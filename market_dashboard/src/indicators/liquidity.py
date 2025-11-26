"""
Liquidity & Credit Module (流动性与信用)

The Engine - 市场的燃料
没有钱，市场哪儿也去不了。这是最底层的物理定律。

包含指标：
- Fed净流动性 (WALCL - WTREGEN - RRPONTSYD)
- 银行准备金 (WRESBAL)
- 逆回购余额 (RRPONTSYD)
- 财政部TGA (WTREGEN)
- 信用利差 (HYG收益率 - LQD收益率)
- 实际利率 (DFII10)
- 收益率曲线 (10Y - 3M)
- SOFR-EFFR利差
"""

from datetime import datetime, timedelta
from typing import Dict, Optional

import pandas as pd

from ..data_sources import get_fred_source, get_yahoo_source
from ..data_sources.base import TimeSeries
from ..processors.normalizer import Normalizer
from ..processors.sparkline_gen import SparklineGenerator
from ..utils.logger import get_logger
from .base import IndicatorModule, IndicatorValue, ModuleResult

logger = get_logger(__name__)


class LiquidityModule(IndicatorModule):
    """
    流动性与信用模块。

    The Engine - 市场的燃料。
    """

    MODULE_NAME = "liquidity"
    MODULE_NAME_CN = "流动性与信用"
    MODULE_ICON = "💧"

    def __init__(
        self,
        normalizer: Optional[Normalizer] = None,
        sparkline_generator: Optional[SparklineGenerator] = None,
    ):
        """初始化流动性模块。"""
        super().__init__(normalizer, sparkline_generator)

        # 指标权重
        self.weights = {
            "fed_net_liquidity": 0.20,
            "bank_reserves": 0.10,
            "reverse_repo": 0.10,
            "tga_balance": 0.10,
            "credit_spread": 0.15,
            "real_rate": 0.15,
            "yield_curve": 0.10,
            "sofr_effr_spread": 0.10,
        }

        # 数据源
        self.fred = get_fred_source()
        self.yahoo = get_yahoo_source()

    def fetch_data(self) -> Dict[str, TimeSeries]:
        """
        获取流动性相关数据。

        Returns:
            {指标名: TimeSeries} 字典
        """
        data = {}
        end_date = datetime.now()
        start_date = end_date - timedelta(days=365)

        # 从FRED获取流动性数据
        try:
            # Fed净流动性（需要计算）
            data["fed_net_liquidity"] = self.fred.calculate_net_liquidity(
                start_date, end_date
            )
        except Exception as e:
            self._logger.warning(f"Failed to fetch net liquidity: {e}")

        try:
            data["bank_reserves"] = self.fred.fetch(
                "WRESBAL", start_date, end_date
            )
        except Exception as e:
            self._logger.warning(f"Failed to fetch bank reserves: {e}")

        try:
            data["reverse_repo"] = self.fred.fetch(
                "RRPONTSYD", start_date, end_date
            )
        except Exception as e:
            self._logger.warning(f"Failed to fetch reverse repo: {e}")

        try:
            data["tga_balance"] = self.fred.fetch(
                "WTREGEN", start_date, end_date
            )
        except Exception as e:
            self._logger.warning(f"Failed to fetch TGA: {e}")

        try:
            data["real_rate"] = self.fred.fetch(
                "DFII10", start_date, end_date
            )
        except Exception as e:
            self._logger.warning(f"Failed to fetch real rate: {e}")

        try:
            data["sofr_effr_spread"] = self.fred.calculate_sofr_effr_spread(
                start_date, end_date
            )
        except Exception as e:
            self._logger.warning(f"Failed to fetch SOFR-EFFR spread: {e}")

        # 从Yahoo获取债券数据计算信用利差
        try:
            data["credit_spread"] = self._calculate_credit_spread(
                start_date, end_date
            )
        except Exception as e:
            self._logger.warning(f"Failed to calculate credit spread: {e}")

        # 计算收益率曲线
        try:
            data["yield_curve"] = self._calculate_yield_curve(
                start_date, end_date
            )
        except Exception as e:
            self._logger.warning(f"Failed to calculate yield curve: {e}")

        return data

    def _calculate_credit_spread(
        self,
        start_date: datetime,
        end_date: datetime,
    ) -> TimeSeries:
        """
        计算信用利差 (HYG - LQD 价格变化的代理)。

        实际中应该用收益率，这里用价格比率作为简化。
        """
        # 获取HYG和LQD数据
        hyg_data = self.yahoo.fetch("HYG", start_date, end_date)
        lqd_data = self.yahoo.fetch("LQD", start_date, end_date)

        # 计算比率（作为信用利差的代理）
        hyg_df = hyg_data.data
        lqd_df = lqd_data.data

        combined = pd.concat([hyg_df, lqd_df], axis=1)
        combined.columns = ["hyg", "lqd"]
        combined = combined.dropna()

        # 计算简化的"利差"：LQD/HYG比率的变化
        # 实际上应该用收益率，这里用价格比作为代理
        # 比率上升 = LQD跑赢HYG = 信用利差收窄（好）
        result = pd.DataFrame(index=combined.index)
        result["value"] = (combined["lqd"] / combined["hyg"] - 1) * 10000  # 转换为类似bp的单位

        return TimeSeries(
            data=result,
            indicator="CREDIT_SPREAD",
            source="calculated",
            start_date=start_date,
            end_date=end_date,
            metadata={"calculation": "Simplified HYG-LQD proxy"},
        )

    def _calculate_yield_curve(
        self,
        start_date: datetime,
        end_date: datetime,
    ) -> TimeSeries:
        """
        计算收益率曲线 (10Y - 3M)。
        """
        # 获取10Y和3M收益率
        tnx_data = self.yahoo.fetch("^TNX", start_date, end_date)  # 10Y
        irx_data = self.yahoo.fetch("^IRX", start_date, end_date)  # 3M (13周)

        tnx_df = tnx_data.data
        irx_df = irx_data.data

        combined = pd.concat([tnx_df, irx_df], axis=1)
        combined.columns = ["tnx", "irx"]
        combined = combined.dropna()

        # 计算利差
        result = pd.DataFrame(index=combined.index)
        result["value"] = combined["tnx"] - combined["irx"]

        return TimeSeries(
            data=result,
            indicator="YIELD_CURVE",
            source="calculated",
            start_date=start_date,
            end_date=end_date,
            metadata={"calculation": "10Y - 3M yield"},
        )

    def calculate(self) -> ModuleResult:
        """
        计算流动性模块结果。

        Returns:
            ModuleResult对象
        """
        self._logger.info("Calculating liquidity module")

        # 获取数据
        data = self.fetch_data()

        # 处理各指标
        indicators = {}

        if "fed_net_liquidity" in data:
            indicators["fed_net_liquidity"] = self.process_indicator(
                name="fed_net_liquidity",
                name_cn="Fed净流动性",
                timeseries=data["fed_net_liquidity"],
                direction="positive",
                unit="trillion",
                weight=self.weights["fed_net_liquidity"],
            )
            # 转换为万亿
            indicators["fed_net_liquidity"].value /= 1e6  # FRED数据单位是百万

        if "bank_reserves" in data:
            indicators["bank_reserves"] = self.process_indicator(
                name="bank_reserves",
                name_cn="银行准备金",
                timeseries=data["bank_reserves"],
                direction="positive",
                unit="billion",
                weight=self.weights["bank_reserves"],
            )
            # 转换为十亿
            indicators["bank_reserves"].value /= 1e3

        if "reverse_repo" in data:
            indicators["reverse_repo"] = self.process_indicator(
                name="reverse_repo",
                name_cn="逆回购余额",
                timeseries=data["reverse_repo"],
                direction="negative",  # 逆回购高=资金淤积
                unit="billion",
                weight=self.weights["reverse_repo"],
            )
            indicators["reverse_repo"].value /= 1e3

        if "tga_balance" in data:
            indicators["tga_balance"] = self.process_indicator(
                name="tga_balance",
                name_cn="财政部TGA",
                timeseries=data["tga_balance"],
                direction="negative",  # TGA高=抽水压力
                unit="billion",
                weight=self.weights["tga_balance"],
            )
            indicators["tga_balance"].value /= 1e3

        if "credit_spread" in data:
            indicators["credit_spread"] = self.process_indicator(
                name="credit_spread",
                name_cn="信用利差",
                timeseries=data["credit_spread"],
                direction="negative",  # 利差走阔=危险
                unit="bps",
                weight=self.weights["credit_spread"],
            )

        if "real_rate" in data:
            indicators["real_rate"] = self.process_indicator(
                name="real_rate",
                name_cn="实际利率",
                timeseries=data["real_rate"],
                direction="negative",  # 实际利率高=科技股承压
                unit="percent",
                weight=self.weights["real_rate"],
            )

        if "yield_curve" in data:
            indicators["yield_curve"] = self.process_indicator(
                name="yield_curve",
                name_cn="收益率曲线",
                timeseries=data["yield_curve"],
                direction="positive",  # 正斜率=健康
                unit="percent",
                weight=self.weights["yield_curve"],
            )

        if "sofr_effr_spread" in data:
            indicators["sofr_effr_spread"] = self.process_indicator(
                name="sofr_effr_spread",
                name_cn="SOFR-EFFR利差",
                timeseries=data["sofr_effr_spread"],
                direction="negative",  # 利差高=资金紧张
                unit="bps",
                weight=self.weights["sofr_effr_spread"],
            )

        # 创建结果
        return self.create_result(indicators)


# 单例
_liquidity_module: Optional[LiquidityModule] = None


def get_liquidity_module() -> LiquidityModule:
    """获取流动性模块单例。"""
    global _liquidity_module
    if _liquidity_module is None:
        _liquidity_module = LiquidityModule()
    return _liquidity_module


__all__ = ["LiquidityModule", "get_liquidity_module"]
