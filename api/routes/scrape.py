from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from api.auth.middleware import get_current_user
from api.middleware.credits import check_credits, deduct_credits
from api.config import get_settings
from crawler.fetch.engine import FetchEngine, FetchConfig, FetchStrategy
from crawler.parse.markdown import MarkdownConverter
from db.models import User

router = APIRouter()
markdown_converter = MarkdownConverter()


class ScrapeRequest(BaseModel):
    url: str
    formats: list[str] = ["markdown"]
    wait_for: Optional[str] = None
    timeout: int = 30000
    include_screenshot: bool = False
    extract_main_content: bool = True
    force_strategy: Optional[str] = None
    headers: dict = {}


class ScrapeResponse(BaseModel):
    success: bool
    url: str
    markdown: Optional[str] = None
    html: Optional[str] = None
    metadata: dict = {}


@router.post("/scrape", response_model=ScrapeResponse)
async def scrape(
    request: ScrapeRequest,
    user: User = Depends(get_current_user),
):
    await check_credits(user, "/scrape")

    force_strategy = None
    if request.force_strategy:
        force_strategy = FetchStrategy(request.force_strategy)

    config = FetchConfig(
        timeout=request.timeout,
        wait_for=request.wait_for,
        headers=request.headers,
        force_strategy=force_strategy,
        include_screenshot=request.include_screenshot,
    )

    engine = FetchEngine()
    try:
        result = await engine.fetch(request.url, config)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Failed to fetch URL: {str(e)}")
    finally:
        await engine.close()

    settings = get_settings()
    strategy_costs = {
        FetchStrategy.HTTPX: settings.credits_scrape_httpx,
        FetchStrategy.PLAYWRIGHT: settings.credits_scrape_playwright,
        FetchStrategy.STEALTH: settings.credits_scrape_stealth,
    }
    actual_cost = strategy_costs.get(result.strategy, 1)

    response_data = {
        "success": True,
        "url": result.url,
        "metadata": {
            "status_code": result.status_code,
            "strategy": result.strategy.value,
            "elapsed_ms": result.elapsed_ms,
            "credits_used": actual_cost,
        },
    }

    if "markdown" in request.formats:
        response_data["markdown"] = markdown_converter.convert(
            result.html, url=result.url, extract_main=request.extract_main_content
        )

    if "html" in request.formats:
        response_data["html"] = result.html

    await deduct_credits(user.id, actual_cost, "/scrape", url=request.url)

    return ScrapeResponse(**response_data)
