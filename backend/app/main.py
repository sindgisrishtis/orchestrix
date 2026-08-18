"""
Orchestrix backend application entrypoint.

Responsible for:
- Configuring structured logging before anything else runs.
- Managing the lifecycle of infrastructure connections (RabbitMQ) via
  the FastAPI lifespan context. PostgreSQL and Redis use lazily-created
  connection pools and do not require explicit startup, but are
  disposed of cleanly on shutdown.
- Registering middleware (request context, body size limits, CORS).
- Registering global exception handlers.
- Mounting the versioned API router.

Run locally with:
    uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
"""

from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging, get_logger
from app.core.middleware import BodySizeLimitMiddleware, RequestContextMiddleware
from app.infrastructure.cache.redis import close_redis_connection
from app.infrastructure.database.session import dispose_engine
from app.infrastructure.messaging.rabbitmq import (
    close_rabbitmq_connection,
    connect_rabbitmq,
)
from app.presentation.api.router import api_router

configure_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Manage startup/shutdown of infrastructure connections."""
    logger.info("app.startup.begin", app_name=settings.APP_NAME, env=settings.APP_ENV.value)

    try:
        await connect_rabbitmq()
    except Exception:
        # Do not crash the process on boot if the broker is briefly
        # unavailable (e.g. during `docker compose up` race conditions).
        # Readiness checks will correctly report the outage until the
        # connection succeeds.
        logger.exception("app.startup.rabbitmq_connect_failed")

    logger.info("app.startup.complete")

    yield

    logger.info("app.shutdown.begin")
    await close_rabbitmq_connection()
    await close_redis_connection()
    await dispose_engine()
    logger.info("app.shutdown.complete")


def create_app() -> FastAPI:
    """Application factory."""
    app = FastAPI(
        title=settings.APP_NAME,
        description="Enterprise Event-Driven Workflow Orchestration Platform",
        version="0.1.0",
        docs_url="/docs" if not settings.is_production else None,
        redoc_url="/redoc" if not settings.is_production else None,
        openapi_url="/openapi.json" if not settings.is_production else None,
        lifespan=lifespan,
    )

    # Order matters: outermost middleware added last executes first.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID", "X-Correlation-ID"],
    )
    app.add_middleware(BodySizeLimitMiddleware)
    app.add_middleware(RequestContextMiddleware)

    register_exception_handlers(app)

    app.include_router(api_router, prefix=settings.API_V1_PREFIX)

    return app


app = create_app()
