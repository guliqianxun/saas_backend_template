"""
FastAPI Users integration - User model, auth backend, and route factories.

Implements JWT bearer authentication using a custom SQLModel async adapter
compatible with fastapi-users v15+.
"""

import uuid
from typing import Any, Optional

from fastapi import Depends
from fastapi_users import BaseUserManager, FastAPIUsers, UUIDIDMixin, schemas
from fastapi_users.authentication import (
    AuthenticationBackend,
    BearerTransport,
    JWTStrategy,
)
from fastapi_users.db import BaseUserDatabase
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import Field, SQLModel, select

from app.core.config import settings
from app.db.engine import async_session


class User(SQLModel, table=True):
    __tablename__ = "user"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    email: str = Field(unique=True, index=True, max_length=320)
    hashed_password: str = Field(max_length=1024)
    is_active: bool = Field(default=True)
    is_superuser: bool = Field(default=False)
    is_verified: bool = Field(default=False)

    nickname: Optional[str] = Field(default=None, max_length=100)
    quota: int = Field(default=100000)
    organization: Optional[str] = Field(default=None, max_length=200)


class UserRead(schemas.BaseUser[uuid.UUID]):
    nickname: Optional[str] = None
    quota: int = 100000
    organization: Optional[str] = None


class UserCreate(schemas.BaseUserCreate):
    nickname: Optional[str] = None
    organization: Optional[str] = None


class UserUpdate(schemas.BaseUserUpdate):
    nickname: Optional[str] = None
    quota: Optional[int] = None
    organization: Optional[str] = None


class SQLModelUserDatabase(BaseUserDatabase[User, uuid.UUID]):
    """Async SQLModel/SQLAlchemy adapter for fastapi-users v15+."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, id: uuid.UUID) -> Optional[User]:
        return await self.session.get(User, id)

    async def get_by_email(self, email: str) -> Optional[User]:
        result = await self.session.execute(
            select(User).where(User.email == email)
        )
        return result.scalars().first()

    async def create(self, create_dict: dict[str, Any]) -> User:
        user = User(**create_dict)
        self.session.add(user)
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def update(self, user: User, update_dict: dict[str, Any]) -> User:
        for key, value in update_dict.items():
            setattr(user, key, value)
        self.session.add(user)
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def delete(self, user: User) -> None:
        await self.session.delete(user)
        await self.session.commit()


async def get_user_db():
    async with async_session() as session:
        yield SQLModelUserDatabase(session)


class UserManager(UUIDIDMixin, BaseUserManager[User, uuid.UUID]):
    reset_password_token_secret = settings.JWT_SECRET
    verification_token_secret = settings.JWT_SECRET

    async def on_after_register(self, user: User, request: Any = None) -> None:
        """Auto-promote the first registered user to superuser."""
        session = self.user_db.session
        result = await session.execute(
            select(User).where(User.is_superuser == True)  # noqa: E712
        )
        if result.scalars().first() is None:
            user.is_superuser = True
            user.is_verified = True
            session.add(user)
            await session.commit()


async def get_user_manager(user_db=Depends(get_user_db)):
    yield UserManager(user_db)


bearer_transport = BearerTransport(tokenUrl="/api/v1/auth/login")


def get_jwt_strategy() -> JWTStrategy:
    return JWTStrategy(secret=settings.JWT_SECRET, lifetime_seconds=3600 * 24)


auth_backend = AuthenticationBackend(
    name="jwt",
    transport=bearer_transport,
    get_strategy=get_jwt_strategy,
)

fastapi_users = FastAPIUsers[User, uuid.UUID](get_user_manager, [auth_backend])

current_active_user = fastapi_users.current_user(active=True)
current_superuser = fastapi_users.current_user(active=True, superuser=True)
