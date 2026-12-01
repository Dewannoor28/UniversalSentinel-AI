@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 goto fallback
py -3.12 launch_preview.py %*
goto result
:fallback
python launch_preview.py %*
:result
set "RC=%errorlevel%"
if not "%RC%"=="0" pause
exit /b %RC%
