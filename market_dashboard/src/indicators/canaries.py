"""
Cross-Asset Canaries Module (跨资产金丝雀)

Leading Indicators - 领先指标
股市往往是最后反应的，其他资产更敏感。

包含指标：
- 铜金比 (HG=F / GC=F)
- 澳元/日元 (AUDJPY=X)
- BTC/NDX (BTC-USD / QQQ)
- 美元指数 (DX-Y.NYB)
- 黄金 (GC=F)
- 原油 (CL=F)
- 高收益债ETF (HYG)
"""

from datetime import datetime, timedelta
from typing import Dict, Optional

import pandas as pd

from ..data_sources import get_yahoo_source
from ..data_sources.base import TimeSeries
from ..processors.normalizer import Normalizer
from ..processors.sparkline_gen import SparklineGenerator
from ..utils.logger import get_logger
from .base import IndicatorModule, IndicatorValue, ModuleResult

logger = get_logger(__name__)


class CanariesModule(IndicatorModule):
    """
    跨资产金丝雀模块。

    Leading Indicators - 领先指标。
    """

    MODULE_NAME = "canaries"
    MODULE_NAME_CN = "跨资产金丝雀"
    MODULE_ICON = "🦅"

    def __init__(
        self,
        normalizer: Optional[Normalizer] = None,
        sparkline_generator: Optional[SparklineGenerator] = None,
    ):
        """初始化跨资产金丝雀模块。"""
        super().__init__(normalizer, sparkline_generator)

        # 指标权重
        self.weights = {
            "copper_gold_ratio": 0.20,
            "audjpy": 0.20,
            "btc_ndx_ratio": 0.15,
            "dxy": 0.15,
            "gold": 0.10,
            "crude_oil": 0.10,
            "hyg": 0.10,
        }

        # 数据源
        self.yahoo = get_yahoo_source()

    def fetch_data(self) -> Dict[str, TimeSeries]:
        """
        获取跨资产数据。

        Returns:
            {指标名: TimeSeries} 字典
        """
        data = {}
        end_date = datetime.now()
        start_date = end_date - timedelta(days=90)

        # 铜金比
        try:
            data["copper_gold_ratio"] = self._calculate_copper_gold_ratio(
                start_date, end_date
            )
        except Exception as e:
            self._logger.warning(f"Failed to calculate copper/gold ratio: {e}")

        # 澳元/日元
        try:
            data["audjpy"] = self.yahoo.fetch("AUDJPY=X", start_date, end_date)
        except Exception as e:
            self._logger.warning(f"Failed to fetch AUD/JPY: {e}")

        # BTC/NDX比率
        try:
            data["btc_ndx_ratio"] = self._calculate_btc_ndx_ratio(
                start_date, end_date
            )
        except Exception as e:
            self._logger.warning(f"Failed to calculate BTC/NDX ratio: {e}")

        # 美元指数
        try:
            data["dxy"] = self.yahoo.fetch("DX-Y.NYB", start_date, end_date)
        except Exception as e:
            self._logger.warning(f"Failed to fetch DXY: {e}")

        # 黄金
        try:
            data["gold"] = self.yahoo.fetch("GC=F", start_date, end_date)
        except Exception as e:
            self._logger.warning(f"Failed to fetch Gold: {e}")

        # 原油
        try:
            data["crude_oil"] = self.yahoo.fetch("CL=F", start_date, end_date)
        except Exception as e:
            self._logger.warning(f"Failed to fetch Crude Oil: {e}")

        # HYG
        try:
            data["hyg"] = self.yahoo.fetch("HYG", start_date, end_date)
        except Exception as e:
            self._logger.warning(f"Failed to fetch HYG: {e}")

        return data

    def _calculate_copper_gold_ratio(
        self,
        start_date: datetime,
        end_date: datetime,
    ) -> TimeSeries:
        """
        计算铜金比。

        铜金比与10Y收益率高度正相关，
        如果两者背离，必有一个在说谎。
        """
        copper_data = self.yahoo.fetch("HG=F", start_date, end_date)
        gold_data = self.yahoo.fetch("GC=F", start_date, end_date)

        copper_df = copper_data.data
        gold_df = gold_data.data

        combined = pd.concat([copper_df, gold_df], axis=1)
        combined.columns = ["copper", "gold"]
        combined = combined.dropna()

        # 计算比率
        result = pd.DataFrame(index=combined.index)
        result["value"] = combined["copper"] / combined["gold"]

        return TimeSeries(
            data=result,
            indicator="COPPER_GOLD_RATIO",
            source="calculated",
            start_date=start_date,
            end_date=end_date,
            metadata={"calculation": "HG=F / GC=F"},
        )

    def _calculate_btc_ndx_ratio(
        self,
        start_date: datetime,
        end_date: datetime,
    ) -> TimeSeries:
        """
        计算BTC/NDX比率。

        BTC是最投机的资产，如果BTC先于纳指下跌，
        可能预示科技股回调。
        """
        btc_data = self.yahoo.fetch("BTC-USD", start_date, end_date)
        qqq_data = self.yahoo.fetch("QQQ", start_date, end_date)

        btc_df = btc_data.data
        qqq_df = qqq_data.data

        combined = pd.concat([btc_df, qqq_df], axis=1)
        combined.columns = ["btc", "qqq"]
        combined = combined.dropna()

        # 计算比率（BTC价格/QQQ价格）
        result = pd.DataFrame(index=combined.index)
        result["value"] = combined["btc"] / combined["qqq"]

        return TimeSeries(
            data=result,
            indicator="BTC_NDX_RATIO",
            source="calculated",
            start_date=start_date,
            end_date=end_date,
            metadata={"calculation": "BTC-USD / QQQ"},
        )

    def calculate(self) -> ModuleResult:
        """
        计算跨资产金丝雀模块结果。

        Returns:
            ModuleResult对象
        """
        self._logger.info("Calculating canaries module")

        # 获取数据
        data = self.fetch_data()

        # 处理各指标
        indicators = {}

        if "copper_gold_ratio" in data:
            indicators["copper_gold_ratio"] = self.process_indicator(
                name="copper_gold_ratio",
                name_cn="铜金比",
                timeseries=data["copper_gold_ratio"],
                direction="positive",  # 铜金比上升=经济乐观
                unit="ratio",
                weight=self.weights["copper_gold_ratio"],
            )

        if "audjpy" in data:
            indicators["audjpy"] = self.process_indicator(
                name="audjpy",
                name_cn="澳元/日元",
                timeseries=data["audjpy"],
                direction="positive",  # AUD/JPY上升=风险偏好高
                unit="rate",
                weight=self.weights["audjpy"],
            )

        if "btc_ndx_ratio" in data:
            indicators["btc_ndx_ratio"] = self.process_indicator(
                name="btc_ndx_ratio",
                name_cn="BTC/NDX",
                timeseries=data["btc_ndx_ratio"],
                direction="positive",  # 比率上升=投机情绪强
                unit="ratio",
                weight=self.weights["btc_ndx_ratio"],
            )

        if "dxy" in data:
            indicators["dxy"] = self.process_indicator(
                name="dxy",
                name_cn="美元指数",
                timeseries=data["dxy"],
                direction="negative",  # 美元强=新兴市场压力
                unit="index",
                weight=self.weights["dxy"],
            )

        if "gold" in data:
            indicators["gold"] = self.process_indicator(
                name="gold",
                name_cn="黄金",
                timeseries=data["gold"],
                direction="negative",  # 黄金涨=避险需求（风险偏好降）
                unit="usd",
                weight=self.weights["gold"],
            )

        if "crude_oil" in data:
            indicators["crude_oil"] = self.process_indicator(
                name="crude_oil",
                name_cn="原油",
                timeseries=data["crude_oil"],
                direction="positive",  # 原油涨=经济活动预期好
                unit="usd",
                weight=self.weights["crude_oil"],
            )

        if "hyg" in data:
            indicators["hyg"] = self.process_indicator(
                name="hyg",
                name_cn="高收益债ETF",
                timeseries=data["hyg"],
                direction="positive",  # HYG涨=风险偏好高
                unit="usd",
                weight=self.weights["hyg"],
            )

        # 创建结果
        return self.create_result(indicators)

    def check_copper_yield_divergence(
        self,
        copper_gold_change: float,
        yield_10y_change: float,
    ) -> Optional[Dict]:
        """
        检查铜金比与10Y收益率的背离。

        Args:
            copper_gold_change: 铜金比变化率(%)
            yield_10y_change: 10Y收益率变化(bp)

        Returns:
            背离信号字典，如果没有背离则返回None
        """
        # 铜金比下降但收益率上升 = 背离
        if copper_gold_change < -2 and yield_10y_change > 10:
            return {
                "type": "copper_yield_divergence",
                "message": f"铜金比跌{copper_gold_change:.1f}%但10Y涨{yield_10y_change:.0f}bp，背离警告",
                "signal": "warning",
            }

        # 铜金比上升但收益率下降 = 背离
        if copper_gold_change > 2 and yield_10y_change < -10:
            return {
                "type": "copper_yield_divergence",
                "message": f"铜金比涨{copper_gold_change:.1f}%但10Y跌{yield_10y_change:.0f}bp，背离警告",
                "signal": "warning",
            }

        return None

    def get_risk_sentiment(self) -> str:
        """
        获取综合风险情绪。

        Returns:
            风险情绪描述
        """
        result = self.calculate()

        if result.score > 0.5:
            return "Risk-On（冒险）"
        elif result.score > 0:
            return "偏Risk-On"
        elif result.score > -0.5:
            return "偏Risk-Off"
        else:
            return "Risk-Off（避险）"


# 单例
_canaries_module: Optional[CanariesModule] = None


def get_canaries_module() -> CanariesModule:
    """获取跨资产金丝雀模块单例。"""
    global _canaries_module
    if _canaries_module is None:
        _canaries_module = CanariesModule()
    return _canaries_module


__all__ = ["CanariesModule", "get_canaries_module"]
