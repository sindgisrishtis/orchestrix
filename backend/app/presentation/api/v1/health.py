"""
Health check endpoints.

- `/api/v1/health/live`: process liveness. Always returns 200 if the
  process is running and able to handle requests -- performs no
  dependency checks.
- `/api/v1/health/ready`: readiness. Verifies PostgreSQL, Redis, and
  RabbitMQ connectivity and returns 503 if any critical dependency is
  unavailable.
- `/api/v1/health`: convenience aggregate endpoint combining both, useful
  for quick manual inspection.
"""

from __future__ import annotations

from fastapi import APIRouter, Response, status
from pydantic import BaseModel

from app.infrastructure.cache.redis import check_redis_connection
from app.infrastructure.database.session import check_database_connection
from app.infrastructure.messaging.rabbitmq import check_rabbitmq_connection

router = APIRouter(prefix="/health", tags=["health"])


class LivenessResponse(BaseModel):
    status: str = "alive"


class DependencyStatus(BaseModel):
    postgres: bool
    redis: bool
    rabbitmq: bool


class ReadinessResponse(BaseModel):
    status: str
    dependencies: DependencyStatus


@router.get("/live", response_model=LivenessResponse, summary="Liveness probe")
async def liveness() -> LivenessResponse:
    """Return 200 if the process is alive. Performs no dependency checks."""
    return LivenessResponse()


@router.get("/ready", response_model=ReadinessResponse, summary="Readiness probe")
async def readiness(response: Response) -> ReadinessResponse:
    """
    Verify connectivity to PostgreSQL, Redis, and RabbitMQ.

    Returns HTTP 503 if any critical dependency is unavailable.
    """
    postgres_ok = await check_database_connection()
    redis_ok = await check_redis_connection()
    rabbitmq_ok = await check_rabbitmq_connection()

    all_ok = postgres_ok and redis_ok and rabbitmq_ok
    response.status_code = status.HTTP_200_OK if all_ok else status.HTTP_503_SERVICE_UNAVAILABLE

    return ReadinessResponse(
        status="ready" if all_ok else "not_ready",
        dependencies=DependencyStatus(postgres=postgres_ok, redis=redis_ok, rabbitmq=rabbitmq_ok),
    )


@router.get("", summary="Aggregate health status")
async def health(response: Response) -> ReadinessResponse:
    """Convenience alias combining liveness/readiness for manual inspection."""
    return await readiness(response)
