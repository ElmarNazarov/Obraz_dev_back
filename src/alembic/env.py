import asyncio
import sys

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from src.api.v1 import *  # noqa: F403
from src.config import settings
from src.database import Base
from src.logger import log

log.configure_logging()

config = context.config
target_metadata = Base.metadata

config.set_main_option("sqlalchemy.url", settings.db.url.render_as_string(hide_password=False))

EXCLUDED_UNIQUE_CONSTRAINTS = {"uq_client_card", "another_constraint"}


def include_object(object_, name, type_, reflected, compare_to) -> bool:
    return type_ == "unique_constraint" and name in EXCLUDED_UNIQUE_CONSTRAINTS


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        include_object=include_object,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        include_object=include_object,
        # compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


try:
    log.system.info("Starting migrations")
    if context.is_offline_mode():
        run_migrations_offline()
    else:
        run_migrations_online()
except Exception:
    log.system.exception("Error during migrations")
    sys.exit(1)
else:
    log.system.info("Finished migrations")
