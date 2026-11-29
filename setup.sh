#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
command -v node >/dev/null || { echo "Node 18+ required"; exit 1; }
command -v python3 >/dev/null || { echo "Python 3.9+ required"; exit 1; }
(cd video && npm install --no-fund --no-audit)
python3 -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q -r pipeline/requirements.txt
command -v codex >/dev/null || echo "note: codex CLI not found; it is only needed for AI images (npm i -g @openai/codex && codex login). Use --images placeholder or your own PNGs instead"
echo "ready: .venv/bin/python pipeline/studio.py all examples/minimal.json --images placeholder"
