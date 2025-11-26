"""
Caching Utilities Module

提供数据缓存功能，减少API调用次数。
"""

import hashlib
import json
import time
from functools import wraps
from typing import Any, Callable, Dict, Optional

from cachetools import TTLCache

from .logger import get_logger

logger = get_logger(__name__)


class DataCache:
    """
    数据缓存类，使用TTL（生存时间）缓存策略。

    Attributes:
        cache: TTL缓存实例
        default_ttl: 默认缓存时间（秒）
    """

    def __init__(self, maxsize: int = 1000, default_ttl: int = 60):
        """
        初始化缓存。

        Args:
            maxsize: 缓存最大条目数
            default_ttl: 默认缓存时间（秒）
        """
        self.cache: TTLCache = TTLCache(maxsize=maxsize, ttl=default_ttl)
        self.default_ttl = default_ttl
        self._stats = {"hits": 0, "misses": 0}

    def _make_key(self, key: str, **kwargs) -> str:
        """
        生成缓存键。

        Args:
            key: 基础键名
            **kwargs: 额外参数用于生成唯一键

        Returns:
            唯一的缓存键
        """
        if kwargs:
            # 将参数序列化并哈希
            params_str = json.dumps(kwargs, sort_keys=True, default=str)
            params_hash = hashlib.md5(params_str.encode()).hexdigest()[:8]
            return f"{key}:{params_hash}"
        return key

    def get(self, key: str, **kwargs) -> Optional[Any]:
        """
        获取缓存值。

        Args:
            key: 缓存键
            **kwargs: 用于生成唯一键的参数

        Returns:
            缓存的值，如果不存在则返回None
        """
        cache_key = self._make_key(key, **kwargs)
        value = self.cache.get(cache_key)
        if value is not None:
            self._stats["hits"] += 1
            logger.debug(f"Cache hit: {cache_key}")
        else:
            self._stats["misses"] += 1
            logger.debug(f"Cache miss: {cache_key}")
        return value

    def set(self, key: str, value: Any, **kwargs) -> None:
        """
        设置缓存值。

        Args:
            key: 缓存键
            value: 要缓存的值
            **kwargs: 用于生成唯一键的参数
        """
        cache_key = self._make_key(key, **kwargs)
        self.cache[cache_key] = value
        logger.debug(f"Cache set: {cache_key}")

    def delete(self, key: str, **kwargs) -> bool:
        """
        删除缓存值。

        Args:
            key: 缓存键
            **kwargs: 用于生成唯一键的参数

        Returns:
            是否成功删除
        """
        cache_key = self._make_key(key, **kwargs)
        if cache_key in self.cache:
            del self.cache[cache_key]
            logger.debug(f"Cache deleted: {cache_key}")
            return True
        return False

    def clear(self) -> None:
        """清空所有缓存。"""
        self.cache.clear()
        logger.info("Cache cleared")

    @property
    def stats(self) -> Dict[str, int]:
        """
        获取缓存统计信息。

        Returns:
            包含命中数和未命中数的字典
        """
        total = self._stats["hits"] + self._stats["misses"]
        hit_rate = self._stats["hits"] / total if total > 0 else 0
        return {
            **self._stats,
            "total": total,
            "hit_rate": hit_rate,
            "size": len(self.cache),
        }


# 全局缓存实例
_global_cache = DataCache()


def cached(
    ttl: Optional[int] = None,
    key_prefix: Optional[str] = None,
) -> Callable:
    """
    缓存装饰器。

    Args:
        ttl: 缓存时间（秒），None使用默认值
        key_prefix: 缓存键前缀

    Returns:
        装饰器函数
    """

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            # 生成缓存键
            prefix = key_prefix or func.__name__
            cache_kwargs = {"args": args, "kwargs": kwargs}

            # 尝试从缓存获取
            cached_value = _global_cache.get(prefix, **cache_kwargs)
            if cached_value is not None:
                return cached_value

            # 执行函数并缓存结果
            result = func(*args, **kwargs)
            _global_cache.set(prefix, result, **cache_kwargs)
            return result

        return wrapper

    return decorator


def get_cache() -> DataCache:
    """获取全局缓存实例。"""
    return _global_cache


__all__ = ["DataCache", "cached", "get_cache"]
