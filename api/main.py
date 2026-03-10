from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.config import get_settings
from api.routes import scrape, crawl, map, batch, usage
from api.auth.router import router as auth_router
from api.middleware.rate_limit import RateLimitMiddleware


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    import redis.asyncio as aioredis
    app.state.redis = aioredis.from_url(settings.redis_url, decode_responses=True)
    yield
    await app.state.redis.close()


app = FastAPI(
    title="Spidra",
    description="Turn any website into clean, structured data for AI pipelines",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RateLimitMiddleware)

app.include_router(auth_router, prefix="/auth", tags=["auth"])
app.include_router(scrape.router, prefix="", tags=["scrape"])
app.include_router(crawl.router, prefix="", tags=["crawl"])
app.include_router(map.router, prefix="", tags=["map"])
app.include_router(batch.router, prefix="", tags=["batch"])
app.include_router(usage.router, prefix="", tags=["usage"])


@app.get("/health")
async def health():
    return {"status": "ok", "service": "spidra"}
