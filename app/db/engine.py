"""
Async database engine and session factory.
"""

import asyncio

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlmodel import SQLModel

from app.core.config import settings

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False,
    pool_pre_ping=True,
)

async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def init_db():
    """Create all tables with bounded retries for slow container starts."""
    last_error = None
    for attempt in range(1, settings.DB_INIT_MAX_RETRIES + 1):
        try:
            async with engine.begin() as conn:
                await conn.run_sync(SQLModel.metadata.create_all)
            return
        except Exception as exc:
            last_error = exc
            if attempt >= settings.DB_INIT_MAX_RETRIES:
                break
            await asyncio.sleep(settings.DB_INIT_RETRY_DELAY_SECONDS)

    raise RuntimeError(
        f"Database init failed after {settings.DB_INIT_MAX_RETRIES} attempts"
    ) from last_error


async def close_db():
    """Dispose of the engine connection pool."""
    await engine.dispose()
