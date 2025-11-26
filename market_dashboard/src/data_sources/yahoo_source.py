"""
Yahoo Finance Data Source Module

使用yfinance库获取股票、ETF、期货、指数和汇率数据。
"""

from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Union

import pandas as pd
import yfinance as yf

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


class YahooFinanceSource(DataSource):
    """
    Yahoo Finance数据源。

    支持获取：
    - 股票价格 (AAPL, MSFT, etc.)
    - ETF (SPY, QQQ, HYG, etc.)
    - 指数 (^VIX, ^TNX, ^SPX, etc.)
    - 期货 (GC=F, CL=F, etc.)
    - 汇率 (AUDJPY=X, EURUSD=X, etc.)
    - 加密货币 (BTC-USD, ETH-USD, etc.)
    """

    def __init__(self, timeout: int = 30, max_retries: int = 3):
        """
        初始化Yahoo Finance数据源。

        Args:
            timeout: 请求超时时间（秒）
            max_retries: 最大重试次数
        """
        super().__init__(
            name="yahoo",
            timeout=timeout,
            max_retries=max_retries,
        )

    def fetch(
        self,
        indicator: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        interval: str = "1d",
        **kwargs,
    ) -> TimeSeries:
        """
        获取指标历史数据。

        Args:
            indicator: Yahoo Finance ticker符号
            start_date: 开始日期，默认30天前
            end_date: 结束日期，默认今天
            interval: 数据间隔 (1d, 1h, 5m, etc.)
            **kwargs: 额外参数

        Returns:
            TimeSeries对象

        Raises:
            DataFetchError: 数据获取失败
        """
        if end_date is None:
            end_date = now()
        if start_date is None:
            start_date = end_date - timedelta(days=30)

        self._logger.info(
            f"Fetching {indicator} from {start_date.date()} to {end_date.date()}"
        )

        try:
            ticker = yf.Ticker(indicator)
            df = self._retry_with_backoff(
                ticker.history,
                start=start_date,
                end=end_date,
                interval=interval,
            )

            if df.empty:
                raise DataFetchError(f"No data returned for {indicator}")

            # 标准化列名
            df = df.reset_index()
            df = df.rename(columns={
                "Date": "timestamp",
                "Datetime": "timestamp",
                "Close": "value",
                "Open": "open",
                "High": "high",
                "Low": "low",
                "Volume": "volume",
            })

            # 确保有必要的列
            if "value" not in df.columns:
                if "Adj Close" in df.columns:
                    df["value"] = df["Adj Close"]
                else:
                    raise DataFetchError(f"No price data for {indicator}")

            # 设置时间索引
            df["timestamp"] = pd.to_datetime(df["timestamp"])
            df = df.set_index("timestamp")

            return TimeSeries(
                data=df[["value"]].copy(),
                indicator=indicator,
                source=self.name,
                start_date=start_date,
                end_date=end_date,
                metadata={"interval": interval},
            )

        except Exception as e:
            self._logger.error(f"Failed to fetch {indicator}: {e}")
            raise DataFetchError(f"Failed to fetch {indicator}: {e}") from e

    def fetch_latest(
        self,
        indicator: str,
        **kwargs,
    ) -> DataPoint:
        """
        获取指标最新数据点。

        Args:
            indicator: Yahoo Finance ticker符号
            **kwargs: 额外参数

        Returns:
            DataPoint对象

        Raises:
            DataFetchError: 数据获取失败
        """
        try:
            ticker = yf.Ticker(indicator)
            info = self._retry_with_backoff(lambda: ticker.info)

            # 尝试获取最新价格
            price = None
            for field in ["regularMarketPrice", "previousClose", "ask", "bid"]:
                if field in info and info[field] is not None:
                    price = info[field]
                    break

            if price is None:
                # 回退到历史数据
                ts = self.fetch(indicator, start_date=now() - timedelta(days=5))
                if ts.latest_value is not None:
                    return ts.to_datapoint()
                raise DataFetchError(f"No price data for {indicator}")

            return DataPoint(
                value=float(price),
                timestamp=now(),
                source=self.name,
                indicator=indicator,
                metadata={"raw_info": {k: v for k, v in info.items() if v is not None}[:10] if isinstance(info, dict) else {}},
            )

        except Exception as e:
            self._logger.error(f"Failed to fetch latest {indicator}: {e}")
            raise DataFetchError(f"Failed to fetch latest {indicator}: {e}") from e

    def fetch_multiple(
        self,
        indicators: List[str],
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        **kwargs,
    ) -> Dict[str, TimeSeries]:
        """
        批量获取多个指标数据。

        Args:
            indicators: ticker符号列表
            start_date: 开始日期
            end_date: 结束日期
            **kwargs: 额外参数

        Returns:
            {indicator: TimeSeries} 字典
        """
        if end_date is None:
            end_date = now()
        if start_date is None:
            start_date = end_date - timedelta(days=30)

        self._logger.info(f"Fetching {len(indicators)} tickers")

        try:
            # 使用yfinance的批量下载
            df = self._retry_with_backoff(
                yf.download,
                tickers=" ".join(indicators),
                start=start_date,
                end=end_date,
                group_by="ticker",
                threads=True,
            )

            results = {}
            for indicator in indicators:
                try:
                    if len(indicators) == 1:
                        ticker_df = df.copy()
                    else:
                        ticker_df = df[indicator].copy()

                    ticker_df = ticker_df.reset_index()
                    ticker_df = ticker_df.rename(columns={
                        "Date": "timestamp",
                        "Close": "value",
                    })
                    ticker_df["timestamp"] = pd.to_datetime(ticker_df["timestamp"])
                    ticker_df = ticker_df.set_index("timestamp")

                    results[indicator] = TimeSeries(
                        data=ticker_df[["value"]].dropna(),
                        indicator=indicator,
                        source=self.name,
                        start_date=start_date,
                        end_date=end_date,
                    )
                except Exception as e:
                    self._logger.warning(f"Failed to process {indicator}: {e}")

            return results

        except Exception as e:
            self._logger.error(f"Failed to fetch multiple tickers: {e}")
            raise DataFetchError(f"Failed to fetch multiple tickers: {e}") from e

    def get_ticker_info(self, indicator: str) -> Dict[str, Any]:
        """
        获取ticker详细信息。

        Args:
            indicator: ticker符号

        Returns:
            ticker信息字典
        """
        try:
            ticker = yf.Ticker(indicator)
            return self._retry_with_backoff(lambda: ticker.info)
        except Exception as e:
            self._logger.error(f"Failed to get info for {indicator}: {e}")
            return {}

    def calculate_ratio(
        self,
        numerator: str,
        denominator: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> TimeSeries:
        """
        计算两个指标的比率。

        Args:
            numerator: 分子ticker
            denominator: 分母ticker
            start_date: 开始日期
            end_date: 结束日期

        Returns:
            比率的TimeSeries
        """
        data = self.fetch_multiple(
            [numerator, denominator],
            start_date=start_date,
            end_date=end_date,
        )

        if numerator not in data or denominator not in data:
            raise DataFetchError(
                f"Failed to fetch data for ratio calculation: {numerator}/{denominator}"
            )

        num_df = data[numerator].data
        den_df = data[denominator].data

        # 对齐日期
        aligned = pd.concat([num_df, den_df], axis=1)
        aligned.columns = ["numerator", "denominator"]
        aligned = aligned.dropna()

        # 计算比率
        ratio_df = pd.DataFrame(index=aligned.index)
        ratio_df["value"] = aligned["numerator"] / aligned["denominator"]

        return TimeSeries(
            data=ratio_df,
            indicator=f"{numerator}/{denominator}",
            source=self.name,
            start_date=start_date or (now() - timedelta(days=30)),
            end_date=end_date or now(),
            metadata={
                "numerator": numerator,
                "denominator": denominator,
            },
        )

    def is_available(self) -> bool:
        """
        检查Yahoo Finance是否可用。

        Returns:
            是否可用
        """
        try:
            ticker = yf.Ticker("SPY")
            info = ticker.info
            return "regularMarketPrice" in info or "previousClose" in info
        except Exception:
            return False


# 单例实例
_yahoo_source: Optional[YahooFinanceSource] = None


def get_yahoo_source() -> YahooFinanceSource:
    """获取Yahoo Finance数据源单例。"""
    global _yahoo_source
    if _yahoo_source is None:
        _yahoo_source = YahooFinanceSource()
    return _yahoo_source


__all__ = ["YahooFinanceSource", "get_yahoo_source"]
