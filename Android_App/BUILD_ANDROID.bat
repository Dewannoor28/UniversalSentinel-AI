@echo off
setlocal
cd /d "%~dp0"
where gradle >nul 2>nul || (echo Install Gradle 8.9, JDK 17 and SDK 35 first. See README. & pause & exit /b 1)
gradle --no-daemon assembleDebug || (pause & exit /b 1)
echo APK: %CD%\app\build\outputs\apk\debug\app-debug.apk
