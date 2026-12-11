#!/usr/bin/env bash
set -euo pipefail

# Start user-space PostgreSQL (if stopped) and (re)start StageHub's Uvicorn server.

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
STATE_DIR="${STAGEHUB_STATE_DIR:-$HOME/.stagehub}"

if [ ! -f "$STATE_DIR/portneuf.env" ]; then
  echo "[StageHub] ERROR: $STATE_DIR/portneuf.env not found." >&2
  echo "[StageHub] Run 'bash deploy/portneuf_deploy.sh' first to initialize the environment." >&2
  exit 1
fi

# shellcheck disable=SC1091
source "$STATE_DIR/portneuf.env"

if [ ! -x "$REPO_DIR/backend/.venv/bin/uvicorn" ]; then
  echo "[StageHub] ERROR: $REPO_DIR/backend/.venv/bin/uvicorn not found." >&2
  echo "[StageHub] Run 'bash deploy/portneuf_deploy.sh' first." >&2
  exit 1
fi

if [ ! -f "$STATE_DIR/pgdata/PG_VERSION" ]; then
  echo "[StageHub] ERROR: PostgreSQL cluster not initialized at $STATE_DIR/pgdata." >&2
  echo "[StageHub] Run 'bash deploy/portneuf_deploy.sh' first." >&2
  exit 1
fi

mkdir -p "$STATE_DIR/logs" "$STATE_DIR/pgsock"
chmod 700 "$STATE_DIR" "$STATE_DIR/pgsock"

# Ensure user-space PostgreSQL is running.
if ! "$PG_BIN_DIR/pg_ctl" -D "$STATE_DIR/pgdata" status >/dev/null 2>&1; then
  echo "[StageHub] Starting user-space PostgreSQL on 127.0.0.1:${STAGEHUB_PGPORT} ..."
  "$PG_BIN_DIR/pg_ctl" \
    -D "$STATE_DIR/pgdata" \
    -l "$STATE_DIR/logs/postgres.log" \
    -o "-k $STATE_DIR/pgsock -h 127.0.0.1 -p $STAGEHUB_PGPORT" \
    -w start
fi

# Stop any previously running Uvicorn instance (leaving PostgreSQL running).
bash "$REPO_DIR/deploy/stop.sh"

echo "[StageHub] Starting Uvicorn on ${STAGEHUB_HOST:-0.0.0.0}:${STAGEHUB_PORT} ..."
cd "$REPO_DIR/backend"
nohup "$REPO_DIR/backend/.venv/bin/uvicorn" app.api:app \
  --host "${STAGEHUB_HOST:-0.0.0.0}" \
  --port "$STAGEHUB_PORT" \
  --proxy-headers \
  --forwarded-allow-ips='*' \
  > "$STATE_DIR/logs/uvicorn.log" 2>&1 < /dev/null &
UVICORN_PID=$!
disown "$UVICORN_PID" 2>/dev/null || true
echo "$UVICORN_PID" > "$STATE_DIR/uvicorn.pid"

# Wait for /api/health to report OK.
HEALTH_URL="http://127.0.0.1:${STAGEHUB_PORT}/api/health"
ROOT_URL="http://127.0.0.1:${STAGEHUB_PORT}/"

for _ in $(seq 1 30); do
  if curl -fsS "$HEALTH_URL" >/dev/null 2>&1; then
    if [ -f "$REPO_DIR/frontend/dist/index.html" ]; then
      if curl -fsS "$ROOT_URL" >/dev/null 2>&1; then
        echo "[StageHub] Server is healthy (PID $UVICORN_PID) on port ${STAGEHUB_PORT}."
        exit 0
      fi
    else
      echo "[StageHub] API is healthy (PID $UVICORN_PID) on port ${STAGEHUB_PORT}."
      exit 0
    fi
  fi
  if ! kill -0 "$UVICORN_PID" 2>/dev/null; then
    break
  fi
  sleep 1
done

echo "[StageHub] ERROR: StageHub did not become healthy on port ${STAGEHUB_PORT}. Last 40 log lines:" >&2
tail -n 40 "$STATE_DIR/logs/uvicorn.log" >&2 || true
exit 1
