"""
FRED (Federal Reserve Economic Data) Data Source Module

使用fredapi库获取美联储经济数据，包括：
- 流动性指标 (WALCL, WRESBAL, RRPONTSYD, etc.)
- 利率数据 (DFII10, SOFR, EFFR, etc.)
- 国债收益率 (DGS10, DGS2, etc.)
"""

import os
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import pandas as pd
from fredapi import Fred

from ..utils.cache import cached
from ..utils.logger import get_logger
from ..utils.time_utils import get_date_range, now
from .base import (
    DataFetchError,
    DataPoint,
    DataSource,
    TimeSeries,
)

logger = get_logger(__name__)


class FREDSource(DataSource):
    """
    FRED数据源。

    常用指标代码：
    - WALCL: Federal Reserve Total Assets (Fed资产负债表)
    - WRESBAL: Reserve Balances (银行准备金)
    - RRPONTSYD: Overnight Reverse Repurchase Agreements (逆回购)
    - WTREGEN: Treasury General Account (财政部TGA)
    - DFII10: 10-Year Treasury Inflation-Indexed Security (10Y TIPS实际利率)
    - SOFR: Secured Overnight Financing Rate
    - EFFR: Effective Federal Funds Rate
    - DGS10: 10-Year Treasury Constant Maturity Rate
    - DGS2: 2-Year Treasury Constant Maturity Rate
    - DGS3MO: 3-Month Treasury Bill Secondary Market Rate
    """

    # 常用FRED系列代码映射
    SERIES_MAP = {
        # 流动性指标
        "fed_assets": "WALCL",
        "bank_reserves": "WRESBAL",
        "reverse_repo": "RRPONTSYD",
        "tga": "WTREGEN",

        # 利率指标
        "real_rate_10y": "DFII10",
        "sofr": "SOFR",
        "effr": "EFFR",

        # 国债收益率
        "yield_10y": "DGS10",
        "yield_2y": "DGS2",
        "yield_3m": "DGS3MO",
        "yield_30y": "DGS30",

        # 信用利差相关
        "baa_yield": "DBAA",
        "aaa_yield": "DAAA",
    }

    def __init__(
        self,
        api_key: Optional[str] = None,
        timeout: int = 30,
        max_retries: int = 3,
    ):
        """
        初始化FRED数据源。

        Args:
            api_key: FRED API密钥，如果为None则从环境变量FRED_API_KEY获取
            timeout: 请求超时时间（秒）
            max_retries: 最大重试次数
        """
        api_key = api_key or os.environ.get("FRED_API_KEY")
        if not api_key:
            logger.warning(
                "FRED API key not found. Set FRED_API_KEY environment variable."
            )

        super().__init__(
            name="fred",
            api_key=api_key,
            timeout=timeout,
            max_retries=max_retries,
        )

        self._client: Optional[Fred] = None
        if api_key:
            self._client = Fred(api_key=api_key)

    def _get_series_code(self, indicator: str) -> str:
        """
        获取FRED系列代码。

        Args:
            indicator: 指标名称或代码

        Returns:
            FRED系列代码
        """
        # 如果是别名，转换为FRED代码
        return self.SERIES_MAP.get(indicator.lower(), indicator.upper())

    def fetch(
        self,
        indicator: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        **kwargs,
    ) -> TimeSeries:
        """
        获取FRED指标历史数据。

        Args:
            indicator: FRED系列代码或别名
            start_date: 开始日期，默认1年前
            end_date: 结束日期，默认今天
            **kwargs: 额外参数

        Returns:
            TimeSeries对象

        Raises:
            DataFetchError: 数据获取失败
        """
        if self._client is None:
            raise DataFetchError("FRED API key not configured")

        if end_date is None:
            end_date = now()
        if start_date is None:
            start_date = end_date - timedelta(days=365)

        series_code = self._get_series_code(indicator)
        self._logger.info(
            f"Fetching FRED {series_code} from {start_date.date()} to {end_date.date()}"
        )

        try:
            series = self._retry_with_backoff(
                self._client.get_series,
                series_code,
                observation_start=start_date,
                observation_end=end_date,
            )

            if series is None or series.empty:
                raise DataFetchError(f"No data returned for {series_code}")

            # 转换为DataFrame
            df = pd.DataFrame({"value": series})
            df.index = pd.to_datetime(df.index)
            df.index.name = "timestamp"

            # 删除NaN值
            df = df.dropna()

            return TimeSeries(
                data=df,
                indicator=series_code,
                source=self.name,
                start_date=start_date,
                end_date=end_date,
                metadata={"original_indicator": indicator},
            )

        except Exception as e:
            self._logger.error(f"Failed to fetch FRED {series_code}: {e}")
            raise DataFetchError(f"Failed to fetch FRED {series_code}: {e}") from e

    def fetch_latest(
        self,
        indicator: str,
        **kwargs,
    ) -> DataPoint:
        """
        获取FRED指标最新数据点。

        Args:
            indicator: FRED系列代码或别名
            **kwargs: 额外参数

        Returns:
            DataPoint对象

        Raises:
            DataFetchError: 数据获取失败
        """
        # FRED数据通常有延迟，获取最近30天数据取最新值
        ts = self.fetch(
            indicator,
            start_date=now() - timedelta(days=30),
            end_date=now(),
        )
        dp = ts.to_datapoint()
        if dp is None:
            raise DataFetchError(f"No data for {indicator}")
        return dp

    def fetch_multiple(
        self,
        indicators: List[str],
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> Dict[str, TimeSeries]:
        """
        批量获取多个FRED指标。

        Args:
            indicators: 指标列表
            start_date: 开始日期
            end_date: 结束日期

        Returns:
            {indicator: TimeSeries} 字典
        """
        results = {}
        for indicator in indicators:
            try:
                results[indicator] = self.fetch(
                    indicator,
                    start_date=start_date,
                    end_date=end_date,
                )
            except Exception as e:
                self._logger.warning(f"Failed to fetch {indicator}: {e}")
        return results

    def calculate_net_liquidity(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> TimeSeries:
        """
        计算Fed净流动性。

        计算公式: WALCL - WTREGEN - RRPONTSYD

        Args:
            start_date: 开始日期
            end_date: 结束日期

        Returns:
            净流动性TimeSeries
        """
        indicators = ["WALCL", "WTREGEN", "RRPONTSYD"]
        data = self.fetch_multiple(indicators, start_date, end_date)

        if len(data) < 3:
            raise DataFetchError("Failed to fetch all components for net liquidity")

        # 对齐日期并计算
        walcl = data["WALCL"].data
        tga = data["WTREGEN"].data
        rrp = data["RRPONTSYD"].data

        # 合并数据，使用外连接保留所有日期
        combined = pd.concat([walcl, tga, rrp], axis=1)
        combined.columns = ["walcl", "tga", "rrp"]

        # 前向填充缺失值（FRED数据更新频率不同）
        combined = combined.ffill()
        combined = combined.dropna()

        # 计算净流动性
        result = pd.DataFrame(index=combined.index)
        result["value"] = combined["walcl"] - combined["tga"] - combined["rrp"]

        return TimeSeries(
            data=result,
            indicator="FED_NET_LIQUIDITY",
            source=self.name,
            start_date=start_date or (now() - timedelta(days=365)),
            end_date=end_date or now(),
            metadata={
                "calculation": "WALCL - WTREGEN - RRPONTSYD",
                "components": indicators,
            },
        )

    def calculate_sofr_effr_spread(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> TimeSeries:
        """
        计算SOFR-EFFR利差。

        Args:
            start_date: 开始日期
            end_date: 结束日期

        Returns:
            利差TimeSeries (单位: 基点)
        """
        data = self.fetch_multiple(["SOFR", "EFFR"], start_date, end_date)

        if len(data) < 2:
            raise DataFetchError("Failed to fetch SOFR and EFFR")

        sofr = data["SOFR"].data
        effr = data["EFFR"].data

        combined = pd.concat([sofr, effr], axis=1)
        combined.columns = ["sofr", "effr"]
        combined = combined.ffill().dropna()

        result = pd.DataFrame(index=combined.index)
        # 转换为基点
        result["value"] = (combined["sofr"] - combined["effr"]) * 100

        return TimeSeries(
            data=result,
            indicator="SOFR_EFFR_SPREAD",
            source=self.name,
            start_date=start_date or (now() - timedelta(days=365)),
            end_date=end_date or now(),
            metadata={
                "calculation": "(SOFR - EFFR) * 100",
                "unit": "basis_points",
            },
        )

    def get_series_info(self, indicator: str) -> Dict[str, Any]:
        """
        获取FRED系列信息。

        Args:
            indicator: FRED系列代码

        Returns:
            系列信息字典
        """
        if self._client is None:
            return {}

        series_code = self._get_series_code(indicator)
        try:
            info = self._client.get_series_info(series_code)
            return info.to_dict() if hasattr(info, "to_dict") else dict(info)
        except Exception as e:
            self._logger.warning(f"Failed to get info for {series_code}: {e}")
            return {}

    def is_available(self) -> bool:
        """
        检查FRED API是否可用。

        Returns:
            是否可用
        """
        if self._client is None:
            return False
        try:
            # 尝试获取一个简单的系列
            series = self._client.get_series(
                "DGS10",
                observation_start=now() - timedelta(days=7),
            )
            return series is not None and not series.empty
        except Exception:
            return False


# 单例实例
_fred_source: Optional[FREDSource] = None


def get_fred_source() -> FREDSource:
    """获取FRED数据源单例。"""
    global _fred_source
    if _fred_source is None:
        _fred_source = FREDSource()
    return _fred_source


__all__ = ["FREDSource", "get_fred_source"]
