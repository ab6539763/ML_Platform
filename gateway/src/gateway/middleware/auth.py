"""JWT authentication middleware."""

from collections.abc import Awaitable, Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from gateway.core.config import GatewaySettings
from platform_common.api.response import ApiResponse
from platform_common.auth.jwt import JWTManager
from platform_common.constants.error_codes import ErrorCode
from platform_common.exceptions.base import UnauthorizedError


class AuthMiddleware(BaseHTTPMiddleware):
    """Validate JWT for protected routes."""

    def __init__(self, app, settings: GatewaySettings) -> None:
        super().__init__(app)
        self._settings = settings
        self._jwt = JWTManager(settings)

    def _is_public(self, path: str) -> bool:
        return any(path == p or path.startswith(p + "/") for p in self._settings.public_paths if p != "/health") or path == "/health"

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        path = request.url.path
        if self._is_public(path):
            return await call_next(request)

        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            body = ApiResponse.error(
                code=int(ErrorCode.UNAUTHORIZED),
                message="Missing or invalid authorization header",
                trace_id=getattr(request.state, "trace_id", ""),
            )
            return JSONResponse(status_code=401, content=body.model_dump(mode="json"))

        token = auth_header.removeprefix("Bearer ").strip()
        try:
            payload = self._jwt.decode_token(token, expected_type="access")
        except UnauthorizedError as exc:
            body = ApiResponse.error(
                code=int(exc.code),
                message=exc.message,
                trace_id=getattr(request.state, "trace_id", ""),
            )
            return JSONResponse(status_code=exc.status_code, content=body.model_dump(mode="json"))

        request.state.user_id = payload.sub
        request.state.username = payload.username
        request.state.permissions = payload.permissions
        return await call_next(request)
