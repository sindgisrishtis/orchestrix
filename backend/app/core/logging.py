"""
Structured logging configuration.

Every log line is emitted as structured (JSON in non-local environments)
data containing at minimum: timestamp, level, service, message, and --
when available in context -- request_id, correlation_id, user_id,
workflow_id, execution_id, and node_id.

Sensitive values are redacted before a log line ever leaves the process.

Usage:
    from app.core.logging import get_logger

    logger = get_logger(__name__)
    logger.info("workflow.created", workflow_id=str(workflow.id))

Request-scoped fields (request_id, correlation_id, user_id, ...) should
be bound via `bind_context_vars` (typically done once per request inside
middleware) so every subsequent log call in that request/task
automatically includes them without having to pass them explicitly.
"""

from __future__ import annotations

import logging
import sys
from typing import Any, cast

import structlog
from structlog.types import EventDict, Processor

from app.core.config import settings
from app.core.constants import REDACTED_VALUE, SENSITIVE_LOG_FIELDS

_CONTEXT_FIELDS = (
    "request_id",
    "correlation_id",
    "user_id",
    "workflow_id",
    "execution_id",
    "node_id",
)

type RedactableValue = (
    str | int | float | bool | None | list[RedactableValue] | dict[str, RedactableValue]
)


def _redact_sensitive_fields(
    _logger: Any,
    _method_name: str,
    event_dict: EventDict,
) -> EventDict:
    """Recursively redact known-sensitive keys from the log event."""

    def _redact(obj: RedactableValue) -> RedactableValue:
        if isinstance(obj, dict):
            return {
                key: (REDACTED_VALUE if key.lower() in SENSITIVE_LOG_FIELDS else _redact(value))
                for key, value in obj.items()
            }

        if isinstance(obj, list):
            return [_redact(item) for item in obj]

        return obj

    redacted = _redact(dict(event_dict))

    return cast(EventDict, redacted)


def _add_service_name(
    _logger: Any,
    _method_name: str,
    event_dict: EventDict,
) -> EventDict:
    event_dict.setdefault("service", settings.APP_NAME.lower())
    event_dict.setdefault("env", settings.APP_ENV.value)

    return event_dict


def configure_logging() -> None:
    """
    Configure `structlog` and the stdlib `logging` module.

    Must be called exactly once at process startup, before any logger is
    used (uvicorn workers each call this independently on boot).
    """
    log_level = getattr(logging, settings.LOG_LEVEL.value, logging.INFO)

    shared_processors: list[Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.processors.TimeStamper(
            fmt="iso",
            utc=True,
            key="timestamp",
        ),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        _add_service_name,
        _redact_sensitive_fields,
    ]

    if settings.LOG_JSON:
        renderer: Processor = structlog.processors.JSONRenderer()
    else:
        renderer = structlog.dev.ConsoleRenderer(colors=True)

    structlog.configure(
        processors=shared_processors
        + [
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    formatter = structlog.stdlib.ProcessorFormatter(
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            renderer,
        ],
        foreign_pre_chain=shared_processors,
    )

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.handlers = [handler]
    root_logger.setLevel(log_level)

    for noisy_logger in (
        "uvicorn.access",
        "uvicorn.error",
        "sqlalchemy.engine",
    ):
        logging.getLogger(noisy_logger).setLevel(
            logging.WARNING if not settings.DEBUG else logging.INFO
        )


def get_logger(name: str | None = None) -> structlog.stdlib.BoundLogger:
    """Return a structlog bound logger, optionally namespaced by `name`."""
    return cast(
        structlog.stdlib.BoundLogger,
        structlog.get_logger(name),
    )


def bind_context_vars(**kwargs: Any) -> None:
    """
    Bind request-scoped fields (request_id, correlation_id, user_id, ...)
    into structlog's contextvars so they are automatically attached to
    every subsequent log call within the current async context.
    """
    filtered = {
        key: value for key, value in kwargs.items() if key in _CONTEXT_FIELDS and value is not None
    }

    structlog.contextvars.bind_contextvars(**filtered)


def clear_context_vars() -> None:
    """Clear all request-scoped structlog context (call at request end)."""
    structlog.contextvars.clear_contextvars()
