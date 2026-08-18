"""
Async SQLAlchemy engine and session management.

Exposes:
- `engine`: the process-wide async engine.
- `AsyncSessionFactory`: a session factory bound to `engine`.
- `get_db`: a FastAPI dependency yielding a request-scoped `AsyncSession`
  that commits on success, rolls back on error, and always closes.
- `check_database_connection`: a lightweight liveness/readiness probe.

Business logic must never manipulate SQLAlchemy sessions directly outside
of the infrastructure/repository layer -- application services depend on
repository interfaces, not on this module.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

engine: AsyncEngine = create_async_engine(
    settings.sqlalchemy_database_uri,
    echo=settings.DATABASE_ECHO,
    pool_size=settings.DATABASE_POOL_SIZE,
    max_overflow=settings.DATABASE_MAX_OVERFLOW,
    pool_timeout=settings.DATABASE_POOL_TIMEOUT,
    pool_pre_ping=True,
    future=True,
)

AsyncSessionFactory = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency yielding a request-scoped database session.

    Commits automatically if the request handler completes without
    raising, rolls back on any exception, and always closes the session.
    """
    async with AsyncSessionFactory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


@asynccontextmanager
async def session_scope() -> AsyncGenerator[AsyncSession, None]:
    """
    Context manager for acquiring a database session outside of a FastAPI
    request lifecycle (e.g. from workers or the scheduler in later
    phases).
    """
    async with AsyncSessionFactory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def check_database_connection() -> bool:
    """Lightweight connectivity probe used by readiness checks."""
    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
        return True
    except Exception:
        logger.exception("database.health_check.failed")
        return False


async def dispose_engine() -> None:
    """Dispose of the engine's connection pool (called on shutdown)."""
    await engine.dispose()
