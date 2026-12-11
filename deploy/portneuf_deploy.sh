#!/usr/bin/env bash
set -euo pipefail

# Rootless one-command installer and updater for ISU's portneuf.cose.isu.edu.
# Requires no sudo and no Docker: uses user-space PostgreSQL, uv (Python 3.12),
# standalone Node.js, and single-port FastAPI static serving.

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
STATE_DIR="${STAGEHUB_STATE_DIR:-$HOME/.stagehub}"

mkdir -p "$STATE_DIR/logs" "$STATE_DIR/tools" "$STATE_DIR/pgsock"
chmod 700 "$STATE_DIR" "$STATE_DIR/pgsock"

# Preserve explicit caller overrides before loading persisted config.
CALLER_HOST="${STAGEHUB_HOST:-}"
CALLER_PORT="${STAGEHUB_PORT:-}"
CALLER_PGPORT="${STAGEHUB_PGPORT:-}"
CALLER_SEED_PASSWORD="${SEED_PASSWORD:-}"

if [ -f "$STATE_DIR/portneuf.env" ]; then
  # shellcheck disable=SC1091
  source "$STATE_DIR/portneuf.env"
fi

port_in_use() {
  local port="$1"
  if command -v ss >/dev/null 2>&1; then
    ss -tln 2>/dev/null | awk 'NR>1 {print $4}' | grep -Eq ":${port}$"
  else
    /usr/bin/python3 -c 'import socket, sys
s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.settimeout(0.2)
rc = s.connect_ex(("127.0.0.1", int(sys.argv[1])))
s.close()
sys.exit(0 if rc == 0 else 1)' "$port"
  fi
}

# Detect PostgreSQL server binaries (prefer PostgreSQL 16 to match CI/local dev).
find_pg_bin_dir() {
  local candidate
  for candidate in \
    "${PG_BIN_DIR:-}" \
    /usr/lib/postgresql/16/bin \
    /usr/lib/postgresql/18/bin \
    /usr/lib/postgresql/17/bin \
    /usr/lib/postgresql/15/bin \
    /usr/lib/postgresql/14/bin
  do
    if [ -n "$candidate" ] \
      && [ -x "$candidate/initdb" ] \
      && [ -x "$candidate/pg_ctl" ] \
      && [ -x "$candidate/psql" ] \
      && [ -x "$candidate/createdb" ]; then
      printf '%s\n' "$candidate"
      return 0
    fi
  done

  if command -v pg_ctl >/dev/null 2>&1; then
    candidate="$(dirname "$(command -v pg_ctl)")"
    if [ -x "$candidate/initdb" ] && [ -x "$candidate/psql" ] && [ -x "$candidate/createdb" ]; then
      printf '%s\n' "$candidate"
      return 0
    fi
  fi

  return 1
}

PG_BIN_DIR="$(find_pg_bin_dir)" || {
  echo "[StageHub] ERROR: PostgreSQL server binaries (initdb, pg_ctl, psql, createdb) not found." >&2
  echo "[StageHub] Expected under /usr/lib/postgresql/<version>/bin or PATH." >&2
  exit 1
}
echo "[StageHub] Using PostgreSQL binaries in $PG_BIN_DIR"

OUR_PG_RUNNING=0
if [ -f "$STATE_DIR/pgdata/PG_VERSION" ] && "$PG_BIN_DIR/pg_ctl" -D "$STATE_DIR/pgdata" status >/dev/null 2>&1; then
  OUR_PG_RUNNING=1
fi

# Choose PostgreSQL port (per-UID default so multiple students on portneuf do not collide).
if [ -n "$CALLER_PGPORT" ]; then
  STAGEHUB_PGPORT="$CALLER_PGPORT"
elif [ -z "${STAGEHUB_PGPORT:-}" ]; then
  CAND=$((50000 + ($(id -u) % 10000)))
  if [ "$OUR_PG_RUNNING" -eq 0 ]; then
    while port_in_use "$CAND"; do
      CAND=$((CAND + 1))
    done
  fi
  STAGEHUB_PGPORT="$CAND"
fi

# Choose HTTP port (default 8080, auto-incrementing on first run if already taken).
STAGEHUB_HOST="${CALLER_HOST:-${STAGEHUB_HOST:-0.0.0.0}}"
if [ -n "$CALLER_PORT" ]; then
  STAGEHUB_PORT="$CALLER_PORT"
elif [ -z "${STAGEHUB_PORT:-}" ]; then
  CAND=8080
  while port_in_use "$CAND"; do
    CAND=$((CAND + 1))
  done
  STAGEHUB_PORT="$CAND"
fi

