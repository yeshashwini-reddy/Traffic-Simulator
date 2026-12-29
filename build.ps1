$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$CppDir = Join-Path $RootDir "cpp_engine"
$BuildDir = Join-Path $CppDir "build"
$ObjDir = Join-Path $BuildDir "obj"

if (!(Test-Path $BuildDir)) { New-Item -ItemType Directory -Path $BuildDir | Out-Null }
if (!(Test-Path $ObjDir)) { New-Item -ItemType Directory -Path $ObjDir | Out-Null }

$Gpp = "g++"
if (Test-Path "c:\msys64\ucrt64\bin\g++.exe") {
    $Gpp = "c:\msys64\ucrt64\bin\g++.exe"
}

$IncludeDir = Join-Path $CppDir "include"
$SrcFiles = Get-ChildItem -Path (Join-Path $CppDir "src") -Filter "*.cpp"
$CoreObjs = @()
$MainObj = $null

foreach ($src in $SrcFiles) {
    $obj = Join-Path $ObjDir ($src.BaseName + ".o")
    $needsCompile = !(Test-Path $obj) -or ($src.LastWriteTime -gt (Get-Item $obj).LastWriteTime)
    if ($needsCompile) {
        Write-Host "Compiling $($src.Name) ..."
        & $Gpp -std=c++17 -O2 -Wall -Wextra -I"$IncludeDir" -c $src.FullName -o "$obj"
        if ($LASTEXITCODE -ne 0) { throw "Failed to compile $($src.Name)" }
    }
    if ($src.Name -eq "main.cpp") {
        $MainObj = $obj
    } else {
        $CoreObjs += $obj
    }
}

$SimExe = Join-Path $BuildDir "traffic_sim.exe"
Write-Host "Linking $SimExe ..."
& $Gpp -std=c++17 -O2 @CoreObjs $MainObj -o "$SimExe"
if ($LASTEXITCODE -ne 0) { throw "Failed to link traffic_sim.exe" }

$TestSrcFiles = Get-ChildItem -Path (Join-Path $CppDir "tests") -Filter "*.cpp"
if ($TestSrcFiles.Count -gt 0) {
    $TestObjs = @()
    foreach ($ts in $TestSrcFiles) {
        $tobj = Join-Path $ObjDir ("test_" + $ts.BaseName + ".o")
        $needsCompile = !(Test-Path $tobj) -or ($ts.LastWriteTime -gt (Get-Item $tobj).LastWriteTime)
        if ($needsCompile) {
            Write-Host "Compiling tests/$($ts.Name) ..."
            & $Gpp -std=c++17 -O2 -Wall -Wextra -I"$IncludeDir" -c $ts.FullName -o "$tobj"
            if ($LASTEXITCODE -ne 0) { throw "Failed to compile $($ts.Name)" }
        }
        $TestObjs += $tobj
    }
    $TestExe = Join-Path $BuildDir "test_cpp.exe"
    Write-Host "Linking $TestExe ..."
    & $Gpp -std=c++17 -O2 @CoreObjs @TestObjs -o "$TestExe"
    if ($LASTEXITCODE -ne 0) { throw "Failed to link test_cpp.exe" }
}

Write-Host "C++ build succeeded."
