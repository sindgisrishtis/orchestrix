"""
Core security primitives.

Generic, reusable password hashing and JWT encode/decode utilities.

This module intentionally does NOT implement authentication endpoints,
user lookup, or token issuance/refresh flows -- those belong to the
Authentication domain and are implemented in Phase 3. What lives here is
the framework-independent cryptographic building blocks that Phase 3
will compose.
"""

from __future__ import annotations

import time
import uuid
from typing import Any

import jwt
from pwdlib import PasswordHash

from app.core.config import settings
from app.core.constants import JWT_ISSUER, TOKEN_TYPE_ACCESS, TOKEN_TYPE_REFRESH
from app.core.exceptions import AuthenticationError

_password_hasher = PasswordHash.recommended()


# ---------------------------------------------------------------------------
# Password hashing
# ---------------------------------------------------------------------------


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using the recommended algorithm (Argon2)."""
    return _password_hasher.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored hash."""
    return _password_hasher.verify(plain_password, password_hash)


# ---------------------------------------------------------------------------
# JWT
# ---------------------------------------------------------------------------


class TokenPayload:
    """Decoded JWT payload."""

    __slots__ = (
        "subject",
        "token_type",
        "jti",
        "issued_at",
        "expires_at",
        "claims",
    )

    def __init__(
        self,
        subject: str,
        token_type: str,
        jti: str,
        issued_at: int,
        expires_at: int,
        claims: dict[str, Any],
    ) -> None:
        self.subject = subject
        self.token_type = token_type
        self.jti = jti
        self.issued_at = issued_at
        self.expires_at = expires_at
        self.claims = claims


def _create_token(
    *,
    subject: str,
    token_type: str,
    expires_in_seconds: int,
    extra_claims: dict[str, Any] | None = None,
) -> str:
    now = int(time.time())
    payload: dict[str, Any] = {
        "sub": subject,
        "type": token_type,
        "iss": JWT_ISSUER,
        "iat": now,
        "exp": now + expires_in_seconds,
        "jti": str(uuid.uuid4()),
    }

    if extra_claims:
        payload.update(extra_claims)

    return jwt.encode(
        payload,
        settings.JWT_SECRET,
        algorithm=settings.JWT_ALGORITHM,
    )


def create_access_token(
    subject: str,
    extra_claims: dict[str, Any] | None = None,
) -> str:
    """Create a signed JWT access token for the given subject (user id)."""
    return _create_token(
        subject=subject,
        token_type=TOKEN_TYPE_ACCESS,
        expires_in_seconds=settings.JWT_ACCESS_TOKEN_EXPIRE,
        extra_claims=extra_claims,
    )


def create_refresh_token(
    subject: str,
    extra_claims: dict[str, Any] | None = None,
) -> str:
    """Create a signed JWT refresh token for the given subject (user id)."""
    return _create_token(
        subject=subject,
        token_type=TOKEN_TYPE_REFRESH,
        expires_in_seconds=settings.JWT_REFRESH_TOKEN_EXPIRE,
        extra_claims=extra_claims,
    )


def decode_token(
    token: str,
    *,
    expected_type: str | None = None,
) -> TokenPayload:
    """
    Decode and validate a JWT.

    Raises `AuthenticationError` if the token is malformed, expired, has
    an invalid signature, or does not match `expected_type`.
    """
    try:
        raw = jwt.decode(
            token,
            settings.JWT_SECRET,
            algorithms=[settings.JWT_ALGORITHM],
            issuer=JWT_ISSUER,
            options={"require": ["exp", "iat", "sub", "type", "jti"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise AuthenticationError("Token has expired.") from exc
    except jwt.InvalidTokenError as exc:
        raise AuthenticationError("Token is invalid.") from exc

    token_type = raw.get("type")

    if not isinstance(token_type, str):
        raise AuthenticationError("Token type claim is invalid.")

    if expected_type is not None and token_type != expected_type:
        raise AuthenticationError(f"Expected a '{expected_type}' token, got '{token_type}'.")

    known_keys = {"sub", "type", "iss", "iat", "exp", "jti"}

    return TokenPayload(
        subject=raw["sub"],
        token_type=token_type,
        jti=raw["jti"],
        issued_at=raw["iat"],
        expires_at=raw["exp"],
        claims={k: v for k, v in raw.items() if k not in known_keys},
    )
