"""
RabbitMQ connection management.

Establishes a single resilient (auto-reconnecting) connection and
channel for the process. Exchange/queue topology, publishers, and
consumer abstractions are defined in Phase 7 (RabbitMQ) -- this module
only establishes connection lifecycle management and a health probe so
that Phase 1 health checks can report RabbitMQ readiness.
"""

from __future__ import annotations

from typing import cast

import aio_pika
from aio_pika.abc import AbstractRobustChannel, AbstractRobustConnection

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_connection: AbstractRobustConnection | None = None
_channel: AbstractRobustChannel | None = None


async def connect_rabbitmq() -> None:
    """Establish the process-wide robust RabbitMQ connection and channel."""
    global _connection, _channel

    if _connection is not None and not _connection.is_closed:
        return

    _connection = await aio_pika.connect_robust(settings.RABBITMQ_URL)
    _channel = cast(AbstractRobustChannel, await _connection.channel())

    logger.info("rabbitmq.connected")


async def get_rabbitmq_channel() -> AbstractRobustChannel:
    """Return the shared RabbitMQ channel, connecting lazily if needed."""
    if _channel is None or _channel.is_closed:
        await connect_rabbitmq()

    assert _channel is not None
    return _channel


async def check_rabbitmq_connection() -> bool:
    """Lightweight connectivity probe used by readiness checks."""
    try:
        if _connection is None or _connection.is_closed:
            await connect_rabbitmq()

        return _connection is not None and not _connection.is_closed

    except Exception:
        logger.exception("rabbitmq.health_check.failed")
        return False


async def close_rabbitmq_connection() -> None:
    """Close the RabbitMQ channel and connection (called on shutdown)."""
    global _connection, _channel

    if _channel is not None and not _channel.is_closed:
        await _channel.close()

    if _connection is not None and not _connection.is_closed:
        await _connection.close()

    _channel = None
    _connection = None

    logger.info("rabbitmq.disconnected")
