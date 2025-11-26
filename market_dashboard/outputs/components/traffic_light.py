"""
Traffic Light Component

交通灯组件，用于显示信号状态。
"""

import streamlit as st
from typing import Optional


def render_traffic_light(
    signal: str,
    size: str = "medium",
    with_text: bool = False,
) -> str:
    """
    渲染交通灯。

    Args:
        signal: 信号类型 (bullish, neutral, bearish)
        size: 大小 (small, medium, large)
        with_text: 是否显示文字

    Returns:
        HTML字符串
    """
    # 颜色映射
    colors = {
        "bullish": "#00C853",
        "neutral": "#FFD600",
        "bearish": "#FF1744",
    }

    # emoji映射
    emojis = {
        "bullish": "🟢",
        "neutral": "🟡",
        "bearish": "🔴",
    }

    # 文字映射
    texts = {
        "bullish": "看涨",
        "neutral": "中性",
        "bearish": "看跌",
    }

    # 大小映射
    sizes = {
        "small": "1.0em",
        "medium": "1.5em",
        "large": "2.0em",
    }

    color = colors.get(signal, "#9E9E9E")
    emoji = emojis.get(signal, "⚪")
    text = texts.get(signal, "未知")
    font_size = sizes.get(size, "1.5em")

    if with_text:
        return f'<span style="font-size: {font_size};">{emoji} {text}</span>'
    else:
        return f'<span style="font-size: {font_size};">{emoji}</span>'


def traffic_light_badge(
    signal: str,
    label: Optional[str] = None,
) -> None:
    """
    在Streamlit中显示交通灯徽章。

    Args:
        signal: 信号类型
        label: 可选标签
    """
    colors = {
        "bullish": "#00C853",
        "neutral": "#FFD600",
        "bearish": "#FF1744",
    }

    emojis = {
        "bullish": "🟢",
        "neutral": "🟡",
        "bearish": "🔴",
    }

    color = colors.get(signal, "#9E9E9E")
    emoji = emojis.get(signal, "⚪")

    if label:
        st.markdown(
            f'<span style="background-color: {color}20; '
            f'padding: 4px 8px; border-radius: 4px; '
            f'border-left: 3px solid {color};">'
            f'{emoji} {label}</span>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(emoji)


def render_signal_row(
    label: str,
    value: str,
    signal: str,
    sparkline: str = "",
    unit: str = "",
) -> str:
    """
    渲染信号行（包含标签、值、交通灯、迷你图）。

    Args:
        label: 标签
        value: 值
        signal: 信号
        sparkline: Sparkline字符串
        unit: 单位

    Returns:
        HTML字符串
    """
    emoji = {"bullish": "🟢", "neutral": "🟡", "bearish": "🔴"}.get(signal, "⚪")

    return f"""
    <div style="display: flex; justify-content: space-between;
                padding: 8px 0; border-bottom: 1px solid #333;">
        <span style="color: #B0B0B0;">{label}</span>
        <span>
            <span style="font-family: monospace;">{value}{unit}</span>
            <span style="margin-left: 8px;">{emoji}</span>
            <span style="font-family: monospace; color: #666; margin-left: 8px;">{sparkline}</span>
        </span>
    </div>
    """


__all__ = [
    "render_traffic_light",
    "traffic_light_badge",
    "render_signal_row",
]
