# Zentra API

FastAPI service for job intake, adaptive plan creation, study tracking, and dashboard data.
Uses a local SQLite database (`zentra.db`) for development.

## Run locally

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --reload
```

API docs: `http://localhost:8000/docs`

## Auth and persistence

Local auth uses email/password with JWT bearer tokens. Accounts and all app data
persist in SQLite (`DATABASE_URL`, default `sqlite:///./zentra.db`).

```
POST /auth/signup
POST /auth/signin
GET  /auth/me
```

## API flow

1. Sign up or sign in to receive an access token.
2. `POST /jobs/analyze` stores the intake and returns extracted skills.
3. `POST /plan/create` creates an adaptive plan from that profile.
4. `POST /lesson/start` and `POST /lesson/complete` record activity and XP.
5. `GET /dashboard` returns the aggregate consumed by the client dashboard.

Run tests with `.venv/bin/pytest -q`.
