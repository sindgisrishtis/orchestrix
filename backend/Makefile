.PHONY: help install dev run test test-cov lint format typecheck check \
        migrate migrate-generate migrate-downgrade docker-up docker-down \
        docker-build docker-logs clean

help:
	@echo "Orchestrix backend — available commands:"
	@echo "  install           Install runtime + dev dependencies into the current environment"
	@echo "  dev               Run the API locally with auto-reload"
	@echo "  run               Run the API locally without auto-reload"
	@echo "  test              Run the test suite"
	@echo "  test-cov          Run the test suite with coverage report"
	@echo "  lint              Run ruff lint checks"
	@echo "  format            Format code with black and ruff --fix"
	@echo "  typecheck         Run mypy static type checking"
	@echo "  check             Run lint + typecheck + test (CI equivalent)"
	@echo "  migrate           Apply all pending Alembic migrations"
	@echo "  migrate-generate  Autogenerate a new Alembic revision (MSG=\"message\")"
	@echo "  migrate-downgrade Downgrade one Alembic revision"
	@echo "  docker-up         Start the full stack via Docker Compose"
	@echo "  docker-down       Stop the full stack"
	@echo "  docker-build      Rebuild the api image"
	@echo "  docker-logs       Tail logs for all services"
	@echo "  clean             Remove caches and build artifacts"

install:
	pip install -e ".[dev]"

dev:
	uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

run:
	uvicorn app.main:app --host 0.0.0.0 --port 8000

test:
	pytest

test-cov:
	pytest --cov=app --cov-report=term-missing --cov-report=html

lint:
	ruff check .

format:
	black .
	ruff check . --fix

typecheck:
	mypy app

check: lint typecheck test

migrate:
	alembic upgrade head

migrate-generate:
	alembic revision --autogenerate -m "$(MSG)"

migrate-downgrade:
	alembic downgrade -1

docker-up:
	docker compose up -d --build

docker-down:
	docker compose down

docker-build:
	docker compose build api

docker-logs:
	docker compose logs -f

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	rm -rf .pytest_cache .mypy_cache .ruff_cache htmlcov .coverage
