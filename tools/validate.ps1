param(
    [string]$Framework = '',
    [string]$Build = 'build',
    [string]$Rom = '',
    [string]$Route = 'tests/boot-route.json',
    [string]$Out = 'validation/boot',
    [string]$Python = '',
    [int]$Port = 4790,
    [switch]$Gates,
    [switch]$NativeOnly
)
$ErrorActionPreference='Stop'
$projectRoot=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
if(!$Framework) { $Framework=Join-Path $projectRoot 'vbrecomp' }
if(!$Rom) { $Rom=Join-Path $projectRoot 'roms/wario_land.vb' }
. (Join-Path $PSScriptRoot 'python.ps1')
$Python=Get-NativePython $Python
$buildPath=if([IO.Path]::IsPathRooted($Build)) { [IO.Path]::GetFullPath($Build) } else { [IO.Path]::GetFullPath((Join-Path $projectRoot $Build)) }
$outPath=if([IO.Path]::IsPathRooted($Out)) { [IO.Path]::GetFullPath($Out) } else { [IO.Path]::GetFullPath((Join-Path $projectRoot $Out)) }
$routePath=if([IO.Path]::IsPathRooted($Route)) { $Route } else { Join-Path $projectRoot $Route }
if($Gates -and $NativeOnly) { throw 'Use -NativeOnly for comparison and run -Gates separately.' }
if(Test-Path -LiteralPath $outPath) { throw "Use a new validation directory: $outPath" }
$arguments=@((Join-Path $Framework 'tools/cosim.py'),$(if($Gates){'gates'}else{'compare'}),
    '--runtime',(Join-Path $buildPath 'vbrecomp/runtime/WarioLandVirtualBoyRecomp.exe'),
    '--oracle',(Join-Path $buildPath 'vbrecomp/runtime/vb-beetle.exe'),
    '--rom',$Rom,'--route',$routePath,'--out',$outPath,'--port',"$Port")
if($NativeOnly) { $arguments+=@('--a-mode','native') }
& $Python @arguments
if($LASTEXITCODE) { throw "Parity validation failed; see $outPath" }
