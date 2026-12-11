# backend

Postgres schema, database helpers and the HTTP API for Stage Hub.

## Run it

```
cp .env.example .env
docker compose up -d db
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
python scripts/verify_db.py
python scripts/seed.py
python scripts/verify_api.py
python scripts/verify_solver.py
uvicorn app.api:app --reload
```

In Git Bash, activate with `source .venv/Scripts/activate` instead. `docker compose down -v` wipes the database.

`seed.py` loads the demo show the frontend used to hard-code (pass `--reset` to wipe and re-seed the demo production). Every account has the password `demo123`: `admin@`, `manager@`, `performer@` (Test Performer 1) and `performer2@` to `performer4@stagehub.com`. Interactive docs are at http://localhost:8000/docs. The frontend's dev server proxies `/api` to port 8000, so run both.

## API

Login is `POST /api/auth/login` (form fields `username` and `password`), which sets a cookie. Every other route needs it. JSON field names match the frontend types in `frontend/src/types`.

| Route | Needs |
|---|---|
| `GET /api/health` | public |
| `POST /api/auth/register` | public |
| `GET /api/me`, `/api/scenes`, `/api/conflicts` | any member |
| `POST /api/scenes`, `PUT` and `DELETE /api/scenes/{uuid}` | `schedule.edit` |
| `GET /api/conflicts/detail`, `POST /api/conflicts`, `PUT` and `DELETE /api/conflicts/{id}` | `schedule.view` (all members if `schedule.edit`) |
| `GET /api/slots` | `schedule.view` |
| `POST /api/slots`, `PUT` and `DELETE /api/slots/{id}` | `schedule.edit` |
| `GET /api/roster` | `roster.view` |
| `GET /api/roster/members` | `roster.edit` or `schedule.edit` |
| `PUT /api/roster` (replaces the whole list) | `roster.edit` |
| `GET /api/rehearsals` | `schedule.view` |
| `POST /api/rehearsals`, `PUT` and `DELETE /api/rehearsals/{id}` | `schedule.edit` |
| `POST /api/schedule/generate`, `DELETE /api/schedule/solver` | `schedule.edit` |
| `GET /api/rehearsals/{id}/reminders/preview` | `schedule.edit` |
| `GET /api/rehearsals/{id}/attendance` | `attendance.view` |
| `PUT /api/rehearsals/{id}/attendance/{member_id}` | `attendance.edit` |
| `GET /api/reports` | `reports.view` |
| `POST /api/rehearsals/{id}/reports` | `reports.create` |
| `GET /api/users`, `PATCH /api/users/{id}` | `users.manage` |
| `GET /api/users/pending`, `POST /api/users/{id}/approve`, `POST /api/users/{id}/reject`, `POST /api/users`, `DELETE /api/users/{id}` | `users.manage` (administrator) |

The UI's roles map onto the database like this: Administrator is `users.is_superuser`, Stage Manager is `stage_manager`, Designer is `production_team` or `crew`, Performer is `cast`. A user gets their role's default permissions unless `production_members.permissions` holds an override. The defaults live in `app/api.py` and `frontend/src/types/permissions.ts`; change both together.

Roster performers are matched by name against active accounts, so someone must have an account before they can be cast (created through self-registration and administrator approval, or `POST /api/users`).

## Changing the schema

Edit `app/db/models.py`, then:

```
alembic revision --autogenerate -m "what changed"
```

Read the generated file before committing it. Never edit a migration that is already merged; add a new one. Autogenerate does not notice a change to the condition of a CHECK constraint, so write those by hand.

A production that has attendance, castings or conflicts cannot be deleted, because the foreign keys to `production_members` are RESTRICT. Archive it (`status = 'archived'`) or delete its history first.

## Layout

```
app/api.py             FastAPI app and routes
app/auth.py            login (FastAPI-Users, cookie + JWT)
app/db/models.py       tables
app/db/session.py      sync and async sessions
app/db/services/       membership lookup, solver read and write
app/solver/            OR-Tools scheduler
migrations/            alembic
scripts/verify_db.py   checks that the schema enforces its rules
scripts/seed.py        demo production and accounts
scripts/verify_api.py  checks the routes, roles and permissions
scripts/verify_solver.py  checks the read, solve and write round trip
```
