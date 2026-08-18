"""
Application layer.

Contains use cases, application services, DTOs, and interfaces (ports)
that the application layer depends on. This layer orchestrates domain
objects but must remain framework-independent.

FastAPI, SQLAlchemy, Redis, and RabbitMQ types must not leak into this
layer's public contracts. Infrastructure implements the interfaces
defined here.

Populated starting in Phase 3 (Authentication) and Phase 4 (Workflow
Definitions).
"""
