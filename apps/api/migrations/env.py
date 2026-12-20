from __future__ import annotations

from logging.config import fileConfig
import os

from alembic import context
from sqlalchemy import engine_from_config, pool

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

url = os.getenv("MIGRATION_DATABASE_URL") or os.getenv("DATABASE_URL")
if not url:
    raise RuntimeError("Defina MIGRATION_DATABASE_URL para executar migrations")
config.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
# Historical migrations must not import the current ORM registry. Load model
# metadata only for an explicit Alembic autogenerate operation.
if getattr(getattr(config, "cmd_opts", None), "autogenerate", False):
    from vulpes_work.core.db import Base
    from vulpes_work.core import model_registry  # noqa: F401 - register current feature models

    target_metadata = Base.metadata
else:
    target_metadata = None


def run_migrations_offline() -> None:
    context.configure(url=config.get_main_option("sqlalchemy.url"), target_metadata=target_metadata,
                      literal_binds=True, dialect_opts={"paramstyle": "named"}, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(config.get_section(config.config_ini_section, {}), prefix="sqlalchemy.",
                                     poolclass=pool.NullPool, future=True)
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
