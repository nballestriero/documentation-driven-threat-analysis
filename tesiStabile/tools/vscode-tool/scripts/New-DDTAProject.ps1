<#
.SYNOPSIS
Create and check a new DDTA document project (VS-PROJ-03/04).
.DESCRIPTION
Requires a compatible installed editor and a new directory outside the
framework repository and installation. Does not open VS Code or create
project documents. Open-DDTAProject.ps1 opens the resulting project.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$ProjectRoot,
    [string]$ProjectName,
    [string]$FrameworkRoot = (Join-Path $PSScriptRoot '..\..\..'),
    [string]$InstallRoot = (Join-Path $env:LOCALAPPDATA 'DDTA\Editor'),
    [string]$Python = 'python'
)
$ErrorActionPreference = 'Stop'
$framework = (Resolve-Path -LiteralPath $FrameworkRoot).Path
$destination = (Resolve-Path -LiteralPath $InstallRoot).Path
$project = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($ProjectRoot)
$arguments = @('-B', (Join-Path $PSScriptRoot 'editor_new.py'),
    '--framework-root', $framework, '--install-root', $destination,
    '--project-root', $project)
if ($PSBoundParameters.ContainsKey('ProjectName')) {
    if ([string]::IsNullOrWhiteSpace($ProjectName)) {
        throw 'ProjectName must not be empty.'
    }
    $arguments += @('--project-name', $ProjectName)
}
& $Python @arguments
if ($LASTEXITCODE -ne 0) { throw 'DDTA project creation failed.' }
