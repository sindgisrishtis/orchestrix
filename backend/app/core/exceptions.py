"""
Application/domain exceptions and their HTTP mapping.

The exception classes themselves (`OrchestrixError` and subclasses) are
framework-agnostic plain Python and may be raised from the domain,
application, or infrastructure layers. Only `register_exception_handlers`
imports FastAPI, and it is wired up exclusively from the presentation
layer (`app/main.py`).

Internal details (stack traces, raw driver errors, etc.) are never
exposed to API clients -- only the fields defined on `ErrorResponse`.
"""

from __future__ import annotations

import uuid
from typing import Any

import structlog
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = structlog.get_logger(__name__)


# ---------------------------------------------------------------------------
# Exception hierarchy (framework-agnostic)
# ---------------------------------------------------------------------------


class OrchestrixError(Exception):
    """Base class for all application/domain exceptions."""

    error_code: str = "orchestrix_error"
    http_status: int = status.HTTP_500_INTERNAL_SERVER_ERROR

    def __init__(self, message: str | None = None, **details: Any) -> None:
        self.message = message or self.__class__.__doc__ or self.error_code
        self.details = details
        super().__init__(self.message)


class AuthenticationError(OrchestrixError):
    """Authentication failed or credentials are missing/invalid."""

    error_code = "authentication_error"
    http_status = status.HTTP_401_UNAUTHORIZED


class AuthorizationError(OrchestrixError):
    """The authenticated principal is not authorized to perform this action."""

    error_code = "authorization_error"
    http_status = status.HTTP_403_FORBIDDEN


class ResourceNotFoundError(OrchestrixError):
    """The requested resource does not exist."""

    error_code = "resource_not_found"
    http_status = status.HTTP_404_NOT_FOUND


class WorkflowNotFound(ResourceNotFoundError):
    """The requested workflow does not exist."""

    error_code = "workflow_not_found"


class WorkflowValidationError(OrchestrixError):
    """The workflow definition failed structural or semantic validation."""

    error_code = "workflow_validation_error"
    http_status = status.HTTP_422_UNPROCESSABLE_ENTITY


class WorkflowExecutionError(OrchestrixError):
    """The workflow execution could not be started or completed."""

    error_code = "workflow_execution_error"
    http_status = status.HTTP_400_BAD_REQUEST


class NodeExecutionError(OrchestrixError):
    """A single node execution failed."""

    error_code = "node_execution_error"
    http_status = status.HTTP_400_BAD_REQUEST


class ResourceConflict(OrchestrixError):
    """The request conflicts with the current state of the resource."""

    error_code = "resource_conflict"
    http_status = status.HTTP_409_CONFLICT


class RateLimitExceeded(OrchestrixError):
    """The caller has exceeded the allowed rate limit."""

    error_code = "rate_limit_exceeded"
    http_status = status.HTTP_429_TOO_MANY_REQUESTS


class InvalidWebhook(OrchestrixError):
    """The incoming webhook payload or signature is invalid."""

    error_code = "invalid_webhook"
    http_status = status.HTTP_400_BAD_REQUEST


class DuplicateEvent(OrchestrixError):
    """The event has already been processed (idempotency violation)."""

    error_code = "duplicate_event"
    http_status = status.HTTP_409_CONFLICT


class ValidationError(OrchestrixError):
    """Generic request/domain input validation failure."""

    error_code = "validation_error"
    http_status = status.HTTP_422_UNPROCESSABLE_ENTITY


class ServiceUnavailableError(OrchestrixError):
    """A required upstream dependency is unavailable."""

    error_code = "service_unavailable"
    http_status = status.HTTP_503_SERVICE_UNAVAILABLE


# ---------------------------------------------------------------------------
# HTTP error response contract
# ---------------------------------------------------------------------------


class ErrorResponse(BaseModel):
    """Standard error envelope returned to API clients."""

    error_code: str
    message: str
    request_id: str | None = None
    details: dict[str, Any] = {}


def _error_json_response(
    *,
    error_code: str,
    message: str,
    http_status: int,
    request: Request,
    details: dict[str, Any] | None = None,
) -> JSONResponse:
    request_id = getattr(request.state, "request_id", None)
    payload = ErrorResponse(
        error_code=error_code,
        message=message,
        request_id=request_id,
        details=details or {},
    )
    return JSONResponse(status_code=http_status, content=payload.model_dump())


def register_exception_handlers(app: FastAPI) -> None:
    """Register global exception handlers on the FastAPI application."""

    @app.exception_handler(OrchestrixError)
    async def orchestrix_error_handler(request: Request, exc: OrchestrixError) -> JSONResponse:
        logger.warning(
            "request.error",
            error_code=exc.error_code,
            message=exc.message,
            path=request.url.path,
            **exc.details,
        )
        return _error_json_response(
            error_code=exc.error_code,
            message=exc.message,
            http_status=exc.http_status,
            request=request,
            details=exc.details,
        )

    @app.exception_handler(RequestValidationError)
    async def request_validation_error_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        logger.warning(
            "request.validation_error",
            path=request.url.path,
            errors=exc.errors(),
        )
        return _error_json_response(
            error_code="validation_error",
            message="Request validation failed.",
            http_status=status.HTTP_422_UNPROCESSABLE_ENTITY,
            request=request,
            details={"errors": exc.errors()},
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        return _error_json_response(
            error_code="http_error",
            message=str(exc.detail),
            http_status=exc.status_code,
            request=request,
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        incident_id = str(uuid.uuid4())
        logger.error(
            "request.unhandled_exception",
            incident_id=incident_id,
            path=request.url.path,
            exc_info=exc,
        )
        return _error_json_response(
            error_code="internal_server_error",
            message="An unexpected error occurred.",
            http_status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            request=request,
            details={"incident_id": incident_id},
        )
