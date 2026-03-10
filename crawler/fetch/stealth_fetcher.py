import time
import random
from typing import Optional

from playwright.async_api import async_playwright, Browser

from crawler.fetch.engine import FetchConfig, FetchResult, FetchStrategy
from crawler.antibot.fingerprint import FingerprintManager, apply_fingerprint


class StealthFetcher:
    def __init__(self, proxy_manager=None):
        self._playwright = None
        self._browser: Optional[Browser] = None
        self.proxy_manager = proxy_manager
        self.fingerprint_manager = FingerprintManager()

    async def _ensure_browser(self, proxy: Optional[dict] = None) -> Browser:
        if self._browser:
            await self._browser.close()
            self._browser = None

        self._playwright = self._playwright or await async_playwright().start()

        launch_args = {
            "headless": True,
            "args": [
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--disable-web-security",
            ],
        }
        if proxy:
            launch_args["proxy"] = proxy

        self._browser = await self._playwright.chromium.launch(**launch_args)
        return self._browser

    async def fetch(self, url: str, config: FetchConfig) -> FetchResult:
        proxy = None
        if self.proxy_manager:
            proxy = self.proxy_manager.get_next()

        browser = await self._ensure_browser(proxy)
        fingerprint = self.fingerprint_manager.get_random()

        context = await browser.new_context(
            user_agent=fingerprint["user_agent"],
            viewport={"width": fingerprint["viewport"]["width"], "height": fingerprint["viewport"]["height"]},
            locale=fingerprint["locale"],
            timezone_id=fingerprint["timezone"],
            color_scheme="light",
        )

        page = await context.new_page()

        # Apply stealth patches
        try:
            from playwright_stealth import stealth_async
            await stealth_async(page)
        except ImportError:
            pass

        await apply_fingerprint(page, fingerprint)

        start = time.monotonic()
        try:
            # Random delay to mimic human behavior
            await page.wait_for_timeout(random.randint(500, 2000))

            response = await page.goto(
                url,
                wait_until="networkidle",
                timeout=config.timeout,
            )

            # Simulate human-like scrolling
            await page.evaluate("window.scrollBy(0, window.innerHeight * 0.3)")
            await page.wait_for_timeout(random.randint(300, 800))
            await page.evaluate("window.scrollBy(0, window.innerHeight * 0.5)")
            await page.wait_for_timeout(random.randint(200, 500))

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
                strategy=FetchStrategy.STEALTH,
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
