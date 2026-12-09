param([Parameter(Mandatory=$true)][string]$RepoRoot)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath $RepoRoot).Path
$tool = $PSScriptRoot
$framework = Join-Path $root 'tesiStabile'
$work = Join-Path $root 'cestino_prove_eliminare'
$run = Join-Path $work ('vscode-analysis-' + [Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $run -Force | Out-Null
$project = Join-Path $run 'project'
Copy-Item -LiteralPath (Join-Path $tool 'examples\contract-project') -Destination $project -Recurse
$config = Join-Path $project 'ddta-project.yaml'
$quoted = ConvertTo-Json -InputObject $framework -Compress
$text = [IO.File]::ReadAllText($config)
$text = $text -replace '(?m)^frameworkRoot:.*$', ('frameworkRoot: ' + $quoted)
[IO.File]::WriteAllText($config, $text, (New-Object System.Text.UTF8Encoding($false)))
$oldPython = $env:PYTHONPATH
try {
    $env:PYTHONPATH = (Join-Path $tool 'server')
    python -B -m ddta_workspace.cli --project $project --output (Join-Path $run 'reports')
    if ($LASTEXITCODE -ne 0) { throw 'Analysis did not complete; inspect report paths above' }
    Write-Host "Project copy: $project"
    $report = Get-ChildItem -LiteralPath (Join-Path $run 'reports') -Filter report.md -Recurse | Select-Object -First 1
    if ($report) { Write-Host "Report: $($report.FullName)"; code -r $report.FullName }
} finally { $env:PYTHONPATH = $oldPython }
