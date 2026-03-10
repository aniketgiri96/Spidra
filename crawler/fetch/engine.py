import structlog
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

logger = structlog.get_logger()


class FetchStrategy(str, Enum):
    HTTPX = "httpx"
    PLAYWRIGHT = "playwright"
    STEALTH = "stealth"


@dataclass
class FetchConfig:
    timeout: int = 30000
    wait_for: Optional[str] = None
    headers: dict = field(default_factory=dict)
    force_strategy: Optional[FetchStrategy] = None
    include_screenshot: bool = False


@dataclass
class FetchResult:
    html: str
    url: str
    status_code: int
    strategy: FetchStrategy
    screenshot: Optional[bytes] = None
    response_headers: dict = field(default_factory=dict)
    elapsed_ms: float = 0


class FetchEngine:
    def __init__(self, proxy_manager=None):
        from crawler.fetch.httpx_fetcher import HttpxFetcher
        from crawler.fetch.playwright_fetcher import PlaywrightFetcher
        from crawler.fetch.stealth_fetcher import StealthFetcher
        from crawler.antibot.detector import BotDetector

        self.httpx_fetcher = HttpxFetcher()
        self.playwright_fetcher = PlaywrightFetcher()
        self.stealth_fetcher = StealthFetcher(proxy_manager=proxy_manager)
        self.bot_detector = BotDetector()

    async def fetch(self, url: str, config: Optional[FetchConfig] = None) -> FetchResult:
        config = config or FetchConfig()

        if config.force_strategy:
            return await self._fetch_with_strategy(url, config, config.force_strategy)

        # Strategy 1: httpx (fast, cheap)
        try:
            result = await self.httpx_fetcher.fetch(url, config)
            if self._is_good_result(result):
                logger.info("fetch.success", url=url, strategy="httpx")
                return result
            logger.info("fetch.escalating", url=url, from_strategy="httpx", reason="low_quality")
        except Exception as e:
            logger.warning("fetch.httpx_failed", url=url, error=str(e))

        # Strategy 2: Playwright (JS rendering)
        try:
            result = await self.playwright_fetcher.fetch(url, config)
            if self._is_good_result(result):
                logger.info("fetch.success", url=url, strategy="playwright")
                return result
            logger.info("fetch.escalating", url=url, from_strategy="playwright", reason="low_quality")
        except Exception as e:
            logger.warning("fetch.playwright_failed", url=url, error=str(e))

        # Strategy 3: Stealth (anti-bot + proxy)
        logger.info("fetch.stealth_attempt", url=url)
        result = await self.stealth_fetcher.fetch(url, config)
        logger.info("fetch.success", url=url, strategy="stealth")
        return result

    async def _fetch_with_strategy(
        self, url: str, config: FetchConfig, strategy: FetchStrategy
    ) -> FetchResult:
        if strategy == FetchStrategy.HTTPX:
            return await self.httpx_fetcher.fetch(url, config)
        elif strategy == FetchStrategy.PLAYWRIGHT:
            return await self.playwright_fetcher.fetch(url, config)
        else:
            return await self.stealth_fetcher.fetch(url, config)

    def _is_good_result(self, result: FetchResult) -> bool:
        if result.status_code in (403, 429, 503):
            return False
        if not result.html or len(result.html.strip()) < 500:
            return False
        if self.bot_detector.is_blocked(result.html):
            return False
        return True

    async def close(self):
        await self.playwright_fetcher.close()
        await self.stealth_fetcher.close()
