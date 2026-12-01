#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if command -v python3.12 >/dev/null 2>&1; then PY=python3.12; else PY=python3; fi
exec "$PY" launch_preview.py "$@"
