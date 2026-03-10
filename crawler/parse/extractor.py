from dataclasses import dataclass
from typing import Optional

from readability import Document


@dataclass
class ExtractedContent:
    title: str
    content_html: str
    short_title: str
    length: int


class ContentExtractor:
    def extract(self, html: str, url: Optional[str] = None) -> ExtractedContent:
        doc = Document(html, url=url)
        content_html = doc.summary(html_partial=True)

        return ExtractedContent(
            title=doc.title(),
            content_html=content_html,
            short_title=doc.short_title(),
            length=len(content_html),
        )
