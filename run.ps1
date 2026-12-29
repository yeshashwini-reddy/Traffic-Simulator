param(
    [int]$Port = 8000
)

$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$VenvPython = Join-Path $RootDir ".venv\Scripts\python.exe"
$SimExe = Join-Path $RootDir "cpp_engine\build\traffic_sim.exe"

if (!(Test-Path $SimExe)) {
    Write-Host "C++ binary not found. Building C++ engine first..."
    & (Join-Path $RootDir "build.ps1")
}

if (!(Test-Path $VenvPython)) {
    throw "Virtual environment not found at $VenvPython"
}

function Test-PortBusy([int]$P) {
    $conn = Get-NetTCPConnection -LocalPort $P -State Listen -ErrorAction SilentlyContinue
    return ($null -ne $conn)
}

if (Test-PortBusy $Port) {
    $Fallback = 8010
    while (Test-PortBusy $Fallback) {
        $Fallback++
    }
    Write-Host "Port $Port is already in use; selecting free port $Fallback."
    $Port = $Fallback
}

Write-Host "Starting Intelligent Traffic Flow Optimization System on http://127.0.0.1:$Port ..."
& $VenvPython -m uvicorn backend.main:app --host 127.0.0.1 --port $Port
