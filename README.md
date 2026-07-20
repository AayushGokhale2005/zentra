# Zentra

Interview prep with a React frontend and FastAPI backend. Data lives in **Supabase Postgres**. LLM default is **OpenAI** (BYOK), with optional other OpenAI-compatible providers.

## Structure

```
frontend/   Landing, auth, dashboard, settings, live coding, mock interviews
backend/    FastAPI API + SQLAlchemy (Supabase Postgres) + agent service
```

## Supabase setup

1. Create a project at [supabase.com](https://supabase.com)
2. Open **Project Settings → Database**
3. Copy the connection string (URI)
4. Put it in `backend/.env` as `DATABASE_URL`

```bash
# backend/.env
DATABASE_URL=postgresql://postgres.[REF]:[PASSWORD]@aws-0-[REGION].pooler.supabase.com:6543/postgres
CORS_ORIGINS=http://localhost:5173,https://your-frontend.vercel.app
ENVIRONMENT=production
JWT_SECRET=generate-a-long-random-secret
```

On first API boot, SQLAlchemy creates tables automatically (`Base.metadata.create_all`).

Local SQLite still works if you set `DATABASE_URL=sqlite:///./zentra.db`.

## Run backend

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env   # then paste your Supabase DATABASE_URL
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

## BYOK LLM (OpenAI default)

In **Settings**:

- **Provider** defaults to **OpenAI** (`https://api.openai.com/v1`, model `gpt-4o-mini`)
- Paste your OpenAI API key from https://platform.openai.com/api-keys
- Or switch provider to Ollama Cloud, OpenRouter, or a custom OpenAI-compatible `/v1` URL

## Agent features

| Feature | Endpoint | Needs |
|--------|----------|--------|
| Plan from job description | `POST /plan/create` | LLM key (falls back without it) |
| Lesson creation | `POST /agent/lesson` | LLM key |
| Live coding | `POST /agent/coding/*` | LLM key |
| Mock interview script | `POST /agent/interview/start` | LLM key |
| Interview voice | `POST /agent/interview/speak` | ElevenLabs key |

## Hosting notes

- Point `DATABASE_URL` at Supabase (pooler port `6543` is usually best for hosted APIs)
- Set `CORS_ORIGINS` to your deployed frontend origin(s)
- Set a strong `JWT_SECRET` in production
- Resume PDF compile still needs `pdflatex` on the machine that runs the API (or skip that feature in cloud without TeX)
