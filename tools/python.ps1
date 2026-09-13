function Get-NativePython([string]$Requested) {
    if ($Requested) { return (Resolve-Path -LiteralPath $Requested).Path }
    $launcher = Get-Command py.exe -ErrorAction SilentlyContinue
    if ($launcher) {
        $candidate = & $launcher.Source -3 -c 'import sys; print(sys.executable)'
        if ($LASTEXITCODE -eq 0 -and (Test-Path -LiteralPath $candidate)) { return $candidate }
    }
    $candidate = Get-Command python.exe -All -ErrorAction SilentlyContinue |
        Where-Object { $_.Source -notmatch '\\usr\\bin\\|\\WindowsApps\\' } |
        Select-Object -First 1
    if ($candidate) { return $candidate.Source }
    throw 'Pass -Python with the absolute path to a native Windows Python 3.11+ interpreter.'
}
