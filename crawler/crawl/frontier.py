from typing import Optional
import redis.asyncio as aioredis


class URLFrontier:
    def __init__(self, redis_client: aioredis.Redis, job_id: str):
        self.redis = redis_client
        self.job_id = job_id
        self.queue_key = f"frontier:queue:{job_id}"
        self.visited_key = f"frontier:visited:{job_id}"
        self.depth_key = f"frontier:depth:{job_id}"

    async def add(self, url: str, depth: int = 0) -> bool:
        if await self.redis.sismember(self.visited_key, url):
            return False
        await self.redis.zadd(self.queue_key, {url: depth})
        await self.redis.hset(self.depth_key, url, depth)
        return True

    async def add_many(self, urls: list[str], depth: int = 0) -> int:
        added = 0
        for url in urls:
            if await self.add(url, depth):
                added += 1
        return added

    async def pop(self) -> Optional[tuple[str, int]]:
        results = await self.redis.zpopmin(self.queue_key, 1)
        if not results:
            return None
        url, _ = results[0]
        if isinstance(url, bytes):
            url = url.decode()
        depth = await self.redis.hget(self.depth_key, url)
        depth = int(depth) if depth else 0
        return url, depth

    async def mark_visited(self, url: str):
        await self.redis.sadd(self.visited_key, url)

    async def is_visited(self, url: str) -> bool:
        return await self.redis.sismember(self.visited_key, url)

    async def queue_size(self) -> int:
        return await self.redis.zcard(self.queue_key)

    async def visited_count(self) -> int:
        return await self.redis.scard(self.visited_key)

    async def cleanup(self):
        await self.redis.delete(self.queue_key, self.visited_key, self.depth_key)
