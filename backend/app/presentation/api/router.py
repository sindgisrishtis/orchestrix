"""
Top-level API router.

Aggregates all versioned routers. Only the health router exists in
Phase 1; auth/workflow/execution/monitoring/analytics routers are added
in their respective phases and simply need to be `include_router`-ed
here.
"""

from __future__ import annotations

from fastapi import APIRouter

from app.presentation.api.v1 import health

api_router = APIRouter()
api_router.include_router(health.router)
