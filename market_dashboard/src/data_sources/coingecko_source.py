"""
CoinGecko Data Source Module

使用CoinGecko API获取加密货币数据，包括：
- 比特币、以太坊等主流加密货币价格
- 市场总览数据（总市值、BTC主导率等）
- Fear & Greed指数
"""

import os
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import pandas as pd
import requests

from ..utils.cache import cached
from ..utils.logger import get_logger
from ..utils.time_utils import from_timestamp, now, to_timestamp
from .base import (
    DataFetchError,
    DataPoint,
    DataSource,
    RateLimitError,
    TimeSeries,
)

logger = get_logger(__name__)


class CoinGeckoSource(DataSource):
    """
    CoinGecko数据源。

    支持获取：
    - 加密货币价格和24h变化
    - 市场总览数据（总市值、BTC主导率、24h成交量等）
    - 单独的Fear & Greed指数（来自alternative.me）

    注意：
    - 免费API有速率限制（约10-50次/分钟）
    - Pro API需要付费
    """

    BASE_URL = "https://api.coingecko.com/api/v3"
    PRO_BASE_URL = "https://pro-api.coingecko.com/api/v3"
    FEAR_GREED_URL = "https://api.alternative.me/fng/"

    # 常用币种ID映射
    COIN_MAP = {
        "btc": "bitcoin",
        "eth": "ethereum",
        "usdt": "tether",
        "usdc": "usd-coin",
        "bnb": "binancecoin",
        "sol": "solana",
        "xrp": "ripple",
        "ada": "cardano",
        "doge": "dogecoin",
    }

    def __init__(
        self,
        api_key: Optional[str] = None,
        timeout: int = 30,
        max_retries: int = 3,
    ):
        """
        初始化CoinGecko数据源。

        Args:
            api_key: CoinGecko Pro API密钥（可选）
            timeout: 请求超时时间（秒）
            max_retries: 最大重试次数
        """
        api_key = api_key or os.environ.get("CG_API_KEY")

        super().__init__(
            name="coingecko",
            api_key=api_key,
            timeout=timeout,
            max_retries=max_retries,
        )

        # 根据是否有API key选择基础URL
        if api_key:
            self.base_url = self.PRO_BASE_URL
            self._headers = {"x-cg-pro-api-key": api_key}
            self._logger.info("Using CoinGecko Pro API")
        else:
            self.base_url = self.BASE_URL
            self._headers = {}
            self._logger.info("Using CoinGecko free API (rate limited)")

    def _get_coin_id(self, coin: str) -> str:
        """
        获取CoinGecko币种ID。

        Args:
            coin: 币种符号或ID

        Returns:
            CoinGecko币种ID
        """
        return self.COIN_MAP.get(coin.lower(), coin.lower())

    def _make_request(
        self,
        endpoint: str,
        params: Optional[Dict] = None,
    ) -> Dict[str, Any]:
        """
        发送API请求。

        Args:
            endpoint: API端点
            params: 请求参数

        Returns:
            响应JSON

        Raises:
            DataFetchError: 请求失败
            RateLimitError: 触发速率限制
        """
        url = f"{self.base_url}/{endpoint}"

        try:
            response = requests.get(
                url,
                params=params,
                headers=self._headers,
                timeout=self.timeout,
            )

            if response.status_code == 429:
                raise RateLimitError("CoinGecko rate limit exceeded")

            response.raise_for_status()
            return response.json()

        except requests.exceptions.RequestException as e:
            raise DataFetchError(f"CoinGecko API request failed: {e}") from e

    def fetch(
        self,
        indicator: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        **kwargs,
    ) -> TimeSeries:
        """
        获取加密货币历史价格。

        Args:
            indicator: 币种ID (bitcoin, ethereum, etc.)
            start_date: 开始日期
            end_date: 结束日期
            **kwargs: 额外参数
                - vs_currency: 报价货币，默认usd

        Returns:
            TimeSeries对象

        Raises:
            DataFetchError: 数据获取失败
        """
        if end_date is None:
            end_date = now()
        if start_date is None:
            start_date = end_date - timedelta(days=30)

        coin_id = self._get_coin_id(indicator)
        vs_currency = kwargs.get("vs_currency", "usd")

        self._logger.info(f"Fetching {coin_id} price history")

        try:
            # 计算时间范围（天数）
            days = (end_date - start_date).days
            if days <= 0:
                days = 1

            data = self._retry_with_backoff(
                self._make_request,
                f"coins/{coin_id}/market_chart",
                params={
                    "vs_currency": vs_currency,
                    "days": days,
                    "interval": "daily",
                },
            )

            if "prices" not in data:
                raise DataFetchError(f"No price data for {coin_id}")

            # 转换为DataFrame
            prices = data["prices"]
            df = pd.DataFrame(prices, columns=["timestamp", "value"])
            df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms")
            df = df.set_index("timestamp")

            return TimeSeries(
                data=df,
                indicator=coin_id,
                source=self.name,
                start_date=start_date,
                end_date=end_date,
                metadata={"vs_currency": vs_currency},
            )

        except Exception as e:
            self._logger.error(f"Failed to fetch {coin_id}: {e}")
            raise DataFetchError(f"Failed to fetch {coin_id}: {e}") from e

    def fetch_latest(
        self,
        indicator: str,
        **kwargs,
    ) -> DataPoint:
        """
        获取加密货币最新价格。

        Args:
            indicator: 币种ID
            **kwargs: 额外参数

        Returns:
            DataPoint对象

        Raises:
            DataFetchError: 数据获取失败
        """
        coin_id = self._get_coin_id(indicator)
        vs_currency = kwargs.get("vs_currency", "usd")

        try:
            data = self._retry_with_backoff(
                self._make_request,
                f"simple/price",
                params={
                    "ids": coin_id,
                    "vs_currencies": vs_currency,
                    "include_24hr_change": "true",
                    "include_market_cap": "true",
                    "include_24hr_vol": "true",
                },
            )

            if coin_id not in data:
                raise DataFetchError(f"No data for {coin_id}")

            coin_data = data[coin_id]
            price = coin_data.get(vs_currency)

            if price is None:
                raise DataFetchError(f"No price for {coin_id}")

            return DataPoint(
                value=float(price),
                timestamp=now(),
                source=self.name,
                indicator=coin_id,
                metadata={
                    "vs_currency": vs_currency,
                    "change_24h": coin_data.get(f"{vs_currency}_24h_change"),
                    "market_cap": coin_data.get(f"{vs_currency}_market_cap"),
                    "volume_24h": coin_data.get(f"{vs_currency}_24h_vol"),
                },
            )

        except Exception as e:
            self._logger.error(f"Failed to fetch latest {coin_id}: {e}")
            raise DataFetchError(f"Failed to fetch latest {coin_id}: {e}") from e

    def fetch_global_data(self) -> Dict[str, Any]:
        """
        获取全球加密货币市场数据。

        Returns:
            市场数据字典，包含：
            - total_market_cap: 总市值
            - total_volume: 24h总成交量
            - btc_dominance: BTC主导率
            - eth_dominance: ETH主导率
            - active_cryptocurrencies: 活跃币种数
        """
        try:
            data = self._retry_with_backoff(
                self._make_request,
                "global",
            )

            if "data" not in data:
                raise DataFetchError("No global data returned")

            global_data = data["data"]

            return {
                "total_market_cap_usd": global_data.get("total_market_cap", {}).get("usd"),
                "total_volume_24h_usd": global_data.get("total_volume", {}).get("usd"),
                "btc_dominance": global_data.get("market_cap_percentage", {}).get("btc"),
                "eth_dominance": global_data.get("market_cap_percentage", {}).get("eth"),
                "active_cryptocurrencies": global_data.get("active_cryptocurrencies"),
                "market_cap_change_24h": global_data.get("market_cap_change_percentage_24h_usd"),
                "updated_at": global_data.get("updated_at"),
            }

        except Exception as e:
            self._logger.error(f"Failed to fetch global data: {e}")
            raise DataFetchError(f"Failed to fetch global data: {e}") from e

    def fetch_fear_greed_index(self) -> DataPoint:
        """
        获取加密货币Fear & Greed指数。

        数据来源：alternative.me

        Returns:
            DataPoint对象，value为0-100的指数
            - 0-25: Extreme Fear
            - 25-45: Fear
            - 45-55: Neutral
            - 55-75: Greed
            - 75-100: Extreme Greed
        """
        try:
            response = requests.get(
                self.FEAR_GREED_URL,
                params={"limit": 1},
                timeout=self.timeout,
            )
            response.raise_for_status()
            data = response.json()

            if "data" not in data or not data["data"]:
                raise DataFetchError("No Fear & Greed data returned")

            fng_data = data["data"][0]

            return DataPoint(
                value=float(fng_data["value"]),
                timestamp=from_timestamp(int(fng_data["timestamp"])),
                source="alternative.me",
                indicator="FEAR_GREED_INDEX",
                metadata={
                    "classification": fng_data.get("value_classification"),
                },
            )

        except Exception as e:
            self._logger.error(f"Failed to fetch Fear & Greed index: {e}")
            raise DataFetchError(f"Failed to fetch Fear & Greed index: {e}") from e

    def fetch_fear_greed_history(
        self,
        days: int = 30,
    ) -> TimeSeries:
        """
        获取Fear & Greed指数历史数据。

        Args:
            days: 获取天数

        Returns:
            TimeSeries对象
        """
        try:
            response = requests.get(
                self.FEAR_GREED_URL,
                params={"limit": days},
                timeout=self.timeout,
            )
            response.raise_for_status()
            data = response.json()

            if "data" not in data or not data["data"]:
                raise DataFetchError("No Fear & Greed history returned")

            records = []
            for item in data["data"]:
                records.append({
                    "timestamp": from_timestamp(int(item["timestamp"])),
                    "value": float(item["value"]),
                })

            df = pd.DataFrame(records)
            df = df.set_index("timestamp")
            df = df.sort_index()

            return TimeSeries(
                data=df,
                indicator="FEAR_GREED_INDEX",
                source="alternative.me",
                start_date=df.index.min(),
                end_date=df.index.max(),
            )

        except Exception as e:
            self._logger.error(f"Failed to fetch Fear & Greed history: {e}")
            raise DataFetchError(f"Failed to fetch Fear & Greed history: {e}") from e

    def fetch_multiple_prices(
        self,
        coins: List[str],
        vs_currency: str = "usd",
    ) -> Dict[str, DataPoint]:
        """
        批量获取多个币种最新价格。

        Args:
            coins: 币种ID列表
            vs_currency: 报价货币

        Returns:
            {coin_id: DataPoint} 字典
        """
        coin_ids = [self._get_coin_id(c) for c in coins]

        try:
            data = self._retry_with_backoff(
                self._make_request,
                "simple/price",
                params={
                    "ids": ",".join(coin_ids),
                    "vs_currencies": vs_currency,
                    "include_24hr_change": "true",
                },
            )

            results = {}
            for coin_id in coin_ids:
                if coin_id in data:
                    coin_data = data[coin_id]
                    results[coin_id] = DataPoint(
                        value=float(coin_data[vs_currency]),
                        timestamp=now(),
                        source=self.name,
                        indicator=coin_id,
                        metadata={
                            "change_24h": coin_data.get(f"{vs_currency}_24h_change"),
                        },
                    )

            return results

        except Exception as e:
            self._logger.error(f"Failed to fetch multiple prices: {e}")
            raise DataFetchError(f"Failed to fetch multiple prices: {e}") from e

    def calculate_eth_btc_ratio(self) -> DataPoint:
        """
        计算ETH/BTC比率。

        Returns:
            DataPoint对象
        """
        prices = self.fetch_multiple_prices(["bitcoin", "ethereum"])

        if "bitcoin" not in prices or "ethereum" not in prices:
            raise DataFetchError("Failed to get BTC or ETH price")

        btc_price = prices["bitcoin"].value
        eth_price = prices["ethereum"].value

        ratio = eth_price / btc_price if btc_price > 0 else 0

        return DataPoint(
            value=ratio,
            timestamp=now(),
            source=self.name,
            indicator="ETH_BTC_RATIO",
            metadata={
                "btc_price": btc_price,
                "eth_price": eth_price,
            },
        )

    def is_available(self) -> bool:
        """
        检查CoinGecko API是否可用。

        Returns:
            是否可用
        """
        try:
            response = requests.get(
                f"{self.base_url}/ping",
                headers=self._headers,
                timeout=10,
            )
            return response.status_code == 200
        except Exception:
            return False


# 单例实例
_coingecko_source: Optional[CoinGeckoSource] = None


def get_coingecko_source() -> CoinGeckoSource:
    """获取CoinGecko数据源单例。"""
    global _coingecko_source
    if _coingecko_source is None:
        _coingecko_source = CoinGeckoSource()
    return _coingecko_source


__all__ = ["CoinGeckoSource", "get_coingecko_source"]
