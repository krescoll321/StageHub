# backend

Postgres schema and database helpers for Stage Hub.

## Run it

```
cp .env.example .env
docker compose up -d db
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
python scripts/verify_db.py
```

In Git Bash, activate with `source .venv/Scripts/activate` instead. `docker compose down -v` wipes the database.

## Changing the schema

Edit `app/db/models.py`, then:

```
alembic revision --autogenerate -m "what changed"
```

Read the generated file before committing it. Never edit a migration that is already merged; add a new one. Autogenerate does not notice a change to the condition of a CHECK constraint, so write those by hand.

A production that has attendance, castings or conflicts cannot be deleted, because the foreign keys to `production_members` are RESTRICT. Archive it (`status = 'archived'`) or delete its history first.

## Layout

```
app/db/models.py       tables
app/db/session.py      sync and async sessions
app/db/services/       membership lookup, solver read and write
migrations/            alembic
scripts/verify_db.py   checks that the schema enforces its rules
```
