import re
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup


class LinkExtractor:
    def __init__(self, base_url: str, include_patterns: list[str] = None, exclude_patterns: list[str] = None):
        self.base_url = base_url
        parsed = urlparse(base_url)
        self.base_domain = parsed.netloc
        self.include_patterns = [re.compile(p) for p in (include_patterns or [])]
        self.exclude_patterns = [re.compile(p) for p in (exclude_patterns or [])]

    def extract(self, html: str) -> list[str]:
        soup = BeautifulSoup(html, "html.parser")
        links = set()

        for tag in soup.find_all("a", href=True):
            href = tag["href"].strip()
            if not href or href.startswith(("#", "javascript:", "mailto:", "tel:")):
                continue

            absolute = urljoin(self.base_url, href)
            parsed = urlparse(absolute)

            if parsed.netloc != self.base_domain:
                continue

            clean = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
            if parsed.query:
                clean += f"?{parsed.query}"

            path_lower = parsed.path.lower()
            skip_exts = (".pdf", ".jpg", ".jpeg", ".png", ".gif", ".svg", ".css", ".js",
                        ".zip", ".tar", ".gz", ".mp4", ".mp3", ".wav", ".ico", ".woff",
                        ".woff2", ".ttf", ".eot")
            if any(path_lower.endswith(ext) for ext in skip_exts):
                continue

            if self.include_patterns:
                if not any(p.search(parsed.path) for p in self.include_patterns):
                    continue

            if self.exclude_patterns:
                if any(p.search(parsed.path) for p in self.exclude_patterns):
                    continue

            links.add(clean)

        return sorted(links)
