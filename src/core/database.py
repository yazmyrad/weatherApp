import sqlite3
import aiosqlite
from sqlalchemy import event
from sqlalchemy.ext.asyncio import create_async_engine
from .config import get_settings
from sqlalchemy.ext.asyncio import async_sessionmaker, AsyncSession
from collections.abc import AsyncGenerator

settings = get_settings()

engine = create_async_engine(settings.database.url, echo=False)

@event.listens_for(engine.sync_engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, _):
    if isinstance(dbapi_connection, aiosqlite.Connection):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

SessionLocal = async_sessionmaker(engine, expire_on_commit=False)

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with SessionLocal() as session:
        yield session