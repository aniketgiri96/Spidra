from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from api.auth.middleware import get_current_user
from api.middleware.credits import check_credits, deduct_credits
from crawler.fetch.engine import FetchEngine, FetchConfig
from crawler.crawl.link_extractor import LinkExtractor
from db.models import User

router = APIRouter()


class MapRequest(BaseModel):
    url: str
    include_paths: list[str] = []
    exclude_paths: list[str] = []
    max_links: int = 500


class MapResponse(BaseModel):
    success: bool
    url: str
    links: list[str]
    total: int


@router.post("/map", response_model=MapResponse)
async def map_site(
    request: MapRequest,
    user: User = Depends(get_current_user),
):
    cost = await check_credits(user, "/map")

    engine = FetchEngine()
    try:
        result = await engine.fetch(request.url)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Failed to fetch URL: {str(e)}")
    finally:
        await engine.close()

    extractor = LinkExtractor(
        base_url=request.url,
        include_patterns=request.include_paths,
        exclude_patterns=request.exclude_paths,
    )
    links = extractor.extract(result.html)
    links = links[:request.max_links]

    await deduct_credits(user.id, cost, "/map", url=request.url)

    return MapResponse(success=True, url=request.url, links=links, total=len(links))
