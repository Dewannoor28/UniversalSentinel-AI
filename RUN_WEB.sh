#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p scan_input
exec python3 web_server.py --input scan_input
