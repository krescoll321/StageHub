# StageHub

StageHub is a web app for **ISU Theatre (Stevens Performing Arts Center)**. It keeps rehearsal schedules, performer conflicts, cast lists, attendance, and rehearsal reports in one place instead of separate spreadsheets. It also includes an automatic scheduler built with **Google OR-Tools**.

---

## Main Features

- **Automatic and Manual Scheduling:** Use Google OR-Tools to build a schedule from open rehearsal slots, scene lengths, rooms, and cast conflicts, or add and edit rehearsals by hand with live conflict warnings. **Clear Solver Schedule** removes auto-generated rehearsals without touching any rehearsal that already has attendance or a report.
- **Performer Conflicts:** Performers can enter times they cannot attend (hard conflicts) or prefer to avoid (soft conflicts). Stage Managers and Administrators can view and edit conflicts for everyone.
- **Scenes, Rehearsal Slots, and Roster:** Add scenes (with page ranges and estimated minutes), set available rooms and rehearsal windows, and assign members to characters.
- **Attendance, Reports, and Reminders:** Mark attendance with check-in timestamps, fill rehearsal reports from recorded attendance, preview SMS call reminders, send email updates, link Telegram accounts via email verification, check upcoming rehearsals, and send automated late-attendance alerts with the Telegram bot.
- **Accounts and Roles:** Users can sign up from the login page for an Administrator to review and approve. Administrators can also set roles and override permissions per person.

---

## User Roles

| Role | Typical Users | Default Access |
|---|---|---|
| **Administrator** | Faculty, production leads, admins | Full access: User Management, Registration Approval, Roster Editing, Scheduling, Scenes & Slots, Conflicts, Attendance, Reports, Reminders |
| **Stage Manager** | Stage management team | Schedule Management, Automatic Scheduling, Scenes & Slots, All Conflicts, Attendance, Reports, Reminders |
| **Designer** | Production team and crew | View Dashboard, Schedule, Roster, and Reports |
| **Performer** | Cast members | View Dashboard, Schedule, and Roster; add and edit their own Conflicts |

**Sign-Up and Approval:** New users click **Create Account** on the login page to submit a request. An Administrator reviews pending requests under **User Management**, approves the account, and picks their role before they can sign in. Sign-up is off unless the server's `backend/.env` has `ALLOW_PUBLIC_REGISTRATION=true` (then restart the backend); Administrators can always add accounts directly from **User Management**.

---

## Tech Stack

| Layer | Tools |
|---|---|
| **Frontend** | React 19, TypeScript, Vite |
| **Backend API** | Python 3.12, FastAPI, FastAPI-Users (cookie + JWT), SQLAlchemy 2 (sync + async), Alembic |
| **Database** | PostgreSQL 16 (`psycopg` + `asyncpg`) |
| **Scheduler** | Google OR-Tools CP-SAT (`ortools`) |
| **Testing and CI** | Python DB/API/Solver scripts, ESLint + TypeScript, Playwright Chromium E2E, GitHub Actions |

---

## Run Locally

### Requirements
- **Docker Desktop** (open and running, for PostgreSQL 16)
- **Python 3.12+**
- **Node.js 22+** (or 24)

### 1. Start PostgreSQL and the Backend

**Windows (PowerShell):**
```powershell
cd backend
Copy-Item .env.example .env
docker compose up -d db

python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

alembic upgrade head
python scripts/seed.py
uvicorn app.api:app --reload
```

**macOS / Linux / Git Bash:**
```bash
cd backend
cp .env.example .env
docker compose up -d db

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

alembic upgrade head
python scripts/seed.py
uvicorn app.api:app --reload
```

The API runs at `http://localhost:8000`, with interactive API docs at `http://localhost:8000/docs`.

### 2. Start the Frontend

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open **`http://localhost:5173`**. Vite forwards `/api` requests to `http://localhost:8000` on the same origin so login cookies work locally.

> **Common issues:**
> - If `alembic upgrade head` hangs or refuses the connection, check that Docker Desktop is running and `docker compose up -d db` succeeded.
> - If the login screen says *"Cannot reach the server"*, check that `uvicorn app.api:app --reload` is running in your first terminal.

---

## Demo Accounts and Resetting Data

`backend/scripts/seed.py` loads a sample show (**Dear Evan Hansen — Fall 2026**) with 6 accounts (all using password **`demo123`**), 3 scenes, 4 cast assignments, 6 rehearsal slots (`Main Stage`), hard and soft conflicts, and show codes (`DEHCAST`, `DEHCREW`):

