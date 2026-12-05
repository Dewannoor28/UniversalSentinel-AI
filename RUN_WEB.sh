#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p scan_input
for PY in python3 python3.15 python3.14 python3.13 python3.12 python3.11 python3.10 python; do
  if command -v "$PY" >/dev/null 2>&1 && "$PY" -c 'import sys, http.server, sqlite3; assert sys.version_info.major == 3 and sys.version_info.minor >= 10' >/dev/null 2>&1; then
    "$PY" -c 'import sys; print("Using Python:", sys.executable, sys.version.split()[0])'
    if [ "${1:-}" = "--check" ]; then exit 0; fi
    exec "$PY" web_server.py --input scan_input
  fi
done
echo 'No working Python 3.10+ interpreter found. See README.' >&2
exit 1
