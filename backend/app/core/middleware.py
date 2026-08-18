"""
HTTP middleware.

- `RequestContextMiddleware` assigns/propagates X-Request-ID and
  X-Correlation-ID, binds them into structlog's context so every log
  line emitted while handling the request automatically carries them,
  and emits a structured access log line per request.
- `BodySizeLimitMiddleware` rejects request bodies larger than the
  configured maximum before they are read into memory.

Both middlewares are framework-bound by nature (Starlette) and therefore
live in `app/core`, not the domain/application layers.
"""

from __future__ import annotations

import time
import uuid
from collections.abc import Awaitable, Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.core.config import settings
from app.core.constants import CORRELATION_ID_HEADER, REQUEST_ID_HEADER
from app.core.logging import bind_context_vars, clear_context_vars, get_logger

logger = get_logger(__name__)

DispatchCallable = Callable[[Request], Awaitable[Response]]


class RequestContextMiddleware(BaseHTTPMiddleware):
    """
    Assigns/propagates request and correlation IDs, binds structured
    logging context for the duration of the request, and logs a
    structured access-log line per request.
    """

    async def dispatch(self, request: Request, call_next: DispatchCallable) -> Response:
        incoming_request_id = request.headers.get(REQUEST_ID_HEADER)
        request_id = incoming_request_id or str(uuid.uuid4())

        correlation_id = request.headers.get(CORRELATION_ID_HEADER) or request_id

        request.state.request_id = request_id
        request.state.correlation_id = correlation_id

        bind_context_vars(request_id=request_id, correlation_id=correlation_id)

        start_time = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
            logger.error(
                "http.request.failed",
                method=request.method,
                path=request.url.path,
                duration_ms=duration_ms,
            )
            clear_context_vars()
            raise

        duration_ms = round((time.perf_counter() - start_time) * 1000, 2)

        response.headers[REQUEST_ID_HEADER] = request_id
        response.headers[CORRELATION_ID_HEADER] = correlation_id

        logger.info(
            "http.request.completed",
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            duration_ms=duration_ms,
        )

        clear_context_vars()
        return response


class BodySizeLimitMiddleware(BaseHTTPMiddleware):
    """Rejects requests whose declared Content-Length exceeds the configured limit."""

    async def dispatch(self, request: Request, call_next: DispatchCallable) -> Response:
        content_length = request.headers.get("content-length")
        if content_length is not None:
            try:
                declared_size = int(content_length)
            except ValueError:
                declared_size = 0

            if declared_size > settings.MAX_REQUEST_BODY_BYTES:
                return JSONResponse(
                    status_code=413,
                    content={
                        "error_code": "payload_too_large",
                        "message": (
                            f"Request body exceeds the maximum allowed size of "
                            f"{settings.MAX_REQUEST_BODY_BYTES} bytes."
                        ),
                    },
                )

        return await call_next(request)
