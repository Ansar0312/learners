"""SQLAlchemy 2.x engine, session factory and declarative base."""
import os
from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.pool import NullPool
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings

if os.environ.get("VERCEL"):
    # Serverless: every function instance is short-lived, so don't keep a connection pool.
    # The hosted database's own pooler (PgBouncer) handles pooling; prepared statements are off for it.
    engine = create_engine(
        settings.database_url, poolclass=NullPool, connect_args={"prepare_threshold": None}
    )
else:
    engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db() -> Iterator[Session]:
    """FastAPI dependency: one database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
