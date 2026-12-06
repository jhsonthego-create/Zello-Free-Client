#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
umask 077
if [[ ! -e config.json ]]; then cp config.example.json config.json; fi
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
echo "Installed. Run ./voice.sh devices to list audio devices."
