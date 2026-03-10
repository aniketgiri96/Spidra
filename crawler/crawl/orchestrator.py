import json
from datetime import datetime

import structlog
import redis.asyncio as aioredis
from sqlalchemy import select, update

from crawler.fetch.engine import FetchEngine, FetchConfig
from crawler.parse.markdown import MarkdownConverter
from crawler.parse.deduplicator import ContentDeduplicator
from crawler.crawl.frontier import URLFrontier
from crawler.crawl.link_extractor import LinkExtractor
from db.models import CrawlJob, CrawlResult
from db.session import async_session_factory

logger = structlog.get_logger()


class CrawlOrchestrator:
    def __init__(self, redis_url: str):
        self.redis_url = redis_url
        self.markdown_converter = MarkdownConverter()

    async def run(self, job_id: str):
        redis_client = aioredis.from_url(self.redis_url, decode_responses=True)
        engine = FetchEngine()

        try:
            async with async_session_factory() as db:
                result = await db.execute(select(CrawlJob).where(CrawlJob.id == job_id))
                job = result.scalar_one_or_none()
                if not job:
                    logger.error("crawl.job_not_found", job_id=job_id)
                    return

                job.status = "running"
                job.started_at = datetime.utcnow()
                await db.commit()

                config = json.loads(job.config) if job.config else {}
                max_pages = job.max_pages
                max_depth = job.max_depth
                webhook_url = job.webhook_url
                base_url = job.url

            frontier = URLFrontier(redis_client, job_id)
            deduplicator = ContentDeduplicator(redis_client)

            await frontier.add(base_url, depth=0)

            pages_scraped = 0
            while pages_scraped < max_pages:
                async with async_session_factory() as db:
                    result = await db.execute(select(CrawlJob.status).where(CrawlJob.id == job_id))
                    status = result.scalar()
                    if status == "cancelled":
                        logger.info("crawl.cancelled", job_id=job_id)
                        return

                next_item = await frontier.pop()
                if not next_item:
                    break

                url, depth = next_item
                if depth > max_depth:
                    continue

                await frontier.mark_visited(url)

                try:
                    fetch_result = await engine.fetch(url, FetchConfig(timeout=30000))
                    markdown = self.markdown_converter.convert(fetch_result.html, url=url)

                    is_dup = await deduplicator.is_duplicate(url, markdown, job_id=job_id)
                    if is_dup:
                        continue

                    async with async_session_factory() as db:
                        crawl_result = CrawlResult(
                            job_id=job_id, url=url, markdown=markdown,
                            content_hash=ContentDeduplicator.compute_hash(markdown),
                            status_code=fetch_result.status_code,
                            strategy_used=fetch_result.strategy.value,
                            elapsed_ms=fetch_result.elapsed_ms,
                        )
                        db.add(crawl_result)

                        pages_scraped += 1
                        await db.execute(
                            update(CrawlJob).where(CrawlJob.id == job_id).values(
                                pages_scraped=pages_scraped,
                                pages_found=await frontier.visited_count() + await frontier.queue_size(),
                            )
                        )
                        await db.commit()

                    extractor = LinkExtractor(
                        base_url=url,
                        include_patterns=config.get("include_paths", []),
                        exclude_patterns=config.get("exclude_paths", []),
                    )
                    links = extractor.extract(fetch_result.html)
                    await frontier.add_many(links, depth=depth + 1)

                    logger.info("crawl.page_done", job_id=job_id, url=url, pages=pages_scraped)

                except Exception as e:
                    logger.error("crawl.page_error", job_id=job_id, url=url, error=str(e))

            async with async_session_factory() as db:
                await db.execute(
                    update(CrawlJob).where(CrawlJob.id == job_id).values(
                        status="completed", completed_at=datetime.utcnow(),
                        pages_scraped=pages_scraped, credits_used=pages_scraped * 2,
                    )
                )
                await db.commit()

            if webhook_url:
                await self._fire_webhook(webhook_url, job_id, pages_scraped)

            await frontier.cleanup()
            logger.info("crawl.complete", job_id=job_id, pages=pages_scraped)

        finally:
            await engine.close()
            await redis_client.close()

    async def _fire_webhook(self, url: str, job_id: str, pages: int):
        import httpx
        try:
            async with httpx.AsyncClient() as client:
                await client.post(
                    url,
                    json={"event": "crawl.completed", "job_id": job_id, "pages_scraped": pages},
                    timeout=10,
                )
        except Exception as e:
            logger.error("webhook.failed", url=url, error=str(e))
