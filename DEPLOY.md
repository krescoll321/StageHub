# Deploying StageHub on `portneuf.cose.isu.edu`

This guide covers deploying StageHub on Idaho State University's CS server **`portneuf.cose.isu.edu`** using a standard student SSH account (**no `sudo` and no Docker required**) and handing the server over to the next semester's cohort.

---

## 1. Quick First-Time Deploy on `portneuf.cose.isu.edu`

1. SSH into `portneuf`:
   ```bash
   ssh <your-isu-username>@portneuf.cose.isu.edu
   ```
2. Clone the repository into your home directory:
   ```bash
   git clone https://github.com/krescoll321/StageHub.git
   cd StageHub
   ```
   > **If the GitHub repository is private:** GitHub will prompt for your GitHub username and a Personal Access Token (PAT) as the password, or you can configure an SSH key. Alternatively, you can upload your local working copy from Windows PowerShell via `scp`:
   > ```powershell
   > tar --exclude=.git --exclude=node_modules --exclude=.venv --exclude=dist --exclude=.env -czf stagehub.tar.gz -C C:\Users\Pramesh\projects StageHub
   > scp stagehub.tar.gz <your-isu-username>@portneuf.cose.isu.edu:~/
   > ```
   > Then on `portneuf`: `tar -xzf ~/stagehub.tar.gz && cd ~/StageHub`.
3. Run the one-command rootless installer:
   ```bash
   bash deploy/portneuf_deploy.sh
   ```
   To set a custom password for the seeded demo accounts instead of the default `demo123`:
   ```bash
   SEED_PASSWORD='your-demo-password' bash deploy/portneuf_deploy.sh
   ```

The script prints the live URL (default `http://portneuf.cose.isu.edu:8080`) once `/api/health` and the built React frontend both respond with HTTP `200`.

---

## 2. Opening StageHub in a Browser

- **On ISU Campus Network or ISU VPN:**
  Open the URL printed at the end of the deploy script, typically:
  ```text
  http://portneuf.cose.isu.edu:8080
  ```
- **Off-Campus (if the campus/host firewall blocks port `8080` externally):**
  Open an SSH tunnel from your laptop and keep that terminal open:
  ```bash
  ssh -L 8080:127.0.0.1:8080 <your-isu-username>@portneuf.cose.isu.edu
  ```
  Then open **`http://localhost:8080`** in your browser. (Replace `8080` if your deploy printed a different `STAGEHUB_PORT`.)

### Demo Accounts
| Email | Role | Default Password |
|---|---|---|
| `admin@stagehub.com` | Administrator | `demo123` (or your `SEED_PASSWORD`) |
| `manager@stagehub.com` | Stage Manager | `demo123` |
| `performer@stagehub.com` | Performer (Evan Hansen) | `demo123` |

---

## 3. How the Rootless `portneuf` Architecture Works

Student accounts on `portneuf.cose.isu.edu` do not have `sudo`, Docker socket access, `systemd --user` linger, or a global Node.js runtime, and the system Python is `3.14` (newer than pinned binary wheels such as `ortools`). `deploy/portneuf_deploy.sh` solves all of these inside your home directory (`~/.stagehub` and `~/StageHub`):

- **User-space PostgreSQL 16 (`~/.stagehub/pgdata`):** Initialized using the server's pre-installed `/usr/lib/postgresql/16/bin/initdb` and `pg_ctl`. Listens on `127.0.0.1:<STAGEHUB_PGPORT>` with `scram-sha-256` password auth (so other accounts on `portneuf` cannot access your database) and a `chmod 700` Unix socket directory at `~/.stagehub/pgsock` for local maintenance.
- **Standalone Python 3.12 (`uv`):** Installs `uv` into `~/.local/bin` and provisions `backend/.venv` with Python 3.12 matching CI and `Dockerfile`.
- **Standalone Node.js 24 LTS (`~/.stagehub/tools/node`):** Downloads the official Linux tarball without `sudo` and builds `frontend/dist`.
- **Single-Port FastAPI Serving:** Uvicorn serves both `/api/*` and the compiled React SPA (`frontend/dist`) from one port (`STAGEHUB_PORT`), so cookies stay same-origin with zero CORS configuration.
- **Plain-HTTP Cookies (`COOKIE_SECURE=false`):** Set automatically in `backend/.env` (`chmod 600`) so browsers retain the session cookie on `http://portneuf.cose.isu.edu:<port>` (while HTTPS hosts keep `COOKIE_SECURE=true` by default).
- **Reboot Survival (`@reboot` cron):** Installs an idempotent `@reboot` crontab entry calling `deploy/start.sh` so PostgreSQL and Uvicorn come back automatically after Ubuntu kernel reboots.

---

## 4. Next-Semester Cohort Handover & Day-2 Operations

### Pulling Updates & Redeploying
After merging pull requests to `main`, SSH into `portneuf` and run:
```bash
cd ~/StageHub
git pull
bash deploy/portneuf_deploy.sh
```
This preserves `backend/.env` and existing database rows, rebuilds `frontend/dist`, updates Python dependencies, runs `alembic upgrade head`, and restarts Uvicorn cleanly.

### Start, Restart, and Stop
```bash
bash deploy/start.sh         # Start PostgreSQL (if stopped) and (re)start Uvicorn
bash deploy/stop.sh          # Stop Uvicorn only (keeps PostgreSQL running)
bash deploy/stop.sh --all    # Stop both Uvicorn and user-space PostgreSQL
```

### Viewing Logs
```bash
tail -f ~/.stagehub/logs/uvicorn.log
tail -f ~/.stagehub/logs/postgres.log
tail -f ~/.stagehub/logs/cron.log
```

### Resetting the Demo Database
To wipe changes made during a presentation or QA session and re-seed *Dear Evan Hansen — Fall 2026*:
```bash
cd ~/StageHub/backend
./.venv/bin/python scripts/seed.py --reset
```

### Connecting to PostgreSQL with `psql`
Read your configured port from `~/.stagehub/portneuf.env`, then connect via your private Unix socket:
```bash
source ~/.stagehub/portneuf.env
"$PG_BIN_DIR/psql" -h ~/.stagehub/pgsock -p "$STAGEHUB_PGPORT" -U stagehub stagehub
```

### Running Multiple Student Instances Side-by-Side
Every student on `portneuf` can run their own isolated StageHub copy without colliding:
- PostgreSQL port defaults to `50000 + (uid % 10000)` and auto-increments if occupied.
- HTTP port defaults to `8080` and auto-increments if another student already bound `8080`, or you can choose an explicit port:
  ```bash
  STAGEHUB_PORT=8090 bash deploy/portneuf_deploy.sh
  ```

### Handing Off Ownership to the Next Cohort Lead
1. Have the new cohort lead SSH into `portneuf.cose.isu.edu` under their own ISU account, clone the repository, and run `bash deploy/portneuf_deploy.sh` (or pick a port with `STAGEHUB_PORT=8080` after the outgoing lead stops the old instance).
2. The outgoing lead stops their instance and removes their autostart cron entry:
   ```bash
   cd ~/StageHub
   bash deploy/stop.sh --all
   crontab -l 2>/dev/null | grep -v '# stagehub-autostart' | crontab -
   ```
3. If the outgoing lead wants to hand over live database contents instead of a fresh seed, dump and restore via `pg_dump`:
   ```bash
   source ~/.stagehub/portneuf.env
   "$PG_BIN_DIR/pg_dump" -h ~/.stagehub/pgsock -p "$STAGEHUB_PGPORT" -U stagehub stagehub > stagehub_backup.sql
   ```
