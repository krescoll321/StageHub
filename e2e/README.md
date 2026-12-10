# Browser tests

`test_app.py` opens the website in a hidden browser and clicks through it the way a person would: signing in as Stage Manager, Performer, and Administrator; creating and deleting manual rehearsals; recording attendance, previewing reminders, and saving reports; running and clearing the OR-Tools schedule generator; managing scenes, rehearsal slots, and performer conflicts; and updating user roles and permission overrides.

GitHub runs it automatically on every pull request (the check is called `e2e`), using a brand new database each time.

## Read this first: the test changes data

It creates and deletes a rehearsal and changes one user's permissions. It puts everything back, but if a run is stopped half way, some data can be left changed. So only ever run it against a throwaway database, never your everyday one.

To make that hard to do by accident, the test refuses to start unless `E2E_ALLOW_WRITES=1` is set.

## Run it on your computer

You need the database container from `backend/README.md` running. Use a separate, empty database for this.

1. Make the throwaway database (run from the `backend` folder):

   ```
   docker compose exec db psql -U stagehub -d postgres -c "create database stagehub_e2e"
   ```

2. In a terminal, copy the `DATABASE_URL` from `backend/.env` but change the database name at the end to `stagehub_e2e`. Then set up and start the API:

   ```
   $env:DATABASE_URL = "postgresql+psycopg://stagehub:devpass@localhost:5432/stagehub_e2e"
   $env:AUTH_SECRET = "any text that is at least 32 characters long"
   cd backend
   alembic upgrade head
   python scripts/seed.py
   uvicorn app.api:app --port 8000
   ```

3. In a second terminal, start the website:

   ```
   cd frontend
   npm run dev
   ```

4. In a third terminal, install the test tools once and run the test:

   ```
   pip install -r e2e/requirements.txt
   python -m playwright install chromium
   $env:E2E_ALLOW_WRITES = "1"
   python e2e/test_app.py
   ```

   At the end you should see `All checks passed`.

5. When you are done, stop the servers and delete the throwaway database:

   ```
   docker compose exec db psql -U stagehub -d postgres -c "drop database stagehub_e2e"
   ```

## Settings

| Variable | What it does | Default |
|---|---|---|
| `E2E_ALLOW_WRITES` | Must be `1`, otherwise the test refuses to run. | not set |
| `E2E_BASE_URL` | Where the website is. | `http://localhost:5173` |
| `E2E_SETTLE_MS` | Extra wait after each page settles. Raise it on a slow machine. | `400` |
