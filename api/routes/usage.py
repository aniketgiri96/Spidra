from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from api.auth.middleware import get_current_user
from db.models import User, UsageLog
from db.session import get_db

router = APIRouter()


@router.get("/usage")
async def get_usage(
    days: int = Query(30, ge=1, le=365),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    since = datetime.utcnow() - timedelta(days=days)

    total_result = await db.execute(
        select(func.sum(UsageLog.credits_used))
        .where(UsageLog.user_id == user.id, UsageLog.created_at >= since)
    )
    total_credits = total_result.scalar() or 0

    by_endpoint = await db.execute(
        select(UsageLog.endpoint, func.sum(UsageLog.credits_used), func.count())
        .where(UsageLog.user_id == user.id, UsageLog.created_at >= since)
        .group_by(UsageLog.endpoint)
    )
    endpoint_breakdown = [
        {"endpoint": row[0], "credits": row[1], "requests": row[2]}
        for row in by_endpoint.all()
    ]

    daily = await db.execute(
        select(
            func.date_trunc("day", UsageLog.created_at).label("date"),
            func.sum(UsageLog.credits_used),
            func.count(),
        )
        .where(UsageLog.user_id == user.id, UsageLog.created_at >= since)
        .group_by("date")
        .order_by("date")
    )
    daily_breakdown = [
        {"date": str(row[0]), "credits": row[1], "requests": row[2]}
        for row in daily.all()
    ]

    return {
        "plan": user.plan,
        "credits_remaining": user.credits_remaining,
        "period_days": days,
        "total_credits_used": total_credits,
        "by_endpoint": endpoint_breakdown,
        "daily": daily_breakdown,
    }
