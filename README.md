# UniversalSentinel AI — v10 cross-platform testing preview

A read-only malware triage research prototype for Windows, Linux, macOS and Android. The v10 desktop scanner includes automatic file discovery, live progress, coverage reporting, graceful stop and pause/resume between items, English/Bangla and light/dark themes. This is a **tester release, not production antivirus**. The public source and automatic builds are **static-only**; v9 trained AI files are not included. AI and signatures are different detection engines.

## 1. Quick start (one command after prerequisites)

Download the source ZIP from the repository Code menu, extract the entire folder, and open a terminal in that folder. Or, after the owner creates and shares the repository, clone it:

```sh
git clone https://github.com/Dewannoor28/UniversalSentinel-AI.git
cd UniversalSentinel-AI
```

Private repo: sign in to GitHub and ask the owner for collaborator access. Do not run code from an unverified publisher. The first source launch requires Internet access for pip dependencies; subsequent runs reuse `.preview_env`. No training, dataset, Jupyter or D: drive is required for the static preview.

| Platform | One command to set up and launch | One command to build locally |
|---|---|---|
| Windows x64 (CMD) | `RUN_DESKTOP.bat` | `RUN_DESKTOP.bat --build` |
| Ubuntu/Debian/Kali (desktop, terminal) | `bash RUN_DESKTOP.sh` | `bash RUN_DESKTOP.sh --build` |
| macOS (Intel or Apple Silicon, Terminal) | `bash RUN_DESKTOP.sh` | `bash RUN_DESKTOP.sh --build` |
| Android (build host Windows) | install generated APK on Android 8+ | `Android_App\BUILD_ANDROID.bat` |
| Android (build host Linux/macOS) | install generated APK on Android 8+ | `bash Android_App/build_android.sh` |

### Windows prerequisites

Install Python 3.12 x64 with Tcl/Tk and the Python Launcher from https://www.python.org/downloads/. Open CMD in the source folder and run `RUN_DESKTOP.bat`. To create a setup executable, install Inno Setup 6 from https://jrsoftware.org/isdl.php first, then run `RUN_DESKTOP.bat --installer`. Native artifacts are placed in `release_output/`. No administrator rights are requested by the launcher. Do not disable Windows security features to run this preview.

### Linux prerequisites

A graphical desktop, Python **3.12** with venv and Tk, and binutils for PyInstaller builds. Package names vary by distribution; on Ubuntu 24.04 the following are typical:

```sh
sudo apt update
sudo apt install python3.12 python3.12-venv python3-tk binutils
python3.12 -c 'import tkinter; print(tkinter.TkVersion)'
bash RUN_DESKTOP.sh
```

On other releases, install a supported Python 3.12 and matching Tk support via the distribution's documented methods. The launcher does not run sudo or install OS packages. For a headless host use CLI commands below; a GUI needs a display. Linux packages are architecture and glibc dependent; a binary built on a newer distro may not run on older ones. Test on the target OS.

### macOS prerequisites

Install the Python 3.12 macOS installer from https://www.python.org/downloads/ (with working Tk). Verify `python3.12 -c 'import tkinter; print(tkinter.TkVersion)'`, then run `bash RUN_DESKTOP.sh`. Build on the target Mac architecture, not Windows. Keep the app and worker together. Unsigned/unnotarized test builds may be blocked by Gatekeeper; do not bypass company or OS security controls. Production distribution requires signing and notarization.

### Android prerequisites (building on a computer)

