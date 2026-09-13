param(
    [string]$Rom = '',
    [string]$Build = 'build',
    [switch]$Direct
)
$ErrorActionPreference = 'Stop'
$projectRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$buildPath = if ([IO.Path]::IsPathRooted($Build)) { $Build } else { Join-Path $projectRoot $Build }
$executable = Join-Path $buildPath 'vbrecomp/runtime/WarioLandVirtualBoyRecomp.exe'
if (!(Test-Path -LiteralPath $executable)) { throw 'Build the game first with tools/build.ps1.' }
$arguments = @($(if ($Direct) { '--no-launcher' } else { '--launcher' }))
if ($Rom) { $arguments += @('--rom', (Resolve-Path -LiteralPath $Rom).Path) }
& $executable @arguments
if ($LASTEXITCODE) { throw "Wario Land exited with code $LASTEXITCODE" }
