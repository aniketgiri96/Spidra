import asyncio
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from api.auth.middleware import get_current_user
from api.middleware.credits import check_credits, deduct_credits
from crawler.fetch.engine import FetchEngine, FetchConfig
from crawler.parse.markdown import MarkdownConverter
from db.models import User

router = APIRouter()
markdown_converter = MarkdownConverter()


class BatchRequest(BaseModel):
    urls: list[str]
    formats: list[str] = ["markdown"]
    timeout: int = 30000
    extract_schema: Optional[dict] = None


class BatchResultItem(BaseModel):
    url: str
    success: bool
    markdown: Optional[str] = None
    error: Optional[str] = None
    metadata: dict = {}


class BatchResponse(BaseModel):
    success: bool
    total: int
    completed: int
    results: list[BatchResultItem]


@router.post("/batch", response_model=BatchResponse)
async def batch_scrape(
    request: BatchRequest,
    user: User = Depends(get_current_user),
):
    if len(request.urls) > 100:
        raise HTTPException(status_code=400, detail="Maximum 100 URLs per batch")

    await check_credits(user, "/batch", count=len(request.urls))

    engine = FetchEngine()
    results = []

    try:
        semaphore = asyncio.Semaphore(10)

        async def process_url(url: str) -> BatchResultItem:
            async with semaphore:
                try:
                    config = FetchConfig(timeout=request.timeout)
                    result = await engine.fetch(url, config)
                    markdown = markdown_converter.convert(result.html, url=result.url)
                    return BatchResultItem(
                        url=url, success=True, markdown=markdown,
                        metadata={
                            "status_code": result.status_code,
                            "strategy": result.strategy.value,
                            "elapsed_ms": result.elapsed_ms,
                        },
                    )
                except Exception as e:
                    return BatchResultItem(url=url, success=False, error=str(e))

        tasks = [process_url(url) for url in request.urls]
        results = await asyncio.gather(*tasks)
    finally:
        await engine.close()

    completed = sum(1 for r in results if r.success)
    await deduct_credits(user.id, completed, "/batch")

    return BatchResponse(success=True, total=len(request.urls), completed=completed, results=results)
