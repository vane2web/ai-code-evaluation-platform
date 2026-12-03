"""Database session handling.

SQLite is the dev fallback (a local file). Set DATABASE_URL to a
PostgreSQL DSN for production / Docker (see docker-compose.yml).
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from .config import settings
from .models import Base

connect_args = {}
if settings.database_url.startswith("sqlite"):
    # SQLite needs this flag for use with FastAPI's threaded server.
    connect_args = {"check_same_thread": False}

engine = create_engine(settings.database_url, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create all tables (used at startup and by the seed script)."""
    Base.metadata.create_all(bind=engine)