| Email | Role | Password | What to Try |
|---|---|---|---|
| `admin@stagehub.com` | Administrator | `demo123` | Manage users, review registrations, edit the cast roster |
| `manager@stagehub.com` | Stage Manager | `demo123` | Click **Generate Schedule**, edit scenes and slots, take attendance, write reports |
| `performer@stagehub.com` | Performer (Evan Hansen) | `demo123` | View schedule and add or edit personal conflicts |
| `performer2@stagehub.com` | Performer (Heidi Hansen) | `demo123` | View schedule and conflicts |
| `performer3@stagehub.com` | Performer (Connor Murphy) | `demo123` | View schedule and conflicts |
| `performer4@stagehub.com` | Performer (Zoe Murphy) | `demo123` | View schedule and conflicts |

To wipe test changes and restore the demo show:

```powershell
cd backend
python scripts/seed.py --reset
```

---

## Hosting and Next-Cohort Handover

In production, FastAPI serves both `/api` and the built React files (`frontend/dist`) from one port, so login cookies work on the same origin with no CORS setup.

### Option A: ISU `portneuf.cose.isu.edu` (No Docker, No `sudo`)

To run StageHub on ISU's CS server for class demos and the next cohort, everything installs inside your home folder (`~/.stagehub`) without `sudo`:

```bash
ssh <your-isu-username>@portneuf.cose.isu.edu
git clone https://github.com/krescoll321/StageHub.git
cd StageHub
bash deploy/portneuf_deploy.sh
```

The script sets up a private PostgreSQL 16 database, Python 3.12 (via `uv`), and Node.js, builds `frontend/dist`, runs migrations and `seed.py`, starts FastAPI on port **`8080`**, and adds an `@reboot` cron job.

- **How to open it today:** `portneuf`'s firewall blocks port `8080` from outside the server, even on ISU VPN. While on campus or connected to ISU VPN, open an SSH tunnel from your computer:
  ```bash
  ssh -L 8080:127.0.0.1:8080 <your-isu-username>@portneuf.cose.isu.edu
  ```
  Then open **`http://localhost:8080`** in your browser. Because this requires an SSH login on `portneuf`, only people with a `portneuf` account (the professor and students in the class) can open it right now. Cast and crew without a `portneuf` account cannot open it directly until CS IT opens port `8080` in the firewall or puts Apache/Nginx in front of `127.0.0.1:8080`.
- **Update after new commits are merged:**
  ```bash
  cd ~/StageHub && git pull && bash deploy/portneuf_deploy.sh
  ```
- See **[DEPLOY.md](DEPLOY.md)** for restarting, stopping, checking logs, resetting demo data, `psql` access, and handing off to the next cohort.

### Option B: Docker

The root [Dockerfile](Dockerfile) builds one image that compiles the frontend and runs FastAPI. The Docker image was tested locally and should work on any host that can run a Dockerfile and provide PostgreSQL.

Set these environment variables on the host:

| Variable | Value |
|---|---|
| `DATABASE_URL` | PostgreSQL connection address (`postgres://`, `postgresql://`, and `?sslmode=require` are all accepted). |
| `AUTH_SECRET` | A long random string for signing login cookies, e.g. `python -c "import secrets; print(secrets.token_hex(32))"` |
| `SEED_PASSWORD` | Password for seeded demo accounts. Set your own on a public host because `demo123` is listed in this README. |
| `COOKIE_SECURE` | Defaults to `true` (for HTTPS and localhost). Set `false` only on plain-HTTP servers without TLS (such as `http://portneuf.cose.isu.edu:8080`). |
| `PORT` | Usually set by the host; defaults to `8000`. |

Each start runs `alembic upgrade head`, then `scripts/seed.py`. `seed.py` only loads the demo data when the show does not exist yet. Changing `SEED_PASSWORD` later does not change existing accounts; run `python scripts/seed.py --reset` against the database for that.

To test the image locally against your dev database:

```powershell
docker build -t stagehub .
docker run -p 8000:8000 -e DATABASE_URL=postgresql://stagehub:devpass@host.docker.internal:5432/stagehub -e AUTH_SECRET=local-only stagehub
```

Then open **`http://localhost:8000`**.

---

## Database Schema and ER Diagram

All 16 PostgreSQL tables live in [backend/app/db/models.py](backend/app/db/models.py) and are managed by Alembic migrations in [backend/migrations/versions/](backend/migrations/versions/). They fall into four groups:

1. **Accounts and Access:** `users`, `person_sensitive` (medical and emergency contact info), `production_members` (roles and permission overrides), `show_codes`
2. **Show and Casting:** `productions`, `characters`, `castings`, `scenes`, `scene_characters`
3. **Conflicts and Scheduling:** `conflicts`, `rehearsal_slots`, `rehearsals`, `rehearsal_scenes`, `rehearsal_calls`
4. **Attendance and Reports:** `attendance`, `reports`