cat > "$STATE_DIR/portneuf.env" <<EOF
REPO_DIR="$REPO_DIR"
STAGEHUB_HOST="$STAGEHUB_HOST"
STAGEHUB_PORT="$STAGEHUB_PORT"
STAGEHUB_PGPORT="$STAGEHUB_PGPORT"
PG_BIN_DIR="$PG_BIN_DIR"
EOF
chmod 600 "$STATE_DIR/portneuf.env"

export PATH="$STATE_DIR/tools/node/bin:$HOME/.local/bin:$HOME/.cargo/bin:$PATH"

# Install standalone Node.js (>= 22, preferring latest v24 LTS) if absent or too old.
need_node=1
if command -v node >/dev/null 2>&1; then
  NODE_MAJOR="$(node -p 'process.versions.node.split(".")[0]' 2>/dev/null || echo 0)"
  if [ "$NODE_MAJOR" -ge 22 ] 2>/dev/null; then
    need_node=0
  fi
fi

if [ "$need_node" -eq 1 ]; then
  case "$(uname -m)" in
    x86_64|amd64) NODE_ARCH="linux-x64" ;;
    aarch64|arm64) NODE_ARCH="linux-arm64" ;;
    *)
      echo "[StageHub] ERROR: Unsupported CPU architecture '$(uname -m)' for Node.js download." >&2
      exit 1
      ;;
  esac

  NODE_TAR="$(curl -fsSL https://nodejs.org/dist/latest-v24.x/SHASUMS256.txt 2>/dev/null \
    | grep -oE "node-v24\.[0-9]+\.[0-9]+-${NODE_ARCH}\.tar\.gz" \
    | head -n 1 || true)"

  if [ -n "$NODE_TAR" ]; then
    NODE_URL="https://nodejs.org/dist/latest-v24.x/${NODE_TAR}"
  else
    NODE_URL="https://nodejs.org/dist/v22.14.0/node-v22.14.0-${NODE_ARCH}.tar.gz"
  fi

  echo "[StageHub] Installing standalone Node.js from $NODE_URL ..."
  rm -rf "$STATE_DIR/tools/node"
  mkdir -p "$STATE_DIR/tools/node"
  curl -fsSL "$NODE_URL" | tar -xz -C "$STATE_DIR/tools/node" --strip-components=1
fi
echo "[StageHub] Node.js: $(node -v) ($(command -v node))"

# Install standalone uv (to provision Python 3.12 without sudo).
if ! command -v uv >/dev/null 2>&1; then
  echo "[StageHub] Installing uv into $HOME/.local/bin ..."
  curl -LsSf https://astral.sh/uv/install.sh | env UV_NO_MODIFY_PATH=1 sh
fi
echo "[StageHub] uv: $(uv --version)"

# Initialize and start user-space PostgreSQL cluster.
PGPASS_TMP="$STATE_DIR/.pgpass_init"
cleanup() {
  rm -f "$PGPASS_TMP"
}
trap cleanup EXIT

DB_PASS="$(/usr/bin/python3 -c 'import secrets; print(secrets.token_hex(24))')"

if [ ! -f "$STATE_DIR/pgdata/PG_VERSION" ]; then
  echo "[StageHub] Initializing user-space PostgreSQL cluster in $STATE_DIR/pgdata ..."
  mkdir -p "$STATE_DIR/pgdata"
  chmod 700 "$STATE_DIR/pgdata"
  (
    umask 077
    printf '%s\n' "$DB_PASS" > "$PGPASS_TMP"
  )
  chmod 600 "$PGPASS_TMP"
  "$PG_BIN_DIR/initdb" \
    -D "$STATE_DIR/pgdata" \
    -U stagehub \
    --auth-local=trust \
    --auth-host=scram-sha-256 \
    --pwfile="$PGPASS_TMP" \
    --encoding=UTF8 \
    --locale=C.UTF-8
  rm -f "$PGPASS_TMP"
  chmod 700 "$STATE_DIR/pgdata"
fi

if ! "$PG_BIN_DIR/pg_ctl" -D "$STATE_DIR/pgdata" status >/dev/null 2>&1; then
  echo "[StageHub] Starting user-space PostgreSQL on 127.0.0.1:${STAGEHUB_PGPORT} ..."
  "$PG_BIN_DIR/pg_ctl" \
    -D "$STATE_DIR/pgdata" \
    -l "$STATE_DIR/logs/postgres.log" \
    -o "-k $STATE_DIR/pgsock -h 127.0.0.1 -p $STAGEHUB_PGPORT" \
    -w start
fi

if ! "$PG_BIN_DIR/psql" -h "$STATE_DIR/pgsock" -p "$STAGEHUB_PGPORT" -U stagehub -d postgres -tAc \
  "SELECT 1 FROM pg_database WHERE datname='stagehub'" | grep -q 1; then
  echo "[StageHub] Creating database 'stagehub' ..."
  "$PG_BIN_DIR/createdb" -h "$STATE_DIR/pgsock" -p "$STAGEHUB_PGPORT" -U stagehub stagehub
