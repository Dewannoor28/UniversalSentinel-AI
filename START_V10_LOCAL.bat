@echo off
setlocal
cd /d "%~dp0"
set "SENTINEL_PROJECT=D:\UniversalSentinel_AI"
set "PY=%SENTINEL_PROJECT%\env_v5\Scripts\python.exe"
set "SENTINEL_MODEL_ROOT="
if not exist "%PY%" (echo Original env_v5 Python not found. & pause & exit /b 1)
if not exist "%SENTINEL_PROJECT%\Trained_Models_v9\ALL" (echo v9 ALL model directory missing. & pause & exit /b 1)
echo Use only the joblib models you trained yourself. Never load untrusted files.
set /p "OK=Check your own trusted v9 models? Type YES: "
if /i not "%OK%"=="YES" exit /b 1
"%PY%" scan_ai.py --project "%SENTINEL_PROJECT%" --trusted-local-models check
if errorlevel 1 (echo One or more v9 models failed compatibility. Read Deployment_Audit_v9.json. & pause & exit /b 1)
echo All six v9 saved-vector parity tests passed. Raw-file validation remains required.
set "SENTINEL_TRUST_CONFIRMED=1"
"%PY%" desktop_v7.py
if errorlevel 1 pause
