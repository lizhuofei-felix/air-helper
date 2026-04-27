#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

BACKEND_URL="http://127.0.0.1:8000"
HEALTH_URL="$BACKEND_URL/health"
DASHBOARD_URL="$BACKEND_URL/dashboard"
LOG_DIR="$ROOT_DIR/logs"
LOG_FILE="$LOG_DIR/backend.log"
PID_FILE="$ROOT_DIR/.backend.pid"

mkdir -p "$LOG_DIR"

is_backend_up() {
  python3 - <<'PY'
import sys
from urllib.request import urlopen

try:
    with urlopen("http://127.0.0.1:8000/health", timeout=1.5) as response:
        sys.exit(0 if response.status == 200 else 1)
except Exception:
    sys.exit(1)
PY
}

if ! is_backend_up; then
  echo "Backend is not running. Starting it in the background..."
  nohup "$ROOT_DIR/start_backend.sh" > "$LOG_FILE" 2>&1 &
  echo $! > "$PID_FILE"

  for _ in $(seq 1 20); do
    if is_backend_up; then
      break
    fi
    sleep 1
  done
fi

if ! is_backend_up; then
  echo "Backend did not become ready. Check $LOG_FILE"
  exit 1
fi

echo "Frontend is available at:"
echo "  $DASHBOARD_URL"
echo "  $BACKEND_URL/recommendation?station=Causeway%20Bay&profile=respiratory_patient"

if command -v open >/dev/null 2>&1; then
  open "$DASHBOARD_URL"
elif command -v xdg-open >/dev/null 2>&1; then
  xdg-open "$DASHBOARD_URL" >/dev/null 2>&1 || true
fi
