# Windows x64 Android APK builder. Review before running.
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$project = Join-Path $PSScriptRoot 'Android_App'
$cache = Join-Path $env:LOCALAPPDATA 'UniversalSentinel\AndroidBuild'
$output = Join-Path $PSScriptRoot 'release_output'
$log = Join-Path $cache 'build.log'
$transcribing = $false
function Native([string]$exe, [string[]]$arguments) {
    & $exe @arguments
    if ($LASTEXITCODE -ne 0) { throw "$exe failed (exit $LASTEXITCODE)." }
}
function DownloadChecked([string]$url,[string]$file,[string]$sha) {
    if ($sha -notmatch '^[a-fA-F0-9]{64}$') { throw 'Invalid published SHA-256.' }
    if (Test-Path $file) {
        if ((Get-FileHash $file -Algorithm SHA256).Hash -eq $sha) { return }
        Remove-Item -LiteralPath $file -Force
    }
    Write-Host "Downloading $url"
    $part = "$file.part"
    Native 'curl.exe' @('--fail','--location','--retry','3','--output',$part,$url)
    if ((Get-FileHash $part -Algorithm SHA256).Hash -ne $sha) {
        Remove-Item -LiteralPath $part -Force
        throw 'Download checksum mismatch. Archive rejected.'
    }
    Move-Item -LiteralPath $part -Destination $file -Force
}
function ExtractZip([string]$zip,[string]$dest,[string]$child) {
    $tmp = Join-Path $cache ([Guid]::NewGuid().ToString())
    New-Item -ItemType Directory -Path $tmp | Out-Null
    try {
        Expand-Archive -LiteralPath $zip -DestinationPath $tmp -Force
        $src = if ($child) { Join-Path $tmp $child } else { (Get-ChildItem -LiteralPath $tmp -Directory | Select-Object -First 1).FullName }
        if (-not $src -or -not (Test-Path $src)) { throw 'Unexpected archive layout.' }
        if (Test-Path $dest) { throw "Incomplete cache folder: $dest. Remove only this tool cache folder and retry." }
        Move-Item -LiteralPath $src -Destination $dest
    } finally {
        Remove-Item -LiteralPath $tmp -Recurse -Force -ErrorAction SilentlyContinue
    }
}
try {
    if (-not [Environment]::Is64BitOperatingSystem -or $env:PROCESSOR_ARCHITECTURE -notin @('AMD64','x86')) { throw 'This builder is intended for Windows x64.' }
    if (-not (Test-Path (Join-Path $project 'settings.gradle'))) { throw 'Keep this builder in the extracted repository root.' }
    if (-not (Get-Command curl.exe -ErrorAction SilentlyContinue)) { throw 'Windows curl.exe is required.' }
    New-Item -ItemType Directory -Force -Path $cache,$output | Out-Null
    Start-Transcript -Path $log -Force | Out-Null
    $transcribing = $true
    Write-Host 'UniversalSentinel Android - local debug APK builder'
    Write-Host 'First run downloads official Java, Gradle and Android SDK tools; several GB of free disk space may be needed.'
    Write-Host "Tools: $cache"
    $jdk = Join-Path $cache 'jdk17'
    $gradle = Join-Path $cache 'gradle-8.9'
    $sdk = Join-Path $cache 'sdk'
    $cmd = Join-Path $sdk 'cmdline-tools\latest'
    if (-not (Test-Path (Join-Path $jdk 'bin\javac.exe'))) {
        Write-Host '[1/5] Downloading Eclipse Temurin JDK 17'
        $meta = @(Invoke-RestMethod -Uri 'https://api.adoptium.net/v3/assets/latest/17/hotspot?architecture=x64&image_type=jdk&os=windows&vendor=eclipse')
        $pkg = $meta[0].binary.package
        if (-not $pkg.link -or -not $pkg.checksum) { throw 'Official JDK metadata missing.' }
        $zip = Join-Path $cache 'jdk17.zip'
        DownloadChecked $pkg.link $zip $pkg.checksum
        ExtractZip $zip $jdk ''
    }
    $env:JAVA_HOME = $jdk
    $env:Path = "$jdk\bin;$env:Path"
    Native (Join-Path $jdk 'bin\java.exe') @('-version')
    if (-not (Test-Path (Join-Path $gradle 'bin\gradle.bat'))) {
        Write-Host '[2/5] Downloading Gradle 8.9'
        $base = 'https://services.gradle.org/distributions/gradle-8.9-bin.zip'
        $sum = (Invoke-WebRequest -UseBasicParsing -Uri "$base.sha256").Content.Trim()
        $zip = Join-Path $cache 'gradle-8.9.zip'
        DownloadChecked $base $zip $sum
        ExtractZip $zip $gradle 'gradle-8.9'
    }
    $env:ANDROID_HOME = $sdk
    $env:ANDROID_SDK_ROOT = $sdk
    $env:GRADLE_USER_HOME = Join-Path $cache 'gradle-home'
    if (-not (Test-Path (Join-Path $cmd 'bin\sdkmanager.bat'))) {
        Write-Host '[3/5] Downloading official Android command-line tools'
        New-Item -ItemType Directory -Force -Path (Split-Path $cmd -Parent) | Out-Null
        $zip = Join-Path $cache 'android-commandline.zip'
        DownloadChecked 'https://dl.google.com/android/repository/commandlinetools-win-15859902_latest.zip' $zip '90ae805d20434428bffcb699c290860f19bb5f66a67e6b330067e3de801fb04a'
        ExtractZip $zip $cmd 'cmdline-tools'
    }
    $manager = Join-Path $cmd 'bin\sdkmanager.bat'
    if (-not (Test-Path (Join-Path $sdk 'platforms\android-35\android.jar')) -or -not (Test-Path (Join-Path $sdk 'build-tools\35.0.0\apksigner.bat')) -or -not (Test-Path (Join-Path $sdk 'platform-tools\adb.exe'))) {
        Write-Host 'Read the Android SDK license prompts. Type y only if you agree.'
        Native $manager @("--sdk_root=$sdk",'--licenses')
        Native $manager @("--sdk_root=$sdk",'platform-tools','platforms;android-35','build-tools;35.0.0')
    }
    Write-Host '[4/5] Running Java scanner tests and building APK'
    $classes = Join-Path $cache 'test-classes'
    New-Item -ItemType Directory -Force -Path $classes | Out-Null
    Native (Join-Path $jdk 'bin\javac.exe') @('-d',$classes,(Join-Path $project 'app\src\main\java\org\universalsentinel\mobile\LocalScanner.java'),(Join-Path $project 'tests\TestLocal.java'))
    Native (Join-Path $jdk 'bin\java.exe') @('-cp',$classes,'TestLocal')
    $props = Join-Path $project 'local.properties'
    $hadProps = Test-Path $props
    if ($hadProps) { $original = [IO.File]::ReadAllBytes($props) }
    try {
        [IO.File]::WriteAllText($props,('sdk.dir=' + $sdk.Replace('\','/') + [Environment]::NewLine),(New-Object Text.UTF8Encoding($false)))
        Push-Location $project
        try { Native (Join-Path $gradle 'bin\gradle.bat') @('--no-daemon','assembleDebug') }
        finally { Pop-Location }
    } finally {
        if ($hadProps) { [IO.File]::WriteAllBytes($props,$original) }
        else { Remove-Item -LiteralPath $props -Force -ErrorAction SilentlyContinue }
    }
    Write-Host '[5/5] Verifying APK signature and exporting'
    $apk = Join-Path $project 'app\build\outputs\apk\debug\app-debug.apk'
    if (-not (Test-Path $apk)) { throw 'Gradle finished but APK is missing.' }
    Native (Join-Path $sdk 'build-tools\35.0.0\apksigner.bat') @('verify','--verbose','--print-certs',$apk)
    $final = Join-Path $output 'UniversalSentinel-Android.apk'
    Copy-Item -LiteralPath $apk -Destination $final -Force
    $hash = (Get-FileHash $final -Algorithm SHA256).Hash.ToLowerInvariant()
    "$hash  UniversalSentinel-Android.apk" | Set-Content -LiteralPath (Join-Path $output 'SHA256SUMS-Android.txt') -Encoding ascii
    Write-Host "BUILD SUCCESSFUL: $final" -ForegroundColor Green
    Write-Host 'Debug-signed test APK. Transfer it to your own Android 8+ phone and test before sharing.'
    Start-Process explorer.exe -ArgumentList ('"' + $output + '"')
    if ((Read-Host 'Install on your authorized USB-connected phone using ADB now? [y/N]') -eq 'y') {
        $adb = Join-Path $sdk 'platform-tools\adb.exe'
        Native $adb @('devices')
        if ((Read-Host 'Confirm exactly one authorized phone is listed as device. Install this APK? [y/N]') -eq 'y') {
            Native $adb @('install','-r',$final)
            Write-Host 'APK installed. Open UniversalSentinel on the phone.'
        }
    }
} catch {
    Write-Host "FAILED: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "Log: $log"
    exit 1
} finally {
    if ($transcribing) { Stop-Transcript | Out-Null }
}
