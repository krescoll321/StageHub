# Deploying StageHub on `portneuf.cose.isu.edu`

This guide explains how to run StageHub on Idaho State University's CS server (**`portneuf.cose.isu.edu`**) using a normal student SSH account (no `sudo` and no Docker required), and how to hand it off to the next cohort.

---

## 1. First-Time Setup on `portneuf.cose.isu.edu`

1. SSH into `portneuf` (from campus or connected to ISU VPN):
   ```bash
   ssh <your-isu-username>@portneuf.cose.isu.edu
   ```
2. Clone the repo into your home folder:
   ```bash
   git clone https://github.com/krescoll321/StageHub.git
   cd StageHub
   ```
   > **If the repo is ever made private:** GitHub will ask for your username and a Personal Access Token (or an SSH key). You can also copy your local folder over from Windows PowerShell with `scp`:
   > ```powershell
   > tar --exclude=.git --exclude=node_modules --exclude=.venv --exclude=dist --exclude=.env -czf stagehub.tar.gz -C C:\path\to\projects StageHub
   > scp stagehub.tar.gz <your-isu-username>@portneuf.cose.isu.edu:~/
   > ```
   > Then on `portneuf`: `tar -xzf ~/stagehub.tar.gz && cd ~/StageHub`.
3. Run the installer script:
   ```bash
   bash deploy/portneuf_deploy.sh
   ```
   To use a custom password for the demo accounts instead of `demo123`:
   ```bash
   SEED_PASSWORD='your-demo-password' bash deploy/portneuf_deploy.sh
   ```
   Note: `seed.py` only loads demo data when the show does not exist yet. Changing `SEED_PASSWORD` later does not change existing accounts; run `./.venv/bin/python scripts/seed.py --reset` inside `~/StageHub/backend` to apply a new password.

When the script finishes, it checks `/api/health` and `/` and prints the port StageHub is listening on (default `8080`).

---

## 2. Opening StageHub in a Browser

- **Current access (SSH tunnel):**
  `portneuf`'s firewall currently blocks port `8080` from outside the server, even when connected to ISU VPN. To open StageHub, run this from your computer (on campus or connected to ISU VPN) and leave that terminal open:
  ```bash
  ssh -L 8080:127.0.0.1:8080 <your-isu-username>@portneuf.cose.isu.edu
  ```
  Then open **`http://localhost:8080`** in your browser. (Replace `8080` if the deploy script picked a different `STAGEHUB_PORT`.)
- **Who can use the tunnel:**
  Because this uses SSH, only people with a `portneuf` login (the professor and students in the class) can open it this way. Cast and crew without a `portneuf` account cannot reach it until CS IT either opens port `8080` in `portneuf`'s firewall or adds an Apache/Nginx reverse proxy to `http://127.0.0.1:8080`. Once that is in place, `http://portneuf.cose.isu.edu:8080` (or the proxied HTTPS address) will open directly without SSH.

### Demo Accounts
| Email | Role | Default Password |
|---|---|---|
| `admin@stagehub.com` | Administrator | `demo123` (or your `SEED_PASSWORD`) |
| `manager@stagehub.com` | Stage Manager | `demo123` |
| `performer@stagehub.com` | Performer (Evan Hansen) | `demo123` |

---

## 3. How It Runs Without `sudo` or Docker

Student accounts on `portneuf.cose.isu.edu` do not have `sudo`, Docker access, `systemd --user` linger, or a global Node.js install, and the system Python is `3.14` (newer than pinned packages like `ortools`). `deploy/portneuf_deploy.sh` installs what it needs inside `~/.stagehub` and `~/StageHub`:

- **Private PostgreSQL 16 (`~/.stagehub/pgdata`):** Created with the server's pre-installed `/usr/lib/postgresql/16/bin/initdb` and `pg_ctl`. It listens on `127.0.0.1:<STAGEHUB_PGPORT>` with `scram-sha-256` password auth (so other accounts on `portneuf` cannot connect) and keeps a `chmod 700` Unix socket folder at `~/.stagehub/pgsock` for local maintenance.
- **Python 3.12 (`uv`):** Installs `uv` in `~/.local/bin` and creates `backend/.venv` with Python 3.12.
- **Node.js (`~/.stagehub/tools/node`):** Downloads the Linux Node.js tarball without `sudo` and builds `frontend/dist`.
- **Single-port server:** Uvicorn serves both `/api/*` and `frontend/dist` on one port (`STAGEHUB_PORT`), so cookies stay on the same origin without CORS.
- **Plain-HTTP cookies (`COOKIE_SECURE=false`):** Written to `backend/.env` (`chmod 600`) so browsers keep the session cookie over plain HTTP. HTTPS hosts keep `COOKIE_SECURE=true` by default.
- **Restart after server reboots (`@reboot` cron):** Adds an `@reboot` crontab line that runs `deploy/start.sh` so PostgreSQL and Uvicorn start back up if `portneuf` is rebooted.

