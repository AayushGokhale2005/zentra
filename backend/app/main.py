from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import Base, engine, ensure_sqlite_columns
from app.routers import agent, auth, dashboard, jobs, leaderboard, learning, notes, plans, resume, settings


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    ensure_sqlite_columns()
    yield


app_settings = get_settings()
app = FastAPI(title="Zentra API", version="0.2.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=app_settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(auth.router)
app.include_router(settings.router)
app.include_router(jobs.router)
app.include_router(plans.router)
app.include_router(learning.router)
app.include_router(dashboard.router)
app.include_router(leaderboard.router)
app.include_router(agent.router)
app.include_router(notes.router)
app.include_router(resume.router)


@app.get("/health", tags=["system"])
def health_check() -> dict[str, str]:
    dialect = engine.dialect.name
    return {"status": "ok", "environment": app_settings.environment, "database": dialect}
