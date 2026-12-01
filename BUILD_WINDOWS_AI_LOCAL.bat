@echo off
setlocal
cd /d "%~dp0"
set "PROJECT=D:\UniversalSentinel_AI"
if defined SENTINEL_PROJECT set "PROJECT=%SENTINEL_PROJECT%"
set "PY=%PROJECT%\env_v5\Scripts\python.exe"
if not exist "%PY%" (echo Existing training environment not found: %PY% & pause & exit /b 1)
echo Local v9 test only. This copies your six self-trained v9 models and 32 parity vectors per format.
echo Do not publish the package until redistribution permissions and security have been reviewed.
set /p "OK=Continue with your own trusted models? Type YES: "
if /i not "%OK%"=="YES" exit /b 1
"%PY%" -m pip install --target "%CD%\.release_tools" "pyinstaller>=6.10,<7" || goto fail
set "PYTHONPATH=%CD%\.release_tools"
"%PY%" build_release.py --ai-project "%PROJECT%" || goto fail
echo Local standalone AI portable ZIP created in release_output. Extract the ENTIRE folder.
pause
exit /b 0
:fail
echo Build or parity check failed. Read the error above. Your training data and models were not deleted.
pause
exit /b 1
