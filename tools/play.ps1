param(
    [string]$Rom = '',
    [string]$Build = 'build',
    [switch]$Direct,
    [ValidateSet('', 'on', 'off')][string]$Color = '',
    [ValidateSet('', 'off', 'adaptive', '16:9', '21:9', '32:9')][string]$Widescreen = '',
    [string]$Profile = ''
)
$ErrorActionPreference = 'Stop'
$projectRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$buildPath = if ([IO.Path]::IsPathRooted($Build)) { $Build } else { Join-Path $projectRoot $Build }
$executable = Join-Path $buildPath 'vbrecomp/runtime/WarioLandVirtualBoyRecomp.exe'
if (!(Test-Path -LiteralPath $executable)) { throw 'Build the game first with tools/build.ps1.' }
if ($Color -or $Widescreen -or $Profile) {
    . (Join-Path $PSScriptRoot 'python.ps1')
    $python = Get-NativePython ''
    $launchArguments = @((Join-Path $PSScriptRoot 'launch_enhanced.py'), '--exe', $executable)
    if ($Rom) { $launchArguments += @('--rom', (Resolve-Path -LiteralPath $Rom).Path) }
    if ($Color) { $launchArguments += @('--color', $Color) }
    if ($Widescreen) { $launchArguments += @('--widescreen', $Widescreen) }
    if ($Direct) { $launchArguments += '--direct' }
    if ($Profile) {
        $profilePath = if ([IO.Path]::IsPathRooted($Profile)) { $Profile } else { Join-Path $projectRoot $Profile }
        $launchArguments += @('--profile', $profilePath)
    }
    & $python @launchArguments
    if ($LASTEXITCODE) { throw "Wario Land exited with code $LASTEXITCODE" }
    return
}
$arguments = @($(if ($Direct) { '--no-launcher' } else { '--launcher' }))
if ($Rom) { $arguments += @('--rom', (Resolve-Path -LiteralPath $Rom).Path) }
& $executable @arguments
if ($LASTEXITCODE) { throw "Wario Land exited with code $LASTEXITCODE" }
