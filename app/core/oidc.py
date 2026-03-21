"""
Authentik OIDC / JWKS token verifier.

Flow
----
1. On first call, fetch the OIDC discovery document from
   ``{AUTHENTIK_ISSUER_URL}/.well-known/openid-configuration``.
2. Extract ``jwks_uri`` from the discovery document and fetch the JWKS.
3. Cache the JWKS in-process (refreshed when a key is not found).
4. Validate the Bearer JWT using PyJWT and the public key(s) from the JWKS.

The module also supports a *dev-mode bypass* (``DEV_MODE_SKIP_AUTH=true``)
that returns a synthetic identity without contacting Authentik — useful for
local development when Authentik is not running.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

import httpx
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKClient, PyJWKClientError

from app.core.config import settings

logger = logging.getLogger(__name__)

_bearer_scheme = HTTPBearer(auto_error=False)

# PyJWKClient handles JWKS fetching and in-process caching.
_jwks_client: PyJWKClient | None = None


def _get_jwks_client() -> PyJWKClient:
    """Return (or lazily create) the shared JWKS client."""
    global _jwks_client
    if _jwks_client is None:
        # Derive JWKS URI from the OIDC discovery document.
        issuer = settings.AUTHENTIK_ISSUER_URL.rstrip("/")
        discovery_url = f"{issuer}/.well-known/openid-configuration"
        try:
            response = httpx.get(discovery_url, timeout=10)
            response.raise_for_status()
            discovery = response.json()
            jwks_uri = discovery["jwks_uri"]
        except Exception as exc:
            logger.error("Failed to fetch OIDC discovery document from %s: %s", discovery_url, exc)
            raise RuntimeError(
                f"Cannot reach Authentik OIDC discovery endpoint: {discovery_url}"
            ) from exc
        _jwks_client = PyJWKClient(jwks_uri, cache_keys=True)
    return _jwks_client


@dataclass
class OIDCUser:
    """Minimal identity extracted from a validated OIDC access token."""

    sub: str
    email: str = ""
    name: str = ""
    groups: list[str] = field(default_factory=list)
    raw_claims: dict[str, Any] = field(default_factory=dict)


def _decode_token(token: str) -> OIDCUser:
    """Validate *token* against Authentik's JWKS and return an :class:`OIDCUser`."""
    client = _get_jwks_client()
    try:
        signing_key = client.get_signing_key_from_jwt(token)
    except PyJWKClientError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Unable to locate signing key: {exc}",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    decode_options: dict[str, Any] = {"leeway": settings.OIDC_LEEWAY}
    audiences = [settings.OIDC_AUDIENCE] if settings.OIDC_AUDIENCE else None

    try:
        claims = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256", "ES256", "RS384", "RS512"],
            audience=audiences,
            issuer=settings.AUTHENTIK_ISSUER_URL.rstrip("/"),
            options=decode_options,
        )
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    except jwt.InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token: {exc}",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    return OIDCUser(
        sub=claims["sub"],
        email=claims.get("email", ""),
        name=claims.get("name", ""),
        groups=claims.get("groups", []),
        raw_claims=claims,
    )


def _mock_user() -> OIDCUser:
    """Return a synthetic dev user — only used when DEV_MODE_SKIP_AUTH is True."""
    return OIDCUser(
        sub="dev-user-001",
        email="dev@example.com",
        name="Dev User",
        groups=["developers"],
        raw_claims={"sub": "dev-user-001", "email": "dev@example.com", "dev_mode": True},
    )


async def require_oidc_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> OIDCUser:
    """
    FastAPI dependency — resolve and validate the Bearer token.

    * If ``DEV_MODE_SKIP_AUTH=true``: returns a mock user (no Authentik needed).
    * If ``AUTHENTIK_ISSUER_URL`` is set: validates against Authentik JWKS.
    * Otherwise: raises 401 (OIDC not configured).
    """
    if settings.DEV_MODE_SKIP_AUTH:
        logger.warning(
            "DEV_MODE_SKIP_AUTH is enabled — returning mock user. NEVER use in production."
        )
        return _mock_user()

    if not settings.AUTHENTIK_ISSUER_URL:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=(
                "OIDC authentication is not configured. "
                "Set AUTHENTIK_ISSUER_URL or enable DEV_MODE_SKIP_AUTH for local development."
            ),
            headers={"WWW-Authenticate": "Bearer"},
        )

    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Bearer token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return _decode_token(credentials.credentials)
