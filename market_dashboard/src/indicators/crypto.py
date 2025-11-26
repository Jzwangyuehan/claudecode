"""
Crypto Sentiment Module (加密情绪)

The Speculation Meter - 投机情绪
加密市场是风险偏好的放大器。

包含指标：
- BTC价格
- BTC 24h涨跌
- ETH/BTC比率
- BTC主导率
- 24h总成交量
- 稳定币占比
- Fear & Greed Index
"""

from datetime import datetime, timedelta
from typing import Dict, Optional

import pandas as pd

from ..data_sources import get_coingecko_source, get_yahoo_source
from ..data_sources.base import TimeSeries, DataPoint
from ..processors.normalizer import Normalizer
from ..processors.sparkline_gen import SparklineGenerator
from ..utils.logger import get_logger
from .base import IndicatorModule, IndicatorValue, ModuleResult

logger = get_logger(__name__)


class CryptoModule(IndicatorModule):
    """
    加密情绪模块。

    The Speculation Meter - 投机情绪。
    """

    MODULE_NAME = "crypto"
    MODULE_NAME_CN = "加密情绪"
    MODULE_ICON = "₿"

    def __init__(
        self,
        normalizer: Optional[Normalizer] = None,
        sparkline_generator: Optional[SparklineGenerator] = None,
    ):
        """初始化加密情绪模块。"""
        super().__init__(normalizer, sparkline_generator)

        # 指标权重
        self.weights = {
            "btc_price": 0.20,
            "btc_24h_change": 0.15,
            "eth_btc_ratio": 0.15,
            "btc_dominance": 0.15,
            "total_volume_24h": 0.15,
            "fear_greed_index": 0.10,
            "stablecoin_ratio": 0.10,
        }

        # 数据源
        self.coingecko = get_coingecko_source()
        self.yahoo = get_yahoo_source()

    def fetch_data(self) -> Dict[str, any]:
        """
        获取加密市场数据。

        Returns:
            数据字典
        """
        data = {}
        end_date = datetime.now()
        start_date = end_date - timedelta(days=60)

        # BTC历史价格
        try:
            data["btc_history"] = self.coingecko.fetch(
                "bitcoin", start_date, end_date
            )
        except Exception as e:
            self._logger.warning(f"Failed to fetch BTC history: {e}")
            # 回退到Yahoo
            try:
                data["btc_history"] = self.yahoo.fetch(
                    "BTC-USD", start_date, end_date
                )
            except Exception as e2:
                self._logger.warning(f"Failed to fetch BTC from Yahoo: {e2}")

        # BTC最新价格和24h变化
        try:
            data["btc_latest"] = self.coingecko.fetch_latest("bitcoin")
        except Exception as e:
            self._logger.warning(f"Failed to fetch BTC latest: {e}")

        # ETH历史价格（用于计算比率）
        try:
            data["eth_history"] = self.coingecko.fetch(
                "ethereum", start_date, end_date
            )
        except Exception as e:
            self._logger.warning(f"Failed to fetch ETH history: {e}")

        # ETH/BTC比率
        try:
            data["eth_btc_ratio"] = self.coingecko.calculate_eth_btc_ratio()
        except Exception as e:
            self._logger.warning(f"Failed to calculate ETH/BTC ratio: {e}")

        # 全球市场数据
        try:
            data["global_data"] = self.coingecko.fetch_global_data()
        except Exception as e:
            self._logger.warning(f"Failed to fetch global data: {e}")

        # Fear & Greed指数
        try:
            data["fear_greed"] = self.coingecko.fetch_fear_greed_index()
        except Exception as e:
            self._logger.warning(f"Failed to fetch Fear & Greed: {e}")

        # Fear & Greed历史
        try:
            data["fear_greed_history"] = self.coingecko.fetch_fear_greed_history(30)
        except Exception as e:
            self._logger.warning(f"Failed to fetch Fear & Greed history: {e}")

        return data

    def calculate(self) -> ModuleResult:
        """
        计算加密情绪模块结果。

        Returns:
            ModuleResult对象
        """
        self._logger.info("Calculating crypto module")

        # 获取数据
        data = self.fetch_data()

        # 处理各指标
        indicators = {}

        # BTC价格
        if "btc_history" in data:
            indicators["btc_price"] = self.process_indicator(
                name="btc_price",
                name_cn="BTC价格",
                timeseries=data["btc_history"],
                direction="positive",
                unit="usd",
                weight=self.weights["btc_price"],
            )

        # BTC 24h变化
        if "btc_latest" in data:
            btc_latest = data["btc_latest"]
            change_24h = btc_latest.metadata.get("change_24h", 0)

            indicators["btc_24h_change"] = IndicatorValue(
                name="btc_24h_change",
                name_cn="BTC 24h涨跌",
                value=change_24h if change_24h else 0,
                unit="percent",
                timestamp=btc_latest.timestamp,
                metadata={
                    "direction": "positive",
                    "weight": self.weights["btc_24h_change"],
                },
            )

            # 24h变化水平标记
            if change_24h:
                if change_24h > 10:
                    indicators["btc_24h_change"].metadata["level"] = "暴涨"
                elif change_24h > 5:
                    indicators["btc_24h_change"].metadata["level"] = "大涨"
                elif change_24h > 2:
                    indicators["btc_24h_change"].metadata["level"] = "上涨"
                elif change_24h > -2:
                    indicators["btc_24h_change"].metadata["level"] = "震荡"
                elif change_24h > -5:
                    indicators["btc_24h_change"].metadata["level"] = "下跌"
                elif change_24h > -10:
                    indicators["btc_24h_change"].metadata["level"] = "大跌"
                else:
                    indicators["btc_24h_change"].metadata["level"] = "崩盘"

        # ETH/BTC比率
        if "eth_btc_ratio" in data:
            eth_btc = data["eth_btc_ratio"]
            indicators["eth_btc_ratio"] = IndicatorValue(
                name="eth_btc_ratio",
                name_cn="ETH/BTC比率",
                value=eth_btc.value,
                unit="ratio",
                timestamp=eth_btc.timestamp,
                metadata={
                    "direction": "positive",  # ETH强=风险偏好高
                    "weight": self.weights["eth_btc_ratio"],
                },
            )

        # 全球市场数据
        if "global_data" in data:
            global_data = data["global_data"]

            # BTC主导率
            btc_dom = global_data.get("btc_dominance")
            if btc_dom:
                indicators["btc_dominance"] = IndicatorValue(
                    name="btc_dominance",
                    name_cn="BTC主导率",
                    value=btc_dom,
                    unit="percent",
                    timestamp=datetime.now(),
                    metadata={
                        "direction": "negative",  # 主导率高=保守
                        "weight": self.weights["btc_dominance"],
                    },
                )
                # 主导率水平标记
                if btc_dom > 55:
                    indicators["btc_dominance"].metadata["level"] = "保守（资金集中BTC）"
                elif btc_dom > 50:
                    indicators["btc_dominance"].metadata["level"] = "中性"
                else:
                    indicators["btc_dominance"].metadata["level"] = "风险偏好高（山寨币活跃）"

            # 24h总成交量
            total_vol = global_data.get("total_volume_24h_usd")
            if total_vol:
                indicators["total_volume_24h"] = IndicatorValue(
                    name="total_volume_24h",
                    name_cn="24h总成交量",
                    value=total_vol / 1e9,  # 转换为十亿
                    unit="billion",
                    timestamp=datetime.now(),
                    metadata={
                        "direction": "positive",
                        "weight": self.weights["total_volume_24h"],
                    },
                )

        # Fear & Greed指数
        if "fear_greed" in data:
            fg = data["fear_greed"]
            indicators["fear_greed_index"] = IndicatorValue(
                name="fear_greed_index",
                name_cn="Fear & Greed Index",
                value=fg.value,
                unit="index",
                timestamp=fg.timestamp,
                metadata={
                    "direction": "positive",
                    "weight": self.weights["fear_greed_index"],
                    "classification": fg.metadata.get("classification", ""),
                },
            )

            # 生成Sparkline（如果有历史数据）
            if "fear_greed_history" in data:
                fg_history = data["fear_greed_history"]
                sparkline = self.sparkline_gen.generate(fg_history.data["value"])
                indicators["fear_greed_index"].sparkline = sparkline

            # 情绪水平标记
            fg_value = fg.value
            if fg_value < 25:
                indicators["fear_greed_index"].metadata["level"] = "极度恐慌"
                indicators["fear_greed_index"].metadata["signal"] = "反向买入机会？"
            elif fg_value < 40:
                indicators["fear_greed_index"].metadata["level"] = "恐慌"
            elif fg_value < 55:
                indicators["fear_greed_index"].metadata["level"] = "中性"
            elif fg_value < 75:
                indicators["fear_greed_index"].metadata["level"] = "贪婪"
            else:
                indicators["fear_greed_index"].metadata["level"] = "极度贪婪"
                indicators["fear_greed_index"].metadata["signal"] = "警惕回调"

        # 创建结果
        return self.create_result(indicators)

    def get_sentiment_summary(self) -> str:
        """
        获取加密市场情绪总结。

        Returns:
            情绪总结文字
        """
        result = self.calculate()

        if result.score > 0.5:
            return "加密市场情绪乐观，投机活跃"
        elif result.score > 0:
            return "加密市场情绪偏积极"
        elif result.score > -0.5:
            return "加密市场情绪谨慎"
        else:
            return "加密市场情绪低迷或恐慌"

    def check_btc_signal(
        self,
        btc_24h_change: float,
        fear_greed: float,
    ) -> Optional[Dict]:
        """
        检查BTC相关信号。

        Args:
            btc_24h_change: BTC 24h涨跌幅(%)
            fear_greed: Fear & Greed指数(0-100)

        Returns:
            信号字典
        """
        signals = []

        # BTC崩盘
        if btc_24h_change < -10:
            signals.append({
                "type": "btc_crash",
                "message": f"BTC 24h跌{abs(btc_24h_change):.1f}%，风险资产遭抛售",
                "level": "warning",
            })

        # 极度恐慌
        if fear_greed < 20:
            signals.append({
                "type": "extreme_fear",
                "message": f"Fear & Greed={fear_greed:.0f}，极度恐慌",
                "level": "opportunity",
            })

        # 极度贪婪
        if fear_greed > 80:
            signals.append({
                "type": "extreme_greed",
                "message": f"Fear & Greed={fear_greed:.0f}，极度贪婪，警惕回调",
                "level": "warning",
            })

        return signals if signals else None


# 单例
_crypto_module: Optional[CryptoModule] = None


def get_crypto_module() -> CryptoModule:
    """获取加密情绪模块单例。"""
    global _crypto_module
    if _crypto_module is None:
        _crypto_module = CryptoModule()
    return _crypto_module


__all__ = ["CryptoModule", "get_crypto_module"]
