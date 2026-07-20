from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings


class Base(DeclarativeBase):
    pass


def normalize_database_url(url: str) -> str:
    """Accept sqlite, postgres, or Supabase URLs and normalize for SQLAlchemy."""
    value = (url or "").strip()
    if not value:
        return "sqlite:///./zentra.db"
    if value.startswith("postgres://"):
        value = "postgresql://" + value[len("postgres://") :]
    # Prefer psycopg v3 driver for Supabase / Postgres.
    if value.startswith("postgresql://") and "+psycopg" not in value and "+psycopg2" not in value:
        value = "postgresql+psycopg://" + value[len("postgresql://") :]
    return value


def build_engine(database_url: str | None = None):
    url = normalize_database_url(database_url or get_settings().database_url)
    if url.startswith("sqlite"):
        return create_engine(url, connect_args={"check_same_thread": False})
    # Supabase pooler / Postgres
    return create_engine(
        url,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
    )


engine = build_engine()
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def ensure_sqlite_columns() -> None:
    """Best-effort additive migrations for local SQLite during development."""
    url = str(engine.url)
    if not url.startswith("sqlite"):
        return
    statements = [
        "ALTER TABLE users ADD COLUMN active_job_profile_id VARCHAR(36)",
        "ALTER TABLE coding_sessions ADD COLUMN learning_node_id VARCHAR(36)",
        "ALTER TABLE coding_sessions ADD COLUMN job_profile_id VARCHAR(36)",
        "ALTER TABLE mock_interview_sessions ADD COLUMN transcript JSON",
        "ALTER TABLE mock_interview_sessions ADD COLUMN current_question_index INTEGER DEFAULT 0",
        "ALTER TABLE mock_interview_sessions ADD COLUMN status VARCHAR(32) DEFAULT 'active'",
        "ALTER TABLE mock_interview_sessions ADD COLUMN job_profile_id VARCHAR(36)",
        "ALTER TABLE learning_nodes ADD COLUMN resources JSON",
        "ALTER TABLE resume_profiles ADD COLUMN filename VARCHAR(255)",
        "ALTER TABLE resume_profiles ADD COLUMN tokens JSON",
        "ALTER TABLE resume_profiles ADD COLUMN draft_text TEXT",
        "ALTER TABLE resume_profiles ADD COLUMN latex_source TEXT",
        "ALTER TABLE resume_profiles ADD COLUMN chat_messages JSON",
        "ALTER TABLE resume_profiles ADD COLUMN pending_edits JSON",
    ]
    with engine.begin() as connection:
        for statement in statements:
            try:
                connection.execute(text(statement))
            except Exception:
                # Column already exists or table not created yet.
                pass
