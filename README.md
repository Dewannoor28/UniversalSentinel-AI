# UniversalSentinel AI

Cross-platform malware inspection and security reporting for Windows, Linux, macOS and Android.

UniversalSentinel brings file inspection, application scanning and security evidence into a local interface. It helps users identify suspicious files, investigate accessible Android applications and review scan coverage without automatically modifying or deleting files.

[Download source code](https://github.com/Dewannoor28/UniversalSentinel-AI/archive/refs/heads/main.zip) | [Android APK / Releases](https://github.com/Dewannoor28/UniversalSentinel-AI/releases) | [Report an issue](https://github.com/Dewannoor28/UniversalSentinel-AI/issues)

**Using an Android phone?** [Download UniversalSentinel Android APK](https://github.com/Dewannoor28/UniversalSentinel-AI/releases/download/android-test-46685916058-1/UniversalSentinel-Android.apk) ([SHA-256 checksum](https://github.com/Dewannoor28/UniversalSentinel-AI/releases/download/android-test-46685916058-1/SHA256SUMS.txt)). Android 8.0 or later. No computer, Python or Gradle is needed to install the APK. This is a debug-signed testing build; physical-device testing is still pending. You can also build your own APK from source. See [Android installation](#android) for details. The same APK is also available in the [main repository file list](https://github.com/Dewannoor28/UniversalSentinel-AI/blob/main/UniversalSentinel-Android.apk). Open the file and choose Download raw file.

## Contents

- [Download and installation](#download-and-installation)
- [Windows](#windows)
- [Linux](#linux)
- [macOS](#macos)
- [Android](#android)
- [CLI, local web dashboard and Docker](#cli-local-web-dashboard-and-docker)
- [Optional VirusTotal reputation research](#optional-virustotal-reputation-research)
- [Supported files and security checks](#supported-files-and-security-checks)
- [Using the scanner](#using-the-scanner)
- [First scan checklist](#first-scan-checklist)
- [Scan results and reports](#scan-results-and-reports)
- [Troubleshooting](#troubleshooting)
- [Building and testing](#building-and-testing)
- [Security and limitations](#security-and-limitations)

## Download and installation

There are two ways to use UniversalSentinel:

1. **Source package:** download, extract and run a launcher after installing the platform prerequisites.
2. **Compiled package:** download a compatible installer, portable archive or Android APK from [Releases](https://github.com/Dewannoor28/UniversalSentinel-AI/releases), when one has been published. These packages do not need the Python development environment.

The source ZIP is not a compiled desktop installer; the repository also includes the published Android testing APK. A release must be built and tested before it is published.

### Quick setup

Download and extract the [source ZIP](https://github.com/Dewannoor28/UniversalSentinel-AI/archive/refs/heads/main.zip). Open a terminal in the extracted folder.

| Platform | Quick command or action | Details |
| --- | --- | --- |
| Windows CMD | `RUN_DESKTOP.bat` | [Windows setup](#windows) |
| Linux / Kali / Ubuntu | `bash RUN_DESKTOP.sh` | [Linux setup](#linux) |
| macOS | `bash RUN_DESKTOP.sh` | [macOS setup](#macos) |
| Android phone | [Download and install APK](https://github.com/Dewannoor28/UniversalSentinel-AI/releases/download/android-test-46685916058-1/UniversalSentinel-Android.apk) | [Android setup](#android) |
| Build Android APK on Windows | `BUILD_ANDROID_ONE_CLICK.bat` | [Android setup](#android) |
| Build Android APK on Linux/macOS | `bash Android_App/build_android.sh` | [Android setup](#android) |

**Desktop prerequisites:** Python 3.10 or newer with Tk and a graphical desktop (tested 3.10–3.14; later versions and optional dependency combinations are not guaranteed). Launchers select an available compatible interpreter. The basic static GUI and scanner do not require pip packages or an Internet connection. For expanded APK manifest decoding, run the launcher with `--apk-tools`; this installs the optional Androguard decoder in a Python-version-specific environment. Native packaging with `--build` or `--installer` also installs its own dependencies and may require additional OS tools. Optional libraries may not yet support every Python release. Check [compatibility runs](https://github.com/Dewannoor28/UniversalSentinel-AI/actions/workflows/compatibility.yml) for tested combinations. Android APK installation requires no Python.

**Kali / Debian / Ubuntu:** if Tk is missing, use the distribution's current Python packages:

```bash
sudo apt update
sudo apt install -y python3 python3-tk python3-venv
bash RUN_DESKTOP.sh
```

Do not replace system Python or force installation of an unavailable Python 3.12 package.

### Download the source

1. Open the [repository](https://github.com/Dewannoor28/UniversalSentinel-AI).
2. Click **Code → Download ZIP**, or use the [direct ZIP download](https://github.com/Dewannoor28/UniversalSentinel-AI/archive/refs/heads/main.zip).
3. Extract all files to a normal writable directory, not inside the ZIP or a protected system directory.
4. Find the extracted folder containing `README.md`, `RUN_DESKTOP.bat`, `RUN_DESKTOP.sh` and `Android_App`.

The usual extracted folder name is `UniversalSentinel-AI-main`. All source commands below are executed from inside that folder unless otherwise stated. Replace example paths with the actual extraction location.

## Windows

**Quick launch:** `RUN_DESKTOP.bat`

<details>
<summary>Detailed Windows installation, testing and build instructions</summary>

### Step 1 — Install Python

Download [Python for Windows](https://www.python.org/downloads/windows/) from the official website. Select a Python 3.10+ x64 installer, include Tcl/Tk and the Python launcher, and enable PATH if offered. Open a new Command Prompt after installation and check:

```cmd
py -3 --version
py -3 -c "import tkinter; print(tkinter.TkVersion)"
```

The first command should print a Python version of 3.10 or newer and the second a Tk version. If `py` is unavailable, verify `python --version` and `python -c "import tkinter; print(tkinter.TkVersion)"`; the Windows launcher supports that fallback when the Python launcher is absent.

### Step 2 — Open the extracted folder

Open File Explorer, enter the extracted project folder, click the address bar, type `cmd` and press Enter. This opens Command Prompt in the correct directory.

If opening CMD manually, use the following example for a ZIP extracted into Downloads:

```cmd
cd /d "%USERPROFILE%\Downloads\UniversalSentinel-AI-main"
dir RUN_DESKTOP.bat
```

If the file is not found, locate the actual extracted directory before continuing.

### Step 3 — Set up and launch

```cmd
RUN_DESKTOP.bat
```

The basic launcher opens the security interface without downloading packages. Use RUN_DESKTOP.bat --apk-tools for optional APK manifest decoding. Double-clicking `RUN_DESKTOP.bat` in File Explorer also works. In PowerShell, use `.\RUN_DESKTOP.bat` instead.

### Step 4 — Verify the installation

Close the GUI before running the automated source checks:

```cmd
RUN_DESKTOP.bat --self-test
```

Check that the test groups finish with `OK` and no failures. Launch again with `RUN_DESKTOP.bat`, choose **Safe demo**, start the scan and open **Report folder**. Continue with the [first scan checklist](#first-scan-checklist).

### Step 5 — Create or use a Windows executable (optional)

To build a portable package locally:

```cmd
RUN_DESKTOP.bat --build
```

For an installer, install [Inno Setup 6](https://jrsoftware.org/isdl.php), then run:

```cmd
RUN_DESKTOP.bat --installer
```

Outputs are saved under `release_output/`. The portable archive contains `UniversalSentinel.exe` and supporting files. Extract the entire archive, then open the executable. For a Setup executable, follow the installer wizard. Do not move the executable away from its worker or supporting files. A correctly compiled package does not require Python on the target computer.

</details>

## Linux

**Quick launch:** `bash RUN_DESKTOP.sh`

<details>
<summary>Detailed Linux installation, testing and build instructions</summary>

The source launcher supports a graphical Linux desktop with Python 3.10 or newer and Tk. Ubuntu, Debian and Kali package availability differs by distribution version. A headless server cannot display the GUI without a desktop display.

### Step 1 — Install prerequisites

For Ubuntu 24.04, use:

```bash
sudo apt update
sudo apt install python3 python3-venv python3-tk binutils
```

On Kali, Debian or another Linux distribution, first check whether Python 3.10 or newer is available through the supported package manager. If not, install a compatible Python 3.10+ distribution with matching Tk and venv support; do not replace the operating system's system Python. Binutils is needed for local native builds.

Verify:

```bash
python3 --version
python3 -c "import tkinter; print(tkinter.TkVersion)"
python3 -m venv --help
```

The commands should show Python 3.10 or newer, a Tk version and the venv help text.

### Step 2 — Download and extract

Download the ZIP through the repository and extract it using the file manager. Open a terminal in the extracted folder or, if extracted into Downloads, run:

```bash
cd "$HOME/Downloads/UniversalSentinel-AI-main"
ls RUN_DESKTOP.sh
```

Alternatively, with Git installed:

```bash
git clone https://github.com/Dewannoor28/UniversalSentinel-AI.git
cd UniversalSentinel-AI
```

Choose either ZIP extraction or Git clone, not both.

### Step 3 — Launch

```bash
bash RUN_DESKTOP.sh
```

The launcher selects a compatible installed Python with Tk and opens the interface. Use --apk-tools for optional APK manifest dependencies. There is no need to run the scanner with sudo. The same command works for later launches.

### Step 4 — Verify

After closing the interface:

```bash
bash RUN_DESKTOP.sh --self-test
```

Confirm the test groups report `OK`. Launch again, run **Safe demo** and open the generated report. Follow the [first scan checklist](#first-scan-checklist).

### Step 5 — Build or run a standalone Linux package (optional)

```bash
bash RUN_DESKTOP.sh --build
```

A successful local build creates a TAR.GZ archive in `release_output/`. For a published matching Linux package, download the archive from Releases, extract it and open a terminal in the extracted `UniversalSentinel` directory. Run:

```bash
./UniversalSentinel
```

Keep the supporting files and worker folder intact. Use the matching CPU architecture and a compatible distribution; native Linux packages depend on system libraries such as glibc.

</details>

## macOS

**Quick launch:** `bash RUN_DESKTOP.sh`

<details>
<summary>Detailed macOS installation, testing and build instructions</summary>

Both Intel and Apple Silicon builds are supported by the build configuration, subject to successful native testing. Check **Apple menu → About This Mac** to find your processor.

### Step 1 — Install Python

Download the [Python 3.10+ macOS installer](https://www.python.org/downloads/macos/) and complete installation, including Tk support. Open Terminal and verify:

```bash
python3 --version
python3 -c "import tkinter; print(tkinter.TkVersion)"
uname -m
```

The first two commands should report Python 3.10 or newer and a Tk version. `arm64` identifies Apple Silicon and `x86_64` identifies an Intel-mode terminal.

### Step 2 — Extract and open Terminal

Download and extract the ZIP using Finder. Open Terminal and navigate to the extracted folder. Example:

```bash
cd "$HOME/Downloads/UniversalSentinel-AI-main"
ls RUN_DESKTOP.sh
```

If the directory is elsewhere, use its actual location. With Git installed, the alternative is to clone the repository and enter the cloned folder.

### Step 3 — Launch

```bash
bash RUN_DESKTOP.sh
```

The same command is used on Intel and Apple Silicon, with the appropriate native Python installation.

### Step 4 — Verify

Close the GUI and run:

```bash
bash RUN_DESKTOP.sh --self-test
```

Check that the automated groups report `OK`. Open the interface again, choose Safe demo and verify the report. See the [first scan checklist](#first-scan-checklist).

### Step 5 — Build or run a standalone Mac application (optional)

```bash
bash RUN_DESKTOP.sh --build
```

The output is saved under `release_output/`. Select a published package matching your architecture, extract it and open `UniversalSentinel.app` with Finder, keeping the companion worker directory next to it. Alternatively, open a terminal in the extracted directory and run:

```bash
open UniversalSentinel.app
```

Test builds may be unsigned or unnotarized. If macOS or your organization's security policy blocks an application, obtain an approved signed build. Do not disable Gatekeeper or other system protections.

</details>

## Android

**Quick install:** [Download APK](https://github.com/Dewannoor28/UniversalSentinel-AI/releases/download/android-test-46685916058-1/UniversalSentinel-Android.apk) · **Windows build:** `BUILD_ANDROID_ONE_CLICK.bat`

<details>
<summary>Detailed Android installation, testing and build instructions</summary>

Android 8.0 (API 26) or later is required. The mobile application is separate from the desktop interface. Python, Git, Gradle and Android Studio are not required on the phone itself.

### Option A — Install an existing APK

[Download the ready-to-install Android APK](https://github.com/Dewannoor28/UniversalSentinel-AI/releases/download/android-test-46685916058-1/UniversalSentinel-Android.apk) · [SHA-256 checksum](https://github.com/Dewannoor28/UniversalSentinel-AI/releases/download/android-test-46685916058-1/SHA256SUMS.txt)

1. Open [Releases](https://github.com/Dewannoor28/UniversalSentinel-AI/releases) on the phone.
2. Open a release titled **UniversalSentinel Android — testing APK**, expand **Assets**, and download `UniversalSentinel-Android.apk`. Do not download Source code (zip) to install the phone app. If no APK is available yet, check the [Android build workflow](https://github.com/Dewannoor28/UniversalSentinel-AI/actions/workflows/android.yml) or follow Option B or C below.
3. Open the trusted APK in the Android Files app. Follow the approved installation procedure if Android requests permission for that installation source.
4. Tap Install, then Open. Find UniversalSentinel in the app launcher for future use.
5. Keep Play Protect enabled. Do not circumvent device-management restrictions. Debug-signed APKs are for authorized testing.

### Option B — Build the APK locally on a computer

**Windows x64 one-click build (recommended for first-time local builders):** Double-click `BUILD_ANDROID_ONE_CLICK.bat` in the extracted repository root, or run it from CMD. Keep the companion `BUILD_ANDROID_ONE_CLICK.ps1` beside it. The launcher downloads and verifies official JDK 17, Gradle 8.9 and Android command-line tools into a per-user cache, prompts for SDK licenses, installs API 35 and build tools 35.0.0, runs Java scanner tests, builds and verifies the debug APK, and opens `release_output/`. Internet access and several GB of free disk space are needed on the first run. No Android Studio or permanent PATH changes are required. Review the scripts before running; if Windows policy blocks the script, follow your organization's approved procedure. The output is `release_output/UniversalSentinel-Android.apk`, with a checksum file. Optionally confirm ADB installation on your own connected, authorized phone. The build log is `%LOCALAPPDATA%\UniversalSentinel\AndroidBuild\build.log`. This Windows bootstrap has not yet been tested end-to-end on Windows.

The manual setup below remains available for all build hosts.

#### 1. Install the build prerequisites

| Component | Required configuration |
| --- | --- |
| Android Studio / SDK Manager | [Official Android Studio download](https://developer.android.com/studio) |
| Java | [JDK 17](https://adoptium.net/) |
| Gradle | [Gradle 8.9](https://gradle.org/releases/) |
| SDK platform | Android API 35 |
| SDK build tools | 35.0.0 |
| SDK Platform-Tools | Optional for USB installation and scanning |

Open Android Studio's SDK Manager, install Android API 35 and Build-Tools 35.0.0, and accept the relevant SDK licenses. Note the Android SDK location. Extract Gradle 8.9 to a writable folder. Configure JAVA_HOME to point to the JDK installation, ANDROID_HOME to the SDK installation, and add the JDK bin, Gradle bin and optional SDK platform-tools directories to PATH.

On Windows, use **Edit environment variables for your account** to set those values, then reopen CMD. On Linux/macOS, set the corresponding environment variables in the shell using the actual installed paths. See the official [Gradle installation guide](https://docs.gradle.org/current/userguide/installation.html) and [Android build configuration guide](https://developer.android.com/build).

Verify the tools on the build computer:

```text
java -version
gradle --version
```

Use JDK 17 and Gradle 8.9. If the SDK location is not detected, create `Android_App/local.properties` with `sdk.dir` set to the actual SDK directory (forward slashes work for Windows paths, too). Do not commit that machine-specific file.

#### 2. Run the APK build command

Open CMD or Terminal in the extracted repository folder.

Windows CMD:

```cmd
Android_App\BUILD_ANDROID.bat
```

Linux or macOS:

```bash
bash Android_App/build_android.sh
```

The scripts run Gradle's debug APK build. Internet access is required to download initial build dependencies. Successful output includes `BUILD SUCCESSFUL` and the APK path.

#### 3. Locate the output

```text
Android_App/app/build/outputs/apk/debug/app-debug.apk
```

Transfer that file to the test phone using USB or another approved method, then follow Option A to install it. This is a debug-signed test APK rather than a production Play Store release.

Alternatively, open the `Android_App` directory as a project in Android Studio, choose JDK 17, configure the SDK, sync the Gradle project and use the IDE's debug APK build option. The output directory is the same.

### Option C — Build and publish only the Android APK using GitHub Actions

A maintainer can open [Build Android APK](https://github.com/Dewannoor28/UniversalSentinel-AI/actions/workflows/android.yml), select **Run workflow** on the main branch and start the build. This independent workflow does not require Windows, Linux or macOS desktop builds to succeed.

The workflow runs five local Java scanner checks, builds a debug-signed APK with Gradle, verifies its APK signature, generates a SHA-256 checksum and uploads the `android-apk` artifact. If those steps and publishing succeed, a clearly labeled Android testing pre-release appears on the [Releases page](https://github.com/Dewannoor28/UniversalSentinel-AI/releases), with these assets:

| Asset | Purpose |
| --- | --- |
| `UniversalSentinel-Android.apk` | Install directly on an authorized Android phone |
| `SHA256SUMS.txt` | Check download integrity |

Open the workflow run to see its actual status. A successful build does not establish physical-device compatibility or malware-detection accuracy. This is a debug-signed test package; a later build using a different debug signing key may require exporting reports and uninstalling the old test app before installing the new one. Do not remove unrelated apps or bypass Android security policies.

The separate **Build all platforms** workflow is still available for maintainers who want desktop packages as well.

### Verify and use the Android app

1. Open UniversalSentinel and select **Scan selected file / APK**.
2. Choose a harmless text file or a known benign APK from the file picker. Check that the scan finishes and displays a SHA-256 hash and a verdict.
3. Select **Scan installed apps**, read the confirmation and tap Scan on an authorized phone.
4. Check visible package names, user/system status, APK attempts and incomplete results. A no-launcher app is not automatically malware.
5. Select **Export local report**, choose a folder and save the TXT file. Open it to check the results were saved.
6. Test **Stop scan** during a larger authorized scan; the app should stop between items and report partial coverage.

The native mobile scanner performs limited static inspection of accessible APKs and selected files. It does not access private application data or perform on-device AI inference. An incomplete or no-indicators result is not a safety guarantee.

### Scan a connected Android phone from a desktop

Install [Android SDK Platform-Tools](https://developer.android.com/tools/releases/platform-tools) and add the platform-tools directory to PATH on the computer. On an authorized phone, enable Developer options and USB debugging according to the device's policy. Connect the USB cable, approve the computer authorization prompt and run:

```text
adb version
adb devices
```

The phone should appear with the status `device`. If it shows `unauthorized`, check the authorization prompt; if it is absent, check the cable, driver and USB connection.

Open the desktop application, choose **Android USB** and start the scan. Review the package inventory, APK evidence and coverage report. Ordinary USB scanning does not require root. Disconnect the phone and turn off USB debugging when finished, where appropriate.

</details>

## CLI, local web dashboard and Docker

| Interface | Quick setup |
| --- | --- |
| Windows local web | `RUN_WEB.bat` |
| Linux/macOS local web | `bash RUN_WEB.sh` |
| CLI (Python 3.10+) | `python sentinel_cli.py --help` |
| Docker Compose | `docker compose up --build` |
| Public landing page source | `docs/index.html` |

<details>
<summary>CLI, web and Docker setup and testing</summary>

### Command-line scanner

Open CMD or Terminal in the repository. Use `python3` on Linux/macOS or `py -3` on Windows if `python` is not available. Examples:

```bash
python sentinel_cli.py doctor
python sentinel_cli.py scan demo
python sentinel_cli.py scan file "sample.pdf"
python sentinel_cli.py scan archive "sample.zip"
python sentinel_cli.py scan folder "scan_input"
```

Reports default to the user's `UniversalSentinel_Reports` directory. Specify `--out` to choose another location. For a compatible, independently trusted model project, run the CLI with the project's Python environment and `--trusted-project PATH --xai`. Public source does not include trained models.

### Local graphical web interface

1. Put harmless, authorized test files in `scan_input/`. This directory is ignored by Git except for its empty placeholder.
2. Double-click `RUN_WEB.bat` on Windows, or run `bash RUN_WEB.sh` on Linux/macOS. The Windows launcher probes working Python 3.10+ installations and skips broken launcher registrations. Run `RUN_WEB.bat --check` to print the selected interpreter without starting the server. If necessary, run `py -3.12 web_server.py --input scan_input` (substitute an installed version).
3. Open http://127.0.0.1:8000 and enter the local session token printed by the terminal. Keep the terminal open.
4. Start Safe demo or Scan authorized input. Select a result to read evidence and recommendations; download the complete JSON report if needed.

Use `python web_server.py --input "PATH"` to choose a different authorized input at launch. Input and report directories must be separate. Only one job is permitted at a time. The web UI defaults to static scanning with a 1,000-input-file limit and first 200 result rows displayed; the saved report contains the full recorded results. Local single-file staging, optional hash reputation and explicit trusted-project inference are available; host inventory is not exposed. This is a local single-user prototype, not a public or production web service. Do not expose its port to other devices or the internet.

### Docker

Install [Docker](https://docs.docker.com/get-docker/) with the Compose plugin. Place authorized test files under `scan_input/`, then:

```bash
docker compose up --build
```

Open http://127.0.0.1:8000, use the session token in the terminal and test Safe demo. Reports are retained in a named Docker volume; download JSON through the dashboard. Stop using Ctrl+C or `docker compose down` (do not add `-v` if retaining reports). The container runs as a non-root user and mounts input read-only. Host file permissions must allow reading. This is a Linux container for Windows/Linux/macOS Docker hosts, not a native full-system scanner and not an Android APK. It has no bundled trained models or ClamAV. Docker compatibility depends on the installed engine and platform; check the latest CI results.

### Landing page

The static public introduction is in `docs/index.html`. To publish it, the repository owner can enable GitHub Pages from Settings → Pages → Deploy from a branch → main → /docs. The landing page is separate from the local scanner; GitHub Pages does not run the Python backend.

</details>

## Optional VirusTotal reputation research

<details>
<summary>API key, quota, round-robin scheduling and report instructions</summary>

Use VirusTotal only if its terms and your authorization permit the use case. The public API is restricted to non-commercial use and is not an antivirus replacement. Commercial/company workflows need an appropriate licensed service. See [API terms and limits](https://docs.virustotal.com/reference/public-vs-premium-api) and [authentication](https://docs.virustotal.com/reference/authentication).

1. Sign in to your own VirusTotal account and obtain the key from [My API Key](https://www.virustotal.com/gui/my-apikey).
2. Run a local scan, then locate its saved `report.json`. The reputation command selects review/high-priority records with SHA-256 hashes.
3. Run the following command. It prompts for the key without echoing it if the `VT_API_KEY` environment variable is absent.

```bash
python sentinel_cli.py reputation "PATH/TO/report.json" --consent --limit 4
```

Replace the example path with the actual report location. `--consent` confirms that you have reviewed the terms and agree to transmit hashes. No files are uploaded. Hashes can still disclose information about known files. The key is not written to the repository or cache; never paste it into public issues or screenshots.

To process multiple reports fairly:

```bash
python sentinel_cli.py reputation "REPORT_A/report.json" "REPORT_B/report.json" --consent --limit 4
```

The reputation queue alternates among reports using round-robin scheduling, deduplicates repeated hashes and uses a persistent SQLite cache (24-hour result freshness). It conservatively enforces four requests per rolling minute, 500 per rolling day and a per-command limit. HTTP 429 stops new requests until the local hold expires. The local cache/counters cannot account for API usage by external apps. No account or key rotation is used.

Each report directory receives a separate `reputation_report.json` containing the provider response status, reported engine counts, date when available and supplementary advice. Existing local scan reports remain unchanged. Unknown hashes, blocked requests and zero malicious votes are not proof of safety. This CLI workflow is also available; desktop and local web offer optional API settings and a separate combined report. Live API calls require the operator's own authorized key.

</details>

## Safe validation

Use Safe demo, harmless synthetic fixtures, official [EICAR](https://www.eicar.org/download-anti-malware-testfile/) or [AMTSO](https://www.amtso.org/security-features-check/) tests, and held-out labelled feature datasets for research. EICAR requires a configured signature engine or matching test rule. Do not create or execute malware to demonstrate scanner operation. Test fixtures and mocked API responses do not establish real-world malware accuracy.

## Integrated graphical scanning and optional API settings

**Optional Web view from desktop:** In the source desktop application, click **Web view** in the header to start an independent localhost-only browser session on an available port. Copy the displayed session token into the browser. Desktop remains native and usable; closing the token dialog does not stop the service. Use **Stop web view** after web scans finish, or close the desktop to stop an idle session. Browser input and reports are under the selected workspace's `Web_Scan_Input` and `Web_Scan_Reports`; browser API settings remain separate. The compiled desktop package uses the independent source web launcher instead. No browser service starts unless requested.

**Desktop:** run `RUN_DESKTOP.bat --gui-tools` on Windows or `bash RUN_DESKTOP.sh --gui-tools` on Linux/macOS once to install the optional drag-and-drop and OS credential-store dependencies in an isolated Python environment. For the existing Windows trusted-model project, run `RUN_LOCAL_AI.bat --gui-tools` once instead. Subsequent launches do not require this flag. If installation fails or the OS/Tk drag-and-drop add-on is unavailable, Browse and multiple-file selection remain usable. The public launcher continues with the working standard-library interpreter rather than requiring a fixed Python version. Drop a file, APK, ZIP or folder onto the drop area, then select Start scan and confirm authorization. Drag-and-drop selects local paths; it never executes files.

**API settings:** paste your own newly issued VirusTotal key into the masked field, confirm permitted use and hash disclosure, enable automatic reputation and apply settings. Optionally remember the key using a supported OS credential store; the separately saved non-secret settings restore the enabled/consent/limit choices on next launch. Otherwise the key is session-only (or supplied through the environment). Use Forget saved key to remove the stored credential and preferences. Never commit a key or share it in screenshots. The Test connection button consumes up to one API request for a fixed empty-file hash. A selected custom file is eligible for lookup even without a local alert, subject to quota. For other scans, review/high-priority records are prioritized unless All recorded hashes is selected. Stop cancels further lookup after the current request. The local scan completes first; optional external lookup failure does not erase local results. The combined report is saved separately as `combined_report.json` and `combined_recommendations.csv`; original local statuses, signature counts and reports are unchanged. External votes are review evidence, not local signature matches. Default report filter is All results. Actual provider quota is not known; only local request budgets are displayed.

**Local web:** connect with the terminal session token, drop or select one nonempty file (up to 100 MiB), then press Scan selected file. Folder scans still use the launch-authorized input path. The file is temporarily staged on the local backend, scanned without execution, then removed; report paths refer to staged names. The API key is session-only and never persisted by the web UI. For trusted local inference, explicitly launch with `python web_server.py --input scan_input --trusted-project PATH` using your own verified model environment. This does not bundle models in the public package or Docker image. Docker temporary storage must accommodate staged input; only one scan runs at a time. Do not expose the local backend publicly.

**Limits:** no full runtime/behavioral, memory or zero-day guarantee; unsupported formats, inaccessible/encrypted/oversized files and archive limits remain. API quotas and provider terms apply. Android native APK remains unchanged. See CI for automated tests and verify physical device behavior independently.

## Supported files and security checks

### File types

The desktop scanner can inspect accessible regular files, regardless of their extension, using SHA-256 hashing and static content checks. The table describes what is actually examined; support for a file type does not mean that every possible threat inside that format can be detected.

| File or application type | Examples | Inspection available |
| --- | --- | --- |
| Windows executables and libraries | .exe, .dll, .sys, .scr, .msi | PE header recognition where applicable, hashing and static byte-pattern inspection |
| Linux executables and libraries | ELF binaries, .so, executable files without extensions | ELF header recognition, hashing and static content inspection |
| macOS executables and applications | Mach-O binaries, .dylib, files within .app bundles | Mach-O header recognition and file-by-file static inspection; not application-signature verification |
| Android packages | .apk, accessible base and split APKs | APK archive inspection, hashes, content rules and manifest analysis on desktop when the decoder is available |
| Android bytecode | .dex | DEX header recognition and static content checks |
| Scripts and configuration files | .bat, .cmd, .ps1, .sh, .py, .js, .json, .xml, .ini, .conf, .plist, .yaml | Hashing and static patterns; scripts are not executed |
| Documents | .pdf, .doc, .xls, .ppt, .docx, .xlsx, .pptx | Raw content inspection; ZIP-based Office formats also receive bounded archive inspection |
| ZIP-based archives and packages | .zip, .jar, .xpi, .ipa | Hashing and bounded archive-member inspection, including supported nested ZIP containers |
| Other files | .txt, images, audio, video, other accessible files | General hash and raw-byte checks; no specialized media analysis |

### ZIP and nested archive scanning (desktop)

Choose **Custom file / folder**, select a ZIP file and start the scan. No manual extraction is required. The scanner checks bounded decompressed members individually, records their SHA-256 hashes and static findings, checks the configured hash list and optional YARA rules, and records unsafe member paths. The optional ClamAV engine continues to inspect the containing file according to its own configuration.

For the trusted local AI workflow, eligible embedded PE (Win32, Win64, .NET), ELF, PDF and APK files can also be evaluated by the existing format-specific models. The public static edition does not include these models. Model alerts require review, not automatic malware confirmation. Model route failures, unsupported formats and skipped AI attempts are reported explicitly.

The in-app Security report includes separate rows with archive-member paths (for example, `download.zip!archive!inner.zip!file.pdf`), per-member SHA-256, evidence, available AI score/threshold and recommended action. Choose **Archive members** to filter those rows. The containing archive reflects detections and review alerts from its members. Individual results are retained in `report.json` and `recommendations.csv`; top-level scan counts still count input files rather than every archive member.

Safety limits: 8 MiB per member, 32 MiB total decompressed bytes (including nested levels), 2,000 file entries, two nested recursion levels and at most 64 model-candidate attempts per input archive. Encrypted, oversized, expansion-limited or unreadable members and uninspected remaining entries are reported as incomplete coverage. AI uses short-lived files under a private temporary directory with sanitized names; archive paths are never extracted to the user's filesystem and files are not executed or automatically deleted. The native Android APK is unchanged and has narrower inspection capability. This feature cannot guarantee detection of all malware.

Non-ZIP archive formats such as RAR and 7z receive general file checks, not full archive extraction. Office macros, PDF scripts and installer internals are not comprehensively decoded by the built-in scanner. An IPA can be checked as an archive on a desktop computer; this is not native iOS application scanning.

### Installed applications and system locations

Yes, installed applications can be inspected. Choose the appropriate mode for the platform.

| Platform | What can be inspected | How to scan |
| --- | --- | --- |
| Windows | Installed software inventory, running process names, accessible application executables, browser files and startup folders | Software inventory, Deep scan, Browser security, Startup inspection or Custom file / folder |
| Linux | Available package-manager inventories (Debian, RPM, Arch, Flatpak), running process names, accessible binaries and libraries, browser and autostart locations | Software inventory, Deep scan or Custom file / folder |
| macOS | Installed application inventory, running process names, accessible files within application bundles, browser files, LaunchAgents and LaunchDaemons | Software inventory, Deep scan or Custom file / folder |
| Android phone | Visible user and system applications, accessible base and split APKs, no-launcher candidates and files selected through the Android file picker | Open the Android application and use installed-app or selected-file scan |
| Android via desktop USB | Accessible APKs, user/system package inventory, disabled and no-launcher status where available, manifest and content checks | Android USB mode on an authorized connected phone |
| Downloaded Android APKs | APK files that have not been installed | APK folder or Custom file / folder on desktop |

A desktop software inventory lists application and process information; it does not inspect process memory or determine whether a running process is malicious. To inspect an application's files, select its accessible installation folder or executable using Custom scan. On Android, applications without a launcher icon may be normal system components. Package visibility and OS permissions limit enumeration.

### What can the scanner identify?

| Security evidence | What it means |
| --- | --- |
| Known file hash match | SHA-256 matches an entry in the configured trusted hash list |
| ClamAV match (optional desktop engine) | A configured ClamAV installation reports a signature match |
| Custom YARA rule match (optional desktop engine) | Content matches a supplied trusted rule; review the rule and evidence |
| Encoded command reference | Static evidence of an encoded PowerShell command |
| Dynamic execution reference | References to dynamic code execution or script/process execution APIs |
| Native injection-related API reference | Static references to APIs associated with process manipulation |
| Dynamic Android code loading | References to DEX loading APIs |
| Sensitive Android permission | Requested SMS, call log, microphone, camera, overlay, package installation or storage capabilities, when the desktop manifest parser succeeds |
| Sensitive permission combinations | For example, SMS and Internet or SMS and boot-related capabilities |
| Risk-relevant Android configuration | Debuggable flag, cleartext traffic configuration, accessibility service or device administrator receiver declaration, when the desktop manifest parser succeeds |
| Cleartext HTTP reference | A matching HTTP string in inspected Android content, not proof of network activity |
| Hidden or no-launcher candidate | File/package metadata for further review, not proof of concealment or infection |
| Unusual archive path | Potentially unsafe entry names flagged by the native Android archive scanner |
| Coverage warning | Inaccessible files, damaged archives, parser errors, encrypted members or size/inspection limits |

The native Android application has a narrower inspection scope than desktop APK analysis: it computes file hashes, checks ZIP entry paths and examines selected small text/configuration members for basic indicators. It does not provide the full desktop permission/manifest analysis. Its file size limit is 100 MiB; the default desktop file size limit is 200 MiB. Additional archive budgets apply.

These indicators can help investigate suspicious applications, possible spyware, trojans, adware, ransomware or potentially unwanted software, but they do not independently establish those malware categories. The scanner does not automatically classify every threat into a malware family, verify that a device is infection-free, or monitor live network connections, process behavior or memory. A sensitive permission or API reference may also occur in legitimate software. The public package does not include trained machine-learning models, and its default real-malware hash list is empty; known-threat coverage depends on the configured signature engines and trusted rules.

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

## First scan checklist

Use harmless files only. These steps check operation, not malware-detection accuracy.

| Step | Action | Expected result |
| --- | --- | --- |
| 1 | Launch the desktop app | Security center opens without a startup error |
| 2 | Select Safe demo and start | Synthetic test evidence and coverage warnings appear; no real malware is used |
| 3 | Create a small test folder with two ordinary text files; choose Custom file / folder | Both eligible files are processed |
| 4 | Select an individual file with the file picker | One eligible file is processed |
| 5 | Choose Software inventory | Available application/package and process inventory appears |
| 6 | Choose Report folder and Security report | The current run directory and in-app report open |
| 7 | Choose Incomplete / Skipped | The coverage list shows paths and reasons if any were recorded |
| 8 | Test Pause, Resume and Stop on a larger harmless folder | Scan responds between items; stopped scan preserves partial results |
| 9 | Choose Scan history | Previous scan directories remain accessible |
| 10 | Optional: APK folder or authorized Android USB | Accessible APK evidence and coverage are reported |

Check the actual number of processed items and warnings, not just the headline verdict. If a check fails, note the OS version, architecture, selected mode and error message. See the [tester checklist](TESTER_CHECKLIST.md) for additional checks. Do not share sensitive file paths, reports or private APKs in public issues.

## Scan results and reports

The desktop application automatically opens its full-width **Security report** tab after a scan. Select **Back to scan** to return to scan setup and live activity. Scroll the file table horizontally or vertically, select a file to see its full path and evidence, or double-click the row / choose **Full evidence** for a larger native window with copyable details. Input scan counters count top-level files or packages; filtered report rows also include archive members and coverage-related results. No external browser is required. Filter high-priority findings, review alerts, incomplete items or all results; search by file or app and select a row to see the exact path, evidence, suggested action, model score and threshold when evaluated, XAI group sensitivity when available, SHA-256 and coverage warnings. The report location remains visible and copyable. Reports remain read-only; no files or apps are removed automatically.

| Recommendation | Meaning |
| --- | --- |
| Isolate / verify before removal | A configured signature matched; confirm with trusted security software before approved quarantine or removal |
| Do not run; investigate | Static indicators or model threshold triggered review, not confirmed malware |
| Rescan / resolve coverage | Inspection was incomplete |
| Keep / routine monitoring | No configured indicators triggered, not proof of safety |
| No removal | Harmless demo/test result |

The private trusted-model workflow provides format-specific AI evidence when evaluated; the public static package supplies rule-based recommendations and clearly states that AI was not evaluated. XAI is group sensitivity, not a causal explanation or SHAP. Never remove system files based on a score. The new recommendations are saved in `recommendations.csv` and `report.json`; the existing HTML dashboard remains an optional offline export, not a required viewing step.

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
| Python version error | Install Python 3.10 or newer with Tk and verify the version before launching |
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
