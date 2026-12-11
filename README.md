# StageHub

Theatre production and rehearsal management platform built for the **Stevens Performing Arts Center (ISU Theatre)**. StageHub replaces scattered spreadsheets and manual call sheets with a unified PostgreSQL-backed web application featuring constraint-based automatic rehearsal scheduling via **Google OR-Tools (CP-SAT)**.

---

## Key Features

- **Constraint-Based Automatic Scheduling (Google OR-Tools CP-SAT):** Automatically assigns scenes to available room/time slots while enforcing hard cast conflicts, scene duration limits (`est_minutes`), room collision prevention, and actor double-booking rules, while optimizing soft performer preferences and supporting best-effort partial schedules.
- **Manual Schedule Management:** Create, edit, and delete rehearsals with real-time cast conflict detection, database-driven suggested slots, room assignments, automatic `rehearsal_calls` syncing, and safe solver-schedule reset (`DELETE /api/schedule/solver`) that protects rehearsals with recorded attendance or reports.
- **Performer Availability & Conflicts:** Performers submit and manage their own hard unavailability and soft scheduling preferences; Stage Managers and Administrators can review and manage conflicts across the entire company.
- **Scenes, Rehearsal Slots & Cast Roster:** Manage scenes (acts, labels, page ranges, estimated durations), available rehearsal windows and rooms, and member-to-character castings with scene assignments.
- **Attendance, Rehearsal Reports & Notifications:** Track per-rehearsal attendance with UTC `check_in_time` timestamps, auto-fill structured rehearsal reports from recorded attendance, preview SMS call reminders, send Gmail SMTP notifications, and query upcoming rehearsals via the Telegram bot (`backend/Messaging/BotTesting/bot.py`).
- **Role-Based Access Control & Registration Review:** Cookie/JWT authentication (`Administrator`, `Stage Manager`, `Designer`, `Performer`) with per-member permission overrides (`production_members.permissions`), self-registration (`@isu.edu` / Gmail) with Administrator approval (`users.account_status`), and soft user removal.

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Frontend** | React 19, TypeScript, Vite |
| **Backend API** | Python 3.12, FastAPI, FastAPI-Users (cookie + JWT), SQLAlchemy 2 (sync + async), Alembic |
| **Database** | PostgreSQL 16 (`psycopg` + `asyncpg`) |
| **Scheduling Solver** | Google OR-Tools CP-SAT (`ortools`) |
| **Testing & CI** | Python DB/API/Solver verification scripts, ESLint + `tsc`, Playwright Chromium E2E, GitHub Actions |

---

## Quick Start (Local Development)

### Prerequisites
- **Docker Desktop** (for PostgreSQL 16)
- **Python 3.12+**
- **Node.js 22+** (or 24)

### 1. Start PostgreSQL and the Backend API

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

- FastAPI runs at `http://localhost:8000` (interactive Swagger docs at `http://localhost:8000/docs`).
- On macOS/Linux or Git Bash, activate the virtual environment with `source .venv/bin/activate` (or `.venv/Scripts/activate`).

### 2. Start the Frontend Web App

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

- Open `http://localhost:5173`. Vite proxies `/api` requests to `http://localhost:8000` on the same origin so authentication cookies work without CORS configuration.

---

## Demo Accounts

`backend/scripts/seed.py` seeds a sample production (**Dear Evan Hansen — Fall 2026**) with 6 accounts (all using password **`demo123`**), 3 scenes, 4 cast assignments, 6 rehearsal slots (`Main Stage`), hard & soft conflicts, and show codes (`DEHCAST`, `DEHCREW`):

| Email | Role | Password | Key Capabilities |
|---|---|---|---|
| `admin@stagehub.com` | Administrator | `demo123` | Full access: User Management, Registration Approval, Roster Editing, Scheduling, Attendance, Reports |
| `manager@stagehub.com` | Stage Manager | `demo123` | Schedule Management, OR-Tools Solver, Scenes & Slots, All Conflicts, Attendance, Reports, Reminders |
| `performer@stagehub.com` | Performer (Evan Hansen) | `demo123` | View Schedule & Roster, submit & manage own Conflicts |
| `performer2@stagehub.com` | Performer (Heidi Hansen) | `demo123` | View Schedule & Roster, submit & manage own Conflicts |
| `performer3@stagehub.com` | Performer (Connor Murphy) | `demo123` | View Schedule & Roster, submit & manage own Conflicts |
| `performer4@stagehub.com` | Performer (Zoe Murphy) | `demo123` | View Schedule & Roster, submit & manage own Conflicts |

To wipe and re-seed the demo production at any time:

```powershell
cd backend
python scripts/seed.py --reset
```

---

## Database Schema & ER Diagram

