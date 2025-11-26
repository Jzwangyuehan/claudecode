"""
Asia Flow Module (亚洲资金流向)

The Regional Pulse - 亚洲市场脉搏
港股通、A股、东盟市场脉搏。

包含指标：
- 北向净买入(今日)
- 北向净买入(5日)
- 南向净买入(今日)
- 南向净买入(5日)
- 恒生指数
- 恒生科技
- AH溢价指数
"""

from datetime import datetime, timedelta
from typing import Dict, Optional

import pandas as pd

from ..data_sources import get_yahoo_source, get_akshare_source, AKSHARE_AVAILABLE
from ..data_sources.base import TimeSeries
from ..processors.normalizer import Normalizer
from ..processors.sparkline_gen import SparklineGenerator
from ..utils.logger import get_logger
from .base import IndicatorModule, IndicatorValue, ModuleResult

logger = get_logger(__name__)


class AsiaFlowModule(IndicatorModule):
    """
    亚洲资金流向模块。

    The Regional Pulse - 亚洲市场脉搏。
    """

    MODULE_NAME = "asia_flow"
    MODULE_NAME_CN = "亚洲资金"
    MODULE_ICON = "🌏"

    def __init__(
        self,
        normalizer: Optional[Normalizer] = None,
        sparkline_generator: Optional[SparklineGenerator] = None,
    ):
        """初始化亚洲资金模块。"""
        super().__init__(normalizer, sparkline_generator)

        # 指标权重
        self.weights = {
            "northbound_daily": 0.20,
            "northbound_5day": 0.10,
            "southbound_daily": 0.20,
            "southbound_5day": 0.10,
            "hsi": 0.15,
            "hstech": 0.10,
            "ah_premium": 0.15,
        }

        # 数据源
        self.yahoo = get_yahoo_source()
        if AKSHARE_AVAILABLE:
            self.akshare = get_akshare_source()
        else:
            self.akshare = None
            self._logger.warning("AkShare not available, Asia flow data limited")

    def fetch_data(self) -> Dict[str, TimeSeries]:
        """
        获取亚洲资金相关数据。

        Returns:
            {指标名: TimeSeries} 字典
        """
        data = {}
        end_date = datetime.now()
        start_date = end_date - timedelta(days=60)

        # 从AkShare获取港股通数据
        if self.akshare:
            try:
                data["northbound"] = self.akshare.fetch(
                    "northbound", start_date, end_date
                )
            except Exception as e:
                self._logger.warning(f"Failed to fetch northbound: {e}")

            try:
                data["southbound"] = self.akshare.fetch(
                    "southbound", start_date, end_date
                )
            except Exception as e:
                self._logger.warning(f"Failed to fetch southbound: {e}")

            try:
                data["ah_premium"] = self.akshare.fetch(
                    "ah_premium", start_date, end_date
                )
            except Exception as e:
                self._logger.warning(f"Failed to fetch AH premium: {e}")

        # 从Yahoo获取港股指数
        try:
            data["hsi"] = self.yahoo.fetch("^HSI", start_date, end_date)
        except Exception as e:
            self._logger.warning(f"Failed to fetch HSI: {e}")

        try:
            data["hstech"] = self.yahoo.fetch("^HSTECH", start_date, end_date)
        except Exception as e:
            self._logger.warning(f"Failed to fetch HSTECH: {e}")

        return data

    def _calculate_5day_sum(self, timeseries: TimeSeries) -> float:
        """
        计算5日累计值。

        Args:
            timeseries: 时间序列数据

        Returns:
            5日累计值
        """
        if timeseries.data is None or len(timeseries.data) < 5:
            return 0.0

        return float(timeseries.data["value"].tail(5).sum())

    def calculate(self) -> ModuleResult:
        """
        计算亚洲资金模块结果。

        Returns:
            ModuleResult对象
        """
        self._logger.info("Calculating asia flow module")

        # 获取数据
        data = self.fetch_data()

        # 处理各指标
        indicators = {}

        # 北向资金
        if "northbound" in data:
            north_ts = data["northbound"]

            # 今日北向
            indicators["northbound_daily"] = self.process_indicator(
                name="northbound_daily",
                name_cn="北向净买入(今日)",
                timeseries=north_ts,
                direction="positive",
                unit="亿元",
                weight=self.weights["northbound_daily"],
            )

            # 5日北向
            north_5day = self._calculate_5day_sum(north_ts)
            # 创建一个简化的TimeSeries用于5日数据
            indicators["northbound_5day"] = IndicatorValue(
                name="northbound_5day",
                name_cn="北向净买入(5日)",
                value=north_5day,
                unit="亿元",
                timestamp=datetime.now(),
                metadata={"direction": "positive", "weight": self.weights["northbound_5day"]},
            )

        # 南向资金
        if "southbound" in data:
            south_ts = data["southbound"]

            # 今日南向
            indicators["southbound_daily"] = self.process_indicator(
                name="southbound_daily",
                name_cn="南向净买入(今日)",
                timeseries=south_ts,
                direction="positive",
                unit="亿元",
                weight=self.weights["southbound_daily"],
            )

            # 5日南向
            south_5day = self._calculate_5day_sum(south_ts)
            indicators["southbound_5day"] = IndicatorValue(
                name="southbound_5day",
                name_cn="南向净买入(5日)",
                value=south_5day,
                unit="亿元",
                timestamp=datetime.now(),
                metadata={"direction": "positive", "weight": self.weights["southbound_5day"]},
            )

        # 恒生指数
        if "hsi" in data:
            indicators["hsi"] = self.process_indicator(
                name="hsi",
                name_cn="恒生指数",
                timeseries=data["hsi"],
                direction="positive",
                unit="index",
                weight=self.weights["hsi"],
            )

        # 恒生科技
        if "hstech" in data:
            indicators["hstech"] = self.process_indicator(
                name="hstech",
                name_cn="恒生科技",
                timeseries=data["hstech"],
                direction="positive",
                unit="index",
                weight=self.weights["hstech"],
            )

        # AH溢价指数
        if "ah_premium" in data:
            indicators["ah_premium"] = self.process_indicator(
                name="ah_premium",
                name_cn="AH溢价指数",
                timeseries=data["ah_premium"],
                direction="negative",  # 溢价高=A股相对港股贵
                unit="index",
                weight=self.weights["ah_premium"],
            )
            # AH溢价水平标记
            ah = indicators["ah_premium"].value
            if ah > 140:
                indicators["ah_premium"].metadata["level"] = "A股相对极贵"
            elif ah > 130:
                indicators["ah_premium"].metadata["level"] = "A股相对贵"
            elif ah > 120:
                indicators["ah_premium"].metadata["level"] = "A股溢价正常"
            elif ah > 110:
                indicators["ah_premium"].metadata["level"] = "A股溢价较低"
            else:
                indicators["ah_premium"].metadata["level"] = "A股相对便宜"

        # 创建结果
        return self.create_result(indicators)

    def get_flow_summary(self) -> Dict[str, float]:
        """
        获取资金流向汇总。

        Returns:
            资金流向汇总字典
        """
        if self.akshare:
            return self.akshare.get_flow_summary(days=5)
        return {}

    def check_flow_signal(
        self,
        northbound: float,
        southbound: float,
    ) -> Optional[Dict]:
        """
        检查资金流向信号。

        Args:
            northbound: 北向净买入（亿元）
            southbound: 南向净买入（亿元）

        Returns:
            信号字典
        """
        signals = []

        # 北向大买入
        if northbound > 100:
            signals.append({
                "type": "northbound_surge",
                "message": f"北向净买入{northbound:.0f}亿元，外资积极做多",
                "level": "opportunity",
            })
        # 北向大撤退
        elif northbound < -100:
            signals.append({
                "type": "northbound_retreat",
                "message": f"北向净流出{abs(northbound):.0f}亿元，外资撤离",
                "level": "warning",
            })

        # 南向大买入
        if southbound > 150:
            signals.append({
                "type": "southbound_surge",
                "message": f"南向净买入{southbound:.0f}亿元，内资大举南下",
                "level": "opportunity",
            })

        return signals if signals else None


# 单例
_asia_flow_module: Optional[AsiaFlowModule] = None


def get_asia_flow_module() -> AsiaFlowModule:
    """获取亚洲资金模块单例。"""
    global _asia_flow_module
    if _asia_flow_module is None:
        _asia_flow_module = AsiaFlowModule()
    return _asia_flow_module


__all__ = ["AsiaFlowModule", "get_asia_flow_module"]
