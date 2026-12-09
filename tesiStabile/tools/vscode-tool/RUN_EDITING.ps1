param([Parameter(Mandatory=$true)][string]$RepoRoot)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath $RepoRoot).Path
$tool = $PSScriptRoot
$framework = Join-Path $root 'tesiStabile'
$ontology = Join-Path $framework 'tools\ontology-tool'
$work = Join-Path $root 'cestino_prove_eliminare'
$run = Join-Path $work ('vscode-editing-' + [Guid]::NewGuid().ToString('N'))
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
    $env:PYTHONPATH = (Join-Path $tool 'server')
    python -B -m ddta_workspace.editing_demo --project $project --schema (Join-Path $schema 'core.ttl')
    if ($LASTEXITCODE -ne 0) { throw 'Editing demonstration failed' }
    Write-Host "Project copy: $project"
    Write-Host "Generated vocabulary: $schema"
} finally {
    $env:PYTHONPATH = $oldPython
}