---

## 4. Common Tasks and Next-Cohort Handover

### Pull Updates and Redeploy
After merging pull requests to `main`, SSH into `portneuf` and run:
```bash
cd ~/StageHub
git pull
bash deploy/portneuf_deploy.sh
```
This keeps your existing `backend/.env` and database rows, rebuilds `frontend/dist`, updates Python packages, runs `alembic upgrade head`, and restarts Uvicorn.

### Start, Restart, and Stop
```bash
bash deploy/start.sh         # Start PostgreSQL (if stopped) and restart Uvicorn
bash deploy/stop.sh          # Stop Uvicorn only (keeps PostgreSQL running)
bash deploy/stop.sh --all    # Stop both Uvicorn and PostgreSQL
```

### Check Logs
```bash
tail -f ~/.stagehub/logs/uvicorn.log
tail -f ~/.stagehub/logs/postgres.log
tail -f ~/.stagehub/logs/cron.log
```

### Reset the Demo Database
To clear test changes and reload *Dear Evan Hansen — Fall 2026*:
```bash
cd ~/StageHub/backend
./.venv/bin/python scripts/seed.py --reset
```

### Open `psql` Against Your Database
Load your port from `~/.stagehub/portneuf.env`, then connect through your private Unix socket:
```bash
source ~/.stagehub/portneuf.env
"$PG_BIN_DIR/psql" -h ~/.stagehub/pgsock -p "$STAGEHUB_PGPORT" -U stagehub stagehub
```

### Running Multiple Student Copies on `portneuf`
More than one student can run StageHub on `portneuf` at the same time without port conflicts:
- PostgreSQL defaults to `50000 + (uid % 10000)` and moves up if that port is busy.
- HTTP defaults to `8080` and moves up if someone else already took `8080`, or you can set one yourself:
  ```bash
  STAGEHUB_PORT=8090 bash deploy/portneuf_deploy.sh
  ```

### Handing Off to the Next Cohort
1. The next cohort lead SSHes into `portneuf.cose.isu.edu` under their own ISU account, clones the repo, and runs `bash deploy/portneuf_deploy.sh` (or sets `STAGEHUB_PORT=8080` after the previous lead stops theirs).
2. The outgoing lead stops their copy and removes the `@reboot` cron line:
   ```bash
   cd ~/StageHub
   bash deploy/stop.sh --all
   crontab -l 2>/dev/null | grep -v '# stagehub-autostart' | crontab -
   ```
3. To pass along live database data instead of a fresh seed, dump it with `pg_dump` on the outgoing account:
   ```bash
   source ~/.stagehub/portneuf.env
   (umask 077 && "$PG_BIN_DIR/pg_dump" --clean --if-exists -h ~/.stagehub/pgsock -p "$STAGEHUB_PGPORT" -U stagehub stagehub > stagehub_backup.sql)
   ```
   Move `stagehub_backup.sql` privately to the new cohort lead's account (for example with `scp` through your laptop, never through GitHub or a shared folder like `/tmp`), because it holds password hashes and emergency/medical contacts (`person_sensitive`). After the new lead finishes step 1, load the backup cleanly and delete it:
   ```bash
   source ~/.stagehub/portneuf.env
   bash ~/StageHub/deploy/stop.sh
   "$PG_BIN_DIR/psql" -v ON_ERROR_STOP=1 --single-transaction -h ~/.stagehub/pgsock -p "$STAGEHUB_PGPORT" -U stagehub -d stagehub -f stagehub_backup.sql && rm stagehub_backup.sql
   cd ~/StageHub && bash deploy/portneuf_deploy.sh
   ```
   Once the restore succeeds, also delete `stagehub_backup.sql` from the outgoing account (`rm stagehub_backup.sql`).
