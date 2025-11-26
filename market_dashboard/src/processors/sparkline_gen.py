"""
Sparkline Generator Module

生成Unicode字符迷你走势图（Sparklines）。
使用字符 ▁▂▃▄▅▆▇█ 表示数据的相对大小。
"""

from dataclasses import dataclass
from typing import List, Optional, Tuple, Union

import numpy as np
import pandas as pd

from ..utils.logger import get_logger

logger = get_logger(__name__)

# Sparkline字符集（从低到高）
SPARKLINE_CHARS = "▁▂▃▄▅▆▇█"
SPARKLINE_CHAR_COUNT = len(SPARKLINE_CHARS)


@dataclass
class Sparkline:
    """
    Sparkline数据类。

    Attributes:
        chars: Sparkline字符串
        values: 原始数值列表
        min_value: 最小值
        max_value: 最大值
        trend: 趋势方向 (up, down, flat)
        change_pct: 首尾变化百分比
    """

    chars: str
    values: List[float]
    min_value: float
    max_value: float
    trend: str
    change_pct: float

    @property
    def colored_chars(self) -> str:
        """
        获取带ANSI颜色的Sparkline（用于终端显示）。

        Returns:
            带颜色的Sparkline字符串
        """
        if self.trend == "up":
            return f"\033[92m{self.chars}\033[0m"  # 绿色
        elif self.trend == "down":
            return f"\033[91m{self.chars}\033[0m"  # 红色
        else:
            return f"\033[93m{self.chars}\033[0m"  # 黄色

    def to_dict(self) -> dict:
        """转换为字典。"""
        return {
            "chars": self.chars,
            "values": self.values,
            "min_value": self.min_value,
            "max_value": self.max_value,
            "trend": self.trend,
            "change_pct": self.change_pct,
        }


