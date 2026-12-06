#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
if [[ -x .venv/bin/python ]]; then
  exec .venv/bin/python voice.py "$@"
fi
if command -v python3 >/dev/null 2>&1; then
  exec python3 voice.py "$@"
fi
echo "Python 3 is required. Install python3 and python3-venv, then run ./install.sh." >&2
exit 1
