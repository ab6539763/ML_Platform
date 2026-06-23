"""FastAPI middleware utilities."""

import time
import uuid
from collections.abc import Awaitable, Callable

import structlog
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from platform_common.api.response import ApiResponse
from platform_common.constants.error_codes import ErrorCode
from platform_common.exceptions.base import AppException


class TraceIdMiddleware(BaseHTTPMiddleware):
    """Inject trace ID into request context and response headers."""

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        trace_id = request.headers.get("X-Trace-Id", str(uuid.uuid4()))
        structlog.contextvars.bind_contextvars(trace_id=trace_id)
        request.state.trace_id = trace_id
        response = await call_next(request)
        response.headers["X-Trace-Id"] = trace_id
        return response


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Log HTTP request/response metadata."""

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        logger = structlog.get_logger("http")
        start = time.perf_counter()
        response = await call_next(request)
        duration_ms = int((time.perf_counter() - start) * 1000)
        logger.info(
            "http_request",
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            duration_ms=duration_ms,
        )
        return response


def register_exception_handlers(app) -> None:
    """Register global exception handlers on a FastAPI app."""

    @app.exception_handler(AppException)
    async def app_exception_handler(request: Request, exc: AppException) -> Response:
        from fastapi.responses import JSONResponse

        trace_id = getattr(request.state, "trace_id", "")
        body = ApiResponse.error(
            code=int(exc.code),
            message=exc.message,
            trace_id=trace_id,
            data=exc.details or None,
        )
        return JSONResponse(status_code=exc.status_code, content=body.model_dump(mode="json"))

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> Response:
        from fastapi.responses import JSONResponse

        logger = structlog.get_logger("error")
        logger.exception("unhandled_exception", error=str(exc))
        trace_id = getattr(request.state, "trace_id", "")
        body = ApiResponse.error(
            code=int(ErrorCode.INTERNAL_ERROR),
            message="Internal server error",
            trace_id=trace_id,
        )
        return JSONResponse(status_code=500, content=body.model_dump(mode="json"))
