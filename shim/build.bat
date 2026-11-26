@echo off
rem Build EOSSDK-Win64-Shipping.dll shim (MSVC x64)
setlocal
set VCBUILD="C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
if not exist %VCBUILD% (
  set VCBUILD="C:\Program Files (x86)\Microsoft Visual Studio\2019\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
)
if not exist %VCBUILD% (
  echo vcvars64.bat not found
  exit /b 1
)
call %VCBUILD% >nul
cd /d %~dp0
cl /nologo /O2 /W3 /LD /MD shim.c /Fe:EOSSDK-Win64-Shipping.dll /link /SUBSYSTEM:WINDOWS
if errorlevel 1 exit /b 1
echo BUILD OK
where dumpbin >nul 2>nul
if not errorlevel 1 dumpbin /exports EOSSDK-Win64-Shipping.dll | find /c ": "
endlocal
