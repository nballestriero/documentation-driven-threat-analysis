param([Parameter(Mandatory=$true)][string]$RepoRoot)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath $RepoRoot).Path
$tool = $PSScriptRoot
$framework = Join-Path $root 'tesiStabile'
$ontology = Join-Path $framework 'tools\ontology-tool'
$work = Join-Path $root 'cestino_prove_eliminare'
$run = Join-Path $work ('vscode-session-' + [Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $run -Force | Out-Null
$project = Join-Path $run 'project'
Copy-Item -LiteralPath (Join-Path $tool 'examples\contract-project') -Destination $project -Recurse
$schema = Join-Path $run 'schema'
$config = Join-Path $project 'ddta-project.yaml'
$quoted = ConvertTo-Json -InputObject $framework -Compress
$text = [IO.File]::ReadAllText($config)
$text = $text -replace '(?m)^frameworkRoot:.*$', ('frameworkRoot: ' + $quoted)
[IO.File]::WriteAllText($config, $text, (New-Object System.Text.UTF8Encoding($false)))
$oldPython = $env:PYTHONPATH
try {
    $env:PYTHONPATH = $ontology
    python -B (Join-Path $ontology 'ontology_from_md.py') --source (Join-Path $framework 'ontologies\core\DDTA_CORE.md') --generate --output-dir $schema
    if ($LASTEXITCODE -ne 0) { throw 'Ontology generation failed' }
    $extension = Join-Path $run 'extension'
    Copy-Item -LiteralPath (Join-Path $tool 'extension') -Destination $extension -Recurse
    Copy-Item -LiteralPath (Join-Path $tool 'server') -Destination (Join-Path $run 'server') -Recurse
    # VS-ENV-01: use the same validated dependency in every disposable session.
    $dependencyFile = Join-Path $tool 'editor-dependencies.json'
    Copy-Item -LiteralPath $dependencyFile -Destination (Join-Path $run 'editor-dependencies.json')
    $dependencies = (Get-Content -LiteralPath $dependencyFile -Raw | ConvertFrom-Json).extensions
    $userData = Join-Path $run 'user-data'
    $extensions = Join-Path $run 'extensions'
    New-Item -ItemType Directory -Force -Path $userData,$extensions | Out-Null
    $userSettings = Join-Path $userData 'User'
    New-Item -ItemType Directory -Force -Path $userSettings | Out-Null
    [IO.File]::WriteAllText((Join-Path $userSettings 'settings.json'), '{"extensions.autoUpdate":false,"extensions.autoCheckUpdates":false}', (New-Object System.Text.UTF8Encoding($false)))
    foreach ($dependency in $dependencies) {
        $expected = "$($dependency.id)@$($dependency.version)"
        $installed = @(code --user-data-dir $userData --extensions-dir $extensions --list-extensions --show-versions)
        if ($LASTEXITCODE -ne 0) { throw 'Extension inventory failed' }
        if ($installed -notcontains $expected) {
            code --user-data-dir $userData --extensions-dir $extensions --install-extension $expected --force
            if ($LASTEXITCODE -ne 0) { throw "Dependency installation failed: $expected" }
        }
        $installed = @(code --user-data-dir $userData --extensions-dir $extensions --list-extensions --show-versions)
        if ($LASTEXITCODE -ne 0 -or $installed -notcontains $expected) { throw "Dependency version mismatch: $expected" }
        Write-Host "PASS: $expected"
    }
    # The syntax probe is not part of model/*.ttl or knowledge/*.ttl.
    $probe = Join-Path $project 'syntax-probe.ttl'
    [IO.File]::WriteAllText($probe, "@prefix ex: <urn:demo:> .`nex:SyntaxProbe a ex:Thing", (New-Object System.Text.UTF8Encoding($false)))
    $settingsDir = Join-Path $project '.vscode'
    New-Item -ItemType Directory -Path $settingsDir -Force | Out-Null
    $settings = @{'ddta.startupCheck' = $true; 'ddta.debugTrace' = $true; 'ddta.python' = (Get-Command python).Source; 'ddta.schema' = (Join-Path $schema 'core.ttl'); 'ddta.reportRoot' = (Join-Path $run 'reports'); 'files.associations' = @{'*.ttl' = 'turtle'}}
    [IO.File]::WriteAllText((Join-Path $settingsDir 'settings.json'), ($settings | ConvertTo-Json -Depth 6), (New-Object System.Text.UTF8Encoding($false)))
    Push-Location $extension
    try {
        npm.cmd install --cache (Join-Path $run 'npm-cache') --no-audit --no-fund
        if ($LASTEXITCODE -ne 0) { throw 'npm install failed' }
        npm.cmd run compile
        if ($LASTEXITCODE -ne 0) { throw 'TypeScript compilation failed' }
    } finally { Pop-Location }
    Write-Host "PASS: vocabulary generation and TypeScript compilation"
    Write-Host "VS Code will run automatic editor checks. See Output > DDTA Language Server."
    Write-Host "Project: $project"
    Write-Host "Session: $run"
    code --new-window --user-data-dir (Join-Path $run 'user-data') --extensions-dir (Join-Path $run 'extensions') --extensionDevelopmentPath=$extension $project
    if ($LASTEXITCODE -ne 0) { throw 'VS Code launch failed' }
} finally { $env:PYTHONPATH = $oldPython }
