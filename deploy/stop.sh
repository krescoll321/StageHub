#!/usr/bin/env bash
set -euo pipefail

# Stop StageHub's Uvicorn server. Pass --all (or --db) to also stop user-space PostgreSQL.

STATE_DIR="${STAGEHUB_STATE_DIR:-$HOME/.stagehub}"
STOP_DB=0
if [ "${1:-}" = "--all" ] || [ "${1:-}" = "--db" ]; then
  STOP_DB=1
fi

if [ -f "$STATE_DIR/portneuf.env" ]; then
  # shellcheck disable=SC1091
  source "$STATE_DIR/portneuf.env"
fi

PID_FILE="$STATE_DIR/uvicorn.pid"
if [ -f "$PID_FILE" ]; then
  PID="$(cat "$PID_FILE" 2>/dev/null || true)"
  if [ -n "$PID" ] && [ -r "/proc/$PID/cmdline" ] && tr '\0' ' ' < "/proc/$PID/cmdline" | grep -q "uvicorn"; then
    echo "[StageHub] Stopping Uvicorn (PID $PID) ..."
    kill "$PID" 2>/dev/null || true
    for _ in $(seq 1 10); do
      if ! kill -0 "$PID" 2>/dev/null; then
        break
      fi
      sleep 1
    done
    if kill -0 "$PID" 2>/dev/null; then
      echo "[StageHub] Uvicorn (PID $PID) did not exit gracefully; sending SIGKILL."
      kill -9 "$PID" 2>/dev/null || true
    fi
  fi
  rm -f "$PID_FILE"
fi

if [ "$STOP_DB" -eq 1 ]; then
  if [ -n "${PG_BIN_DIR:-}" ] && [ -x "$PG_BIN_DIR/pg_ctl" ] && [ -f "$STATE_DIR/pgdata/PG_VERSION" ]; then
    if "$PG_BIN_DIR/pg_ctl" -D "$STATE_DIR/pgdata" status >/dev/null 2>&1; then
      echo "[StageHub] Stopping user-space PostgreSQL ..."
      "$PG_BIN_DIR/pg_ctl" -D "$STATE_DIR/pgdata" -m fast stop
    else
      echo "[StageHub] User-space PostgreSQL is already stopped."
    fi
  fi
fi
