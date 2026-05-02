"""Alembic environment: uses calm_companion models and DATABASE_URL from .env."""

from __future__ import annotations

import sys
from logging.config import fileConfig
from pathlib import Path

from alembic import context
from sqlalchemy import create_engine, pool

# Project root on sys.path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from calm_companion.core.config import DATABASE_URL  # noqa: E402
from calm_companion.db.database import Base  # noqa: E402
from calm_companion.models import JournalEntry, User  # noqa: E402, F401
from calm_companion.spiritual.db_models import SpiritualVerse  # noqa: E402, F401

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

config.set_main_option("sqlalchemy.url", DATABASE_URL.replace("%", "%%"))

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=DATABASE_URL,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connect_kw: dict = {}
    if DATABASE_URL.startswith("sqlite"):
        connect_kw["connect_args"] = {"check_same_thread": False}
    connectable = create_engine(DATABASE_URL, poolclass=pool.NullPool, **connect_kw)
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
