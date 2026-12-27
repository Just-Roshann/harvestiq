"""SQLAlchemy database engine with serverless PostgreSQL pooling & SQLite fallback."""
from __future__ import annotations

from sqlalchemy import create_engine, event
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from sqlalchemy.pool import NullPool
from typing import Generator

from app.config import IS_VERCEL, get_settings

settings = get_settings()
db_url = settings.normalized_database_url
is_sqlite = db_url.startswith("sqlite")

engine_kwargs = {"pool_pre_ping": True, "future": True}
if is_sqlite:
    engine_kwargs["connect_args"] = {"check_same_thread": False}
elif IS_VERCEL:
    # Serverless: NullPool avoids exhausting PgBouncer/Neon connection slots across lambdas
    engine_kwargs["poolclass"] = NullPool
    engine_kwargs["connect_args"] = {"connect_timeout": 10}
else:
    engine_kwargs["pool_size"] = 5
    engine_kwargs["max_overflow"] = 10
    engine_kwargs["pool_timeout"] = 20
    engine_kwargs["pool_recycle"] = 1800

engine = create_engine(db_url, **engine_kwargs)

if is_sqlite:
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.close()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)
Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    from sqlalchemy import inspect, text
    from app import models  # noqa: F401
    Base.metadata.create_all(bind=engine)
    # Safe additive column migration for pre-existing databases (PostgreSQL & SQLite)
    inspector = inspect(engine)
    if "selling_analyses" in inspector.get_table_names():
        existing_cols = {c["name"] for c in inspector.get_columns("selling_analyses")}
        additions = [
            ("owner_session_id", "VARCHAR(80)"),
            ("confirmed_at", "TIMESTAMP"),
            ("confirmed_by", "VARCHAR(120)"),
            ("confirmation_note", "TEXT"),
        ]
        with engine.begin() as conn:
            for col_name, col_type in additions:
                if col_name not in existing_cols:
                    conn.execute(text(f"ALTER TABLE selling_analyses ADD COLUMN {col_name} {col_type}"))


def describe_database() -> dict:
    s = get_settings()
    if s.is_postgres:
        return {
            "engine": "postgresql",
            "persistent": True,
            "pooling": "NullPool (serverless)" if IS_VERCEL else "QueuePool",
        }
    return {
        "engine": "sqlite",
        "persistent": not IS_VERCEL,
        "location": "/tmp/harvestiq.db (ephemeral serverless)" if IS_VERCEL else "local file harvestiq.db",
    }
