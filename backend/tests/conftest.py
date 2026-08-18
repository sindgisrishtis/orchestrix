"""
Pytest fixtures shared across the test suite.

Phase 1 provides only the HTTP test client fixture, since no database
models/repositories exist yet to justify a transactional DB fixture.
Phase 2+ will extend this file with database session fixtures (typically
wrapping each test in a transaction that is rolled back afterward).
"""

from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport

from app.main import app


@pytest_asyncio.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    """Async HTTP client bound directly to the FastAPI ASGI app (no network I/O)."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac


@pytest.fixture(scope="session")
def anyio_backend() -> str:
    return "asyncio"
