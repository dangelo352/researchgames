@echo off
call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul
cd /d C:\Users\DAngelo\Documents\ChatGPT\xenoverse\researchgames\shim\steam
cl /nologo /O2 /W3 /LD /MD ..\shim_steam.c /Fe:EOSSDK-Win64-Shipping.dll /link /SUBSYSTEM:WINDOWS
if errorlevel 1 exit /b 1
echo BUILD_OK_steam
