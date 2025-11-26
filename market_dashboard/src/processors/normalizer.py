"""
Normalizer Module

提供数据标准化功能，主要使用Z-Score方法将不同量纲的指标转换为可比较的分数。
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Union

import numpy as np
import pandas as pd

from ..data_sources.base import TimeSeries
from ..utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class NormalizedValue:
    """
    标准化后的值。

    Attributes:
        raw_value: 原始值
        z_score: Z-Score标准化值
        percentile: 百分位数 (0-100)
        direction: 指标方向 (positive, negative, context)
        signal: 信号 (bullish, neutral, bearish)
        signal_strength: 信号强度 (-1 to 1)
    """

    raw_value: float
    z_score: float
    percentile: float
    direction: str
    signal: str
    signal_strength: float

    def to_dict(self) -> Dict:
        """转换为字典。"""
        return {
            "raw_value": self.raw_value,
            "z_score": self.z_score,
            "percentile": self.percentile,
            "direction": self.direction,
            "signal": self.signal,
            "signal_strength": self.signal_strength,
        }


class Normalizer:
    """
    数据标准化器。

    使用滚动窗口计算Z-Score和百分位数，将不同指标转换为统一的可比较分数。

    Z-Score计算：
        z = (x - mean) / std

    信号判断（正向指标）：
        z > 0.5  → 看涨 (bullish)
        z < -0.5 → 看跌 (bearish)
        else     → 中性 (neutral)

    信号判断（负向指标）：
        z < -0.5 → 看涨 (bullish)
        z > 0.5  → 看跌 (bearish)
        else     → 中性 (neutral)
    """

    # 默认阈值
    DEFAULT_THRESHOLDS = {
        "bullish": 0.5,
        "bearish": -0.5,
    }

    def __init__(
        self,
        lookback_days: int = 252,
        min_periods: int = 20,
        thresholds: Optional[Dict[str, float]] = None,
    ):
        """
        初始化标准化器。

        Args:
            lookback_days: 计算统计量的回溯天数，默认252（约1年交易日）
            min_periods: 最小样本数量，默认20
            thresholds: 信号阈值字典
        """
        self.lookback_days = lookback_days
        self.min_periods = min_periods
        self.thresholds = thresholds or self.DEFAULT_THRESHOLDS
        self._logger = get_logger(__name__)

    def normalize_value(
        self,
        value: float,
        historical_data: pd.Series,
        direction: str = "positive",
    ) -> NormalizedValue:
        """
        标准化单个值。

        Args:
            value: 当前值
            historical_data: 历史数据Series
            direction: 指标方向 (positive, negative, context)

        Returns:
            NormalizedValue对象
        """
        # 确保有足够的历史数据
        if len(historical_data) < self.min_periods:
            self._logger.warning(
                f"Insufficient historical data: {len(historical_data)} < {self.min_periods}"
            )
            # 返回中性信号
            return NormalizedValue(
                raw_value=value,
                z_score=0.0,
                percentile=50.0,
                direction=direction,
                signal="neutral",
                signal_strength=0.0,
            )

        # 计算统计量
        mean = historical_data.mean()
        std = historical_data.std()

        # 避免除以零
        if std == 0 or np.isnan(std):
            z_score = 0.0
        else:
            z_score = (value - mean) / std

        # 计算百分位数
        percentile = (historical_data < value).sum() / len(historical_data) * 100

        # 根据方向和Z-Score判断信号
        signal, signal_strength = self._determine_signal(z_score, direction)

        return NormalizedValue(
            raw_value=value,
            z_score=z_score,
            percentile=percentile,
            direction=direction,
            signal=signal,
            signal_strength=signal_strength,
        )

    def _determine_signal(
        self,
        z_score: float,
        direction: str,
    ) -> Tuple[str, float]:
        """
        根据Z-Score和方向判断信号。

        Args:
            z_score: Z-Score值
            direction: 指标方向

        Returns:
            (信号, 信号强度) 元组
        """
        bullish_threshold = self.thresholds.get("bullish", 0.5)
        bearish_threshold = self.thresholds.get("bearish", -0.5)

        if direction == "positive":
            # 正向指标：值越高越好
            if z_score > bullish_threshold:
                signal = "bullish"
                # 信号强度：0.5到3.0映射到0到1
                signal_strength = min((z_score - bullish_threshold) / 2.5, 1.0)
            elif z_score < bearish_threshold:
                signal = "bearish"
                signal_strength = max((z_score - bearish_threshold) / 2.5, -1.0)
            else:
                signal = "neutral"
                signal_strength = z_score / bullish_threshold * 0.5 if bullish_threshold != 0 else 0

        elif direction == "negative":
            # 负向指标：值越低越好
            if z_score < bearish_threshold:
                signal = "bullish"
                signal_strength = min((-z_score - abs(bearish_threshold)) / 2.5, 1.0)
            elif z_score > bullish_threshold:
                signal = "bearish"
                signal_strength = max((-z_score + bullish_threshold) / 2.5, -1.0)
            else:
                signal = "neutral"
                signal_strength = -z_score / abs(bearish_threshold) * 0.5 if bearish_threshold != 0 else 0

        else:  # context - 需要上下文判断
            signal = "neutral"
            signal_strength = 0.0

        return signal, signal_strength

    def normalize_timeseries(
        self,
        timeseries: TimeSeries,
        direction: str = "positive",
    ) -> pd.DataFrame:
        """
        标准化整个时间序列。

        Args:
            timeseries: TimeSeries对象
            direction: 指标方向

        Returns:
            包含标准化结果的DataFrame
        """
        df = timeseries.data.copy()

        # 计算滚动统计量
        rolling = df["value"].rolling(
            window=self.lookback_days,
            min_periods=self.min_periods,
        )

        df["mean"] = rolling.mean()
        df["std"] = rolling.std()

        # 计算Z-Score
        df["z_score"] = (df["value"] - df["mean"]) / df["std"]
        df["z_score"] = df["z_score"].fillna(0)

        # 计算滚动百分位
        def rolling_percentile(x):
            if len(x) < 2:
                return 50.0
            return (x[:-1] < x.iloc[-1]).sum() / (len(x) - 1) * 100

        df["percentile"] = (
            df["value"]
            .rolling(window=self.lookback_days, min_periods=self.min_periods)
            .apply(rolling_percentile, raw=False)
        )
        df["percentile"] = df["percentile"].fillna(50)

        # 判断信号
        signals = []
        strengths = []
        for z in df["z_score"]:
            signal, strength = self._determine_signal(z, direction)
            signals.append(signal)
            strengths.append(strength)

        df["signal"] = signals
        df["signal_strength"] = strengths
        df["direction"] = direction

        return df

    def get_signal_color(self, signal: str) -> str:
        """
        获取信号对应的颜色代码。

        Args:
            signal: 信号类型

        Returns:
            颜色代码
        """
        colors = {
            "bullish": "#00C853",  # 绿色
            "neutral": "#FFD600",  # 黄色
            "bearish": "#FF1744",  # 红色
        }
        return colors.get(signal, "#9E9E9E")

    def get_traffic_light(self, signal: str) -> str:
        """
        获取信号对应的交通灯emoji。

        Args:
            signal: 信号类型

        Returns:
            交通灯emoji
        """
        lights = {
            "bullish": "🟢",
            "neutral": "🟡",
            "bearish": "🔴",
        }
        return lights.get(signal, "⚪")


class MultiIndicatorNormalizer:
    """
    多指标标准化器。

    用于批量标准化多个指标并生成汇总分数。
    """

    def __init__(
        self,
        normalizer: Optional[Normalizer] = None,
    ):
        """
        初始化多指标标准化器。

        Args:
            normalizer: Normalizer实例，如果为None则创建默认实例
        """
        self.normalizer = normalizer or Normalizer()
        self._logger = get_logger(__name__)

    def normalize_indicators(
        self,
        indicators: Dict[str, Tuple[float, pd.Series, str, float]],
    ) -> Dict[str, NormalizedValue]:
        """
        批量标准化指标。

        Args:
            indicators: {指标名: (当前值, 历史数据, 方向, 权重)} 字典

        Returns:
            {指标名: NormalizedValue} 字典
        """
        results = {}
        for name, (value, history, direction, weight) in indicators.items():
            try:
                normalized = self.normalizer.normalize_value(
                    value, history, direction
                )
                results[name] = normalized
            except Exception as e:
                self._logger.warning(f"Failed to normalize {name}: {e}")
                results[name] = NormalizedValue(
                    raw_value=value,
                    z_score=0.0,
                    percentile=50.0,
                    direction=direction,
                    signal="neutral",
                    signal_strength=0.0,
                )
        return results

    def calculate_composite_score(
        self,
        normalized_values: Dict[str, NormalizedValue],
        weights: Dict[str, float],
    ) -> float:
        """
        计算加权综合分数。

        Args:
            normalized_values: 标准化值字典
            weights: 权重字典

        Returns:
            综合分数 (-1 to 1)
        """
        total_weight = 0
        weighted_sum = 0

        for name, nv in normalized_values.items():
            weight = weights.get(name, 1.0)
            weighted_sum += nv.signal_strength * weight
            total_weight += weight

        if total_weight == 0:
            return 0.0

        return weighted_sum / total_weight

    def get_composite_signal(self, composite_score: float) -> str:
        """
        根据综合分数获取综合信号。

        Args:
            composite_score: 综合分数

        Returns:
            综合信号
        """
        if composite_score > 0.3:
            return "bullish"
        elif composite_score < -0.3:
            return "bearish"
        else:
            return "neutral"


__all__ = [
    "Normalizer",
    "NormalizedValue",
    "MultiIndicatorNormalizer",
]
