"""
Sparkline Component

迷你走势图组件。
"""

import streamlit as st
from typing import List, Optional, Union

import numpy as np
import pandas as pd


# Sparkline字符
SPARK_CHARS = "▁▂▃▄▅▆▇█"


def generate_sparkline(
    values: Union[List[float], pd.Series, np.ndarray],
    width: int = 7,
) -> str:
    """
    生成Sparkline字符串。

    Args:
        values: 数值序列
        width: 宽度（字符数）

    Returns:
        Sparkline字符串
    """
    if isinstance(values, pd.Series):
        values = values.dropna().tolist()
    elif isinstance(values, np.ndarray):
        values = values[~np.isnan(values)].tolist()

    if not values:
        return ""

    # 重采样到目标宽度
    if len(values) > width:
        chunk_size = len(values) / width
        resampled = []
        for i in range(width):
            start = int(i * chunk_size)
            end = int((i + 1) * chunk_size)
            chunk = values[start:end]
            if chunk:
                resampled.append(sum(chunk) / len(chunk))
        values = resampled

    # 归一化
    min_val = min(values)
    max_val = max(values)
    value_range = max_val - min_val

    chars = []
    for val in values:
        if value_range == 0:
            idx = len(SPARK_CHARS) // 2
        else:
            normalized = (val - min_val) / value_range
            idx = int(normalized * (len(SPARK_CHARS) - 1))
            idx = max(0, min(idx, len(SPARK_CHARS) - 1))
        chars.append(SPARK_CHARS[idx])

    return "".join(chars)


def render_sparkline(
    values: Union[List[float], pd.Series],
    width: int = 7,
    color: Optional[str] = None,
    show_trend: bool = True,
) -> str:
    """
    渲染带颜色的Sparkline HTML。

    Args:
        values: 数值序列
        width: 宽度
        color: 颜色（如果为None则根据趋势自动选择）
        show_trend: 是否显示趋势颜色

    Returns:
        HTML字符串
    """
    sparkline = generate_sparkline(values, width)

    if not sparkline:
        return ""

    # 确定颜色
    if color is None and show_trend:
        if isinstance(values, pd.Series):
            values_list = values.dropna().tolist()
        else:
            values_list = list(values)

        if len(values_list) >= 2:
            first = values_list[0]
            last = values_list[-1]
            if first != 0:
                change = (last - first) / abs(first)
                if change > 0.02:
                    color = "#00C853"  # 绿色
                elif change < -0.02:
                    color = "#FF1744"  # 红色
                else:
                    color = "#B0B0B0"  # 灰色
            else:
                color = "#B0B0B0"
        else:
            color = "#B0B0B0"
    elif color is None:
        color = "#B0B0B0"

    return f'<span style="font-family: monospace; color: {color}; letter-spacing: 1px;">{sparkline}</span>'


def sparkline_with_label(
    label: str,
    values: Union[List[float], pd.Series],
    current_value: Optional[float] = None,
    unit: str = "",
    width: int = 7,
) -> None:
    """
    在Streamlit中显示带标签的Sparkline。

    Args:
        label: 标签
        values: 数值序列
        current_value: 当前值
        unit: 单位
        width: Sparkline宽度
    """
    sparkline_html = render_sparkline(values, width)

    if current_value is not None:
        value_str = f"{current_value:.2f}{unit}"
    else:
        value_str = ""

    st.markdown(
        f"""
        <div style="display: flex; justify-content: space-between; align-items: center;">
            <span>{label}</span>
            <span>
                {value_str}
                {sparkline_html}
            </span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def mini_chart(
    values: Union[List[float], pd.Series],
    height: int = 50,
    color: str = "#00C853",
) -> None:
    """
    使用Streamlit原生图表显示迷你走势图。

    Args:
        values: 数值序列
        height: 高度（像素）
        color: 颜色
    """
    if isinstance(values, list):
        values = pd.Series(values)

    st.line_chart(values, height=height, use_container_width=True)


__all__ = [
    "SPARK_CHARS",
    "generate_sparkline",
    "render_sparkline",
    "sparkline_with_label",
    "mini_chart",
]
