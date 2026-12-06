"""
Database session factory.

SQLAlchemy is used for all DB access.
The DATABASE_URL in config determines the actual database:
  - SQLite  → local development (no Docker needed)
  - PostgreSQL → staging / production

Switching databases is a single env-variable change.
No code changes required.
"""

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from app.config import get_settings

settings = get_settings()

# SQLite requires the connect_args flag; PostgreSQL does not.
# We handle this transparently here so the rest of the codebase
# doesn't need to know which DB is active.
connect_args = {}
engine_kwargs: dict = {"echo": settings.DEBUG}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}
else:
    # Managed serverless PostgreSQL (such as Neon) closes idle connections on
    # compute scale-to-zero; pre-ping and recycle prevent stale-socket 500s.
    engine_kwargs["pool_pre_ping"] = True
    engine_kwargs["pool_recycle"] = 300

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    **engine_kwargs,
)

if settings.DATABASE_URL.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record):
        """SQLite disables FK enforcement by default; enable it per connection."""
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """
    All SQLAlchemy models inherit from this class.
    Keeps all models under one metadata registry,
    which is required for alembic migrations.
    """
    pass


def get_db():
    """
    FastAPI dependency that yields a database session per request.
    The session is always closed after the request, even on error.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_tables():
    """
    Creates all tables defined in the models.

    Only used for local development and tests. Staging/production must apply
    Alembic migrations so schema changes are versioned and reviewable.
    """
    # Import all models so Base.metadata knows about them
    from app.models import (  # noqa: F401
        user,
        profile,
        resume,
        roadmap,
        assessment,
        mentorship,
        github_verification,
    )
    Base.metadata.create_all(bind=engine)
