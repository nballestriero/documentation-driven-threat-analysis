<#
.SYNOPSIS
Check or open a project with an installed DDTA editor (VS-SETUP-03/04/05/07).
.DESCRIPTION
No download or build. CheckOnly does not write project settings. Normal mode
updates only managed DDTA settings in a strict JSON object. Trust the project
explicitly in VS Code. Close the previous DDTA window before reopening.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$ProjectRoot,
    [string]$FrameworkRoot = (Join-Path $PSScriptRoot '..\..\..'),
    [string]$InstallRoot = (Join-Path $env:LOCALAPPDATA 'DDTA\Editor'),
    [string]$Python = 'python',
    [switch]$CheckOnly
)
$ErrorActionPreference = 'Stop'
$framework = (Resolve-Path -LiteralPath $FrameworkRoot).Path
$project = (Resolve-Path -LiteralPath $ProjectRoot).Path
$destination = (Resolve-Path -LiteralPath $InstallRoot).Path
$arguments = @('-B', (Join-Path $PSScriptRoot 'editor_open.py'),
    '--framework-root', $framework, '--install-root', $destination,
    '--project-root', $project)
if ($CheckOnly) { $arguments += '--check-only' }
& $Python @arguments
if ($LASTEXITCODE -ne 0) { throw 'DDTA project launch failed.' }
