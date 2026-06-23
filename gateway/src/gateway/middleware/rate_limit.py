"""Redis-based rate limiting middleware."""

import time
from collections.abc import Awaitable, Callable

import redis.asyncio as aioredis
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from gateway.core.config import GatewaySettings
from platform_common.api.response import ApiResponse
from platform_common.constants.error_codes import ErrorCode


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Token bucket rate limiter using Redis."""

    def __init__(self, app, settings: GatewaySettings) -> None:
        super().__init__(app)
        self._settings = settings
        self._redis: aioredis.Redis | None = None

    async def _get_redis(self) -> aioredis.Redis:
        if self._redis is None:
            self._redis = aioredis.from_url(self._settings.redis_url, decode_responses=True)
        return self._redis

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        if request.url.path == "/health":
            return await call_next(request)

        client_id = getattr(request.state, "user_id", None) or (
            request.client.host if request.client else "anonymous"
        )
        key = f"rate_limit:{client_id}:{int(time.time()) // self._settings.rate_limit_window_seconds}"

        try:
            redis = await self._get_redis()
            count = await redis.incr(key)
            if count == 1:
                await redis.expire(key, self._settings.rate_limit_window_seconds)
            if count > self._settings.rate_limit_requests:
                body = ApiResponse.error(
                    code=int(ErrorCode.RATE_LIMITED),
                    message="Rate limit exceeded",
                    trace_id=getattr(request.state, "trace_id", ""),
                )
                return JSONResponse(status_code=429, content=body.model_dump(mode="json"))
        except Exception:
            # Fail open if Redis unavailable
            pass

        return await call_next(request)
