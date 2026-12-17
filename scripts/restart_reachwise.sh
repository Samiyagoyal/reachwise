#!/usr/bin/env bash
# Restart ReachWise API with current code (fixes stale routes / 405 errors).
set -euo pipefail
cd "$(dirname "$0")/.."
PORT="${REACHWISE_PORT:-8000}"
echo "Stopping anything on port ${PORT}..."
lsof -ti ":${PORT}" | xargs kill -9 2>/dev/null || true
sleep 1
echo "Starting ReachWise on http://127.0.0.1:${PORT}"
exec python -m uvicorn web.main:app --host 127.0.0.1 --port "${PORT}"
