"""Reverse proxy routing to backend services."""

import time
from typing import Any

import httpx
from starlette.requests import Request
from starlette.responses import JSONResponse, Response, StreamingResponse

from gateway.core.config import GatewaySettings
from platform_common.api.response import ApiResponse
from platform_common.constants.error_codes import ErrorCode


class ServiceRouter:
    """Proxy HTTP requests to backend microservices."""

    def __init__(self, settings: GatewaySettings) -> None:
        self._settings = settings
        self._routes: list[tuple[str, str]] = [
            ("/api/v1/auth", settings.admin_service_url),
            ("/api/v1/admin", settings.admin_service_url),
            ("/api/v1/datasets", settings.data_service_url),
            ("/api/v1/feature-sets", settings.feature_service_url),
            ("/api/v1/feature-pipelines", settings.feature_service_url),
            ("/api/v1/training", settings.training_service_url),
            ("/api/v1/algorithms", settings.training_service_url),
            ("/api/v1/tuning", settings.tuning_service_url),
            ("/api/v1/experiments", settings.experiment_service_url),
        ]

    def resolve(self, path: str) -> str | None:
        """Resolve request path to backend base URL."""
        for prefix, base_url in self._routes:
            if path == prefix or path.startswith(prefix + "/"):
                return base_url
        return None

    async def proxy(self, request: Request) -> Response:
        """Forward request to the appropriate backend service."""
        base_url = self.resolve(request.url.path)
        if base_url is None:
            trace_id = getattr(request.state, "trace_id", "")
            body = ApiResponse.error(
                code=int(ErrorCode.NOT_FOUND),
                message=f"No route for path: {request.url.path}",
                trace_id=trace_id,
            )
            return JSONResponse(status_code=404, content=body.model_dump(mode="json"))

        target_url = f"{base_url}{request.url.path}"
        if request.url.query:
            target_url = f"{target_url}?{request.url.query}"

        headers = dict(request.headers)
        headers.pop("host", None)
        trace_id = getattr(request.state, "trace_id", "")
        if trace_id:
            headers["X-Trace-Id"] = trace_id

        body = await request.body()
        start = time.perf_counter()

        async with httpx.AsyncClient(timeout=60.0) as client:
            try:
                upstream = await client.request(
                    method=request.method,
                    url=target_url,
                    headers=headers,
                    content=body,
                )
            except httpx.RequestError as exc:
                error_body = ApiResponse.error(
                    code=int(ErrorCode.INTERNAL_ERROR),
                    message=f"Upstream service unavailable: {exc}",
                    trace_id=trace_id,
                )
                return JSONResponse(status_code=502, content=error_body.model_dump(mode="json"))

        duration_ms = int((time.perf_counter() - start) * 1000)
        response_headers = {
            k: v
            for k, v in upstream.headers.items()
            if k.lower() not in {"content-encoding", "transfer-encoding", "content-length"}
        }
        response_headers["X-Upstream-Duration-Ms"] = str(duration_ms)

        if "text/event-stream" in upstream.headers.get("content-type", ""):
            return StreamingResponse(
                upstream.aiter_bytes(),
                status_code=upstream.status_code,
                headers=response_headers,
                media_type=upstream.headers.get("content-type"),
            )

        return Response(
            content=upstream.content,
            status_code=upstream.status_code,
            headers=response_headers,
            media_type=upstream.headers.get("content-type"),
        )
