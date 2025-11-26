"""
Time and Date Utilities Module

提供时间和日期处理的工具函数。
"""

from datetime import datetime, timedelta
from typing import Optional, Tuple, Union

import pytz
from dateutil import parser as date_parser

# 常用时区
TIMEZONE_UTC = pytz.UTC
TIMEZONE_US_EASTERN = pytz.timezone("US/Eastern")
TIMEZONE_ASIA_SHANGHAI = pytz.timezone("Asia/Shanghai")
TIMEZONE_ASIA_HONG_KONG = pytz.timezone("Asia/Hong_Kong")


def now(tz: Optional[pytz.timezone] = None) -> datetime:
    """
    获取当前时间。

    Args:
        tz: 时区，默认为UTC

    Returns:
        当前时间的datetime对象
    """
    if tz is None:
        tz = TIMEZONE_UTC
    return datetime.now(tz)


def now_shanghai() -> datetime:
    """获取当前上海时间。"""
    return now(TIMEZONE_ASIA_SHANGHAI)


def now_eastern() -> datetime:
    """获取当前美东时间。"""
    return now(TIMEZONE_US_EASTERN)


def parse_date(
    date_str: str,
    tz: Optional[pytz.timezone] = None,
) -> datetime:
    """
    解析日期字符串。

    Args:
        date_str: 日期字符串
        tz: 时区

    Returns:
        解析后的datetime对象
    """
    dt = date_parser.parse(date_str)
    if tz and dt.tzinfo is None:
        dt = tz.localize(dt)
    return dt


def format_date(
    dt: datetime,
    fmt: str = "%Y-%m-%d",
) -> str:
    """
    格式化日期。

    Args:
        dt: datetime对象
        fmt: 格式字符串

    Returns:
        格式化后的日期字符串
    """
    return dt.strftime(fmt)


def format_datetime(
    dt: datetime,
    fmt: str = "%Y-%m-%d %H:%M:%S",
) -> str:
    """
    格式化日期时间。

    Args:
        dt: datetime对象
        fmt: 格式字符串

    Returns:
        格式化后的日期时间字符串
    """
    return dt.strftime(fmt)


def to_timestamp(dt: datetime) -> int:
    """
    转换为Unix时间戳。

    Args:
        dt: datetime对象

    Returns:
        Unix时间戳（秒）
    """
    return int(dt.timestamp())


def from_timestamp(
    ts: int,
    tz: Optional[pytz.timezone] = None,
) -> datetime:
    """
    从Unix时间戳转换。

    Args:
        ts: Unix时间戳（秒）
        tz: 时区

    Returns:
        datetime对象
    """
    dt = datetime.fromtimestamp(ts, tz=TIMEZONE_UTC)
    if tz:
        dt = dt.astimezone(tz)
    return dt


def get_trading_day(
    market: str = "us",
    dt: Optional[datetime] = None,
) -> datetime:
    """
    获取交易日。

    Args:
        market: 市场代码 (us, cn, hk)
        dt: 参考日期，默认为当前时间

    Returns:
        最近的交易日
    """
    if dt is None:
        if market == "us":
            dt = now_eastern()
        elif market in ("cn", "hk"):
            dt = now_shanghai()
        else:
            dt = now()

    # 简单处理：周末回退到周五
    while dt.weekday() >= 5:  # 5=周六, 6=周日
        dt -= timedelta(days=1)

    return dt


def get_date_range(
    days: int = 30,
    end_date: Optional[datetime] = None,
) -> Tuple[datetime, datetime]:
    """
    获取日期范围。

    Args:
        days: 天数
        end_date: 结束日期，默认为今天

    Returns:
        (开始日期, 结束日期) 元组
    """
    if end_date is None:
        end_date = now()
    start_date = end_date - timedelta(days=days)
    return start_date, end_date


def is_market_open(market: str = "us") -> bool:
    """
    检查市场是否开盘。

    Args:
        market: 市场代码 (us, cn, hk)

    Returns:
        是否开盘
    """
    if market == "us":
        current = now_eastern()
        # 周一到周五，9:30-16:00
        if current.weekday() >= 5:
            return False
        market_open = current.replace(hour=9, minute=30, second=0, microsecond=0)
        market_close = current.replace(hour=16, minute=0, second=0, microsecond=0)
        return market_open <= current <= market_close

    elif market == "cn":
        current = now_shanghai()
        # 周一到周五，9:30-11:30, 13:00-15:00
        if current.weekday() >= 5:
            return False
        morning_open = current.replace(hour=9, minute=30, second=0, microsecond=0)
        morning_close = current.replace(hour=11, minute=30, second=0, microsecond=0)
        afternoon_open = current.replace(hour=13, minute=0, second=0, microsecond=0)
        afternoon_close = current.replace(hour=15, minute=0, second=0, microsecond=0)
        return (morning_open <= current <= morning_close) or (
            afternoon_open <= current <= afternoon_close
        )

    elif market == "hk":
        current = now_shanghai()  # 香港与上海同时区
        # 周一到周五，9:30-12:00, 13:00-16:00
        if current.weekday() >= 5:
            return False
        morning_open = current.replace(hour=9, minute=30, second=0, microsecond=0)
        morning_close = current.replace(hour=12, minute=0, second=0, microsecond=0)
        afternoon_open = current.replace(hour=13, minute=0, second=0, microsecond=0)
        afternoon_close = current.replace(hour=16, minute=0, second=0, microsecond=0)
        return (morning_open <= current <= morning_close) or (
            afternoon_open <= current <= afternoon_close
        )

    return False


def relative_time(dt: datetime) -> str:
    """
    获取相对时间描述。

    Args:
        dt: datetime对象

    Returns:
        相对时间描述，如"5分钟前"
    """
    current = now(dt.tzinfo)
    diff = current - dt

    seconds = diff.total_seconds()
    if seconds < 0:
        return "未来"

    if seconds < 60:
        return "刚刚"
    elif seconds < 3600:
        minutes = int(seconds / 60)
        return f"{minutes}分钟前"
    elif seconds < 86400:
        hours = int(seconds / 3600)
        return f"{hours}小时前"
    elif seconds < 604800:
        days = int(seconds / 86400)
        return f"{days}天前"
    else:
        return format_date(dt)


__all__ = [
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
