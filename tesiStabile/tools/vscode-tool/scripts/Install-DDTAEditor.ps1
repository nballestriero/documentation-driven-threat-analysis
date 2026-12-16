<#
.SYNOPSIS
Install or update the isolated Windows x64 DDTA editor (VS-SETUP-01/02/06/07).
.DESCRIPTION
Delegates to the standard-library Python installer. Close all DDTA editor
windows before updating. No source or project is modified. The installed
release becomes active only after verification.
#>
[CmdletBinding()]
param(
    [string]$FrameworkRoot = (Join-Path $PSScriptRoot '..\..\..'),
    [string]$InstallRoot = (Join-Path $env:LOCALAPPDATA 'DDTA\Editor'),
    [string]$Python = 'python',
    [switch]$Update
)
$ErrorActionPreference = 'Stop'
$framework = (Resolve-Path -LiteralPath $FrameworkRoot).Path
$destination = [IO.Path]::GetFullPath($InstallRoot)
$arguments = @('-B', (Join-Path $PSScriptRoot 'editor_setup.py'),
    '--framework-root', $framework, '--install-root', $destination)
if ($Update) { $arguments += '--update' }
& $Python @arguments
if ($LASTEXITCODE -ne 0) { throw 'DDTA editor installation failed.' }
