"""
Redis client management.

Redis is used across later phases for caching, idempotency coordination,
distributed locks, rate limiting, and temporary workflow state. It is
NEVER the durable source of truth for workflow execution history --
PostgreSQL is.

This module only establishes connection management and a health probe.
Idempotency/lock/rate-limit primitives are implemented in the phases
that need them (Phase 9, Phase 10) to avoid speculative abstractions.
"""

from __future__ import annotations

from redis.asyncio import ConnectionPool, Redis

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_pool: ConnectionPool = ConnectionPool.from_url(
    str(settings.REDIS_URL),
    decode_responses=True,
    max_connections=50,
)

redis_client: Redis = Redis(connection_pool=_pool)


async def get_redis() -> Redis:
    """FastAPI dependency returning the shared async Redis client."""
    return redis_client


async def check_redis_connection() -> bool:
    """Lightweight connectivity probe used by readiness checks."""
    try:
        return bool(await redis_client.ping())
    except Exception:
        logger.exception("redis.health_check.failed")
        return False


async def close_redis_connection() -> None:
    """Close the Redis connection pool (called on shutdown)."""
    await redis_client.aclose()
    await _pool.disconnect()
