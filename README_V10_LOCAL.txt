UniversalSentinel AI v10 — Local Coverage Pilot
================================================
Uses your existing v9 EMBER models and env_v5. Does not retrain models.
Do not replace v9. Extract this ZIP as a separate folder.

Windows: double-click START_V10_LOCAL.bat. Enter YES only for your own
trusted joblib models. The launcher checks all six saved-vector parity tests
before opening the GUI. The Model location is D:\UniversalSentinel_AI.
The target path is the folder/drive/file you want to scan, not the model location.

Choose Safe demo first, then Custom file / folder and Browse. Full system scan
uses the system drive; select a different drive using Custom. No file-count
cap for Custom, Full or Deep; Quick/focused desktop scans cap at 10,000 and
list remaining discovered files. Discovery does not follow symlinks, junctions,
reparse points or configured exclusions. Skipped subtrees have unknown file counts.
Size and archive safety budgets remain. Unsupported formats are not guaranteed
safe. Android APK folder only selects .apk; USB is limited by authorized access.

Live progress: discovered/processed, remaining, approximate ETA and speed,
review/signature/coverage counts, AI evaluated count and report location.
Pause/Resume and Stop work between items, not during a lengthy file parse or
ADB transfer. Graceful stop writes partial report and discovered pending list.
No persistent restart/resume after closing or power loss. Discovery list is
saved after enumeration; the append-only journal retains processed entries.
Detailed coverage table and CSV are available after finish or graceful stop.
Coverage warnings include items that also have detection/review evidence.

Reports:
D:\UniversalSentinel_AI\Scan_Reports_v10\Desktop\scan_TIMESTAMP\
D:\UniversalSentinel_AI\Scan_Reports_v10\Android\scan_TIMESTAMP\
  dashboard.html: interactive local dashboard
  report.csv / report.json: item-level results
  incomplete_skipped_pending.csv: paths and reasons, including exclusions
  scan_summary.json: metadata and coverage counts
  scan_journal.jsonl: append-only per-item results
  discovered_paths.jsonl: desktop discovered paths after enumeration
  apks/: Android USB collected APKs when applicable (keep reports private)
Report folder opens the current run directory. Scan history opens v10 history.
The View Incomplete / Skipped button shows paginated coverage rows, and full CSV.
Software/process inventory remains available as its own scan mode.

Speed: eliminates repeated full HTML/JSON/CSV rewrites during scan; final
reports still take time for very large scans. Single-threaded analysis remains;
no caching or batch inference yet. XAI defaults off; AI uses v9 model files.
No speed guarantee; RAM use rises with discovery and final-report size.

Tests: harmless desktop and Android demos, coverage export, cap accounting,
graceful stop, GUI launch and progress rendering in Linux test environment.
Windows native run, actual v9 raw-file inference, Linux/macOS binaries, Android
APK build and enterprise security validation remain unverified. Native Android
app has not been upgraded to this desktop UI or on-device AI. Optional ClamAV,
YARA, ADB require separate configuration. No malware execution or deletion.
Do not test real malware on a daily-use computer. No GitHub upload needed.
