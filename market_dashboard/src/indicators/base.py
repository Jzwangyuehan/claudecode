"""
Indicator Base Module

定义指标模块的基类和通用数据结构。
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from ..data_sources.base import DataPoint, TimeSeries
from ..processors.normalizer import NormalizedValue, Normalizer
from ..processors.sparkline_gen import SparklineGenerator, Sparkline
from ..utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class IndicatorValue:
    """
    单个指标的完整值。

    Attributes:
        name: 指标名称
        name_cn: 指标中文名称
        value: 原始值
        unit: 单位
        normalized: 标准化结果
        sparkline: 迷你走势图
        history: 历史数据
        timestamp: 时间戳
        metadata: 额外元数据
    """

    name: str
    name_cn: str
    value: float
    unit: str
    normalized: Optional[NormalizedValue] = None
    sparkline: Optional[Sparkline] = None
    history: Optional[pd.Series] = None
    timestamp: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def signal(self) -> str:
        """获取信号。"""
        if self.normalized:
            return self.normalized.signal
        return "neutral"

    @property
    def traffic_light(self) -> str:
        """获取交通灯emoji。"""
        lights = {
            "bullish": "🟢",
            "neutral": "🟡",
            "bearish": "🔴",
        }
        return lights.get(self.signal, "⚪")

    @property
    def sparkline_str(self) -> str:
        """获取Sparkline字符串。"""
        if self.sparkline:
            return self.sparkline.chars
        return ""

    def format_value(self, decimal_places: int = 2) -> str:
        """
        格式化显示值。

        Args:
            decimal_places: 小数位数

        Returns:
            格式化后的字符串
        """
        if self.unit == "percent":
            return f"{self.value:.{decimal_places}f}%"
        elif self.unit == "billion":
            return f"${self.value:.{decimal_places}f}B"
        elif self.unit == "trillion":
            return f"${self.value:.{decimal_places}f}T"
        elif self.unit == "亿元":
            return f"{self.value:.{decimal_places}f}亿"
        elif self.unit == "bps":
            return f"{self.value:.0f}bp"
        elif self.unit == "ratio":
            return f"{self.value:.{decimal_places}f}"
        else:
            return f"{self.value:.{decimal_places}f}"

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典。"""
        return {
            "name": self.name,
            "name_cn": self.name_cn,
            "value": self.value,
            "formatted_value": self.format_value(),
            "unit": self.unit,
            "signal": self.signal,
            "traffic_light": self.traffic_light,
            "sparkline": self.sparkline_str,
            "normalized": self.normalized.to_dict() if self.normalized else None,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "metadata": self.metadata,
        }


