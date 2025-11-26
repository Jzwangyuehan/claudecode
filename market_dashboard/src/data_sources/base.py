"""
Data Source Base Module

定义数据源的抽象基类和通用异常。
所有数据源都应继承DataSource基类。
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Union

import pandas as pd

from ..utils.logger import get_logger

logger = get_logger(__name__)


class DataSourceError(Exception):
    """数据源相关异常的基类。"""

    pass


class DataFetchError(DataSourceError):
    """数据获取失败异常。"""

    pass


class DataValidationError(DataSourceError):
    """数据验证失败异常。"""

    pass


class RateLimitError(DataSourceError):
    """API速率限制异常。"""

    pass


@dataclass
class DataPoint:
    """
    单个数据点。

    Attributes:
        value: 数据值
        timestamp: 时间戳
        source: 数据来源
        indicator: 指标名称
        metadata: 额外元数据
    """

    value: float
    timestamp: datetime
    source: str
    indicator: str
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典。"""
        return {
            "value": self.value,
            "timestamp": self.timestamp.isoformat(),
            "source": self.source,
            "indicator": self.indicator,
            "metadata": self.metadata,
        }


@dataclass
class TimeSeries:
    """
    时间序列数据。

    Attributes:
        data: pandas DataFrame，包含时间序列数据
        indicator: 指标名称
        source: 数据来源
        start_date: 开始日期
        end_date: 结束日期
        metadata: 额外元数据
    """

    data: pd.DataFrame
    indicator: str
    source: str
    start_date: datetime
    end_date: datetime
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def latest_value(self) -> Optional[float]:
        """获取最新值。"""
        if self.data.empty:
            return None
        return float(self.data.iloc[-1]["value"])

    @property
    def latest_timestamp(self) -> Optional[datetime]:
        """获取最新时间戳。"""
        if self.data.empty:
            return None
        return self.data.index[-1]

    def get_change(self, periods: int = 1) -> Optional[float]:
        """
        获取变化量。

        Args:
            periods: 周期数

        Returns:
            变化量（绝对值）
        """
        if len(self.data) < periods + 1:
            return None
        return float(self.data["value"].iloc[-1] - self.data["value"].iloc[-1 - periods])

    def get_pct_change(self, periods: int = 1) -> Optional[float]:
        """
        获取变化百分比。

        Args:
            periods: 周期数

        Returns:
            变化百分比
        """
        if len(self.data) < periods + 1:
            return None
        old_value = self.data["value"].iloc[-1 - periods]
        if old_value == 0:
            return None
        return float(
            (self.data["value"].iloc[-1] - old_value) / old_value * 100
        )

    def to_datapoint(self) -> Optional[DataPoint]:
        """转换为最新的DataPoint。"""
        if self.data.empty:
            return None
        return DataPoint(
            value=self.latest_value,
            timestamp=self.latest_timestamp,
            source=self.source,
            indicator=self.indicator,
            metadata=self.metadata,
        )


class DataSource(ABC):
    """
    数据源抽象基类。

    所有数据源都应继承此类并实现抽象方法。

    Attributes:
        name: 数据源名称
        base_url: API基础URL（如适用）
        api_key: API密钥（如适用）
        timeout: 请求超时时间（秒）
        max_retries: 最大重试次数
    """

    def __init__(
        self,
        name: str,
        base_url: Optional[str] = None,
        api_key: Optional[str] = None,
        timeout: int = 30,
        max_retries: int = 3,
    ):
        """
        初始化数据源。

        Args:
            name: 数据源名称
            base_url: API基础URL
            api_key: API密钥
            timeout: 请求超时时间（秒）
            max_retries: 最大重试次数
        """
        self.name = name
        self.base_url = base_url
        self.api_key = api_key
        self.timeout = timeout
        self.max_retries = max_retries
        self._logger = get_logger(f"{__name__}.{name}")

    @abstractmethod
    def fetch(
        self,
        indicator: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        **kwargs,
    ) -> TimeSeries:
        """
        获取指标数据。

        Args:
            indicator: 指标代码/名称
            start_date: 开始日期
            end_date: 结束日期
            **kwargs: 额外参数

        Returns:
            TimeSeries对象

        Raises:
            DataFetchError: 数据获取失败
        """
        pass

    @abstractmethod
    def fetch_latest(
        self,
        indicator: str,
        **kwargs,
    ) -> DataPoint:
        """
        获取指标最新数据点。

        Args:
            indicator: 指标代码/名称
            **kwargs: 额外参数

        Returns:
            DataPoint对象

        Raises:
            DataFetchError: 数据获取失败
        """
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """
        检查数据源是否可用。

        Returns:
            数据源是否可用
        """
        pass

    def _retry_with_backoff(
        self,
        func,
        *args,
        max_retries: Optional[int] = None,
        **kwargs,
    ) -> Any:
        """
        带指数退避的重试机制。

        Args:
            func: 要执行的函数
            *args: 函数参数
            max_retries: 最大重试次数
            **kwargs: 函数关键字参数

        Returns:
            函数执行结果

        Raises:
            最后一次异常
        """
        import time

        retries = max_retries or self.max_retries
        last_exception = None

        for attempt in range(retries + 1):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                last_exception = e
                if attempt < retries:
                    wait_time = 2 ** attempt  # 指数退避: 1, 2, 4, 8...
                    self._logger.warning(
                        f"Attempt {attempt + 1} failed: {e}. "
                        f"Retrying in {wait_time}s..."
                    )
                    time.sleep(wait_time)
                else:
                    self._logger.error(
                        f"All {retries + 1} attempts failed for {func.__name__}"
                    )

        raise last_exception

    def validate_data(
        self,
        data: pd.DataFrame,
        required_columns: List[str],
    ) -> bool:
        """
        验证数据完整性。

        Args:
            data: 要验证的DataFrame
            required_columns: 必需的列名列表

        Returns:
            数据是否有效

        Raises:
            DataValidationError: 数据验证失败
        """
        if data is None or data.empty:
            raise DataValidationError("Data is empty")

        missing_cols = set(required_columns) - set(data.columns)
        if missing_cols:
            raise DataValidationError(
                f"Missing required columns: {missing_cols}"
            )

        return True


__all__ = [
    "DataSource",
    "DataSourceError",
    "DataFetchError",
    "DataValidationError",
    "RateLimitError",
    "DataPoint",
    "TimeSeries",
]
