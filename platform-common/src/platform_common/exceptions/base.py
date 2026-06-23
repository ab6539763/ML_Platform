"""Application exception hierarchy."""

from platform_common.constants.error_codes import ErrorCode


class AppException(Exception):
    """Base application exception with HTTP mapping."""

    def __init__(
        self,
        code: ErrorCode,
        message: str,
        status_code: int = 400,
        details: dict | None = None,
    ) -> None:
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details or {}
        super().__init__(message)


class NotFoundError(AppException):
    """Resource not found."""

    def __init__(self, message: str = "Resource not found", code: ErrorCode = ErrorCode.NOT_FOUND):
        super().__init__(code=code, message=message, status_code=404)


class ValidationError(AppException):
    """Request validation failed."""

    def __init__(self, message: str = "Validation failed", details: dict | None = None):
        super().__init__(
            code=ErrorCode.VALIDATION_ERROR,
            message=message,
            status_code=422,
            details=details,
        )


class UnauthorizedError(AppException):
    """Authentication required or failed."""

    def __init__(
        self,
        message: str = "Unauthorized",
        code: ErrorCode = ErrorCode.UNAUTHORIZED,
    ):
        super().__init__(code=code, message=message, status_code=401)


class ForbiddenError(AppException):
    """Permission denied."""

    def __init__(self, message: str = "Forbidden", code: ErrorCode = ErrorCode.FORBIDDEN):
        super().__init__(code=code, message=message, status_code=403)


class ConflictError(AppException):
    """Resource conflict."""

    def __init__(self, message: str = "Conflict", code: ErrorCode = ErrorCode.CONFLICT):
        super().__init__(code=code, message=message, status_code=409)


class RateLimitError(AppException):
    """Rate limit exceeded."""

    def __init__(self, message: str = "Rate limit exceeded"):
        super().__init__(code=ErrorCode.RATE_LIMITED, message=message, status_code=429)