fi

# Create backend/.env on first run (preserving existing secrets on updates).
ENV_FILE="$REPO_DIR/backend/.env"
if [ ! -f "$ENV_FILE" ]; then
  echo "[StageHub] Generating $ENV_FILE ..."
  "$PG_BIN_DIR/psql" -h "$STATE_DIR/pgsock" -p "$STAGEHUB_PGPORT" -U stagehub -d postgres \
    -v ON_ERROR_STOP=1 \
    -c "ALTER ROLE stagehub WITH PASSWORD '${DB_PASS}';" >/dev/null
  AUTH_SECRET="$(/usr/bin/python3 -c 'import secrets; print(secrets.token_hex(32))')"
  SEED_PW="${CALLER_SEED_PASSWORD:-demo123}"
  (
    umask 077
    cat > "$ENV_FILE" <<EOF
DATABASE_URL=postgresql+psycopg://stagehub:${DB_PASS}@127.0.0.1:${STAGEHUB_PGPORT}/stagehub
AUTH_SECRET=${AUTH_SECRET}
COOKIE_SECURE=false
SEED_PASSWORD=${SEED_PW}
EOF
  )
  chmod 600 "$ENV_FILE"
else
  if ! grep -q '^COOKIE_SECURE=' "$ENV_FILE"; then
    printf '\nCOOKIE_SECURE=false\n' >> "$ENV_FILE"
  fi
fi

# Build the React frontend into frontend/dist.
echo "[StageHub] Building frontend ..."
(
  cd "$REPO_DIR/frontend"
  npm ci
  npm run build
)
if [ ! -f "$REPO_DIR/frontend/dist/index.html" ]; then
  echo "[StageHub] ERROR: Frontend build did not produce frontend/dist/index.html." >&2
  exit 1
fi

# Create/update Python 3.12 virtual environment and install backend dependencies.
echo "[StageHub] Setting up Python 3.12 backend environment ..."
(
  cd "$REPO_DIR/backend"
  uv venv --python 3.12 --allow-existing .venv
  uv pip install --python .venv/bin/python -r requirements.txt
)

# Apply Alembic migrations and seed demo data (seed.py skips if already seeded).
echo "[StageHub] Applying database migrations and seeding demo data ..."
(
  cd "$REPO_DIR/backend"
  ./.venv/bin/alembic upgrade head
  ./.venv/bin/python scripts/seed.py
)

# Start (or restart) FastAPI/Uvicorn and verify health.
bash "$REPO_DIR/deploy/start.sh"

# Best-effort @reboot crontab entry so StageHub restarts automatically after server reboots.
CRON_LINE="@reboot /bin/bash \"$REPO_DIR/deploy/start.sh\" >> \"$STATE_DIR/logs/cron.log\" 2>&1 # stagehub-autostart"
if command -v crontab >/dev/null 2>&1; then
  EXISTING_CRON="$(crontab -l 2>/dev/null || true)"
  CLEANED_CRON="$(printf '%s\n' "$EXISTING_CRON" | grep -v '# stagehub-autostart' || true)"
  if printf '%s\n%s\n' "$CLEANED_CRON" "$CRON_LINE" | sed '/^[[:space:]]*$/d' | crontab - 2>/dev/null; then
    echo "[StageHub] Installed @reboot autostart entry in user crontab."
  else
    echo "[StageHub] Note: crontab update not permitted on this account; run 'bash deploy/start.sh' after server reboots."
  fi
fi

HOST_FQDN="$(hostname -f 2>/dev/null || hostname)"
cat <<EOF

====================================================================
StageHub is running!
====================================================================
Open in your browser via SSH tunnel (from campus or ISU VPN):
  ssh -L ${STAGEHUB_PORT}:127.0.0.1:${STAGEHUB_PORT} $(whoami)@portneuf.cose.isu.edu
  Then open: http://localhost:${STAGEHUB_PORT}

Direct URL (only if CS IT opens port ${STAGEHUB_PORT} in portneuf's firewall):
  http://${HOST_FQDN}:${STAGEHUB_PORT}

Demo accounts (default password 'demo123' unless SEED_PASSWORD was set):
  Admin:         admin@stagehub.com
  Stage Manager: manager@stagehub.com
  Performer:     performer@stagehub.com

Useful commands:
  Update & redeploy: git pull && bash deploy/portneuf_deploy.sh
  Restart server:    bash deploy/start.sh
  Stop app:          bash deploy/stop.sh
  Stop app + DB:     bash deploy/stop.sh --all
  Reset demo data:   cd "$REPO_DIR/backend" && ./.venv/bin/python scripts/seed.py --reset
  View logs:         tail -f "$STATE_DIR/logs/uvicorn.log" "$STATE_DIR/logs/postgres.log"
====================================================================
EOF
