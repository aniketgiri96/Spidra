import uuid
import json
from typing import Optional
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.auth.middleware import get_current_user
from api.middleware.credits import check_credits
from db.models import User, CrawlJob, CrawlResult
from db.session import get_db

router = APIRouter()


class CrawlRequest(BaseModel):
    url: str
    max_pages: int = 50
    max_depth: int = 3
    include_paths: list[str] = []
    exclude_paths: list[str] = []
    webhook_url: Optional[str] = None
    extract_schema: Optional[dict] = None


class CrawlStatusResponse(BaseModel):
    id: str
    url: str
    status: str
    pages_scraped: int
    pages_found: int
    credits_used: int
    created_at: datetime
    completed_at: Optional[datetime] = None
    results: list[dict] = []


@router.post("/crawl")
async def start_crawl(
    request: CrawlRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await check_credits(user, "/crawl", count=request.max_pages)

    job = CrawlJob(
        id=uuid.uuid4(),
        user_id=user.id,
        url=request.url,
        status="pending",
        config=json.dumps({
            "include_paths": request.include_paths,
            "exclude_paths": request.exclude_paths,
            "extract_schema": request.extract_schema,
        }),
        max_pages=request.max_pages,
        max_depth=request.max_depth,
        webhook_url=request.webhook_url,
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)

    from workers.tasks import crawl_task
    crawl_task.delay(str(job.id))

    return {"id": str(job.id), "url": job.url, "status": "pending"}


@router.get("/crawl/{job_id}", response_model=CrawlStatusResponse)
async def get_crawl_status(
    job_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(CrawlJob).where(CrawlJob.id == uuid.UUID(job_id), CrawlJob.user_id == user.id)
    )
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Crawl job not found")

    results_query = await db.execute(
        select(CrawlResult).where(CrawlResult.job_id == job.id).order_by(CrawlResult.created_at)
    )
    results = results_query.scalars().all()

    return CrawlStatusResponse(
        id=str(job.id), url=job.url, status=job.status,
        pages_scraped=job.pages_scraped, pages_found=job.pages_found,
        credits_used=job.credits_used, created_at=job.created_at,
        completed_at=job.completed_at,
        results=[
            {"url": r.url, "markdown": r.markdown[:500] if r.markdown else None,
             "status_code": r.status_code, "strategy": r.strategy_used}
            for r in results
        ],
    )


@router.delete("/crawl/{job_id}")
async def cancel_crawl(
    job_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(CrawlJob).where(CrawlJob.id == uuid.UUID(job_id), CrawlJob.user_id == user.id)
    )
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Crawl job not found")

    if job.status in ("completed", "failed", "cancelled"):
        raise HTTPException(status_code=400, detail=f"Job already {job.status}")

    job.status = "cancelled"
    job.completed_at = datetime.utcnow()
    await db.commit()

    return {"status": "cancelled", "id": str(job.id)}
