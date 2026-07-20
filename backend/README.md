# Zentra API

FastAPI service with SQLAlchemy on **Supabase Postgres** (SQLite still works locally), JWT auth, BYOK LLM agents (OpenAI default), and ElevenLabs mock-interview voice.

## Run

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env   # set DATABASE_URL to your Supabase URI
.venv/bin/uvicorn app.main:app --reload
```

## Database

Set `DATABASE_URL` to your Supabase connection string. SQLAlchemy talks to Postgres; the FastAPI app is unchanged. Tables are created on startup.

## Agent service

`app/services/agent.py` orchestrates:

1. **Planning** from a job description (`build_plan_nodes`)
2. **Lesson creation** (`generate_lesson`)
3. **Live coding** problem + review (`generate_coding_problem`, `review_coding_submission`)
4. **Mock interviews** (`generate_mock_interview` + ElevenLabs TTS)

LLM calls go through `app/services/llm.py`. Default provider is OpenAI (`https://api.openai.com/v1`). Users can switch to Ollama Cloud, OpenRouter, or any custom OpenAI-compatible `/v1` endpoint in Settings.

## Settings

```
GET/PUT /settings
```

Stores encrypted LLM + ElevenLabs keys per user in the database.

Run tests with `.venv/bin/pytest -q`.
