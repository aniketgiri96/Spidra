from typing import Optional

from mcp.server.fastmcp import FastMCP

from crawler.fetch.engine import FetchEngine, FetchConfig
from crawler.parse.markdown import MarkdownConverter
from crawler.crawl.link_extractor import LinkExtractor

mcp = FastMCP("Spidra", description="Turn any website into clean, structured data for AI pipelines")
markdown_converter = MarkdownConverter()


@mcp.tool()
async def scrape_url(
    url: str,
    formats: list[str] = ["markdown"],
    wait_for: Optional[str] = None,
    timeout: int = 30000,
    extract_main_content: bool = True,
) -> dict:
    """Scrape a URL and return clean markdown or HTML content.

    Args:
        url: The URL to scrape
        formats: Output formats - 'markdown' and/or 'html'
        wait_for: CSS selector to wait for before extracting content
        timeout: Request timeout in milliseconds
        extract_main_content: Whether to extract only main content (removes nav/footer)
    """
    config = FetchConfig(timeout=timeout, wait_for=wait_for)
    engine = FetchEngine()

    try:
        result = await engine.fetch(url, config)
        response = {
            "success": True,
            "url": result.url,
            "status_code": result.status_code,
            "strategy": result.strategy.value,
        }

        if "markdown" in formats:
            response["markdown"] = markdown_converter.convert(
                result.html, url=result.url, extract_main=extract_main_content
            )
        if "html" in formats:
            response["html"] = result.html

        return response
    except Exception as e:
        return {"success": False, "error": str(e)}
    finally:
        await engine.close()


@mcp.tool()
async def map_site(
    url: str,
    max_links: int = 200,
    include_paths: list[str] = [],
    exclude_paths: list[str] = [],
) -> dict:
    """Discover all URLs on a website by extracting links from the page.

    Args:
        url: The URL to map
        max_links: Maximum number of links to return
        include_paths: Only include URLs matching these patterns
        exclude_paths: Exclude URLs matching these patterns
    """
    engine = FetchEngine()
    try:
        result = await engine.fetch(url)
        extractor = LinkExtractor(
            base_url=url, include_patterns=include_paths, exclude_patterns=exclude_paths,
        )
        links = extractor.extract(result.html)[:max_links]
        return {"success": True, "url": url, "links": links, "total": len(links)}
    except Exception as e:
        return {"success": False, "error": str(e)}
    finally:
        await engine.close()


@mcp.tool()
async def extract_structured(
    url: str,
    schema: dict,
    timeout: int = 30000,
) -> dict:
    """Scrape a URL and extract structured data using LLM according to a JSON schema.

    Args:
        url: The URL to scrape
        schema: JSON schema describing the data structure to extract
        timeout: Request timeout in milliseconds
    """
    from api.config import get_settings
    from extraction.extractor import LLMExtractor

    settings = get_settings()
    engine = FetchEngine()
    extractor = LLMExtractor(api_key=settings.anthropic_api_key)

    try:
        result = await engine.fetch(url, FetchConfig(timeout=timeout))
        markdown = markdown_converter.convert(result.html, url=result.url)
        data = await extractor.extract(markdown, schema)
        return {"success": True, "url": url, "data": data}
    except Exception as e:
        return {"success": False, "error": str(e)}
    finally:
        await engine.close()


def main():
    mcp.run()


if __name__ == "__main__":
    main()
