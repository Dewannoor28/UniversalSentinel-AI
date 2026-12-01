UniversalSentinel v9 local integration pilot
Extract the entire folder separately from v8. Do not overwrite old training artifacts.
1. CHECK_V9_MODELS.bat -> YES (only own trusted joblib files). It reads D:/UniversalSentinel_AI/Results_v9/ALL and Trained_Models_v9/ALL with original env_v5.
2. START_V9_LOCAL.bat -> YES. After GUI opens select D:/UniversalSentinel_AI, trust your own models, XAI, and Safe demo. Then test a small folder containing known benign EXE/APK/PDF files.
3. BUILD_WINDOWS_AI_LOCAL.bat -> YES to attempt the standalone v9 portable ZIP. No GitHub upload. Clean-machine testing required.
Audit: D:/UniversalSentinel_AI/Deployment_Audit_v9.json. GUI reports: Scan_Reports_v9.
Only six EMBER routes are enabled, with BEST_validation_F1.joblib and its recorded threshold (0.5). High-confidence FPR bundles are not automatically used. No claims of universal detection, raw extraction parity, or company deployment readiness. Native Android app remains static. Linux/macOS static builds remain source/build automation; use native OS and compatible dependencies. No prebuilt EXE/APK. Default real-malware hash database is empty.
