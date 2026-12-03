@echo off
setlocal
cd /d "%~dp0"
if not exist scan_input mkdir scan_input
where py >nul 2>nul
if errorlevel 1 (python web_server.py --input scan_input) else (py -3 web_server.py --input scan_input)
pause
