"""General utilities."""

import math
from datetime import UTC, datetime


def utc_now() -> datetime:
    """Return current UTC datetime."""
    return datetime.now(UTC)


def calc_total_pages(total: int, page_size: int) -> int:
    """Calculate total pages for pagination."""
    if total == 0:
        return 0
    return math.ceil(total / page_size)
