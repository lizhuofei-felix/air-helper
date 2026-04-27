#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

if [ ! -d ".venv" ]; then
  python3 -m venv .venv
fi

if [ ! -x ".venv/bin/uvicorn" ]; then
  .venv/bin/pip install -r requirements.txt
fi

echo "Backend starting at http://127.0.0.1:8000"
exec .venv/bin/uvicorn src.app.main:app --host 127.0.0.1 --port 8000 --reload
