param(
    [string]$Rom = '',
    [string]$Framework = '',
    [string]$Ui = '',
    [string]$Oracle = '',
    [string]$Build = 'build',
    [string]$Toolchain = 'C:\msys64\mingw64\bin',
    [string]$Python = '',
    [switch]$NoUi,
    [switch]$Production
)
$ErrorActionPreference='Stop'
$projectRoot=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
. (Join-Path $PSScriptRoot 'python.ps1')
$Python=Get-NativePython $Python
if(!$Rom) { $Rom=Join-Path $projectRoot 'roms\wario_land.vb' }
if(!$Framework) { $Framework=Join-Path $projectRoot 'vbrecomp' }
if(!$Ui) { $Ui=Join-Path $projectRoot 'recomp-ui' }
if(!$Oracle) { $Oracle=Join-Path $projectRoot 'beetle-vb' }
foreach($path in @($Rom,$Framework,$Python,(Join-Path $Toolchain 'cmake.exe'),(Join-Path $Toolchain 'ninja.exe'),
    (Join-Path $Toolchain 'gcc.exe'),(Join-Path $Toolchain 'g++.exe'),(Join-Path $Toolchain 'SDL2.dll'))) {
    if(!(Test-Path -LiteralPath $path)) { throw "Missing dependency: $path" }
}
if(!$NoUi -and !(Test-Path -LiteralPath (Join-Path $Ui 'recomp_ui.cmake'))) {
    throw 'recomp-ui is missing. Run git submodule update --init --recursive.'
}
$expected='abfb74c94c07808d368139db2e875cd91608f95e4ab892ac9b9d0442214c7198'
if((Get-FileHash -LiteralPath $Rom -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expected) { throw 'Wrong Wario Land cartridge revision' }
$Rom=(Resolve-Path -LiteralPath $Rom).Path
$Framework=(Resolve-Path -LiteralPath $Framework).Path
$buildPath=if([IO.Path]::IsPathRooted($Build)) { [IO.Path]::GetFullPath($Build) } else { [IO.Path]::GetFullPath((Join-Path $projectRoot $Build)) }
$previousPath=$env:PATH
function Invoke-Native([string]$Executable,[string[]]$Arguments) {
    $previousPreference=$ErrorActionPreference
    try {
        $ErrorActionPreference='Continue'
        & $Executable @Arguments
        $nativeExit=$LASTEXITCODE
    } finally { $ErrorActionPreference=$previousPreference }
    if($nativeExit -ne 0) { throw "$Executable failed ($nativeExit)" }
}
try {
    $env:PATH=$Toolchain+';'+$env:PATH
    Push-Location -LiteralPath $Framework
    try {
        Invoke-Native $Python @('-u','-m','recompiler.cli.vbrecomp_codegen','--rom',$Rom,'--module','wario_land',
            '--out',(Join-Path $projectRoot 'generated'),'--seeds-toml',(Join-Path $projectRoot 'wario_land.toml'))
    } finally { Pop-Location }
    $options=@('-S',$projectRoot,'-B',$buildPath,'-G','Ninja','-DCMAKE_BUILD_TYPE=Release',
        "-DCMAKE_MAKE_PROGRAM=$Toolchain/ninja.exe","-DCMAKE_C_COMPILER=$Toolchain/gcc.exe",
        "-DCMAKE_CXX_COMPILER=$Toolchain/g++.exe","-DPython3_EXECUTABLE=$Python",
        "-DVBRECOMP_ROOT=$Framework","-DRECOMP_UI_ROOT=$Ui","-DBEETLE_VB_ROOT=$Oracle",
        ('-DWARIO_LAND_UI='+$(if($NoUi){'OFF'}else{'ON'})),
        ('-DVBRECOMP_DEBUG_TOOLS='+$(if($Production){'OFF'}else{'ON'})),
        ('-DVBRECOMP_CPUHOOK='+$(if($Production){'OFF'}else{'ON'})))
    Invoke-Native (Join-Path $Toolchain 'cmake.exe') $options
    Invoke-Native (Join-Path $Toolchain 'cmake.exe') @('--build',$buildPath,'--parallel','8')
    Copy-Item -LiteralPath (Join-Path $Toolchain 'SDL2.dll') -Destination (Join-Path $buildPath 'vbrecomp/runtime/SDL2.dll') -Force
    Invoke-Native (Join-Path $Toolchain 'ctest.exe') @('--test-dir',$buildPath,'--output-on-failure')
} finally { $env:PATH=$previousPath }
