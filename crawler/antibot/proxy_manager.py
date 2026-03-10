import random
import time
from dataclasses import dataclass
from typing import Optional

import structlog

logger = structlog.get_logger()


@dataclass
class ProxyInfo:
    url: str
    username: Optional[str] = None
    password: Optional[str] = None
    success_count: int = 0
    fail_count: int = 0
    last_used: float = 0
    is_healthy: bool = True

    @property
    def success_rate(self) -> float:
        total = self.success_count + self.fail_count
        if total == 0:
            return 1.0
        return self.success_count / total

    def to_playwright_proxy(self) -> dict:
        proxy = {"server": self.url}
        if self.username:
            proxy["username"] = self.username
        if self.password:
            proxy["password"] = self.password
        return proxy


class ProxyManager:
    def __init__(self, proxy_urls: Optional[str] = None):
        self.proxies: list[ProxyInfo] = []
        self._index = 0

        if proxy_urls:
            for url in proxy_urls.split(","):
                url = url.strip()
                if url:
                    self._add_proxy(url)

    def _add_proxy(self, url: str):
        proxy = ProxyInfo(url=url)
        if "@" in url:
            auth_part = url.split("://")[1].split("@")[0]
            if ":" in auth_part:
                proxy.username, proxy.password = auth_part.split(":", 1)
        self.proxies.append(proxy)

    def get_next(self) -> Optional[dict]:
        if not self.proxies:
            return None

        healthy = [p for p in self.proxies if p.is_healthy]
        if not healthy:
            for p in self.proxies:
                p.is_healthy = True
            healthy = self.proxies

        weights = [max(p.success_rate, 0.1) for p in healthy]
        proxy = random.choices(healthy, weights=weights, k=1)[0]
        proxy.last_used = time.time()
        return proxy.to_playwright_proxy()

    def report_success(self, proxy_url: str):
        for p in self.proxies:
            if p.url == proxy_url:
                p.success_count += 1
                break

    def report_failure(self, proxy_url: str):
        for p in self.proxies:
            if p.url == proxy_url:
                p.fail_count += 1
                if p.success_rate < 0.2 and (p.success_count + p.fail_count) > 5:
                    p.is_healthy = False
                    logger.warning("proxy.marked_unhealthy", proxy=proxy_url, success_rate=p.success_rate)
                break

    @property
    def healthy_count(self) -> int:
        return sum(1 for p in self.proxies if p.is_healthy)

    @property
    def total_count(self) -> int:
        return len(self.proxies)

    def get_stats(self) -> dict:
        return {
            "total": self.total_count,
            "healthy": self.healthy_count,
            "proxies": [
                {
                    "url": p.url[:30] + "...",
                    "success_rate": round(p.success_rate, 2),
                    "is_healthy": p.is_healthy,
                }
                for p in self.proxies
            ],
        }
