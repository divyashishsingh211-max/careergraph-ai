"""
Alembic environment for CareerGraph AI.

The database URL comes from the application settings (``DATABASE_URL``, or a
matching ``DATABASE_URL_UNPOOLED``) so migrations never diverge from the
running app. All model modules are imported so ``Base.metadata`` is fully
populated for autogenerate/diffing.
"""

import os
import sys
from logging.config import fileConfig
from urllib.parse import urlsplit

from alembic import context
from sqlalchemy import create_engine, pool

# Make the `app` package importable when alembic runs from backend/.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.config import get_settings  # noqa: E402
from app.database.session import Base  # noqa: E402
import app.models  # noqa: E402,F401  (registers every model on Base.metadata)

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata
settings = get_settings()


def _paired_direct_url(application_url: str, direct_url: str) -> str:
    """Use the direct URL only when it clearly belongs to the same database.

    Neon's pooled host inserts ``-pooler`` before the endpoint suffix. Checking
    that relationship prevents a developer's local ``.env.local`` from
    redirecting an explicitly overridden test database to Neon.
    """
    if not direct_url:
        return application_url
    app = urlsplit(application_url)
    direct = urlsplit(direct_url)
    if app.scheme.startswith("sqlite") or direct.scheme.startswith("sqlite"):
        return application_url
    app_host = (app.hostname or "").replace("-pooler", "")
    if app_host == (direct.hostname or "") and app.path == direct.path:
        return direct_url
    return application_url


def get_url() -> str:
    # The pooled endpoint is for application traffic. Schema changes should use
    # the direct endpoint when the platform provides one (as Neon does).
    return _paired_direct_url(settings.DATABASE_URL, settings.DATABASE_URL_UNPOOLED)


def _connect_args(url: str) -> dict:
    return {"check_same_thread": False} if url.startswith("sqlite") else {}


def run_migrations_offline() -> None:
    """Run migrations without a live DB connection (emits SQL)."""
    context.configure(
        url=get_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        render_as_batch=get_url().startswith("sqlite"),
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations against a live DB connection."""
    url = get_url()
    connectable = create_engine(url, poolclass=pool.NullPool, connect_args=_connect_args(url))
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            render_as_batch=url.startswith("sqlite"),
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
