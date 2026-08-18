"""Tests for liveness/readiness health check endpoints."""

from __future__ import annotations

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


async def test_liveness_returns_200(client: AsyncClient) -> None:
    response = await client.get("/api/v1/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "alive"}


async def test_readiness_response_shape(client: AsyncClient) -> None:
    """
    Readiness depends on live PostgreSQL/Redis/RabbitMQ connections which
    are not guaranteed in a unit-test environment without Docker
    Compose, so this test only asserts on the response shape/contract
    rather than requiring a 200 status.
    """
    response = await client.get("/api/v1/health/ready")

    assert response.status_code in (200, 503)
    body = response.json()
    assert "status" in body
    assert "dependencies" in body
    assert set(body["dependencies"].keys()) == {"postgres", "redis", "rabbitmq"}


async def test_request_id_header_is_propagated(client: AsyncClient) -> None:
    response = await client.get(
        "/api/v1/health/live", headers={"X-Request-ID": "test-request-id-123"}
    )

    assert response.headers["X-Request-ID"] == "test-request-id-123"
    assert "X-Correlation-ID" in response.headers


async def test_request_id_is_generated_when_absent(client: AsyncClient) -> None:
    response = await client.get("/api/v1/health/live")

    assert response.headers["X-Request-ID"]
    assert response.headers["X-Correlation-ID"]


async def test_unknown_route_returns_structured_404(client: AsyncClient) -> None:
    response = await client.get("/api/v1/this-route-does-not-exist")

    assert response.status_code == 404
    body = response.json()
    assert body["error_code"] == "http_error"
    assert "message" in body
