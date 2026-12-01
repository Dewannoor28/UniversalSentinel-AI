# UniversalSentinel — release build kit

A bilingual black/white, read-only security research preview for Windows, Linux, macOS and Android. This repository contains **source and build automation, not already compiled installers**. No datasets, live malware, trained models or private signing keys are included.

## বাংলা: GitHub release তৈরি

1. ZIP extract করে ছোট path-এ রাখুন, যেমন `D:\US_Release\UniversalSentinel_GitHub_Release_Kit`। আগের v8 ও `D:\UniversalSentinel_AI` অপরিবর্তিত রাখুন।
2. GitHub-এ নতুন **empty** repository তৈরি করুন, যেমন `UniversalSentinel-AI`। শুরুতে private রাখা ভালো; CI quota/charges পরীক্ষা করুন। Git install না থাকলে https://git-scm.com/downloads থেকে নিন।
3. CMD-তে এই folder-এ গিয়ে নিচের command চালান। `YOUR_USERNAME` আপনার GitHub username দিয়ে বদলান। Repository আগে থেকে files থাকলে এই instructions ব্যবহার করে overwrite করবেন না।

```cmd
 git init -b main
 git add .
 git commit -m "Add cross-platform release build kit"
 git remote add origin https://github.com/YOUR_USERNAME/UniversalSentinel-AI.git
 git push -u origin main
```

GitHub authentication চাইলে নিজের account দিয়ে সম্পন্ন করুন। কোনো token, password, model pack বা signing key commit করবেন না। GitHub username/email configure করতে বলা হলে নিজের identity সেট করুন। `.github/workflows/release.yml` upload হয়েছে কি না দেখুন।

4. GitHub repository → **Actions → Build all platforms → Run workflow**। Default tag `v8.1.0-preview` বা নতুন unique tag দিন। Workflow native runners-এ build করে draft release বানায়; failure হলে job log দেখুন।
5. **Releases**-এ draft খুলে assets download করুন এবং পরিষ্কার test device-এ install/launch, Safe demo, small custom scan, language/theme ও report পরীক্ষা করুন। Source/dependency licensing review ও signing না করে production হিসেবে প্রকাশ করবেন না। সফল পরীক্ষার পর প্রয়োজন হলে **Publish release** চাপুন। তখন public repository-তে download link শেয়ার করা যাবে।

## Downloads for users (once the release has been built and published)

| Platform | Asset | Start |
| --- | --- | --- |
| Windows x64 | `UniversalSentinel-Static-Windows-x64-Setup.exe` | Install, open Start menu app |
| Windows portable | `UniversalSentinel-Static-Windows-x64.zip` | Extract whole folder, open UniversalSentinel.exe |
| Linux x64 | `UniversalSentinel-Static-Linux-x64.tar.gz` | Extract, run UniversalSentinel/UniversalSentinel |
| Apple Silicon | `UniversalSentinel-Static-macOS-arm64.zip` | Extract whole folder, open UniversalSentinel.app |
| Intel Mac | `UniversalSentinel-Static-macOS-x64.zip` | Same, Intel build |
| Android | `UniversalSentinel-Static-Android-test.apk` | Test-install APK on authorized device |

User reports default to `~/UniversalSentinel_Reports` (on Windows, your user profile). Desktop packages include a Python runtime and a separate bundled scan worker; keep all files together. The installer is per-user. USB scanning still needs authorized ADB, optional ClamAV requires an external installation. Linux is built for x64 desktop environments compatible with Ubuntu 22.04. Desktop builds are unsigned/unnotarized; the Android debug build is not a production signed APK and its signing identity may change between builds. Respect OS security warnings; do not disable protective controls. No iOS app.

## AI edition: local Windows test build, separate from public workflow

GitHub workflow deliberately builds **static preview only**. Actual v9 models are stored on your PC and are not in this repository. To try bundling your six own trusted EMBER models, double-click `BUILD_WINDOWS_AI_LOCAL.bat` and approve the prompt. It uses your existing `D:\UniversalSentinel_AI\env_v5`, installs PyInstaller into an isolated local tools folder, and tries to bundle a standalone runtime plus the six models and minimal parity data (up to 32 feature vectors per format, no raw binaries). If successful, it produces an `AI-v9-Local` portable ZIP under `release_output`. It requires the frozen worker to reproduce saved predictions before packaging. Keep the whole extracted folder. It does not upload the result. This build path needs actual Windows testing and can fail due to native dependencies.

Only trusted self-created joblib files should be loaded. Joblib deserialization can execute code. Do not distribute the local AI ZIP until dataset/model redistribution permissions, the included validation vectors, third-party licensing, trusted distribution and independent real-file detection testing have been reviewed. Optional installer build requires Inno Setup 6 and `python build_release.py --ai-project D:\UniversalSentinel_AI --installer` from the matching environment with PyInstaller available. For Linux/macOS AI, native-library parity must be checked separately. Direct Android AI and validated Mach-O AI are not included.

## Security and scope

Static rules and optional external signatures only in public preview. Default verified threat hash list is empty. Hidden/installed files only within OS permissions and scan limits. No fileless, memory or full real-time protection. Never interpret a clean report as proof of safety. The synthetic demo is harmless and tests report flow, not malware accuracy. No upload/delete by default. Review distribution licensing for source dependencies and models before publication.

## Tests

`python -m unittest discover -s tests -p 'test_*.py'` in a research environment with numpy, joblib, scikit-learn and Tk. CI static jobs run scanner/GUI/public-launcher unit tests plus a frozen-worker safe demo; actual user-device tests are still required. See `TEST_STATUS.txt` for what was tested in the authoring environment.
