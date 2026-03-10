import time
import random
from typing import Optional

import httpx

from crawler.fetch.engine import FetchConfig, FetchResult, FetchStrategy

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:125.0) Gecko/20100101 Firefox/125.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
]

DEFAULT_HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "DNT": "1",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
}


class HttpxFetcher:
    def __init__(self):
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                follow_redirects=True,
                timeout=httpx.Timeout(30.0),
                limits=httpx.Limits(max_connections=100, max_keepalive_connections=20),
            )
        return self._client

    async def fetch(self, url: str, config: FetchConfig) -> FetchResult:
        client = await self._get_client()

        headers = {**DEFAULT_HEADERS, **config.headers}
        headers["User-Agent"] = random.choice(USER_AGENTS)

        timeout = httpx.Timeout(config.timeout / 1000)
        start = time.monotonic()

        response = await client.get(url, headers=headers, timeout=timeout)

        elapsed = (time.monotonic() - start) * 1000

        return FetchResult(
            html=response.text,
            url=str(response.url),
            status_code=response.status_code,
            strategy=FetchStrategy.HTTPX,
            response_headers=dict(response.headers),
            elapsed_ms=elapsed,
        )

    async def close(self):
        if self._client:
            await self._client.aclose()
            self._client = None
