# UniversalSentinel AI

Cross-platform malware inspection and security reporting for Windows, Linux, macOS and Android.

UniversalSentinel brings file inspection, application scanning and security evidence into a local interface. It helps users identify suspicious files, investigate accessible Android applications and review scan coverage without automatically modifying or deleting files.

[Download source code](https://github.com/Dewannoor28/UniversalSentinel-AI/archive/refs/heads/main.zip) | [Releases](https://github.com/Dewannoor28/UniversalSentinel-AI/releases) | [Report an issue](https://github.com/Dewannoor28/UniversalSentinel-AI/issues)

## Contents

- [Download and installation](#download-and-installation)
- [Windows](#windows)
- [Linux](#linux)
- [macOS](#macos)
- [Android](#android)
- [Using the scanner](#using-the-scanner)
- [Scan results and reports](#scan-results-and-reports)
- [Troubleshooting](#troubleshooting)
- [Building and testing](#building-and-testing)
- [Security and limitations](#security-and-limitations)

## Download and installation

The source package is available through the green **Code → Download ZIP** button at the top of this repository. Extract the entire ZIP into a writable folder before running any command. There is no need to download training data or install Jupyter.

If a compatible compiled package has been published on the [Releases page](https://github.com/Dewannoor28/UniversalSentinel-AI/releases), use that package instead of installing the development dependencies. Compiled installers and APKs are not included in the source ZIP.

| Platform | Requirements for running from source | Launch / build command |
| --- | --- | --- |
| Windows | Python 3.12 with Tk | `RUN_DESKTOP.bat` |
| Linux | Python 3.12, venv, Tk and graphical desktop | `bash RUN_DESKTOP.sh` |
| macOS | Python 3.12 with Tk, Intel or Apple Silicon Mac | `bash RUN_DESKTOP.sh` |
| Android | Android 8.0 or later; a built APK | Install the APK on the phone |

For desktop source installations, the first launch creates an isolated Python environment and installs the required Python packages automatically. Internet access is needed for the initial dependency setup. Later launches reuse that environment. Install the platform prerequisites first.

## Windows

### Run from the source ZIP

1. Install [Python 3.12 for Windows](https://www.python.org/downloads/). Include the Python launcher and Tcl/Tk support. Select the appropriate x64 installer.
2. Download the source ZIP and select **Extract All**. Open the extracted folder containing `RUN_DESKTOP.bat`.
3. Click the File Explorer address bar, type `cmd` and press Enter. A Command Prompt opens in the correct folder.
4. Run:

```cmd
RUN_DESKTOP.bat
```

Alternatively, double-click `RUN_DESKTOP.bat`. The launcher sets up the required packages and opens the desktop interface. Use the same command for subsequent launches.

### Run a compiled Windows package

When a Windows build is available in Releases, download the x64 portable ZIP or Setup executable. For the portable package, extract everything and double-click `UniversalSentinel.exe`. Keep its accompanying folders next to the executable. For the installer, follow the setup wizard. A successfully bundled Windows package does not need a separate Python installation.

### Build locally

From the source folder, run:

```cmd
RUN_DESKTOP.bat --build
```

For a Windows setup executable, first install [Inno Setup 6](https://jrsoftware.org/isdl.php), then run:

```cmd
RUN_DESKTOP.bat --installer
```

The generated packages are written to `release_output/`.

## Linux

A graphical desktop is required for the desktop interface. The following setup example is for Ubuntu 24.04. On Debian, Kali and other distributions, obtain Python 3.12 and matching Tk/venv packages using the distribution's supported installation methods; package availability varies.

### Install prerequisites

```bash
sudo apt update
sudo apt install python3.12 python3.12-venv python3-tk binutils
python3.12 --version
python3.12 -c "import tkinter; print(tkinter.TkVersion)"
```

If Python 3.12 or its matching Tk module is unavailable through the package manager, install a supported Python 3.12 distribution with Tk before continuing. Binutils is used for local executable builds.

### Download and run

Download and extract the source ZIP. Open a terminal in the extracted folder, or navigate to it. For example, if it was extracted into Downloads:

```bash
cd "$HOME/Downloads/UniversalSentinel-AI-main"
bash RUN_DESKTOP.sh
```

Alternatively, if Git is installed:

```bash
git clone https://github.com/Dewannoor28/UniversalSentinel-AI.git
cd UniversalSentinel-AI
bash RUN_DESKTOP.sh
```

After the initial setup, only `bash RUN_DESKTOP.sh` is required from the source folder. The launcher does not request root privileges or automatically install operating system packages.

### Build or run a standalone Linux application

```bash
bash RUN_DESKTOP.sh --build
```

The Linux archive is saved in `release_output/`. If a matching Linux x64 archive is available in Releases, download and extract the entire TAR.GZ package. Open a terminal in the extracted directory containing the UniversalSentinel executable and run:

```bash
./UniversalSentinel
```

Use a package built for your architecture and a compatible Linux distribution. Linux executable compatibility depends on system libraries, including glibc.

## macOS

The desktop application can be built on Intel and Apple Silicon Macs. Select a package matching the processor listed in **Apple menu → About This Mac**.

### Run from the source ZIP

1. Install [Python 3.12 for macOS](https://www.python.org/downloads/) with working Tk support.
2. Download the source ZIP and extract it.
3. Open Terminal and verify the prerequisites:

```bash
python3.12 --version
python3.12 -c "import tkinter; print(tkinter.TkVersion)"
```

4. Navigate to the extracted folder and launch the application:

```bash
cd "$HOME/Downloads/UniversalSentinel-AI-main"
bash RUN_DESKTOP.sh
```

Change the folder path if you extracted it somewhere else. Alternatively, clone the repository using Git and run the same launcher inside the cloned folder.

### Build or run a standalone Mac application

```bash
bash RUN_DESKTOP.sh --build
```

The Mac ZIP package is saved in `release_output/`. When a compatible compiled package is published in Releases, download and extract it using Finder. Open `UniversalSentinel.app` inside the extracted package, keeping the companion worker folder in place.

From a terminal in the directory containing the application:

```bash
open UniversalSentinel.app
```

Test builds are not necessarily signed or notarized. If macOS or organizational security policy blocks the application, contact the maintainer for an approved signed build. Do not disable system security controls.

## Android

### Install on an Android phone

Android 8.0 (API 26) or later is required. The Android application is separate from the desktop application.

1. Open the [Releases page](https://github.com/Dewannoor28/UniversalSentinel-AI/releases) on the phone.
2. Download the Android APK if a build has been published. Otherwise, build it on a computer using the instructions below.
3. Open the downloaded APK in the Android Files app. Only install a trusted build obtained from the repository maintainer.
4. If installation from that source requires permission, follow the device's approved installation procedure. Do not bypass organizational restrictions or Play Protect.
5. Complete installation and open UniversalSentinel from the app launcher.
6. Choose the installed-app scan or selected-file scan option. Review the detected indicators and export a report using the Android file picker.

Python, Git and Android Studio are not required on the phone. The Android application performs local static inspection of accessible installed APKs and selected files, using hash matching and basic security indicators. Package visibility and file access are subject to Android restrictions. It does not access other applications' private data.

### Build the Android APK on a computer

Install these prerequisites once on the build computer:

| Requirement | Version / source |
| --- | --- |
| Android Studio / SDK tools | [Android Studio](https://developer.android.com/studio) |
| Java Development Kit | JDK 17 |
| Gradle | 8.9 |
| Android SDK platform | API 35 |
| Android SDK build tools | 35.0.0 |

In Android Studio's SDK Manager, install the required SDK platform and build tools. Configure the Android SDK location, Java and Gradle so that the command-line tools are available. Alternatively, open the `Android_App` directory in Android Studio and build a debug APK.

From the extracted repository folder, use the command for your computer:

**Windows Command Prompt**

```cmd
Android_App\BUILD_ANDROID.bat
```

**Linux or macOS Terminal**

```bash
bash Android_App/build_android.sh
```

After a successful build, the APK is available at:

```text
Android_App/app/build/outputs/apk/debug/app-debug.apk
```

Transfer this file to an authorized test phone and install it. This is a debug-signed test APK, not a signed production Play Store release.

### Scan an Android phone from a computer

The desktop Android USB scan provides an additional way to inspect accessible APKs on an authorized phone.

- Install [Android SDK Platform-Tools](https://developer.android.com/tools/releases/platform-tools) on the computer and make `adb` available in PATH.
- On your own or approved test device, enable USB debugging as permitted by device policy, connect the USB cable and approve the computer's authorization request.
- Run `adb devices` to confirm the device is connected and authorized.
- Open UniversalSentinel on the computer, select Android USB scan and start scanning.
- Review the APK results and coverage report. Disconnect the phone and turn off USB debugging when finished, if appropriate.

Ordinary USB scanning does not require root access. Do not root devices or circumvent access restrictions.

## Using the scanner

Start with **Safe demo** to check that the interface, scanning workflow and report generation work. The demo uses harmless test files.

| Scan mode | Purpose |
| --- | --- |
| Quick scan | Selected common security-relevant locations, automatically capped at 10,000 files |
| Deep scan | Broader system and application inspection |
| Full scan | Accessible files on the system drive, subject to exclusions |
| Custom file / folder | Inspect an individual file, directory or selected drive |
| APK folder | Inspect accessible APK files in a selected folder |
| Android USB | Inspect accessible APKs on an authorized connected phone |
| Inventory / focused inspection | Review supported installed applications and security-relevant locations |

For Custom, Deep and Full scans, there is no manual file-count cap. Permission restrictions, unsupported file formats, size budgets and exclusions still apply.

To scan a folder, select the Custom file / folder mode, browse to the target, then start the scan. The report workspace is where results are stored; it is not the scan target.

The desktop interface displays discovered and processed items, remaining items, scan speed, elapsed time, estimated remaining time and coverage warnings. Pause, resume and stop operate between items; a large file or USB transfer may delay the response. A stopped scan records discovered pending files. Resuming after application exit is not supported.

## Scan results and reports

| Result | Meaning |
| --- | --- |
| Detection | A configured signature matched |
| Review | Suspicious evidence that requires investigation |
| No indicators | No evidence was found by the enabled engines; not a guarantee of safety |
| Incomplete | One or more analysis steps could not be completed |
| Skipped | An item or location was excluded or could not be inspected |
| Pending | A discovered item was not processed before the scan stopped or reached its limit |
| Test marker | Harmless evidence generated by the demo |

Select **Incomplete / Skipped** to review file names, full paths and reasons. A suspicious result may also contain a coverage warning. If an entire directory is inaccessible, the number of files inside it may be unknown.

Select **Report folder** to open the exact output directory. **Scan history** opens earlier runs.

Default desktop report workspace:

| Platform | Location |
| --- | --- |
| Windows | `%USERPROFILE%\UniversalSentinel_Reports` |
| Linux | `~/UniversalSentinel_Reports` |
| macOS | `~/UniversalSentinel_Reports` |
| Android | Location selected in the Android export dialog |

Each desktop scan creates its own timestamped output folder below the workspace, under `Scan_Reports/Desktop/` or `Scan_Reports/Android/`. Use the Report folder button to locate the exact directory.

| Report file | Contents |
| --- | --- |
| `dashboard.html` | Interactive offline report |
| `report.csv` | Individual scan results in spreadsheet format |
| `report.json` | Detailed structured evidence |
| `incomplete_skipped_pending.csv` | Coverage exceptions and reasons |
| `scan_summary.json` | Counts, scan duration and coverage |
| `scan_journal.jsonl` | Incrementally recorded scan results |
| `discovered_paths.jsonl` | Discovered desktop paths |

The native Android app exports a text report. Keep reports private because file paths, hashes and application inventories can reveal sensitive information.

## Troubleshooting

| Problem | What to check |
| --- | --- |
| Launcher or command not found | Extract the ZIP first and open the terminal in the folder containing the launcher |
| Python version error | Install Python 3.12 and verify the version before launching |
| Tkinter missing | Install matching Tk support and verify that `import tkinter` succeeds |
| Dependency installation fails | Check Internet access and the package-installation error; rerun after resolving it |
| No GUI on Linux | Use a graphical desktop session with a working display |
| USB device not found | Verify ADB installation, cable, USB authorization and `adb devices` |
| APK build fails | Check JDK 17, Gradle 8.9, SDK platform 35 and build tools 35.0.0 |
| Scan takes a long time | Use a smaller target first; large files and archives increase processing time |
| Some files were not scanned | Open the incomplete/skipped report for the reason |
| Native executable is blocked | Use an approved compatible build or contact the maintainer |

Do not disable antivirus or operating system security protections to resolve installation problems.

## Building and testing

To verify the desktop source installation, run:

**Windows**

```cmd
RUN_DESKTOP.bat --self-test
```

**Linux / macOS**

```bash
bash RUN_DESKTOP.sh --self-test
```

Run the Safe demo and inspect the generated reports. Use the [tester checklist](TESTER_CHECKLIST.md) for additional platform-specific checks.

Maintainers can build all platform packages through **Actions → Build all platforms → Run workflow**. Choose an unused semantic release tag. Successful jobs produce Windows, Linux, macOS and Android artifacts, checksums and a draft release for review. Native packages must be tested, and signing and distribution requirements reviewed, before publishing. Source tests do not establish malware-detection accuracy or guarantee native compatibility.

## Security and limitations

UniversalSentinel is a read-only security inspection tool currently provided for evaluation. The distributed package uses static analysis, file hashes and configured security rules. Optional ClamAV and trusted YARA signatures require separate installation and configuration; the default real-malware hash list is empty. Trained machine-learning models are not included in the public package.

No automatic file deletion, cloud upload, real-time protection, memory scanning or runtime behavioral detection is provided. The native Android application and desktop interface have different capabilities. Protected locations, unsupported formats and archive safety limits affect coverage. The scanner cannot guarantee that every malware sample will be detected.

Keep existing endpoint protection enabled, scan only files and devices you are authorized to inspect, and do not use live malware on an everyday computer. Review organizational policy and third-party licensing before commercial distribution.

## Project layout

| Path | Purpose |
| --- | --- |
| `RUN_DESKTOP.bat` / `RUN_DESKTOP.sh` | Desktop setup and launch |
| `desktop.py` | Desktop security interface |
| `scan_ai.py`, `sentinel.py`, `universal.py` | File and application inspection |
| `scan_progress.py` | Progress and coverage tracking |
| `Android_App/` | Native Android application |
| `rules/` | Configurable detection rules |
| `tests/` | Automated checks |
| `build_release.py` | Native package builder |

## Maintainer

Dewannoor28 · [GitHub profile](https://github.com/Dewannoor28)

For installation problems or reproducible defects, use [GitHub Issues](https://github.com/Dewannoor28/UniversalSentinel-AI/issues). Include the operating system, architecture, command and relevant error message, with private paths and sensitive information removed.
