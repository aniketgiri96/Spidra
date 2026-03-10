import hashlib
from typing import Optional

import redis.asyncio as aioredis


class ContentDeduplicator:
    def __init__(self, redis_client: aioredis.Redis, prefix: str = "dedup"):
        self.redis = redis_client
        self.prefix = prefix

    @staticmethod
    def compute_hash(content: str) -> str:
        return hashlib.sha256(content.encode("utf-8")).hexdigest()

    async def is_duplicate(self, url: str, content: str, job_id: Optional[str] = None) -> bool:
        content_hash = self.compute_hash(content)
        key = f"{self.prefix}:{job_id or 'global'}:{url}"

        existing = await self.redis.get(key)
        if existing and existing == content_hash:
            return True

        await self.redis.set(key, content_hash, ex=86400 * 7)  # 7 days TTL
        return False

    async def has_changed(self, url: str, content: str) -> bool:
        content_hash = self.compute_hash(content)
        key = f"{self.prefix}:delta:{url}"

        existing = await self.redis.get(key)
        if existing == content_hash:
            return False

        await self.redis.set(key, content_hash, ex=86400 * 30)  # 30 days TTL
        return True
