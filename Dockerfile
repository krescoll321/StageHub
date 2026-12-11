# One image for the whole app: build the React pages, then run FastAPI, which serves them and /api.
FROM node:24-slim AS frontend
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./
COPY --from=frontend /app/frontend/dist /app/frontend/dist

# Hosts set PORT and put HTTPS in front of the app; --forwarded-allow-ips trusts their proxy headers.
# Every start applies migrations, then loads the demo data (seed.py skips a database that already has it).
CMD ["sh", "-c", "alembic upgrade head && python scripts/seed.py && exec uvicorn app.api:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]
