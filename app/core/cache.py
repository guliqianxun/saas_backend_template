"""
Redis-backed cache with silent degradation.
Falls back gracefully if Redis is unavailable.
"""
import logging
from typing import Optional

import redis.asyncio as aioredis

from app.core.config import settings

logger = logging.getLogger(__name__)


class RedisCache:
    """Async Redis cache with silent degradation."""

    def __init__(self):
        self._redis: Optional[aioredis.Redis] = None
        self._available = False
        self._prefix = "cache:"
        self._ttl = 60 * 60 * 24 * 7  # 7 days

    async def connect(self):
        """Attempt to connect to Redis. Non-blocking on failure."""
        try:
            self._redis = aioredis.from_url(
                settings.REDIS_URL,
                decode_responses=True,
                socket_connect_timeout=3,
            )
            await self._redis.ping()
            self._available = True
            logger.info(f"Redis cache connected: {settings.REDIS_URL}")
        except Exception as e:
            self._available = False
            logger.warning(f"Redis unavailable, cache disabled: {e}")

    async def get(self, key: str) -> Optional[str]:
        if not self._available:
            return None
        try:
            return await self._redis.get(f"{self._prefix}{key}")
        except Exception as e:
            logger.warning(f"Redis GET failed: {e}")
            return None

    async def set(self, key: str, value: str, ttl: Optional[int] = None):
        if not self._available:
            return
        try:
            await self._redis.set(f"{self._prefix}{key}", value, ex=ttl or self._ttl)
        except Exception as e:
            logger.warning(f"Redis SET failed: {e}")

    async def delete(self, key: str):
        if not self._available:
            return
        try:
            await self._redis.delete(f"{self._prefix}{key}")
        except Exception as e:
            logger.warning(f"Redis DELETE failed: {e}")

    async def close(self):
        if self._redis:
            await self._redis.close()

    @property
    def is_available(self) -> bool:
        return self._available


redis_cache = RedisCache()
