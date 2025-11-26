"""
Utilities Module

Common utilities for the market dashboard:
- Logging configuration
- Caching helpers
- Time/date utilities
"""

from .logger import logger, setup_logger, get_logger
from .cache import DataCache, cached, get_cache
from .time_utils import (
    TIMEZONE_UTC,
    TIMEZONE_US_EASTERN,
    TIMEZONE_ASIA_SHANGHAI,
    TIMEZONE_ASIA_HONG_KONG,
    now,
    now_shanghai,
    now_eastern,
    parse_date,
    format_date,
    format_datetime,
    to_timestamp,
    from_timestamp,
    get_trading_day,
    get_date_range,
    is_market_open,
    relative_time,
)

__all__ = [
    # Logger
    "logger",
    "setup_logger",
    "get_logger",
    # Cache
    "DataCache",
    "cached",
    "get_cache",
    # Time Utils
    "TIMEZONE_UTC",
    "TIMEZONE_US_EASTERN",
    "TIMEZONE_ASIA_SHANGHAI",
    "TIMEZONE_ASIA_HONG_KONG",
    "now",
    "now_shanghai",
    "now_eastern",
    "parse_date",
    "format_date",
    "format_datetime",
    "to_timestamp",
    "from_timestamp",
    "get_trading_day",
    "get_date_range",
    "is_market_open",
    "relative_time",
]
