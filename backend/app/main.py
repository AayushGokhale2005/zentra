from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import Base, engine
from app.routers import auth, dashboard, jobs, learning, plans


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Alembic owns schema migrations in production. This keeps the local vertical slice zero-config.
    Base.metadata.create_all(bind=engine)
    yield


settings = get_settings()
app = FastAPI(title="Zentra API", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(auth.router)
app.include_router(jobs.router)
app.include_router(plans.router)
app.include_router(learning.router)
app.include_router(dashboard.router)


@app.get("/health", tags=["system"])
def health_check() -> dict[str, str]:
    return {"status": "ok", "environment": settings.environment}
