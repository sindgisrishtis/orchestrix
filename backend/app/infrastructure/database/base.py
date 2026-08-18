"""
SQLAlchemy declarative base.

A single shared `Base` (and its naming convention for constraints) is
required so that Alembic autogenerate produces consistent, predictable
constraint/index names across all future domain models. Concrete ORM
models are introduced starting in Phase 2 -- this module only
establishes the shared metadata/base infrastructure.
"""

from __future__ import annotations

from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

# Explicit naming convention so Alembic autogenerate produces stable,
# predictable constraint names instead of database-generated defaults.
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

metadata = MetaData(naming_convention=NAMING_CONVENTION)


class Base(DeclarativeBase):
    """Shared declarative base for all Orchestrix ORM models."""

    metadata = metadata
