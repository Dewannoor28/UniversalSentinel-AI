@echo off
setlocal
cd /d "%~dp0"
set "SENTINEL_PROJECT=D:\UniversalSentinel_AI"
set "PY=%SENTINEL_PROJECT%\env_v5\Scripts\python.exe"
set "SENTINEL_MODEL_ROOT="
if not exist "%PY%" (echo Compatible project Python not found. & pause & exit /b 1)
if not exist "%SENTINEL_PROJECT%\Trained_Models_v9\ALL" (echo Trained model directory missing. & pause & exit /b 1)
echo Use only the joblib models you trained yourself. Never load untrusted files.
set /p "OK=Check your own trusted models? Type YES: "
if /i not "%OK%"=="YES" exit /b 1
"%PY%" scan_ai.py --project "%SENTINEL_PROJECT%" --trusted-local-models check
if errorlevel 1 (echo One or more models failed compatibility. Read Deployment_Audit.json. & pause & exit /b 1)
echo All six saved-vector parity tests passed. Raw-file validation remains required.
set "SENTINEL_TRUST_CONFIRMED=1"
if /i "%~1"=="--gui-tools" (
  "%PY%" -m pip install "tkinterdnd2>=0.4,<1" "keyring>=25,<27"
  if errorlevel 1 echo Optional GUI add-ons failed; Browse and session-only API remain available.
)
"%PY%" desktop.py
if errorlevel 1 pause
