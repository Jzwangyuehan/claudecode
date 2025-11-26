"""
Market Breadth Module (市场广度)

The Truth - 市场的真实度
指数可以骗人（比如只有NVDA在涨），但广度指标不会骗人。

包含指标：
- 50MA上方股票% - 需外部数据
- 200MA上方股票% - 需外部数据
- 新高-新低差 - 需外部数据
- McClellan Oscillator - 需外部数据
- SPY/RSP比率 (头部集中度)
- IWM/SPY比率 (小盘vs大盘)
"""

from datetime import datetime, timedelta
from typing import Dict, Optional

import pandas as pd

from ..data_sources import get_yahoo_source, get_external_source
from ..data_sources.base import TimeSeries
from ..processors.normalizer import Normalizer
from ..processors.sparkline_gen import SparklineGenerator
from ..utils.logger import get_logger
from .base import IndicatorModule, IndicatorValue, ModuleResult

logger = get_logger(__name__)


class BreadthModule(IndicatorModule):
    """
    市场广度模块。

    The Truth - 市场的真实度。
    """

    MODULE_NAME = "breadth"
    MODULE_NAME_CN = "市场广度"
    MODULE_ICON = "📈"

    def __init__(
        self,
        normalizer: Optional[Normalizer] = None,
        sparkline_generator: Optional[SparklineGenerator] = None,
    ):
        """初始化市场广度模块。"""
        super().__init__(normalizer, sparkline_generator)

        # 指标权重
        self.weights = {
            "pct_above_50ma": 0.20,
            "pct_above_200ma": 0.15,
            "new_high_low": 0.20,
            "mcclellan": 0.15,
            "spy_rsp_ratio": 0.15,
            "iwm_spy_ratio": 0.15,
        }

        # 数据源
        self.yahoo = get_yahoo_source()
        self.external = get_external_source()

    def fetch_data(self) -> Dict[str, TimeSeries]:
        """
        获取市场广度相关数据。

        Returns:
            {指标名: TimeSeries} 字典
        """
        data = {}
        end_date = datetime.now()
        start_date = end_date - timedelta(days=90)

        # 从外部数据源获取广度数据
        try:
            data["pct_above_50ma"] = self.external.fetch(
                "pct_above_50ma", start_date, end_date
            )
        except Exception as e:
            self._logger.warning(f"Failed to fetch 50MA%: {e}")

        try:
            data["pct_above_200ma"] = self.external.fetch(
                "pct_above_200ma", start_date, end_date
            )
        except Exception as e:
            self._logger.warning(f"Failed to fetch 200MA%: {e}")

        try:
            data["new_high_low"] = self.external.fetch(
                "new_high_low", start_date, end_date
            )
        except Exception as e:
            self._logger.warning(f"Failed to fetch New High-Low: {e}")

        try:
            data["mcclellan"] = self.external.fetch(
                "mcclellan", start_date, end_date
            )
        except Exception as e:
            self._logger.warning(f"Failed to fetch McClellan: {e}")

        # 从Yahoo获取ETF数据计算比率
        try:
            data["spy_rsp_ratio"] = self._calculate_spy_rsp_ratio(
                start_date, end_date
            )
        except Exception as e:
            self._logger.warning(f"Failed to calculate SPY/RSP ratio: {e}")

        try:
            data["iwm_spy_ratio"] = self._calculate_iwm_spy_ratio(
                start_date, end_date
            )
        except Exception as e:
            self._logger.warning(f"Failed to calculate IWM/SPY ratio: {e}")

        return data

    def _calculate_spy_rsp_ratio(
        self,
        start_date: datetime,
        end_date: datetime,
    ) -> TimeSeries:
        """
        计算SPY/RSP比率（头部集中度）。

        SPY是市值加权，RSP是等权重。
        比率高表示大盘股（头部）相对强势。
        """
        spy_data = self.yahoo.fetch("SPY", start_date, end_date)
        rsp_data = self.yahoo.fetch("RSP", start_date, end_date)

        spy_df = spy_data.data
        rsp_df = rsp_data.data

        combined = pd.concat([spy_df, rsp_df], axis=1)
        combined.columns = ["spy", "rsp"]
        combined = combined.dropna()

        # 计算比率
        result = pd.DataFrame(index=combined.index)
        result["value"] = combined["spy"] / combined["rsp"]

        return TimeSeries(
            data=result,
            indicator="SPY_RSP_RATIO",
            source="calculated",
            start_date=start_date,
            end_date=end_date,
            metadata={"calculation": "SPY / RSP"},
        )

    def _calculate_iwm_spy_ratio(
        self,
        start_date: datetime,
        end_date: datetime,
    ) -> TimeSeries:
        """
        计算IWM/SPY比率（小盘vs大盘）。

        比率上升表示小盘股相对强势（风险偏好高）。
        """
        iwm_data = self.yahoo.fetch("IWM", start_date, end_date)
        spy_data = self.yahoo.fetch("SPY", start_date, end_date)

        iwm_df = iwm_data.data
        spy_df = spy_data.data

        combined = pd.concat([iwm_df, spy_df], axis=1)
        combined.columns = ["iwm", "spy"]
        combined = combined.dropna()

        # 计算比率
        result = pd.DataFrame(index=combined.index)
        result["value"] = combined["iwm"] / combined["spy"]

        return TimeSeries(
            data=result,
            indicator="IWM_SPY_RATIO",
            source="calculated",
            start_date=start_date,
            end_date=end_date,
            metadata={"calculation": "IWM / SPY"},
        )

    def calculate(self) -> ModuleResult:
        """
        计算市场广度模块结果。

        Returns:
            ModuleResult对象
        """
        self._logger.info("Calculating breadth module")

        # 获取数据
        data = self.fetch_data()

        # 处理各指标
        indicators = {}

        if "pct_above_50ma" in data:
            indicators["pct_above_50ma"] = self.process_indicator(
                name="pct_above_50ma",
                name_cn="50MA上方股票%",
                timeseries=data["pct_above_50ma"],
                direction="positive",
                unit="percent",
                weight=self.weights["pct_above_50ma"],
            )
            # 广度水平标记
            pct = indicators["pct_above_50ma"].value
            if pct > 70:
                indicators["pct_above_50ma"].metadata["level"] = "强势"
            elif pct > 50:
                indicators["pct_above_50ma"].metadata["level"] = "健康"
            elif pct > 30:
                indicators["pct_above_50ma"].metadata["level"] = "偏弱"
            else:
                indicators["pct_above_50ma"].metadata["level"] = "极弱"

        if "pct_above_200ma" in data:
            indicators["pct_above_200ma"] = self.process_indicator(
                name="pct_above_200ma",
                name_cn="200MA上方股票%",
                timeseries=data["pct_above_200ma"],
                direction="positive",
                unit="percent",
                weight=self.weights["pct_above_200ma"],
            )

        if "new_high_low" in data:
            indicators["new_high_low"] = self.process_indicator(
                name="new_high_low",
                name_cn="新高-新低差",
                timeseries=data["new_high_low"],
                direction="positive",
                unit="count",
                weight=self.weights["new_high_low"],
            )

        if "mcclellan" in data:
            indicators["mcclellan"] = self.process_indicator(
                name="mcclellan",
                name_cn="McClellan Oscillator",
                timeseries=data["mcclellan"],
                direction="positive",
                unit="points",
                weight=self.weights["mcclellan"],
            )
            # McClellan特殊标记
            mc = indicators["mcclellan"].value
            if mc > 100:
                indicators["mcclellan"].metadata["level"] = "超买"
            elif mc < -100:
                indicators["mcclellan"].metadata["level"] = "超卖"
                indicators["mcclellan"].metadata["opportunity"] = "可能有反弹"
            elif mc < -150:
                indicators["mcclellan"].metadata["level"] = "极度超卖"
                indicators["mcclellan"].metadata["opportunity"] = "强反弹信号"

        if "spy_rsp_ratio" in data:
            indicators["spy_rsp_ratio"] = self.process_indicator(
                name="spy_rsp_ratio",
                name_cn="SPY/RSP比率",
                timeseries=data["spy_rsp_ratio"],
                direction="negative",  # 比率高=头部集中，不健康
                unit="ratio",
                weight=self.weights["spy_rsp_ratio"],
            )

        if "iwm_spy_ratio" in data:
            indicators["iwm_spy_ratio"] = self.process_indicator(
                name="iwm_spy_ratio",
                name_cn="IWM/SPY比率",
                timeseries=data["iwm_spy_ratio"],
                direction="positive",  # 小盘强=风险偏好高
                unit="ratio",
                weight=self.weights["iwm_spy_ratio"],
            )

        # 创建结果
        return self.create_result(indicators)

    def check_breadth_divergence(
        self,
        spy_at_high: bool,
        pct_above_50ma: float,
        previous_pct_above_50ma: float,
    ) -> Optional[Dict]:
        """
        检查广度背离信号。

        Args:
            spy_at_high: SPY是否创新高
            pct_above_50ma: 当前50MA上方股票%
            previous_pct_above_50ma: 之前的50MA上方股票%

        Returns:
            背离信号字典，如果没有背离则返回None
        """
        # 指数新高但广度下降 = 顶背离
        if spy_at_high and pct_above_50ma < previous_pct_above_50ma - 5:
            return {
                "type": "top_divergence",
                "message": f"指数创新高但50MA%从{previous_pct_above_50ma:.0f}%降至{pct_above_50ma:.0f}%",
                "signal": "warning",
            }

        return None


# 单例
_breadth_module: Optional[BreadthModule] = None


def get_breadth_module() -> BreadthModule:
    """获取市场广度模块单例。"""
    global _breadth_module
    if _breadth_module is None:
        _breadth_module = BreadthModule()
    return _breadth_module


__all__ = ["BreadthModule", "get_breadth_module"]
