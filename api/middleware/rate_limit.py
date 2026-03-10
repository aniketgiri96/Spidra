import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from api.config import get_settings


class RateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        if request.url.path in ("/health", "/docs", "/openapi.json", "/redoc"):
            return await call_next(request)

        settings = get_settings()
        redis = getattr(request.app.state, "redis", None)
        if not redis:
            return await call_next(request)

        auth = request.headers.get("Authorization", "")
        if auth.startswith("Bearer "):
            identifier = auth.split(" ", 1)[1][:16]
        else:
            identifier = request.client.host if request.client else "unknown"

        key = f"ratelimit:{identifier}:{int(time.time()) // settings.rate_limit_window}"

        try:
            current = await redis.incr(key)
            if current == 1:
                await redis.expire(key, settings.rate_limit_window)

            if current > settings.rate_limit_default:
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Rate limit exceeded"},
                    headers={"Retry-After": str(settings.rate_limit_window)},
                )
        except Exception:
            pass  # Don't block requests if Redis is down

        response = await call_next(request)
        return response
