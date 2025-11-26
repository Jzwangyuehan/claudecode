"""
Valuation Anchor Module (估值锚点)

The Gravity - 价格贵不贵
长期来看，估值是地心引力。

包含指标：
- 股权风险溢价(ERP) = 1/PE - US10Y
- Shiller CAPE - 需外部数据
- Forward PE - 需外部数据
- 股息率
- 巴菲特指标 - 需外部数据/计算
"""

from datetime import datetime, timedelta
from typing import Dict, Optional

import pandas as pd

from ..data_sources import get_yahoo_source, get_fred_source, get_external_source
from ..data_sources.base import TimeSeries
from ..processors.normalizer import Normalizer
from ..processors.sparkline_gen import SparklineGenerator
from ..utils.logger import get_logger
from .base import IndicatorModule, IndicatorValue, ModuleResult

logger = get_logger(__name__)


class ValuationModule(IndicatorModule):
    """
    估值锚点模块。

    The Gravity - 价格贵不贵。
    """

    MODULE_NAME = "valuation"
    MODULE_NAME_CN = "估值锚点"
    MODULE_ICON = "⚖️"

    def __init__(
        self,
        normalizer: Optional[Normalizer] = None,
        sparkline_generator: Optional[SparklineGenerator] = None,
    ):
        """初始化估值锚点模块。"""
        super().__init__(normalizer, sparkline_generator)

        # 指标权重
        self.weights = {
            "equity_risk_premium": 0.30,
            "cape": 0.20,
            "forward_pe": 0.20,
            "dividend_yield": 0.15,
            "buffett_indicator": 0.15,
        }

        # 数据源
        self.yahoo = get_yahoo_source()
        self.fred = get_fred_source()
        self.external = get_external_source()

    def fetch_data(self) -> Dict[str, TimeSeries]:
        """
        获取估值相关数据。

        Returns:
            {指标名: TimeSeries} 字典
        """
        data = {}
        end_date = datetime.now()
        start_date = end_date - timedelta(days=365)

        # 从外部数据源获取CAPE
        try:
            data["cape"] = self.external.fetch("cape", start_date, end_date)
        except Exception as e:
            self._logger.warning(f"Failed to fetch CAPE: {e}")

        # Forward PE
        try:
            data["forward_pe"] = self.external.fetch(
                "forward_pe", start_date, end_date
            )
        except Exception as e:
            self._logger.warning(f"Failed to fetch Forward PE: {e}")

        # 巴菲特指标
        try:
            data["buffett_indicator"] = self.external.fetch(
                "buffett_indicator", start_date, end_date
            )
        except Exception as e:
            self._logger.warning(f"Failed to fetch Buffett Indicator: {e}")

        # 计算股权风险溢价
        try:
            data["equity_risk_premium"] = self._calculate_erp(start_date, end_date)
        except Exception as e:
            self._logger.warning(f"Failed to calculate ERP: {e}")

        # 股息率 - 从SPY获取
        try:
            data["dividend_yield"] = self._get_dividend_yield(start_date, end_date)
        except Exception as e:
            self._logger.warning(f"Failed to get dividend yield: {e}")

        return data

    def _calculate_erp(
        self,
        start_date: datetime,
        end_date: datetime,
    ) -> TimeSeries:
        """
        计算股权风险溢价 (Equity Risk Premium)。

        ERP = 收益率(1/PE) - 无风险利率(10Y Treasury)

        当ERP接近0或为负，股票相对债券极度昂贵。
        """
        # 获取10Y收益率
        try:
            tnx_data = self.yahoo.fetch("^TNX", start_date, end_date)
            tnx_df = tnx_data.data / 100  # 转换为小数
        except Exception:
            # 回退到FRED
            tnx_data = self.fred.fetch("DGS10", start_date, end_date)
            tnx_df = tnx_data.data / 100

        # 获取SPY数据计算简化PE
        spy_data = self.yahoo.fetch("SPY", start_date, end_date)
        spy_df = spy_data.data

        # 简化处理：假设SPY的PE约为Forward PE的1.1倍
        # 实际应该从外部获取准确的PE数据
        # 这里使用一个固定的估计PE（约22倍）作为简化
        estimated_pe = 22.0
        earnings_yield = 1 / estimated_pe  # 约4.5%

        # 构建ERP时间序列
        result = pd.DataFrame(index=tnx_df.index)
        result["value"] = earnings_yield * 100 - tnx_df["value"] * 100  # 转换为百分比

        return TimeSeries(
            data=result.dropna(),
            indicator="EQUITY_RISK_PREMIUM",
            source="calculated",
            start_date=start_date,
            end_date=end_date,
            metadata={"calculation": "1/PE - 10Y Yield", "note": "Simplified calculation"},
        )

    def _get_dividend_yield(
        self,
        start_date: datetime,
        end_date: datetime,
    ) -> TimeSeries:
        """
        获取SPY股息率。

        简化处理：使用历史平均股息率约1.3-1.5%
        """
        spy_data = self.yahoo.fetch("SPY", start_date, end_date)

        # 简化：假设股息率与价格反向相关
        # 实际应该用真实股息数据计算
        spy_df = spy_data.data

        # 使用固定的年化股息估计（约$6.5/股）
        estimated_annual_dividend = 6.5
        result = pd.DataFrame(index=spy_df.index)
        result["value"] = (estimated_annual_dividend / spy_df["value"]) * 100  # 转换为百分比

        return TimeSeries(
            data=result.dropna(),
            indicator="DIVIDEND_YIELD",
            source="calculated",
            start_date=start_date,
            end_date=end_date,
            metadata={"calculation": "Estimated dividend / SPY price"},
        )

    def calculate(self) -> ModuleResult:
        """
        计算估值锚点模块结果。

        Returns:
            ModuleResult对象
        """
        self._logger.info("Calculating valuation module")

        # 获取数据
        data = self.fetch_data()

        # 处理各指标
        indicators = {}

        if "equity_risk_premium" in data:
            indicators["equity_risk_premium"] = self.process_indicator(
                name="equity_risk_premium",
                name_cn="股权风险溢价(ERP)",
                timeseries=data["equity_risk_premium"],
                direction="positive",  # ERP高=股票相对便宜
                unit="percent",
                weight=self.weights["equity_risk_premium"],
            )
            # ERP水平标记
            erp = indicators["equity_risk_premium"].value
            if erp > 3:
                indicators["equity_risk_premium"].metadata["level"] = "股票有吸引力"
            elif erp > 2:
                indicators["equity_risk_premium"].metadata["level"] = "合理"
            elif erp > 1:
                indicators["equity_risk_premium"].metadata["level"] = "偏贵"
            elif erp > 0:
                indicators["equity_risk_premium"].metadata["level"] = "昂贵"
            else:
                indicators["equity_risk_premium"].metadata["level"] = "极度昂贵/泡沫"

        if "cape" in data:
            indicators["cape"] = self.process_indicator(
                name="cape",
                name_cn="Shiller CAPE",
                timeseries=data["cape"],
                direction="negative",  # CAPE高=贵
                unit="ratio",
                weight=self.weights["cape"],
            )
            # CAPE水平标记
            cape = indicators["cape"].value
            if cape < 15:
                indicators["cape"].metadata["level"] = "便宜"
            elif cape < 20:
                indicators["cape"].metadata["level"] = "合理"
            elif cape < 25:
                indicators["cape"].metadata["level"] = "偏贵"
            elif cape < 30:
                indicators["cape"].metadata["level"] = "昂贵"
            else:
                indicators["cape"].metadata["level"] = "非常昂贵"

        if "forward_pe" in data:
            indicators["forward_pe"] = self.process_indicator(
                name="forward_pe",
                name_cn="Forward PE",
                timeseries=data["forward_pe"],
                direction="negative",  # PE高=贵
                unit="ratio",
                weight=self.weights["forward_pe"],
            )

        if "dividend_yield" in data:
            indicators["dividend_yield"] = self.process_indicator(
                name="dividend_yield",
                name_cn="股息率",
                timeseries=data["dividend_yield"],
                direction="positive",  # 股息率高=有支撑
                unit="percent",
                weight=self.weights["dividend_yield"],
            )

        if "buffett_indicator" in data:
            indicators["buffett_indicator"] = self.process_indicator(
                name="buffett_indicator",
                name_cn="巴菲特指标",
                timeseries=data["buffett_indicator"],
                direction="negative",  # 指标高=贵
                unit="percent",
                weight=self.weights["buffett_indicator"],
            )
            # 巴菲特指标水平标记
            bi = indicators["buffett_indicator"].value
            if bi < 75:
                indicators["buffett_indicator"].metadata["level"] = "低估"
            elif bi < 100:
                indicators["buffett_indicator"].metadata["level"] = "合理"
            elif bi < 120:
                indicators["buffett_indicator"].metadata["level"] = "偏高"
            elif bi < 150:
                indicators["buffett_indicator"].metadata["level"] = "高估"
            else:
                indicators["buffett_indicator"].metadata["level"] = "显著高估"

        # 创建结果
        return self.create_result(indicators)

    def get_valuation_summary(self) -> str:
        """
        获取估值总结。

        Returns:
            估值总结文字
        """
        result = self.calculate()

        if result.score > 0.5:
            return "整体估值合理或偏低，有投资价值"
        elif result.score > 0:
            return "估值中性，需精选个股"
        elif result.score > -0.5:
            return "整体估值偏高，需谨慎"
        else:
            return "估值极高，长期回报预期下降"


# 单例
_valuation_module: Optional[ValuationModule] = None


def get_valuation_module() -> ValuationModule:
    """获取估值锚点模块单例。"""
    global _valuation_module
    if _valuation_module is None:
        _valuation_module = ValuationModule()
    return _valuation_module


__all__ = ["ValuationModule", "get_valuation_module"]
