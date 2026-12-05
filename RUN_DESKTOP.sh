#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
for PY in python3 python3.15 python3.14 python3.13 python3.12 python3.11 python3.10 python; do
  if command -v "$PY" >/dev/null 2>&1 && "$PY" -c 'import sys, tkinter; assert sys.version_info.major == 3 and sys.version_info.minor >= 10' >/dev/null 2>&1; then
    exec "$PY" launch_preview.py "$@"
  fi
done
echo 'Python 3.10+ with Tk is required. On Kali/Debian/Ubuntu: sudo apt install python3 python3-tk python3-venv' >&2
exit 1
