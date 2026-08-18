"""
Application-wide constants.

Centralizes literal values referenced across layers so they are not
scattered/duplicated throughout the codebase.
"""

from __future__ import annotations

# --- HTTP / request context ------------------------------------------------------------
REQUEST_ID_HEADER = "X-Request-ID"
CORRELATION_ID_HEADER = "X-Correlation-ID"

# --- JWT ------------------------------------------------------------
TOKEN_TYPE_ACCESS = "access"
TOKEN_TYPE_REFRESH = "refresh"
JWT_ISSUER = "orchestrix"

# --- Pagination ------------------------------------------------------------
DEFAULT_PAGE = 1
DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100

# --- Idempotency / locking ------------------------------------------------------------
IDEMPOTENCY_KEY_HEADER = "Idempotency-Key"
DISTRIBUTED_LOCK_DEFAULT_TTL_SECONDS = 30

# --- Messaging ------------------------------------------------------------
ROUTING_KEY_WORKFLOW_TRIGGERED = "workflow.triggered"
ROUTING_KEY_WORKFLOW_EXECUTION_STARTED = "workflow.execution.started"
ROUTING_KEY_WORKFLOW_NODE_EXECUTE = "workflow.node.execute"
ROUTING_KEY_WORKFLOW_NODE_COMPLETED = "workflow.node.completed"
ROUTING_KEY_WORKFLOW_NODE_FAILED = "workflow.node.failed"
ROUTING_KEY_WORKFLOW_EXECUTION_COMPLETED = "workflow.execution.completed"
ROUTING_KEY_WORKFLOW_EXECUTION_FAILED = "workflow.execution.failed"
ROUTING_KEY_NOTIFICATION_EMAIL = "notification.email"
ROUTING_KEY_NOTIFICATION_SLACK = "notification.slack"
ROUTING_KEY_SCHEDULER_JOB = "scheduler.job"

# --- Field names redacted from structured logs ------------------------------
SENSITIVE_LOG_FIELDS = frozenset(
    {
        "password",
        "password_hash",
        "token",
        "access_token",
        "refresh_token",
        "authorization",
        "secret",
        "jwt_secret",
        "api_key",
        "credit_card",
        "ssn",
    }
)

REDACTED_VALUE = "***REDACTED***"
