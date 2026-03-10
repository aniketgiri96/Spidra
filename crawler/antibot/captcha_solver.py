import asyncio
from typing import Optional

import httpx
import structlog

logger = structlog.get_logger()


class CaptchaSolver:
    def __init__(self, api_key: Optional[str] = None, service: str = "2captcha"):
        self.api_key = api_key
        self.service = service

    async def solve_turnstile(self, site_key: str, page_url: str) -> Optional[str]:
        if not self.api_key:
            logger.warning("captcha.no_api_key", service=self.service)
            return None

        if self.service == "2captcha":
            return await self._solve_2captcha(site_key, page_url)
        return None

    async def _solve_2captcha(self, site_key: str, page_url: str) -> Optional[str]:
        async with httpx.AsyncClient(timeout=120) as client:
            response = await client.post(
                "https://2captcha.com/in.php",
                data={
                    "key": self.api_key,
                    "method": "turnstile",
                    "sitekey": site_key,
                    "pageurl": page_url,
                    "json": 1,
                },
            )
            result = response.json()
            if result.get("status") != 1:
                logger.error("captcha.submit_failed", error=result)
                return None

            task_id = result["request"]

            for _ in range(30):
                await asyncio.sleep(5)
                response = await client.get(
                    "https://2captcha.com/res.php",
                    params={"key": self.api_key, "action": "get", "id": task_id, "json": 1},
                )
                result = response.json()
                if result.get("status") == 1:
                    return result["request"]
                if result.get("request") != "CAPCHA_NOT_READY":
                    logger.error("captcha.solve_failed", error=result)
                    return None

        return None
