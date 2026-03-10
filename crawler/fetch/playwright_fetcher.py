import time
from typing import Optional

from playwright.async_api import async_playwright, Browser

from crawler.fetch.engine import FetchConfig, FetchResult, FetchStrategy


class PlaywrightFetcher:
    def __init__(self):
        self._playwright = None
        self._browser: Optional[Browser] = None

    async def _ensure_browser(self) -> Browser:
        if self._browser is None:
            self._playwright = await async_playwright().start()
            self._browser = await self._playwright.chromium.launch(
                headless=True,
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                ],
            )
        return self._browser

    async def fetch(self, url: str, config: FetchConfig) -> FetchResult:
        browser = await self._ensure_browser()
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
            viewport={"width": 1920, "height": 1080},
            locale="en-US",
        )
        page = await context.new_page()

        start = time.monotonic()
        try:
            response = await page.goto(
                url,
                wait_until="networkidle",
                timeout=config.timeout,
            )

            if config.wait_for:
                await page.wait_for_selector(config.wait_for, timeout=config.timeout)

            html = await page.content()
            status_code = response.status if response else 0

            screenshot = None
            if config.include_screenshot:
                screenshot = await page.screenshot(full_page=True)

            elapsed = (time.monotonic() - start) * 1000

            return FetchResult(
                html=html,
                url=page.url,
                status_code=status_code,
                strategy=FetchStrategy.PLAYWRIGHT,
                screenshot=screenshot,
                elapsed_ms=elapsed,
            )
        finally:
            await context.close()

    async def close(self):
        if self._browser:
            await self._browser.close()
            self._browser = None
        if self._playwright:
            await self._playwright.stop()
            self._playwright = None
