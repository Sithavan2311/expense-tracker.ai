import json
import time
from typing import Any

import redis.asyncio as aioredis
from redis.exceptions import RedisError

from app.core.config import get_settings
from app.core.logging import logger


class CacheService:
    """
    Async cache & token-revocation store.
    Uses Redis when REDIS_URL is configured; falls back to an in-memory TTL store otherwise.
    """

    def __init__(self) -> None:
        self._memory: dict[str, tuple[float, str]] = {}
        self._redis: aioredis.Redis | None = None
        self._redis_url_checked: str | None = None

    def _get_redis(self) -> aioredis.Redis | None:
        settings = get_settings()
        if not settings.REDIS_URL:
            return None
        if self._redis is None or self._redis_url_checked != settings.REDIS_URL:
            self._redis = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
            self._redis_url_checked = settings.REDIS_URL
        return self._redis

    async def get_json(self, key: str) -> Any | None:
        client = self._get_redis()
        if client is not None:
            try:
                raw = await client.get(key)
                return json.loads(raw) if raw is not None else None
            except (RedisError, json.JSONDecodeError, OSError, TimeoutError) as exc:
                logger.warning('Redis GET failed (%s); falling back to memory.', type(exc).__name__)

        entry = self._memory.get(key)
        if not entry:
            return None
        expires_at, raw = entry
        if time.monotonic() > expires_at:
            self._memory.pop(key, None)
            return None
        return json.loads(raw)

    async def set_json(self, key: str, value: Any, ttl_seconds: int = 60) -> None:
        raw = json.dumps(value, default=str)
        client = self._get_redis()
        if client is not None:
            try:
                await client.setex(key, ttl_seconds, raw)
                return
            except (RedisError, json.JSONDecodeError, OSError, TimeoutError) as exc:
                logger.warning('Redis SETEX failed (%s); falling back to memory.', type(exc).__name__)

        self._memory[key] = (time.monotonic() + ttl_seconds, raw)

    async def delete(self, key: str) -> None:
        self._memory.pop(key, None)
        client = self._get_redis()
        if client is not None:
            try:
                await client.delete(key)
            except (RedisError, json.JSONDecodeError, OSError, TimeoutError) as exc:
                logger.warning('Redis DELETE failed (%s).', type(exc).__name__)

    async def delete_prefix(self, prefix: str) -> None:
        for k in [key for key in self._memory if key.startswith(prefix)]:
            self._memory.pop(k, None)
        client = self._get_redis()
        if client is not None:
            try:
                keys = [k async for k in client.scan_iter(match=f'{prefix}*')]
                if keys:
                    await client.delete(*keys)
            except (RedisError, json.JSONDecodeError, OSError, TimeoutError) as exc:
                logger.warning('Redis prefix delete failed (%s).', type(exc).__name__)

    async def revoke_token(self, jti: str, ttl_seconds: int) -> None:
        await self.set_json(f'revoked_jti:{jti}', {'revoked': True}, ttl_seconds=max(1, ttl_seconds))

    async def is_token_revoked(self, jti: str) -> bool:
        return (await self.get_json(f'revoked_jti:{jti}')) is not None

    def clear_memory(self) -> None:
        self._memory.clear()


cache = CacheService()