Install Android Studio (https://developer.android.com/studio), JDK 17, Gradle 8.9, SDK API 35 and build tools 35.0.0. Configure Java, Android SDK and Gradle on the host; or open `Android_App/` in Android Studio and build a debug APK. The one-command build assumes these prerequisites. APK output: `Android_App/app/build/outputs/apk/debug/app-debug.apk`. Transfer to an authorized test phone; install the APK only under approved security policy. The build is debug-signed; it is not a production Play Store APK. Android 8.0+ (API 26), target SDK 35. Native mobile app has the older static interface and no local AI inference; it can inspect accessible installed APKs, selected files, hashes and basic indicators. It cannot read private app data or guarantee all packages are visible. No iOS support.

## 2. Using the desktop app

- First run **Safe demo** (harmless fixtures, no live malware).
- Choose **Custom file / folder** and select a small folder or an individual file. Report workspace is the report location, not the target. Quick/focused scan automatically caps at 10,000; Custom, Deep and Full have no file-count cap. Full scans the system drive; select another drive via Custom.
- See discovered, processed, remaining, speed, elapsed time, ETA (estimate only), warnings and current path. Pause/Resume and Stop operate between items; a long parse or ADB transfer may delay them. A stopped scan lists discovered pending paths. No resume after process exit or power loss.
- **Incomplete / Skipped** shows file/path and reason (including a review result with a coverage warning). An excluded subtree may have unknown file count. Report folder opens the actual location; Scan history opens prior runs.
- **APK folder** scans accessible `.apk` files. **Android USB** needs installed ADB from https://developer.android.com/tools/releases/platform-tools and explicit USB debugging authorization on your own or approved test phone. `adb devices` must show the authorized device. No root is needed for ordinary scans. Do not root or bypass device controls. The separate existing-root option is only for an already approved lab device.
- Optional ClamAV, trusted YARA rules and hash database require separate setup. Default real-malware hash list is empty. No automatic deletion, cloud upload or real-time protection. Keep existing endpoint protection enabled.

## 3. Report locations and interpretation

Desktop preview report workspace defaults to `~/UniversalSentinel_Reports` (`%USERPROFILE%\UniversalSentinel_Reports` on Windows). Each run is in `Scan_Reports_v10/Desktop/scan_TIMESTAMP/` or `Scan_Reports_v10/Android/scan_TIMESTAMP/` under that workspace. Local AI uses its model project as the workspace. Native Android app exports a text report to the file location chosen in the Android file picker.

| Output | Meaning |
|---|---|
| `dashboard.html` | Offline dashboard; open in browser |
| `report.csv` / `report.json` | Individual results and engine evidence |
| `incomplete_skipped_pending.csv` | Incomplete, excluded, pending and warning paths, reasons |
| `scan_summary.json` | Counts, duration and coverage metadata |
| `scan_journal.jsonl` | Incrementally written processed results |
| `discovered_paths.jsonl` | Desktop discovered paths after enumeration |
| `apks/` | APKs collected in authorized USB scan, when applicable |

Detection = configured signature match; Review = suspicious evidence, not confirmed malware; No indicators = no evidence with enabled engines, not a clean guarantee; Incomplete/Skipped/Pending = coverage limitation. AI score is only available with the separately enabled model pack. Do not share raw reports publicly: they may contain sensitive file paths, hashes and app inventory.

## 4. Test before sharing a build

Run `RUN_DESKTOP.bat --self-test` (Windows CMD) or `bash RUN_DESKTOP.sh --self-test` (Linux/macOS). These source tests do not require training files. For manual testing use [TESTER_CHECKLIST.md](TESTER_CHECKLIST.md). In Safe Demo expect harmless synthetic evidence, not actual malware. Never download or execute live malware on an everyday device. Measure actual elapsed time; no fixed speed guarantee. GUI/OS compatibility must be tested on each native platform. Report-only scanner; protected locations, file/ZIP size budgets, unsupported formats and exclusions apply. Single-threaded analysis; no cache or persistent resume.

CLI examples after first setup (Linux/macOS; on Windows substitute `.preview_env\Scripts\python.exe` and Windows paths):

```sh
.preview_env/bin/python scan_ai.py --project "$HOME/UniversalSentinel_Reports" desktop demo --out "$HOME/UniversalSentinel_Reports/Scan_Reports_v10/Desktop"
.preview_env/bin/python scan_ai.py --project "$HOME/UniversalSentinel_Reports" desktop folder --path "$HOME/Downloads" --max-files 0 --out "$HOME/UniversalSentinel_Reports/Scan_Reports_v10/Desktop"
```

## 5. Existing v9 AI models (separate private test only)

The owner can use `START_V10_LOCAL.bat` with the original `D:\UniversalSentinel_AI\env_v5` and `Results_v9/ALL`, `Trained_Models_v9/ALL`. The six saved-vector parity checks must pass. No retraining needed for this launch. For another OS, the owner must first review dataset/model redistribution rights and company policy, then provide a separately verified trusted model pack and a compatible Python environment with matching library/extractor versions. The public ZIP does **not** include models, training data, parity vectors, or the Python training environment. Do not download arbitrary joblib/pickle files: loading them can execute code. No automatic model download.

For the owner only, an optional minimal private model pack can be exported on the original Windows PC after approval (the destination must not exist). From this repository folder in CMD:

```cmd
call "D:\UniversalSentinel_AI\env_v5\Scripts\activate.bat"
python -c "from pathlib import Path; from build_release import export_pack; export_pack(Path(r'D:\UniversalSentinel_AI'), Path(r'D:\UniversalSentinel_AI\Private_v9_Model_Pack'))"
```

This copies six trained bundles plus schemas, comparison files, 32 saved test vectors and matching predictions per format. It does not include raw datasets, but those vectors are data and must be cleared for sharing. Transfer the pack privately only after authorization and independent integrity verification. Do not commit it to Git. A compatible runtime, including the exact training extractor revision and library versions, is still needed on the other OS.

After installing the exact compatible dependencies in an isolated environment, activate it and run:

```sh
python run_trusted_ai.py /absolute/path/to/trusted-model-pack
```

On Windows, use a quoted Windows path. This command prompts for consent and checks all six models before opening the GUI. This is not a verified Linux/macOS AI port. No Mach-O model, native Android AI, memory or behavioral collector is provided. The owner can create a local Windows portable AI build with `BUILD_WINDOWS_AI_LOCAL.bat`; its own frozen parity and clean-PC tests must pass. Sharing the private model pack needs a separate approval; keep training data, private reports and secrets out of Git.

## 6. GitHub Actions / native build outputs

`.github/workflows/release.yml` is a manual testing workflow. In GitHub Actions, select **Build all platforms → Run workflow**, tag `v10.0.0-preview`. Jobs build static Windows x64 (ZIP + Setup), Linux x64 (tar.gz), macOS Intel and arm64 (ZIP with app + worker), Android debug APK. Successful jobs produce artifacts, SHA256SUMS.txt and a draft release. Native build availability, runner labels, quotas, dependencies and permissions must be verified during the first CI run. Inspect failures; do not publish failed/untested packages. Private repositories can consume Actions minutes. Review signatures, licenses, checksum integrity and test results before publishing. No compiled artifacts included in this source ZIP.

Expected outputs include `UniversalSentinel-Static-v10-Windows-x64.zip`, `UniversalSentinel-Static-v10-Windows-x64-Setup.exe`, `UniversalSentinel-Static-v10-Linux-x64.tar.gz`, `UniversalSentinel-Static-v10-macOS-arm64.zip`, `UniversalSentinel-Static-v10-macOS-x64.zip`, and `UniversalSentinel-Static-v10-Android-test.apk`. Extract the entire archive; do not move the desktop executable alone. Android local build output is `app-debug.apk` as above.

## 7. Current validation and limitations

34 local Python tests passed (including synthetic AI adapter and coverage checks). The owner reported Windows testing completed; independent clean-machine testing is not documented here. Source tests are not an antivirus accuracy or performance benchmark. The new one-command dependency install, PyInstaller native builds and Android Gradle build have not been run end-to-end in this environment. Actual v9 model files are not included. Cross-platform testers should report all failures using the checklist. Do not treat this preview as company production protection. No 100% malware detection guarantee.

Author/maintainer: Dewannoor28. Source shared for authorized testing; commercial/open-source licensing and third-party dependency obligations require owner review before public redistribution.
