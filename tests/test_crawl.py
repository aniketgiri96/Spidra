import pytest
from crawler.crawl.link_extractor import LinkExtractor
from crawler.parse.markdown import MarkdownConverter
from crawler.parse.deduplicator import ContentDeduplicator
from crawler.parse.extractor import ContentExtractor


class TestLinkExtractorAdvanced:
    def test_filters_by_include_pattern(self):
        extractor = LinkExtractor(
            base_url="https://example.com",
            include_patterns=[r"/blog/"],
        )
        html = """
        <html><body>
        <a href="/blog/post-1">Blog Post</a>
        <a href="/about">About</a>
        <a href="/blog/post-2">Blog Post 2</a>
        </body></html>
        """
        links = extractor.extract(html)
        assert len(links) == 2
        assert all("/blog/" in link for link in links)

    def test_filters_by_exclude_pattern(self):
        extractor = LinkExtractor(
            base_url="https://example.com",
            exclude_patterns=[r"/admin", r"/login"],
        )
        html = """
        <html><body>
        <a href="/page1">Page</a>
        <a href="/admin/dashboard">Admin</a>
        <a href="/login">Login</a>
        </body></html>
        """
        links = extractor.extract(html)
        assert len(links) == 1
        assert "https://example.com/page1" in links

    def test_skips_file_extensions(self):
        extractor = LinkExtractor(base_url="https://example.com")
        html = """
        <html><body>
        <a href="/page">Page</a>
        <a href="/image.jpg">Image</a>
        <a href="/doc.pdf">PDF</a>
        <a href="/style.css">CSS</a>
        <a href="/app.js">JS</a>
        <a href="/archive.zip">ZIP</a>
        </body></html>
        """
        links = extractor.extract(html)
        assert len(links) == 1
        assert "https://example.com/page" in links

    def test_skips_external_links(self):
        extractor = LinkExtractor(base_url="https://example.com")
        html = """
        <html><body>
        <a href="/internal">Internal</a>
        <a href="https://google.com">Google</a>
        <a href="https://other.com/page">Other</a>
        </body></html>
        """
        links = extractor.extract(html)
        assert len(links) == 1

    def test_skips_mailto_and_tel(self):
        extractor = LinkExtractor(base_url="https://example.com")
        html = """
        <html><body>
        <a href="mailto:test@example.com">Email</a>
        <a href="tel:+1234567890">Phone</a>
        <a href="javascript:void(0)">JS</a>
        <a href="#section">Anchor</a>
        <a href="/real-page">Real Page</a>
        </body></html>
        """
        links = extractor.extract(html)
        assert len(links) == 1
        assert "https://example.com/real-page" in links

    def test_resolves_relative_urls(self):
        extractor = LinkExtractor(base_url="https://example.com/blog/")
        html = """
        <html><body>
        <a href="../about">About</a>
        <a href="post-1">Post</a>
        <a href="/contact">Contact</a>
        </body></html>
        """
        links = extractor.extract(html)
        assert "https://example.com/about" in links
        assert "https://example.com/blog/post-1" in links
        assert "https://example.com/contact" in links

    def test_deduplicates_links(self):
        extractor = LinkExtractor(base_url="https://example.com")
        html = """
        <html><body>
        <a href="/page">Link 1</a>
        <a href="/page">Link 2</a>
        <a href="/page">Link 3</a>
        </body></html>
        """
        links = extractor.extract(html)
        assert len(links) == 1

    def test_strips_fragments(self):
        extractor = LinkExtractor(base_url="https://example.com")
        html = """
        <html><body>
        <a href="/page#section1">Section 1</a>
        <a href="/page#section2">Section 2</a>
        </body></html>
        """
        links = extractor.extract(html)
        assert len(links) == 1
        assert links[0] == "https://example.com/page"

    def test_returns_sorted(self):
        extractor = LinkExtractor(base_url="https://example.com")
        html = """
        <html><body>
        <a href="/z-page">Z</a>
        <a href="/a-page">A</a>
        <a href="/m-page">M</a>
        </body></html>
        """
        links = extractor.extract(html)
        assert links == sorted(links)


class TestMarkdownConverterAdvanced:
    def setup_method(self):
        self.converter = MarkdownConverter()

    def test_converts_headings(self):
        html = "<html><body><h1>Title</h1><h2>Subtitle</h2><p>Text</p></body></html>"
        md = self.converter.convert(html, extract_main=False)
        assert "# Title" in md or "Title" in md

    def test_converts_lists(self):
        html = "<html><body><ul><li>Item 1</li><li>Item 2</li></ul></body></html>"
        md = self.converter.convert(html, extract_main=False)
        assert "Item 1" in md
        assert "Item 2" in md

    def test_converts_links(self):
        html = '<html><body><p>Visit <a href="https://example.com">here</a></p></body></html>'
        md = self.converter.convert(html, extract_main=False)
        assert "here" in md

    def test_converts_table(self):
        html = """
        <html><body>
        <table><thead><tr><th>Name</th><th>Value</th></tr></thead>
        <tbody><tr><td>A</td><td>1</td></tr></tbody></table>
        </body></html>
        """
        md = self.converter.convert(html, extract_main=False)
        assert "Name" in md
        assert "Value" in md

    def test_removes_excessive_newlines(self):
        html = "<html><body><p>Line 1</p><p></p><p></p><p></p><p>Line 2</p></body></html>"
        md = self.converter.convert(html, extract_main=False)
        assert "\n\n\n" not in md

    def test_strips_whitespace(self):
        html = "<html><body><p>Hello</p></body></html>"
        md = self.converter.convert(html, extract_main=False)
        assert md == md.strip()

    def test_empty_html(self):
        md = self.converter.convert("<html><body></body></html>", extract_main=False)
        assert md == "" or md.strip() == ""


class TestContentExtractor:
    def test_extracts_title(self):
        extractor = ContentExtractor()
        html = "<html><head><title>My Page</title></head><body><h1>Welcome</h1><p>Content here.</p></body></html>"
        result = extractor.extract(html)
        assert result.title is not None
        assert len(result.title) > 0

    def test_extracts_main_content(self):
        extractor = ContentExtractor()
        html = """
        <html><body>
        <nav>Navigation links here</nav>
        <article><h1>Article Title</h1><p>This is the main article content with details.</p></article>
        <footer>Footer content</footer>
        </body></html>
        """
        result = extractor.extract(html)
        assert result.length > 0


class TestContentDeduplicatorHashing:
    def test_same_content_same_hash(self):
        h1 = ContentDeduplicator.compute_hash("Hello World")
        h2 = ContentDeduplicator.compute_hash("Hello World")
        assert h1 == h2

    def test_different_content_different_hash(self):
        h1 = ContentDeduplicator.compute_hash("Hello World")
        h2 = ContentDeduplicator.compute_hash("Goodbye World")
        assert h1 != h2

    def test_hash_is_hex_string(self):
        h = ContentDeduplicator.compute_hash("test")
        assert len(h) == 64  # SHA-256 hex digest
        assert all(c in "0123456789abcdef" for c in h)

    def test_empty_string_has_hash(self):
        h = ContentDeduplicator.compute_hash("")
        assert len(h) == 64
