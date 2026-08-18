# syntax=docker/dockerfile:1

# ---------------------------------------------------------------------------
# Builder stage
# ---------------------------------------------------------------------------
FROM python:3.12-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /build

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential \
        libpq-dev \
    && rm -rf /var/lib/apt/lists/*

RUN python -m venv /opt/venv

ENV PATH="/opt/venv/bin:$PATH"

COPY pyproject.toml ./
COPY app ./app

# Install runtime + development dependencies.
# The dev dependencies contain pytest, pytest-asyncio,
# ruff, black, mypy and pre-commit.
RUN pip install --upgrade pip \
    && pip install ".[dev]"


# ---------------------------------------------------------------------------
# Runtime stage
# ---------------------------------------------------------------------------
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    RUFF_CACHE_DIR="/tmp/ruff_cache" \
    BLACK_CACHE_DIR="/tmp/black_cache" \
    MYPY_CACHE_DIR="/tmp/mypy_cache"

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        libpq5 \
        curl \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 1000 orchestrix

WORKDIR /app

COPY --from=builder /opt/venv /opt/venv

COPY --chown=orchestrix:orchestrix app ./app
COPY --chown=orchestrix:orchestrix alembic ./alembic
COPY --chown=orchestrix:orchestrix alembic.ini ./alembic.ini
COPY --chown=orchestrix:orchestrix pyproject.toml ./pyproject.toml
COPY --chown=orchestrix:orchestrix tests ./tests

USER orchestrix

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8000/api/v1/health/live || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]