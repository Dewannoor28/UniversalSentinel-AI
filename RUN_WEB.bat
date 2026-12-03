@echo off
setlocal
cd /d "%~dp0"
if not exist scan_input mkdir scan_input
set "PROBE=import sys, http.server, sqlite3; sys.exit(0 if sys.version_info.major == 3 and sys.version_info.minor >= 10 else 1)"
where py >nul 2>nul
if errorlevel 1 goto fallback
py -3 -c "%PROBE%" >nul 2>nul
if not errorlevel 1 (
  set "PYVER=-3"
  goto launch_py
)
for %%V in (3.14 3.13 3.12 3.11 3.10 3.15) do (
  py -%%V -c "%PROBE%" >nul 2>nul
  if not errorlevel 1 (
    set "PYVER=-%%V"
    goto launch_py
  )
)
:fallback
python -c "%PROBE%" >nul 2>nul
if errorlevel 1 (
  echo No working Python 3.10+ interpreter found. Check py -0p and python --version.
  pause
  exit /b 1
)
python -c "import sys; print('Using Python:', sys.executable, sys.version.split()[0])"
if /i "%~1"=="--check" exit /b 0
python web_server.py --input scan_input
goto result
:launch_py
py %PYVER% -c "import sys; print('Using Python:', sys.executable, sys.version.split()[0])"
if /i "%~1"=="--check" exit /b 0
py %PYVER% web_server.py --input scan_input
:result
set "RC=%errorlevel%"
if not "%RC%"=="0" pause
exit /b %RC%
