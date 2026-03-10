import asyncio
from workers.celery_app import celery_app
from api.config import get_settings


def run_async(coro):
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(bind=True, queue="crawl", max_retries=3)
def crawl_task(self, job_id: str):
    from crawler.crawl.orchestrator import CrawlOrchestrator

    settings = get_settings()
    orchestrator = CrawlOrchestrator(redis_url=settings.redis_url)

    try:
        run_async(orchestrator.run(job_id))
    except Exception as exc:
        self.retry(exc=exc, countdown=60)


@celery_app.task(bind=True, queue="extraction", max_retries=2)
def extraction_task(self, url: str, markdown: str, schema: dict):
    from extraction.extractor import LLMExtractor

    settings = get_settings()
    extractor = LLMExtractor(api_key=settings.anthropic_api_key)

    try:
        result = run_async(extractor.extract(markdown, schema))
        return result
    except Exception as exc:
        self.retry(exc=exc, countdown=30)
