from fastapi import HTTPException
from sqlalchemy import update

from db.models import User, UsageLog
from db.session import async_session_factory
from api.config import get_settings

ENDPOINT_COSTS = {
    "/scrape": "credits_scrape_httpx",
    "/crawl": "credits_crawl_per_page",
    "/map": "credits_map",
    "/batch": "credits_scrape_httpx",
}


async def check_credits(user: User, endpoint: str, count: int = 1):
    settings = get_settings()
    cost_key = ENDPOINT_COSTS.get(endpoint)
    if not cost_key:
        return 0

    cost_per_unit = getattr(settings, cost_key, 1)
    total_cost = cost_per_unit * count

    if user.credits_remaining < total_cost:
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Insufficient credits",
                "credits_remaining": user.credits_remaining,
                "credits_required": total_cost,
            },
        )
    return total_cost


async def deduct_credits(user_id, credits: int, endpoint: str, url: str = None):
    async with async_session_factory() as db:
        await db.execute(
            update(User)
            .where(User.id == user_id)
            .values(credits_remaining=User.credits_remaining - credits)
        )

        log = UsageLog(
            user_id=user_id,
            endpoint=endpoint,
            credits_used=credits,
            url=url,
            status="success",
        )
        db.add(log)
        await db.commit()
