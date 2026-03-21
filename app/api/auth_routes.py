"""
OIDC / Authentik auth routes.

Routes
------
GET /me  — returns the identity from the validated Authentik access token.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.core.oidc import OIDCUser, require_oidc_user

router = APIRouter(tags=["oidc-auth"])


class MeResponse(BaseModel):
    sub: str
    email: str
    name: str
    groups: list[str]


@router.get(
    "/me",
    response_model=MeResponse,
    summary="Current user identity (OIDC)",
    description=(
        "Returns the identity extracted from the validated Authentik Bearer token. "
        "Requires a valid access token issued by Authentik. "
        "In dev mode (DEV_MODE_SKIP_AUTH=true), returns a synthetic user."
    ),
)
async def get_me(user: OIDCUser = Depends(require_oidc_user)) -> MeResponse:
    return MeResponse(
        sub=user.sub,
        email=user.email,
        name=user.name,
        groups=user.groups,
    )
