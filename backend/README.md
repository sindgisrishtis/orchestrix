# Orchestrix — Backend

Enterprise Event-Driven Workflow Orchestration Platform.

> This README currently documents **Phase 1 — Backend Project Foundation**
> only. See `ORCHESTRIX_SPEC.md` at the project root for the full system
> specification and the complete phased implementation plan.

## Phase 1 scope

Phase 1 establishes the runnable skeleton of the backend with no domain
functionality yet:

- FastAPI application (`app/main.py`) with a factory pattern and async
  lifespan management.
- Clean Architecture directory boundaries: `domain/`, `application/`,
  `infrastructure/`, `presentation/` (see `ORCHESTRIX_SPEC.md` §7).
- Centralized configuration via Pydantic Settings (`app/core/config.py`).
- Structured JSON logging with request/correlation ID propagation and
  automatic redaction of sensitive fields (`app/core/logging.py`).
- A framework-agnostic exception hierarchy with global FastAPI exception
  handlers (`app/core/exceptions.py`).
- Request-context middleware (request ID / correlation ID) and a request
  body size limit middleware (`app/core/middleware.py`).
- Async PostgreSQL connectivity via SQLAlchemy 2.0 + asyncpg
  (`app/infrastructure/database/`).
- Async Redis connectivity (`app/infrastructure/cache/redis.py`).
- Robust RabbitMQ connection management via aio-pika
  (`app/infrastructure/messaging/rabbitmq.py`).
- Liveness and readiness health check endpoints
  (`/api/v1/health/live`, `/api/v1/health/ready`).
- Alembic configured for async migrations (no models yet — Phase 2).
- Dockerfile (multi-stage) and Docker Compose stack: `api`, `postgres`,
  `redis`, `rabbitmq`.
- Testing foundation with `pytest` + `pytest-asyncio` + `httpx`.
- Developer tooling: Ruff, Black, Mypy, pre-commit, centralized in
  `pyproject.toml`.

Explicitly **not** part of Phase 1 (see later phases in
`ORCHESTRIX_SPEC.md`): domain entities, repositories, authentication,
workflow CRUD, the execution engine, RabbitMQ topology/publishers,
workers, webhooks, the scheduler, notifications, WebSockets, monitoring,
and analytics.

## Requirements

- Python 3.12
- Docker + Docker Compose (recommended for local development)

## Getting started (Docker — recommended)

```bash
cp .env.example .env
# Edit .env if needed — defaults work out of the box with Docker Compose.

make docker-up
```

This starts `api`, `postgres`, `redis`, and `rabbitmq`. The API is
available at `http://localhost:8000`, interactive docs at
`http://localhost:8000/docs`, and the RabbitMQ management UI at
`http://localhost:15672` (user/pass: `orchestrix` / `orchestrix`).

Check readiness:

```bash
curl http://localhost:8000/api/v1/health/ready
```

## Getting started (local Python environment)

Requires local PostgreSQL, Redis, and RabbitMQ instances (or run just
those three via `docker compose up postgres redis rabbitmq`).

```bash
python3.12 -m venv .venv
source .venv/bin/activate

cp .env.example .env
# Point DATABASE_URL / REDIS_URL / RABBITMQ_URL at localhost.

make install
make dev
```

## Testing

```bash
make test        # run the test suite
make test-cov     # run with coverage report (htmlcov/index.html)
```

## Code quality

```bash
make lint         # ruff
make format       # black + ruff --fix
make typecheck    # mypy
make check        # lint + typecheck + test (what CI runs)
```

## Project layout

```text
backend/
├── app/
│   ├── main.py                  # FastAPI app factory + lifespan
│   ├── core/                    # config, logging, exceptions, middleware, security, constants
│   ├── domain/                  # entities, value_objects, enums, events, repositories (Phase 2+)
│   ├── application/              # dto, interfaces, services, use_cases (Phase 3+)
│   ├── infrastructure/
│   │   ├── database/             # async SQLAlchemy engine/session + declarative base
│   │   ├── cache/                 # async Redis client
│   │   ├── messaging/             # RabbitMQ connection management
│   │   ├── repositories/          # concrete repository implementations (Phase 2+)
│   │   ├── scheduler/             # Phase 12
│   │   └── notifications/         # Phase 13
│   └── presentation/
│       ├── api/
│       │   ├── v1/health.py       # liveness/readiness endpoints
│       │   ├── dependencies.py    # shared FastAPI Depends
│       │   └── router.py          # aggregate API router
│       └── websocket/             # Phase 14
├── alembic/                       # async-configured migrations (no models yet)
├── tests/
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml
├── Makefile
├── .env.example
└── README.md
```

## Environment variables

See `.env.example` for the full list. All configuration is loaded
through `app/core/config.py` (Pydantic Settings) — no component reads
`os.environ` directly.

## Next phase

Phase 2 — Database & Domain: User, Workflow, WorkflowVersion, Event,
WorkflowExecution, NodeExecution, ExecutionLog, Job, Webhook, Schedule,
AuditLog, and OutboxEvent domain entities, their SQLAlchemy models,
repositories, and initial Alembic migration.