All 16 PostgreSQL tables are defined in [backend/app/db/models.py](backend/app/db/models.py) and managed via Alembic migrations in [backend/migrations/versions/](backend/migrations/versions/).

> **History Protection Design:** Foreign keys pointing to `production_members` (`castings`, `conflicts`, `rehearsal_calls`, `attendance`, `reports`) use `ON DELETE RESTRICT` so removing a member cannot silently wipe historical records. Deleting a `rehearsal` uses `ON DELETE CASCADE` to clean up its `rehearsal_scenes`, `rehearsal_calls`, `attendance`, and `reports`.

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

## Automated Tests & Verification

GitHub Actions runs three automated workflows on pull requests and pushes to `main` (`.github/workflows/db-ci.yml`, `frontend-ci.yml`, `e2e-ci.yml`).

### Backend & Solver Checks
```powershell
cd backend
alembic check
python scripts/verify_db.py
python scripts/verify_api.py
python scripts/verify_solver.py
python scripts/verify_advanced_solver.py
```

### Frontend Lint & Build
```powershell
cd frontend
npm run lint
npm run build
```

### End-to-End Browser Tests (Playwright)
See [e2e/README.md](e2e/README.md) for running `e2e/test_app.py` against a throwaway PostgreSQL database.

---

## Deploying

The root `Dockerfile` builds one image: it builds the frontend, and FastAPI serves those pages and `/api` from the same address, so no CORS setup is needed. Any host that can run a Dockerfile and provide PostgreSQL works.

Set these environment variables on the host:

| Variable | Value |
|---|---|
| `DATABASE_URL` | The host's PostgreSQL address. `postgres://`, `postgresql://` and `?sslmode=require` are all accepted. |
| `AUTH_SECRET` | A long random string, e.g. `python -c "import secrets; print(secrets.token_hex(32))"` |
| `SEED_PASSWORD` | Password for the demo accounts. Set your own, because `demo123` is published in this README. |
| `COOKIE_SECURE` | Defaults to `true`. Set `false` only for plain-HTTP intranet hosts without TLS (such as `http://portneuf.cose.isu.edu:8080`). |
| `PORT` | Usually set by the host; defaults to `8000`. |

Each start runs `alembic upgrade head`, then `seed.py`, which only loads the demo data into an empty database. Changing `SEED_PASSWORD` later does not change existing accounts; run `python scripts/seed.py --reset` against the hosted database for that. Serve the site over HTTPS (hosts do this by default), because the login cookie is marked Secure unless `COOKIE_SECURE=false` is explicitly set.

To try the image locally against the dev database:

```powershell
docker build -t stagehub .
docker run -p 8000:8000 -e DATABASE_URL=postgresql://stagehub:devpass@host.docker.internal:5432/stagehub -e AUTH_SECRET=local-only stagehub
```

Then open `http://localhost:8000`.

### Deploying on ISU `portneuf.cose.isu.edu` (No Docker / No Sudo)

For hosting on ISU's shared Linux server `portneuf.cose.isu.edu` (including next-semester cohort handover), use the rootless installer script — it sets up a private user-space PostgreSQL 16 cluster, Python 3.12 (`uv`), Node.js, builds `frontend/dist`, migrates/seeds the database, starts Uvicorn, and configures `@reboot` autostart:

```bash
bash deploy/portneuf_deploy.sh
```

See [DEPLOY.md](DEPLOY.md) for full SSH deployment, off-campus tunneling, logs, database reset, and cohort handover instructions.

---

## Repository Layout

```text
StageHub/
├── backend/                # FastAPI API, SQLAlchemy models, Alembic migrations, OR-Tools solver, Messaging
│   ├── app/                # api.py, auth.py, db/models.py, db/services/, solver/scheduler.py
│   ├── migrations/         # Alembic migration history
│   ├── scripts/            # seed.py, verify_db.py, verify_api.py, verify_solver.py, verify_advanced_solver.py
│   ├── Messaging/          # Email, Google Chat, and Telegram bot scripts
│   └── README.md           # Detailed backend setup & API reference
├── frontend/               # React 19 + TypeScript + Vite web client
├── e2e/                    # Playwright Chromium end-to-end test suite (see e2e/README.md)
├── solver/                 # Standalone OR-Tools scheduling prototype
├── deploy/                 # Rootless portneuf.cose.isu.edu deployment scripts (portneuf_deploy.sh, start.sh, stop.sh)
├── DEPLOY.md               # Step-by-step portneuf.cose.isu.edu hosting & next-cohort handover guide
├── Dockerfile              # One-container build for hosting (see Deploying)
└── .github/workflows/      # CI jobs (db-ci, frontend-ci, e2e-ci)
```
