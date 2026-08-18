"""
Shared FastAPI dependencies for the presentation layer.

Phase 1 only exposes infrastructure-level dependencies (DB session,
Redis client). Authentication dependencies (`get_current_user`, RBAC
guards, etc.) are added in Phase 3 once the User domain and JWT-backed
auth flow exist.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import Depends
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.cache.redis import get_redis
from app.infrastructure.database.session import get_db

DbSession = Annotated[AsyncSession, Depends(get_db)]
RedisClient = Annotated[Redis, Depends(get_redis)]


async def get_request_id_dependency() -> AsyncGenerator[None, None]:  # pragma: no cover
    """Placeholder documenting where request-scoped dependencies live.

    Request ID / correlation ID are set on `request.state` by
    `RequestContextMiddleware` (see app/core/middleware.py) rather than
    injected via a Depends, since middleware runs before routing.
    """
    yield
