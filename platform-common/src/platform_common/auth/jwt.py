"""JWT token utilities."""

from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

from jose import JWTError, jwt

from platform_common.config.settings import BaseAppSettings
from platform_common.constants.error_codes import ErrorCode
from platform_common.exceptions.base import UnauthorizedError
from platform_common.schemas.common import TokenPayload


class JWTManager:
    """Create and validate JWT tokens."""

    def __init__(self, settings: BaseAppSettings) -> None:
        self._settings = settings

    def create_access_token(
        self,
        user_id: str,
        username: str,
        permissions: list[str],
        expires_minutes: int | None = None,
    ) -> str:
        """Create a signed access token."""
        expire_minutes = expires_minutes or self._settings.jwt_access_token_expire_minutes
        expire = datetime.now(UTC) + timedelta(minutes=expire_minutes)
        payload = {
            "sub": user_id,
            "username": username,
            "permissions": permissions,
            "exp": expire,
            "type": "access",
            "jti": str(uuid4()),
        }
        return jwt.encode(
            payload,
            self._settings.jwt_secret_key,
            algorithm=self._settings.jwt_algorithm,
        )

    def create_refresh_token(self, user_id: str, username: str) -> str:
        """Create a signed refresh token."""
        expire = datetime.now(UTC) + timedelta(days=self._settings.jwt_refresh_token_expire_days)
        payload = {
            "sub": user_id,
            "username": username,
            "permissions": [],
            "exp": expire,
            "type": "refresh",
            "jti": str(uuid4()),
        }
        return jwt.encode(
            payload,
            self._settings.jwt_secret_key,
            algorithm=self._settings.jwt_algorithm,
        )

    def decode_token(self, token: str, expected_type: str | None = None) -> TokenPayload:
        """Decode and validate a JWT token."""
        try:
            data: dict[str, Any] = jwt.decode(
                token,
                self._settings.jwt_secret_key,
                algorithms=[self._settings.jwt_algorithm],
            )
        except JWTError as exc:
            raise UnauthorizedError(
                message="Invalid or expired token",
                code=ErrorCode.TOKEN_EXPIRED,
            ) from exc

        token_type = data.get("type", "access")
        if expected_type and token_type != expected_type:
            raise UnauthorizedError(message=f"Expected {expected_type} token")

        return TokenPayload(
            sub=str(data["sub"]),
            username=str(data.get("username", "")),
            permissions=list(data.get("permissions", [])),
            exp=int(data["exp"]) if data.get("exp") else None,
            type=token_type,
        )
