"""Unified error codes for all platform services."""

from enum import IntEnum


class ErrorCode(IntEnum):
    """Platform-wide error code enumeration."""

    SUCCESS = 0

    # General errors (10000-10999)
    INTERNAL_ERROR = 10001
    VALIDATION_ERROR = 10002
    NOT_FOUND = 10003
    CONFLICT = 10004
    RATE_LIMITED = 10005

    # Auth errors (20000-20999)
    UNAUTHORIZED = 20001
    FORBIDDEN = 20002
    TOKEN_EXPIRED = 20003
    INVALID_CREDENTIALS = 20004

    # Admin errors (38000-38999)
    USER_NOT_FOUND = 38001
    ROLE_NOT_FOUND = 38002
    USER_ALREADY_EXISTS = 38003
