import pytest
from crawler.fetch.engine import FetchEngine, FetchConfig, FetchStrategy


@pytest.fixture
def engine():
    return FetchEngine()


class TestHttpxFetcher:
    @pytest.mark.asyncio
    async def test_fetch_simple_page(self, engine):
        result = await engine.fetch(
            "https://example.com",
            FetchConfig(force_strategy=FetchStrategy.HTTPX),
        )
        assert result.status_code == 200
        assert result.strategy == FetchStrategy.HTTPX
        assert len(result.html) > 0
        await engine.close()

    @pytest.mark.asyncio
    async def test_fetch_with_redirect(self, engine):
        result = await engine.fetch(
            "http://example.com",
            FetchConfig(force_strategy=FetchStrategy.HTTPX),
        )
        assert result.status_code == 200
        await engine.close()


class TestFetchCascade:
    @pytest.mark.asyncio
    async def test_cascade_starts_with_httpx(self, engine):
        result = await engine.fetch("https://example.com")
        assert result.strategy == FetchStrategy.HTTPX
        await engine.close()


class TestMarkdownConverter:
    def test_basic_html_to_markdown(self):
        from crawler.parse.markdown import MarkdownConverter
        converter = MarkdownConverter()
        html = "<html><body><h1>Title</h1><p>Hello world</p></body></html>"
        md = converter.convert(html, extract_main=False)
        assert "Title" in md
        assert "Hello world" in md


class TestBotDetector:
    def test_detects_cloudflare(self):
        from crawler.antibot.detector import BotDetector
        detector = BotDetector()
        html = "<html><body>Just a moment... Checking your browser</body></html>"
        assert detector.is_blocked(html) is True

    def test_passes_clean_html(self):
        from crawler.antibot.detector import BotDetector
        detector = BotDetector()
        html = "<html><body><h1>Welcome</h1><p>This is a real page with enough content. " * 20 + "</p></body></html>"
        assert detector.is_blocked(html) is False


class TestLinkExtractor:
    def test_extracts_same_domain_links(self):
        from crawler.crawl.link_extractor import LinkExtractor
        extractor = LinkExtractor(base_url="https://example.com")
        html = """
        <html><body>
        <a href="/page1">Page 1</a>
        <a href="https://example.com/page2">Page 2</a>
        <a href="https://other.com/page3">External</a>
        <a href="mailto:test@example.com">Email</a>
        </body></html>
        """
        links = extractor.extract(html)
        assert "https://example.com/page1" in links
        assert "https://example.com/page2" in links
        assert "https://other.com/page3" not in links


class TestContentDeduplicator:
    def test_compute_hash(self):
        from crawler.parse.deduplicator import ContentDeduplicator
        h1 = ContentDeduplicator.compute_hash("hello world")
        h2 = ContentDeduplicator.compute_hash("hello world")
        h3 = ContentDeduplicator.compute_hash("different content")
        assert h1 == h2
        assert h1 != h3


class TestSchemaValidator:
    def test_validates_simple_object(self):
        from extraction.schema_validator import SchemaValidator
        validator = SchemaValidator()
        schema = {
            "type": "object",
            "properties": {"name": {"type": "string"}, "age": {"type": "integer"}},
            "required": ["name"],
        }
        is_valid, errors = validator.validate({"name": "John", "age": 30}, schema)
        assert is_valid

    def test_detects_missing_required(self):
        from extraction.schema_validator import SchemaValidator
        validator = SchemaValidator()
        schema = {
            "type": "object",
            "properties": {"name": {"type": "string"}},
            "required": ["name"],
        }
        is_valid, errors = validator.validate({}, schema)
        assert not is_valid
        assert len(errors) > 0