@dataclass
class ModuleResult:
    """
    模块计算结果。

    Attributes:
        module_name: 模块名称
        module_name_cn: 模块中文名称
        icon: 模块图标
        indicators: 各指标结果
        score: 模块综合得分
        signal: 模块信号
        timestamp: 计算时间
        metadata: 额外元数据
    """

    module_name: str
    module_name_cn: str
    icon: str
    indicators: Dict[str, IndicatorValue]
    score: float
    signal: str
    timestamp: datetime
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def traffic_light(self) -> str:
        """获取交通灯emoji。"""
        lights = {
            "bullish": "🟢",
            "neutral": "🟡",
            "bearish": "🔴",
        }
        return lights.get(self.signal, "⚪")

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典。"""
        return {
            "module_name": self.module_name,
            "module_name_cn": self.module_name_cn,
            "icon": self.icon,
            "indicators": {k: v.to_dict() for k, v in self.indicators.items()},
            "score": self.score,
            "signal": self.signal,
            "traffic_light": self.traffic_light,
            "timestamp": self.timestamp.isoformat(),
            "metadata": self.metadata,
        }


class IndicatorModule(ABC):
    """
    指标模块抽象基类。

    所有七大模块都应继承此类。
    """

    # 模块配置（子类需要覆盖）
    MODULE_NAME = "base"
    MODULE_NAME_CN = "基础模块"
    MODULE_ICON = "📊"

    def __init__(
        self,
        normalizer: Optional[Normalizer] = None,
        sparkline_generator: Optional[SparklineGenerator] = None,
    ):
        """
        初始化指标模块。

        Args:
            normalizer: 标准化器
            sparkline_generator: Sparkline生成器
        """
        self.normalizer = normalizer or Normalizer()
        self.sparkline_gen = sparkline_generator or SparklineGenerator()
        self._logger = get_logger(f"{__name__}.{self.MODULE_NAME}")

        # 指标权重（子类应覆盖）
        self.weights: Dict[str, float] = {}

    @abstractmethod
    def fetch_data(self) -> Dict[str, TimeSeries]:
        """
        获取模块所需的所有数据。

        Returns:
            {指标名: TimeSeries} 字典
        """
        pass

    @abstractmethod
    def calculate(self) -> ModuleResult:
        """
        计算模块结果。

        Returns:
            ModuleResult对象
        """
        pass

    def process_indicator(
        self,
        name: str,
        name_cn: str,
        timeseries: TimeSeries,
        direction: str = "positive",
        unit: str = "value",
        weight: float = 1.0,
    ) -> IndicatorValue:
        """
        处理单个指标。

        Args:
            name: 指标名称
            name_cn: 指标中文名称
            timeseries: 时间序列数据
            direction: 方向 (positive, negative, context)
            unit: 单位
            weight: 权重

        Returns:
            IndicatorValue对象
        """
        # 获取当前值
        current_value = timeseries.latest_value
        if current_value is None:
            self._logger.warning(f"No data for {name}")
            return IndicatorValue(
                name=name,
                name_cn=name_cn,
                value=0.0,
                unit=unit,
                timestamp=datetime.now(),
            )

        # 获取历史数据
        history = timeseries.data["value"]

        # 标准化
        normalized = self.normalizer.normalize_value(
            current_value,
            history,
            direction,
        )

        # 生成Sparkline
        sparkline = self.sparkline_gen.generate(history)

        return IndicatorValue(
            name=name,
            name_cn=name_cn,
            value=current_value,
            unit=unit,
            normalized=normalized,
            sparkline=sparkline,
            history=history,
            timestamp=timeseries.latest_timestamp,
            metadata={
                "direction": direction,
                "weight": weight,
            },
        )

    def calculate_module_score(
        self,
        indicators: Dict[str, IndicatorValue],
    ) -> Tuple[float, str]:
        """
        计算模块综合得分。

        Args:
            indicators: 指标值字典

        Returns:
            (得分, 信号) 元组
        """
        total_weight = 0
        weighted_sum = 0

        for name, iv in indicators.items():
            if iv.normalized is None:
                continue

            weight = self.weights.get(name, 1.0)
            weighted_sum += iv.normalized.signal_strength * weight
            total_weight += weight

        score = weighted_sum / total_weight if total_weight > 0 else 0

        # 判断信号
        if score > 0.3:
            signal = "bullish"
        elif score < -0.3:
            signal = "bearish"
        else:
            signal = "neutral"

        return score, signal

    def create_result(
        self,
        indicators: Dict[str, IndicatorValue],
    ) -> ModuleResult:
        """
        创建模块结果。

        Args:
            indicators: 指标值字典

        Returns:
            ModuleResult对象
        """
        score, signal = self.calculate_module_score(indicators)

        return ModuleResult(
            module_name=self.MODULE_NAME,
            module_name_cn=self.MODULE_NAME_CN,
            icon=self.MODULE_ICON,
            indicators=indicators,
            score=score,
            signal=signal,
            timestamp=datetime.now(),
        )


__all__ = [
    "IndicatorValue",
    "ModuleResult",
    "IndicatorModule",
]
