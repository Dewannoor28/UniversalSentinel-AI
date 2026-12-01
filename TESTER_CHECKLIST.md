# UniversalSentinel v10 — tester checklist

Use only owned or explicitly authorized devices and harmless files. Keep existing security software enabled. Do not upload private file paths, hashes, APKs, or raw reports to public issues.

| Field | Tester fills in |
|---|---|
| Tester / date | |
| OS / version / architecture | |
| Python version (source) or artifact name | |
| Static or separately approved AI | |
| RAM / processor / storage type | |
| Setup command / return code | |
| GUI opened (Y/N) | |
| Error text (redact sensitive paths) | |

Mark PASS / FAIL / N/A (unsupported), include elapsed seconds and notes.

| Test | Expected | Result / time |
|---|---|---|
| One-command launch | opens GUI after dependencies | |
| Light and dark | UI readable | |
| English and Bangla | translated controls | |
| Safe Demo (desktop) | harmless synthetic results, coverage CSV | |
| Custom folder with 10 harmless files | 10 processed if eligible | |
| Custom single file | one file processed if eligible | |
| Custom folder >10,000 harmless files (optional) | no file-count cap; review coverage | |
| Quick scan | limit and pending count visible if reached | |
| Pause and resume | continues between items | |
| Stop | partial report and discovered pending paths | |
| Incomplete/skipped | path and reason visible | |
| Report folder | opens current run | |
| Dashboard / CSV / JSON | opens/readable | |
| Scan history | previous report folders visible | |
| Known benign APK | scan evidence and coverage, no guarantee of safety | |
| Authorized Android USB (optional) | visible APK inventory and coverage | |
| Native Android | install, visible apps, selected file, export TXT | |
| Trusted AI (private only) | 6/6 parity then raw benign files show evaluated engine | |
| Clean-machine portable build | opens with all extracted files intact | |

Record total discovered, processed, pending, warnings, elapsed time and active engines. A signature match in a synthetic demo does not establish real detection quality. Send summarized results or redacted screenshots privately to the owner.
