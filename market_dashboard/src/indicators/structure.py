"""
Market Structure Module (市场结构)

The Mechanics - 市场的骨架
量化与金工的领域，普通散户看不见。

包含指标：
- GEX (伽马敞口) - 来自SqueezeMetrics，需手动更新
- DIX (暗池指数) - 来自SqueezeMetrics，需手动更新
- VIX期限结构 (VIX3M/VIX)
- Put/Call Ratio - 需外部数据
- VIX绝对值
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


class StructureModule(IndicatorModule):
    """
    市场结构模块。

    The Mechanics - 市场的骨架。
    """

    MODULE_NAME = "structure"
    MODULE_NAME_CN = "市场结构"
    MODULE_ICON = "🔧"

    def __init__(
        self,
        normalizer: Optional[Normalizer] = None,
        sparkline_generator: Optional[SparklineGenerator] = None,
    ):
        """初始化市场结构模块。"""
        super().__init__(normalizer, sparkline_generator)

        # 指标权重
        self.weights = {
            "gex": 0.25,
            "dix": 0.25,
            "vix_term_structure": 0.20,
            "put_call_ratio": 0.15,
            "vix_level": 0.15,
        }

        # 数据源
        self.yahoo = get_yahoo_source()
        self.external = get_external_source()

    def fetch_data(self) -> Dict[str, TimeSeries]:
        """
        获取市场结构相关数据。

        Returns:
            {指标名: TimeSeries} 字典
        """
        data = {}
        end_date = datetime.now()
        start_date = end_date - timedelta(days=90)

        # 从外部数据源获取GEX和DIX
        try:
            data["gex"] = self.external.fetch("gex", start_date, end_date)
        except Exception as e:
            self._logger.warning(f"Failed to fetch GEX: {e}")

        try:
            data["dix"] = self.external.fetch("dix", start_date, end_date)
        except Exception as e:
            self._logger.warning(f"Failed to fetch DIX: {e}")

        # Put/Call Ratio
        try:
            data["put_call_ratio"] = self.external.fetch(
                "put_call_ratio", start_date, end_date
            )
        except Exception as e:
            self._logger.warning(f"Failed to fetch Put/Call ratio: {e}")

        # 从Yahoo获取VIX数据
        try:
            data["vix_level"] = self.yahoo.fetch("^VIX", start_date, end_date)
        except Exception as e:
            self._logger.warning(f"Failed to fetch VIX: {e}")

        # 计算VIX期限结构
        try:
            data["vix_term_structure"] = self._calculate_vix_term_structure(
                start_date, end_date
            )
        except Exception as e:
            self._logger.warning(f"Failed to calculate VIX term structure: {e}")

        return data

    def _calculate_vix_term_structure(
        self,
        start_date: datetime,
        end_date: datetime,
    ) -> TimeSeries:
        """
        计算VIX期限结构 (VIX3M / VIX)。

        正常情况下应该 > 1 (升水/contango)
        倒挂 < 1 表示极度恐慌
        """
        # 获取VIX和VIX3M
        vix_data = self.yahoo.fetch("^VIX", start_date, end_date)
        vix3m_data = self.yahoo.fetch("^VIX3M", start_date, end_date)

        vix_df = vix_data.data
        vix3m_df = vix3m_data.data

        combined = pd.concat([vix3m_df, vix_df], axis=1)
        combined.columns = ["vix3m", "vix"]
        combined = combined.dropna()

        # 计算比率
        result = pd.DataFrame(index=combined.index)
        result["value"] = combined["vix3m"] / combined["vix"]

        return TimeSeries(
            data=result,
            indicator="VIX_TERM_STRUCTURE",
            source="calculated",
            start_date=start_date,
            end_date=end_date,
            metadata={"calculation": "VIX3M / VIX"},
        )

    def calculate(self) -> ModuleResult:
        """
        计算市场结构模块结果。

        Returns:
            ModuleResult对象
        """
        self._logger.info("Calculating structure module")

        # 获取数据
        data = self.fetch_data()

        # 处理各指标
        indicators = {}

        if "gex" in data:
            indicators["gex"] = self.process_indicator(
                name="gex",
                name_cn="GEX (伽马敞口)",
                timeseries=data["gex"],
                direction="context",  # GEX需要上下文判断
                unit="billion",
                weight=self.weights["gex"],
            )
            # GEX特殊处理：正Gamma=震荡市，负Gamma=暴涨暴跌
            gex_value = indicators["gex"].value
            if gex_value > 2:
                indicators["gex"].metadata["interpretation"] = "强正Gamma，市场倾向震荡"
            elif gex_value < -2:
                indicators["gex"].metadata["interpretation"] = "强负Gamma，市场可能剧烈波动"
            else:
                indicators["gex"].metadata["interpretation"] = "Gamma中性"

        if "dix" in data:
            indicators["dix"] = self.process_indicator(
                name="dix",
                name_cn="DIX (暗池指数)",
                timeseries=data["dix"],
                direction="positive",  # DIX高=机构看涨
                unit="percent",
                weight=self.weights["dix"],
            )

        if "vix_term_structure" in data:
            indicators["vix_term_structure"] = self.process_indicator(
                name="vix_term_structure",
                name_cn="VIX期限结构",
                timeseries=data["vix_term_structure"],
                direction="positive",  # 升水=正常，倒挂=危险
                unit="ratio",
                weight=self.weights["vix_term_structure"],
            )
            # 期限结构特殊标记
            term_value = indicators["vix_term_structure"].value
            if term_value < 0.95:
                indicators["vix_term_structure"].metadata["warning"] = "严重倒挂"
            elif term_value < 1.0:
                indicators["vix_term_structure"].metadata["warning"] = "倒挂"
            elif term_value < 1.05:
                indicators["vix_term_structure"].metadata["warning"] = "接近倒挂"

        if "put_call_ratio" in data:
            indicators["put_call_ratio"] = self.process_indicator(
                name="put_call_ratio",
                name_cn="Put/Call Ratio",
                timeseries=data["put_call_ratio"],
                direction="negative",  # 作为反向指标处理
                unit="ratio",
                weight=self.weights["put_call_ratio"],
            )
            # Put/Call特殊处理：极端值是反向指标
            pc_value = indicators["put_call_ratio"].value
            if pc_value > 1.2:
                indicators["put_call_ratio"].metadata["interpretation"] = "极度恐慌，可能是反向买点"
            elif pc_value < 0.6:
                indicators["put_call_ratio"].metadata["interpretation"] = "极度乐观，可能是反向卖点"

        if "vix_level" in data:
            indicators["vix_level"] = self.process_indicator(
                name="vix_level",
                name_cn="VIX绝对值",
                timeseries=data["vix_level"],
                direction="negative",  # VIX高=恐慌
                unit="points",
                weight=self.weights["vix_level"],
            )
            # VIX水平标记
            vix_value = indicators["vix_level"].value
            if vix_value > 40:
                indicators["vix_level"].metadata["level"] = "极度恐慌"
            elif vix_value > 30:
                indicators["vix_level"].metadata["level"] = "恐慌"
            elif vix_value > 25:
                indicators["vix_level"].metadata["level"] = "警惕"
            elif vix_value > 20:
                indicators["vix_level"].metadata["level"] = "正常偏高"
            else:
                indicators["vix_level"].metadata["level"] = "低波动"

        # 创建结果
        return self.create_result(indicators)

    def check_divergence(
        self,
        spy_change: float,
        dix_value: float,
    ) -> Optional[Dict]:
        """
        检查DIX背离信号。

        Args:
            spy_change: SPY日涨跌幅(%)
            dix_value: DIX值(%)

        Returns:
            背离信号字典，如果没有背离则返回None
        """
        # SPY下跌但DIX上升 = 机构吸筹
        if spy_change < -0.5 and dix_value > 45:
            return {
                "type": "bullish_divergence",
                "message": f"SPY跌{spy_change:.1f}%但DIX={dix_value:.1f}%，机构可能在吸筹",
                "signal": "opportunity",
            }

        # SPY上涨但DIX下降 = 机构出货
        if spy_change > 0.5 and dix_value < 40:
            return {
                "type": "bearish_divergence",
                "message": f"SPY涨{spy_change:.1f}%但DIX={dix_value:.1f}%，机构可能在出货",
                "signal": "warning",
            }

        return None


# 单例
_structure_module: Optional[StructureModule] = None


def get_structure_module() -> StructureModule:
    """获取市场结构模块单例。"""
    global _structure_module
    if _structure_module is None:
        _structure_module = StructureModule()
    return _structure_module


__all__ = ["StructureModule", "get_structure_module"]
