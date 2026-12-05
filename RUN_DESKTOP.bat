@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 goto fallback
py -3 -c "import sys, tkinter; assert sys.version_info.major == 3 and sys.version_info.minor >= 10" >nul 2>nul
if not errorlevel 1 (
  py -3 launch_preview.py %*
  goto result
)
for %%V in (3.14 3.13 3.12 3.11 3.10 3.15) do (
  py -%%V -c "import tkinter" >nul 2>nul
  if not errorlevel 1 (
    py -%%V launch_preview.py %*
    goto result
  )
)
:fallback
python -c "import sys, tkinter; assert sys.version_info.major == 3 and sys.version_info.minor >= 10" >nul 2>nul
if errorlevel 1 (
  echo Install Python 3.10 or newer with Tcl/Tk support. See README.
  pause
  exit /b 1
)
python launch_preview.py %*
:result
set "RC=%errorlevel%"
if not "%RC%"=="0" pause
exit /b %RC%