> **History Protection:** Deleting a member is blocked (`ON DELETE RESTRICT`) if they have castings, conflicts, calls, attendance, or reports so past show records are not silently lost. Deleting a rehearsal removes its linked scenes, calls, attendance, and reports (`ON DELETE CASCADE`).

```mermaid
erDiagram
    users {
        uuid id PK
        string email UK
        string hashed_password
        string full_name
        string phone
        string pronouns
        bigint messaging_id UK
        string account_status
        boolean is_active
        boolean is_superuser
        boolean is_verified
        timestamptz created_at
        timestamptz updated_at
    }

    person_sensitive {
        uuid user_id PK,FK
        text allergies
        text medical_notes
        string emergency_contact_name
        string emergency_contact_phone
        timestamptz created_at
        timestamptz updated_at
    }

    productions {
        uuid id PK
        string name
        string season
        string status
        string timezone
        timestamptz created_at
        timestamptz updated_at
    }

    show_codes {
        uuid id PK
        uuid production_id FK
        string code UK
        string role_granted
        timestamptz created_at
        timestamptz updated_at
    }

    production_members {
        uuid id PK
        uuid user_id FK
        uuid production_id FK
        string role
        text_array permissions
        timestamptz created_at
        timestamptz updated_at
    }

    characters {
        uuid id PK
        uuid production_id FK
        string name
        timestamptz created_at
        timestamptz updated_at
    }

    castings {
        uuid id PK
        uuid member_id FK
        uuid character_id FK
        timestamptz created_at
        timestamptz updated_at
    }

    scenes {
        uuid id PK
        uuid production_id FK
        string scene_label
        string title
        int page_start
        int page_end
        int sort_order
        int est_minutes
        timestamptz created_at
        timestamptz updated_at
    }

    scene_characters {
        uuid scene_id PK,FK
        uuid character_id PK,FK
    }

    conflicts {
        uuid id PK
        uuid member_id FK
        date conflict_date
        time start_time
        time end_time
        boolean is_hard
        text note
        timestamptz created_at
        timestamptz updated_at
    }

    rehearsal_slots {
        uuid id PK
        uuid production_id FK
        date slot_date
        time start_time
        time end_time
        string room
        timestamptz created_at
        timestamptz updated_at
    }

    rehearsals {
        uuid id PK
        uuid production_id FK
        date event_date
        time start_time
        time end_time
        string room
        string origin
        timestamptz created_at
        timestamptz updated_at
    }

    rehearsal_scenes {
        uuid rehearsal_id PK,FK
        uuid scene_id PK,FK
    }

    rehearsal_calls {
        uuid id PK
        uuid rehearsal_id FK
        uuid member_id FK
        time call_time
        time release_time
        timestamptz created_at
        timestamptz updated_at
    }

    attendance {
        uuid id PK
        uuid rehearsal_id FK
        uuid member_id FK
        string status
        timestamptz check_in_time
        text note
        timestamptz created_at
        timestamptz updated_at
    }

    reports {
        uuid id PK
        uuid rehearsal_id FK
        uuid author_id FK
        text notes
        timestamptz published_at
        timestamptz created_at
        timestamptz updated_at
    }

    users ||--o| person_sensitive : "has sensitive profile"
    users ||--o{ production_members : "joins"
    productions ||--o{ show_codes : "issues"
    productions ||--o{ production_members : "has members"
    productions ||--o{ characters : "defines"
    productions ||--o{ scenes : "contains"
    productions ||--o{ rehearsal_slots : "offers slots"
    productions ||--o{ rehearsals : "schedules"

    production_members ||--o{ castings : "cast as"
    characters ||--o{ castings : "played by"
    scenes ||--o{ scene_characters : "requires"
    characters ||--o{ scene_characters : "appears in"

    production_members ||--o{ conflicts : "reports"
    rehearsals ||--o{ rehearsal_scenes : "rehearses"
    scenes ||--o{ rehearsal_scenes : "scheduled in"
    rehearsals ||--o{ rehearsal_calls : "calls"
    production_members ||--o{ rehearsal_calls : "called to"
    rehearsals ||--o{ attendance : "tracks"
    production_members ||--o{ attendance : "checked in"
    rehearsals ||--o{ reports : "summarized by"
    production_members ||--o{ reports : "authored by"
```

---

## Automated Tests

GitHub Actions runs three checks on pull requests and pushes to `main` (`.github/workflows/db-ci.yml`, `frontend-ci.yml`, and `e2e-ci.yml`).

