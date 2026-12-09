param([Parameter(Mandatory=$true)][string]$RepoRoot)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath $RepoRoot).Path
$tool = $PSScriptRoot
$ontology = Join-Path $root 'tesiStabile\tools\ontology-tool'
$diagnostic = Join-Path $root 'tesiStabile\tools\diagnostic-tool'
$work = Join-Path $root 'cestino_prove_eliminare'
foreach ($path in @($tool, $ontology, $diagnostic)) {
    if (-not (Test-Path -LiteralPath $path -PathType Container)) { throw "Missing: $path" }
}
New-Item -ItemType Directory -Path $work -Force | Out-Null
$oldPython = $env:PYTHONPATH
$oldOntology = $env:DDTA_ONTOLOGY_TOOL
$oldTemp = $env:TEMP
$oldTmp = $env:TMP
$oldTmpDir = $env:TMPDIR
try {
    $env:PYTHONPATH = (@((Join-Path $tool 'server'), (Join-Path $tool 'tests'), $ontology, $diagnostic) -join [IO.Path]::PathSeparator)
    $env:DDTA_ONTOLOGY_TOOL = $ontology
    $env:TEMP = $work
    $env:TMP = $work
    $env:TMPDIR = $work
    python -B -m unittest discover -s (Join-Path $tool 'tests') -v
    if ($LASTEXITCODE -ne 0) { throw 'Foundation tests failed' }
    Write-Host 'PASS: Foundation, isolated engines, reports and ontology editing; no repository sources modified.'
} finally {
    $env:PYTHONPATH = $oldPython
    $env:DDTA_ONTOLOGY_TOOL = $oldOntology
    $env:TEMP = $oldTemp
    $env:TMP = $oldTmp
    $env:TMPDIR = $oldTmpDir
}
