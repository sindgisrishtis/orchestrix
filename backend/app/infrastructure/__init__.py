"""
Infrastructure layer.

Contains concrete implementations of application/domain interfaces:
database access, message broker integration, caching, notification
providers, and scheduling. This is the only layer permitted to depend
directly on FastAPI, SQLAlchemy, Redis, and RabbitMQ client libraries.
"""
