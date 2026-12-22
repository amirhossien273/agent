from functools import lru_cache
from sqlite3 import LEGACY_TRANSACTION_CONTROL
from typing import Any

from sqlalchemy import event
from sqlalchemy.dialects import postgresql, sqlite
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import settings


def database_engine(url: str, **options: Any) -> AsyncEngine:
    if not url.startswith("sqlite+aiosqlite://"):
        return create_async_engine(url, hide_parameters=True, **options)

    engine = create_async_engine(
        url,
        hide_parameters=True,
        connect_args={"autocommit": LEGACY_TRANSACTION_CONTROL, "timeout": 30},
        **options,
    )

    @event.listens_for(engine.sync_engine, "connect")
    def configure_sqlite(connection, _record) -> None:
        cursor = connection.cursor()
        try:
            cursor.execute("PRAGMA foreign_keys = ON")
            cursor.execute("PRAGMA journal_mode = WAL")
        finally:
            cursor.close()

    return engine


@lru_cache
def session_factory() -> async_sessionmaker[AsyncSession]:
    engine = database_engine(settings().database_url, pool_pre_ping=True)
    return async_sessionmaker(engine, expire_on_commit=False)


def insert_for(db: AsyncSession, model: type):
    if db.get_bind().dialect.name == "sqlite":
        return sqlite.insert(model)
    return postgresql.insert(model)


async def lock_sqlite_writes(db: AsyncSession) -> None:
    if db.get_bind().dialect.name != "sqlite":
        return
    connection = await db.connection()
    driver = (await connection.get_raw_connection()).driver_connection
    if not driver.in_transaction:
        # SQLite has no row locks. Reserve the write transaction before reading
        # records whose state the caller will use to decide what to write.
        await connection.exec_driver_sql("BEGIN IMMEDIATE")
