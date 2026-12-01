@echo off
setlocal
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File "%~dp0BUILD_ANDROID_ONE_CLICK.ps1"
set "RC=%errorlevel%"
if not "%RC%"=="0" echo Build did not complete successfully. Review the error above.
pause
exit /b %RC%