### Backend, Database, and Solver
Checks schema rules, API routes and permissions, and the OR-Tools scheduler:
```powershell
cd backend
alembic check
python scripts/verify_db.py
python scripts/verify_api.py
python scripts/verify_solver.py
python scripts/verify_advanced_solver.py
```

### Frontend Lint and Build
Checks ESLint rules, TypeScript types, and the Vite build:
```powershell
cd frontend
npm run lint
npm run build
```

### Browser Tests (Playwright)
Opens the app in Chromium and clicks through Stage Manager, Performer, and Administrator tasks against a throwaway database. See **[e2e/README.md](e2e/README.md)** for instructions.

---

## Folder Layout

```text
StageHub/
├── backend/                # FastAPI API, SQLAlchemy models, Alembic migrations, OR-Tools solver, Messaging
│   ├── app/                # api.py, auth.py, db/models.py, db/services/, solver/scheduler.py
│   ├── migrations/         # Alembic migration history
│   ├── scripts/            # seed.py, verify_db.py, verify_api.py, verify_solver.py, verify_advanced_solver.py
│   ├── Messaging/          # Email, Google Chat, and Telegram bot scripts
│   └── README.md           # Backend setup and API route list
├── frontend/               # React 19 + TypeScript + Vite web app
├── e2e/                    # Playwright Chromium browser tests (see e2e/README.md)
├── solver/                 # Standalone OR-Tools scheduling prototype
├── deploy/                 # portneuf.cose.isu.edu scripts (portneuf_deploy.sh, start.sh, stop.sh)
├── DEPLOY.md               # portneuf.cose.isu.edu setup and next-cohort handover guide
├── Dockerfile              # Single-container Docker build
└── .github/workflows/      # CI jobs (db-ci, frontend-ci, e2e-ci)
```


---

## Telegram Bot & Automated Attendance Notifications

StageHub includes an asynchronous Telegram bot (`backend/Messaging/BotTesting/bot.py`) powered by `python-telegram-bot` and `httpx` that connects to the FastAPI backend via `StageHubAPI` (`backend/Messaging/BotTesting/api_client.py`).

### Configuration & Running

1. Fill in `TELEGRAM_TOKEN`, `STAGEHUB_API_URL`, `STAGEHUB_BOT_EMAIL`, and `STAGEHUB_BOT_PASSWORD` in `backend/.env` (alongside `GMAIL_SENDER` and `GMAIL_APP_PASSWORD` for `backend/Messaging/email_sender.py`). During local development with seeded `@stagehub.com` accounts, verification codes are also printed in the bot terminal.
2. With PostgreSQL and the FastAPI server (`uvicorn app.api:app --reload`) running, start the bot from the repository root:
   ```powershell
   python backend/Messaging/BotTesting/bot.py
   ```

### Bot Commands

| Command | Access | Description |
|---|---|---|
| `/start <email>` | Anyone | Generates a 6-character, 10-minute one-time verification code and emails it to `<email>` via Gmail SMTP |
| `/connect <code>` | Anyone | Verifies the one-time code and links the user's Telegram chat ID to `users.messaging_id` (`POST /api/messaging/link`) |
| `/rehearsal` | Anyone | Queries `GET /api/rehearsals` and replies with the next upcoming rehearsal time, scene, and cast |
| `/notify_late` | Stage Manager / Admin | Verifies caller permissions (`attendance.edit` via `GET /api/messaging/user/{messaging_id}`) and messages performers marked `late` |
| `/help` | Anyone | Displays available bot commands |

### Automated Late-Attendance Alerts

- While running, the bot executes an `asyncio` background check (`late_check_loop`) every 60 seconds.
- For any rehearsal currently in progress that is **5 or more minutes past `startTime`**, the bot fetches `GET /api/rehearsals/{rehearsal_id}/attendance` and sends a direct Telegram alert to any linked cast member whose status is `not_marked` or `late`.
- Notifications are tracked in memory per `(rehearsal_id, member_id)` so each performer is only alerted once per rehearsal.

### Messaging Backend Endpoints & Schema

- **Schema (`backend/app/db/models.py`):** `users.messaging_id` (`BigInteger`, unique) stores each linked user's Telegram chat ID.
- **`POST /api/messaging/link`** (`attendance.edit`): Links a StageHub user's email to their `messagingId`.
- **`GET /api/messaging/user/{messaging_id}`** (`attendance.view`): Resolves a Telegram chat ID to its `StageHubUser` profile, role, and permissions.
- **`GET /api/rehearsals/{rehearsal_id}/attendance`** (`attendance.view`): Includes each cast member's `messagingId` alongside their attendance status.