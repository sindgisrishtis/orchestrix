"""
Domain layer.

Contains enterprise-wide business rules: entities, value objects, enums,
domain events, and repository interfaces.

This layer MUST NOT import FastAPI, SQLAlchemy, Redis, RabbitMQ, or any
other infrastructure/framework code. It contains pure Python only.

Populated starting in Phase 2 (Database & Domain).
"""
