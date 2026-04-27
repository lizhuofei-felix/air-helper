#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

PID_FILE="$ROOT_DIR/.backend.pid"

if [ -f "$PID_FILE" ]; then
  PID="$(cat "$PID_FILE")"
  if kill -0 "$PID" >/dev/null 2>&1; then
    kill "$PID"
    rm -f "$PID_FILE"
    echo "Backend stopped (PID $PID)."
    exit 0
  fi
  rm -f "$PID_FILE"
fi

PIDS="$(lsof -ti :8000 || true)"
if [ -n "$PIDS" ]; then
  echo "$PIDS" | xargs kill
  echo "Stopped backend process on port 8000."
  exit 0
fi

echo "No backend process found on port 8000."
