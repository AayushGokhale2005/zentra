# Zentra

Interview prep product with a React frontend and FastAPI backend. Local development uses SQLite.

## Structure

```
frontend/   Vite + React app (landing, auth, dashboard)
backend/    FastAPI API + SQLite (`zentra.db`)
```

## Run backend

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --reload
```

API: http://localhost:8000 · Docs: http://localhost:8000/docs

## Run frontend

```bash
cd frontend
npm install
npm run dev
```

App: http://localhost:5173

## Local database

SQLite file is created automatically at `backend/zentra.db` on first API start. Auth (signup/signin), job profiles, plans, and study sessions all persist there.