class SparklineGenerator:
    """
    Sparkline生成器。

    将数值序列转换为Unicode字符迷你走势图。
    """

    def __init__(
        self,
        chars: str = SPARKLINE_CHARS,
        default_width: int = 7,
        show_trend_color: bool = True,
    ):
        """
        初始化Sparkline生成器。

        Args:
            chars: 使用的字符集
            default_width: 默认宽度（字符数）
            show_trend_color: 是否显示趋势颜色
        """
        self.chars = chars
        self.char_count = len(chars)
        self.default_width = default_width
        self.show_trend_color = show_trend_color
        self._logger = get_logger(__name__)

    def generate(
        self,
        values: Union[List[float], pd.Series, np.ndarray],
        width: Optional[int] = None,
        normalize: bool = True,
    ) -> Sparkline:
        """
        生成Sparkline。

        Args:
            values: 数值序列
            width: 宽度（字符数），如果为None则使用默认宽度
            normalize: 是否归一化（默认True）

        Returns:
            Sparkline对象
        """
        # 转换为列表
        if isinstance(values, pd.Series):
            values = values.dropna().tolist()
        elif isinstance(values, np.ndarray):
            values = values[~np.isnan(values)].tolist()

        if not values:
            return Sparkline(
                chars="",
                values=[],
                min_value=0,
                max_value=0,
                trend="flat",
                change_pct=0,
            )

        # 确定宽度
        target_width = width or self.default_width

        # 如果数据点太多，进行采样
        if len(values) > target_width:
            values = self._resample(values, target_width)
        # 如果数据点太少，可以选择填充或保持原样
        elif len(values) < target_width:
            # 保持原样，不填充
            pass

        # 计算统计量
        min_val = min(values)
        max_val = max(values)
        value_range = max_val - min_val

        # 生成字符
        chars = []
        for val in values:
            if value_range == 0:
                # 所有值相同，使用中间字符
                char_index = self.char_count // 2
            else:
                # 归一化到0-1，然后映射到字符索引
                normalized = (val - min_val) / value_range
                char_index = int(normalized * (self.char_count - 1))
                char_index = max(0, min(char_index, self.char_count - 1))

            chars.append(self.chars[char_index])

        # 计算趋势
        trend, change_pct = self._calculate_trend(values)

        return Sparkline(
            chars="".join(chars),
            values=values,
            min_value=min_val,
            max_value=max_val,
            trend=trend,
            change_pct=change_pct,
        )

    def _resample(
        self,
        values: List[float],
        target_length: int,
    ) -> List[float]:
        """
        对数据进行重采样。

        Args:
            values: 原始值列表
            target_length: 目标长度

        Returns:
            重采样后的值列表
        """
        if len(values) <= target_length:
            return values

        # 使用分段平均进行重采样
        result = []
        chunk_size = len(values) / target_length

        for i in range(target_length):
            start = int(i * chunk_size)
            end = int((i + 1) * chunk_size)
            chunk = values[start:end]
            if chunk:
                result.append(sum(chunk) / len(chunk))
            else:
                result.append(values[-1])

        return result

    def _calculate_trend(
        self,
        values: List[float],
    ) -> Tuple[str, float]:
        """
        计算趋势。

        Args:
            values: 值列表

        Returns:
            (趋势方向, 变化百分比) 元组
        """
        if len(values) < 2:
            return "flat", 0.0

        first_val = values[0]
        last_val = values[-1]

        if first_val == 0:
            change_pct = 0.0 if last_val == 0 else float("inf")
        else:
            change_pct = (last_val - first_val) / abs(first_val) * 100

        # 使用阈值判断趋势
        if change_pct > 2:
            trend = "up"
        elif change_pct < -2:
            trend = "down"
        else:
            trend = "flat"

        return trend, change_pct

    def generate_from_series(
        self,
        series: pd.Series,
        days: Optional[int] = None,
    ) -> Sparkline:
        """
        从pandas Series生成Sparkline。

        Args:
            series: 时间序列数据
            days: 使用最近N天的数据

        Returns:
            Sparkline对象
        """
        if days is not None and len(series) > days:
            series = series.tail(days)

        return self.generate(series)

    def generate_with_reference(
        self,
        values: List[float],
        reference_values: List[float],
        width: Optional[int] = None,
    ) -> Tuple[Sparkline, Sparkline]:
        """
        生成带参考线的Sparkline。

        使用相同的归一化范围，方便比较两个序列。

        Args:
            values: 主数据序列
            reference_values: 参考数据序列
            width: 宽度

        Returns:
            (主Sparkline, 参考Sparkline) 元组
        """
        # 合并计算归一化范围
        all_values = values + reference_values
        global_min = min(all_values)
        global_max = max(all_values)

        target_width = width or self.default_width

        # 重采样
        if len(values) > target_width:
            values = self._resample(values, target_width)
        if len(reference_values) > target_width:
            reference_values = self._resample(reference_values, target_width)

        # 生成主Sparkline
        main_chars = self._generate_chars_with_range(
            values, global_min, global_max
        )
        main_trend, main_change = self._calculate_trend(values)
        main_sparkline = Sparkline(
            chars=main_chars,
            values=values,
            min_value=min(values),
            max_value=max(values),
            trend=main_trend,
            change_pct=main_change,
        )

        # 生成参考Sparkline
        ref_chars = self._generate_chars_with_range(
            reference_values, global_min, global_max
        )
        ref_trend, ref_change = self._calculate_trend(reference_values)
        ref_sparkline = Sparkline(
            chars=ref_chars,
            values=reference_values,
            min_value=min(reference_values),
            max_value=max(reference_values),
            trend=ref_trend,
            change_pct=ref_change,
        )

        return main_sparkline, ref_sparkline

    def _generate_chars_with_range(
        self,
        values: List[float],
        global_min: float,
        global_max: float,
    ) -> str:
        """
        使用指定范围生成字符。

        Args:
            values: 值列表
            global_min: 全局最小值
            global_max: 全局最大值

        Returns:
            Sparkline字符串
        """
        value_range = global_max - global_min
        chars = []

        for val in values:
            if value_range == 0:
                char_index = self.char_count // 2
            else:
                normalized = (val - global_min) / value_range
                char_index = int(normalized * (self.char_count - 1))
                char_index = max(0, min(char_index, self.char_count - 1))
            chars.append(self.chars[char_index])

        return "".join(chars)

    def generate_bar(
        self,
        value: float,
        min_val: float = 0,
        max_val: float = 100,
        width: int = 10,
    ) -> str:
        """
        生成单值条形图。

        Args:
            value: 当前值
            min_val: 最小值
            max_val: 最大值
            width: 条形宽度

        Returns:
            条形图字符串
        """
        if max_val <= min_val:
            return self.chars[-1] * width

        # 归一化值
        normalized = (value - min_val) / (max_val - min_val)
        normalized = max(0, min(normalized, 1))

        # 计算填充数量
        fill_count = int(normalized * width)

        # 生成条形
        bar = self.chars[-1] * fill_count + self.chars[0] * (width - fill_count)

        return bar


# 便捷函数
def sparkline(
    values: Union[List[float], pd.Series, np.ndarray],
    width: int = 7,
) -> str:
    """
    快速生成Sparkline字符串。

    Args:
        values: 数值序列
        width: 宽度

    Returns:
        Sparkline字符串
    """
    generator = SparklineGenerator(default_width=width)
    return generator.generate(values).chars


def sparkline_with_trend(
    values: Union[List[float], pd.Series, np.ndarray],
    width: int = 7,
) -> Tuple[str, str, float]:
    """
    生成带趋势信息的Sparkline。

    Args:
        values: 数值序列
        width: 宽度

    Returns:
        (Sparkline字符串, 趋势方向, 变化百分比) 元组
    """
    generator = SparklineGenerator(default_width=width)
    sp = generator.generate(values, width=width)
    return sp.chars, sp.trend, sp.change_pct


__all__ = [
    "SPARKLINE_CHARS",
    "Sparkline",
    "SparklineGenerator",
    "sparkline",
    "sparkline_with_trend",
]
