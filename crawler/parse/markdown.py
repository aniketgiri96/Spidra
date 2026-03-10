import re
from typing import Optional

from markdownify import markdownify as md

from crawler.parse.extractor import ContentExtractor


class MarkdownConverter:
    def __init__(self):
        self.content_extractor = ContentExtractor()

    def convert(self, html: str, url: Optional[str] = None, extract_main: bool = True) -> str:
        if extract_main:
            extracted = self.content_extractor.extract(html, url)
            source_html = extracted.content_html
        else:
            source_html = html

        markdown = md(
            source_html,
            heading_style="ATX",
            bullets="-",
            strip=["img", "script", "style", "nav", "footer", "header"],
            convert=["p", "h1", "h2", "h3", "h4", "h5", "h6", "a", "ul", "ol", "li",
                     "table", "thead", "tbody", "tr", "th", "td", "blockquote",
                     "code", "pre", "strong", "em", "br"],
        )

        markdown = self._clean(markdown)
        return markdown

    def _clean(self, text: str) -> str:
        text = re.sub(r"\n{3,}", "\n\n", text)
        text = "\n".join(line.rstrip() for line in text.split("\n"))
        text = text.strip()
        return text
