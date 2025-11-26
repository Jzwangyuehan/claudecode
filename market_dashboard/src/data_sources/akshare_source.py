"""
AkShare Data Source Module

使用akshare库获取中国及亚洲市场数据，包括：
- 港股通北向/南向资金流向
- A股市场数据
- AH溢价指数
"""

from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import pandas as pd

from ..utils.cache import cached
from ..utils.logger import get_logger
from ..utils.time_utils import get_date_range, now, now_shanghai
from .base import (
    DataFetchError,
    DataPoint,
    DataSource,
    TimeSeries,
)

logger = get_logger(__name__)

# 延迟导入akshare，因为它可能不总是可用
try:
    import akshare as ak
    AKSHARE_AVAILABLE = True
except ImportError:
    AKSHARE_AVAILABLE = False
    logger.warning("akshare not installed. Asia flow data will not be available.")


class AkShareSource(DataSource):
    """
    AkShare数据源。

    支持获取：
    - 北向资金（沪股通+深股通）净流入
    - 南向资金（港股通）净流入
    - AH股溢价指数
    - 中国市场指数
    """

    def __init__(self, timeout: int = 30, max_retries: int = 3):
        """
        初始化AkShare数据源。

        Args:
            timeout: 请求超时时间（秒）
            max_retries: 最大重试次数
        """
        super().__init__(
            name="akshare",
            timeout=timeout,
            max_retries=max_retries,
        )

        if not AKSHARE_AVAILABLE:
            self._logger.warning("AkShare library not available")

    def fetch(
        self,
        indicator: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        **kwargs,
    ) -> TimeSeries:
        """
        获取指标历史数据。

        Args:
            indicator: 指标名称
                - northbound: 北向资金净流入
                - southbound: 南向资金净流入
                - ah_premium: AH溢价指数
            start_date: 开始日期
            end_date: 结束日期
            **kwargs: 额外参数

        Returns:
            TimeSeries对象

        Raises:
            DataFetchError: 数据获取失败
        """
        if not AKSHARE_AVAILABLE:
            raise DataFetchError("AkShare library not available")

        if end_date is None:
            end_date = now_shanghai()
        if start_date is None:
            start_date = end_date - timedelta(days=30)

        indicator_lower = indicator.lower()

        try:
            if indicator_lower in ("northbound", "north", "北向"):
                return self._fetch_northbound(start_date, end_date)
            elif indicator_lower in ("southbound", "south", "南向"):
                return self._fetch_southbound(start_date, end_date)
            elif indicator_lower in ("ah_premium", "ah溢价", "溢价"):
                return self._fetch_ah_premium(start_date, end_date)
            else:
                raise DataFetchError(f"Unknown indicator: {indicator}")

        except Exception as e:
            self._logger.error(f"Failed to fetch {indicator}: {e}")
            raise DataFetchError(f"Failed to fetch {indicator}: {e}") from e

    def _fetch_northbound(
        self,
        start_date: datetime,
        end_date: datetime,
    ) -> TimeSeries:
        """
        获取北向资金数据。

        Args:
            start_date: 开始日期
            end_date: 结束日期

        Returns:
            TimeSeries对象
        """
        self._logger.info(f"Fetching northbound flow data")

        try:
            # 尝试获取北向资金历史数据
            df = self._retry_with_backoff(
                ak.stock_hsgt_north_net_flow_in_em
            )

            if df is None or df.empty:
                raise DataFetchError("No northbound data returned")

            # 标准化列名
            df = df.rename(columns={
                "日期": "timestamp",
                "date": "timestamp",
                "当日净买额": "value",
                "当日净流入": "value",
                "净买额": "value",
            })

            # 确保有必要的列
            if "timestamp" not in df.columns:
                # 可能使用日期作为索引
                df = df.reset_index()
                df = df.rename(columns={"index": "timestamp"})

            if "value" not in df.columns:
                # 尝试找到包含金额的列
                value_cols = [c for c in df.columns if "净" in str(c) or "额" in str(c)]
                if value_cols:
                    df["value"] = df[value_cols[0]]
                else:
                    raise DataFetchError("Cannot find value column in northbound data")

            df["timestamp"] = pd.to_datetime(df["timestamp"])
            df = df.set_index("timestamp")
            df = df.sort_index()

            # 过滤日期范围
            mask = (df.index >= pd.Timestamp(start_date)) & (df.index <= pd.Timestamp(end_date))
            df = df.loc[mask]

            # 确保value是数值类型
            df["value"] = pd.to_numeric(df["value"], errors="coerce")

            return TimeSeries(
                data=df[["value"]].dropna(),
                indicator="NORTHBOUND",
                source=self.name,
                start_date=start_date,
                end_date=end_date,
                metadata={"unit": "亿元", "description": "北向资金净流入"},
            )

        except Exception as e:
            self._logger.error(f"Failed to fetch northbound data: {e}")
            raise DataFetchError(f"Failed to fetch northbound data: {e}") from e

    def _fetch_southbound(
        self,
        start_date: datetime,
        end_date: datetime,
    ) -> TimeSeries:
        """
        获取南向资金数据。

        Args:
            start_date: 开始日期
            end_date: 结束日期

        Returns:
            TimeSeries对象
        """
        self._logger.info(f"Fetching southbound flow data")

        try:
            # 尝试获取南向资金历史数据
            df = self._retry_with_backoff(
                ak.stock_hsgt_south_net_flow_in_em
            )

            if df is None or df.empty:
                raise DataFetchError("No southbound data returned")

            # 标准化列名
            df = df.rename(columns={
                "日期": "timestamp",
                "date": "timestamp",
                "当日净买额": "value",
                "当日净流入": "value",
                "净买额": "value",
            })

            if "timestamp" not in df.columns:
                df = df.reset_index()
                df = df.rename(columns={"index": "timestamp"})

            if "value" not in df.columns:
                value_cols = [c for c in df.columns if "净" in str(c) or "额" in str(c)]
                if value_cols:
                    df["value"] = df[value_cols[0]]
                else:
                    raise DataFetchError("Cannot find value column in southbound data")

            df["timestamp"] = pd.to_datetime(df["timestamp"])
            df = df.set_index("timestamp")
            df = df.sort_index()

            mask = (df.index >= pd.Timestamp(start_date)) & (df.index <= pd.Timestamp(end_date))
            df = df.loc[mask]

            df["value"] = pd.to_numeric(df["value"], errors="coerce")

            return TimeSeries(
                data=df[["value"]].dropna(),
                indicator="SOUTHBOUND",
                source=self.name,
                start_date=start_date,
                end_date=end_date,
                metadata={"unit": "亿元", "description": "南向资金净流入"},
            )

        except Exception as e:
            self._logger.error(f"Failed to fetch southbound data: {e}")
            raise DataFetchError(f"Failed to fetch southbound data: {e}") from e

    def _fetch_ah_premium(
        self,
        start_date: datetime,
        end_date: datetime,
    ) -> TimeSeries:
        """
        获取AH溢价指数。

        Args:
            start_date: 开始日期
            end_date: 结束日期

        Returns:
            TimeSeries对象
        """
        self._logger.info(f"Fetching AH premium index")

        try:
            df = self._retry_with_backoff(
                ak.stock_a_ah_premium_em
            )

            if df is None or df.empty:
                raise DataFetchError("No AH premium data returned")

            # 标准化列名
            df = df.rename(columns={
                "日期": "timestamp",
                "date": "timestamp",
                "恒生AH股溢价指数": "value",
                "AH溢价指数": "value",
            })

            if "timestamp" not in df.columns:
                df = df.reset_index()
                df = df.rename(columns={"index": "timestamp"})

            if "value" not in df.columns:
                # 尝试找到包含溢价或指数的列
                value_cols = [c for c in df.columns if "溢价" in str(c) or "指数" in str(c)]
                if value_cols:
                    df["value"] = df[value_cols[0]]
                else:
                    raise DataFetchError("Cannot find value column in AH premium data")

            df["timestamp"] = pd.to_datetime(df["timestamp"])
            df = df.set_index("timestamp")
            df = df.sort_index()

            mask = (df.index >= pd.Timestamp(start_date)) & (df.index <= pd.Timestamp(end_date))
            df = df.loc[mask]

            df["value"] = pd.to_numeric(df["value"], errors="coerce")

            return TimeSeries(
                data=df[["value"]].dropna(),
                indicator="AH_PREMIUM",
                source=self.name,
                start_date=start_date,
                end_date=end_date,
                metadata={"description": "恒生AH股溢价指数"},
            )

        except Exception as e:
            self._logger.error(f"Failed to fetch AH premium data: {e}")
            raise DataFetchError(f"Failed to fetch AH premium data: {e}") from e

    def fetch_latest(
        self,
        indicator: str,
        **kwargs,
    ) -> DataPoint:
        """
        获取指标最新数据点。

        Args:
            indicator: 指标名称
            **kwargs: 额外参数

        Returns:
            DataPoint对象

        Raises:
            DataFetchError: 数据获取失败
        """
        ts = self.fetch(
            indicator,
            start_date=now_shanghai() - timedelta(days=10),
            end_date=now_shanghai(),
        )
        dp = ts.to_datapoint()
        if dp is None:
            raise DataFetchError(f"No data for {indicator}")
        return dp

    def get_flow_summary(self, days: int = 5) -> Dict[str, Any]:
        """
        获取资金流向汇总。

        Args:
            days: 统计天数

        Returns:
            资金流向汇总字典
        """
        end_date = now_shanghai()
        start_date = end_date - timedelta(days=days + 5)  # 多获取几天以确保有足够数据

        result = {}

        try:
            north = self.fetch("northbound", start_date, end_date)
            if north.data is not None and len(north.data) >= 1:
                result["northbound_latest"] = north.latest_value
                if len(north.data) >= days:
                    result["northbound_sum"] = float(north.data["value"].tail(days).sum())
                else:
                    result["northbound_sum"] = float(north.data["value"].sum())
        except Exception as e:
            self._logger.warning(f"Failed to get northbound summary: {e}")

        try:
            south = self.fetch("southbound", start_date, end_date)
            if south.data is not None and len(south.data) >= 1:
                result["southbound_latest"] = south.latest_value
                if len(south.data) >= days:
                    result["southbound_sum"] = float(south.data["value"].tail(days).sum())
                else:
                    result["southbound_sum"] = float(south.data["value"].sum())
        except Exception as e:
            self._logger.warning(f"Failed to get southbound summary: {e}")

        return result

    def is_available(self) -> bool:
        """
        检查AkShare是否可用。

        Returns:
            是否可用
        """
        if not AKSHARE_AVAILABLE:
            return False
        try:
            # 尝试获取一个简单的数据
            df = ak.stock_hsgt_north_net_flow_in_em()
            return df is not None and not df.empty
        except Exception:
            return False


# 单例实例
_akshare_source: Optional[AkShareSource] = None


def get_akshare_source() -> AkShareSource:
    """获取AkShare数据源单例。"""
    global _akshare_source
    if _akshare_source is None:
        _akshare_source = AkShareSource()
    return _akshare_source


__all__ = ["AkShareSource", "get_akshare_source", "AKSHARE_AVAILABLE"]
