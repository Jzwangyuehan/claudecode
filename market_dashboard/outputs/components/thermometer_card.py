"""
Thermometer Card Component

温度计卡片组件，用于显示模块综合得分和状态。
"""

import streamlit as st
from typing import Dict, List, Optional, Any


def render_module_card(
    icon: str,
    name: str,
    score: float,
    signal: str,
    sparkline: str = "",
    expanded: bool = False,
    indicators: Optional[List[Dict]] = None,
) -> None:
    """
    渲染模块卡片。

    Args:
        icon: 模块图标
        name: 模块名称
        score: 综合得分 (-1 to 1)
        signal: 信号类型
        sparkline: Sparkline字符串
        expanded: 是否展开显示详情
        indicators: 指标列表
    """
    # 信号颜色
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
    score_sign = "+" if score >= 0 else ""

    # 卡片HTML
    card_html = f"""
    <div style="
        background: linear-gradient(135deg, #1E1E1E 0%, #2D2D2D 100%);
        border-radius: 12px;
        padding: 16px;
        border-left: 4px solid {color};
        margin-bottom: 12px;
    ">
        <div style="display: flex; justify-content: space-between; align-items: center;">
            <div>
                <span style="font-size: 1.5em;">{icon}</span>
                <span style="font-size: 1.1em; font-weight: 600; margin-left: 8px;">{name}</span>
            </div>
            <div style="text-align: right;">
                <span style="font-size: 1.2em; margin-right: 8px;">{emoji}</span>
                <span style="
                    font-size: 1.3em;
                    font-weight: 700;
                    color: {color};
                ">{score_sign}{score:.1f}</span>
            </div>
        </div>
        <div style="margin-top: 8px; color: #888; font-family: monospace;">
            {sparkline}
        </div>
    </div>
    """

    st.markdown(card_html, unsafe_allow_html=True)

    # 展开详情
    if expanded and indicators:
        with st.expander("详细指标", expanded=False):
            for ind in indicators:
                ind_emoji = emojis.get(ind.get("signal", "neutral"), "⚪")
                ind_value = ind.get("value", 0)
                ind_name = ind.get("name", "")
                ind_spark = ind.get("sparkline", "")
                st.markdown(
                    f"{ind_emoji} **{ind_name}**: {ind_value:.2f} `{ind_spark}`"
                )


def render_overview_bar(
    modules: List[Dict[str, Any]],
) -> None:
    """
    渲染顶部综合态势一览条。

    Args:
        modules: 模块数据列表
    """
    st.markdown("""
    <style>
    .overview-container {
        display: flex;
        justify-content: space-between;
        background: #1a1a1a;
        border-radius: 8px;
        padding: 12px;
        margin-bottom: 20px;
    }
    .overview-item {
        text-align: center;
        flex: 1;
        padding: 8px;
        border-right: 1px solid #333;
    }
    .overview-item:last-child {
        border-right: none;
    }
    .overview-icon {
        font-size: 1.2em;
    }
    .overview-name {
        font-size: 0.8em;
        color: #888;
        margin-top: 4px;
    }
    .overview-score {
        font-size: 1.1em;
        font-weight: 700;
        margin-top: 4px;
    }
    .overview-spark {
        font-family: monospace;
        font-size: 0.9em;
        color: #666;
        margin-top: 4px;
    }
    </style>
    """, unsafe_allow_html=True)

    items_html = ""
    for m in modules:
        signal = m.get("signal", "neutral")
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
        score = m.get("score", 0)
        score_sign = "+" if score >= 0 else ""

        items_html += f"""
        <div class="overview-item">
            <div class="overview-icon">{m.get('icon', '📊')}</div>
            <div class="overview-name">{m.get('name', '')}</div>
            <div class="overview-score" style="color: {color};">
                {emoji}{score_sign}{score:.1f}
            </div>
            <div class="overview-spark">{m.get('sparkline', '')}</div>
        </div>
        """

    st.markdown(
        f'<div class="overview-container">{items_html}</div>',
        unsafe_allow_html=True,
    )


def render_score_gauge(
    score: float,
    label: str = "综合得分",
    width: int = 200,
) -> None:
    """
    渲染得分仪表盘。

    Args:
        score: 得分 (-1 to 1)
        label: 标签
        width: 宽度
    """
    # 归一化到0-100
    normalized = (score + 1) / 2 * 100

    # 确定颜色
    if score > 0.3:
        color = "#00C853"
    elif score > -0.3:
        color = "#FFD600"
    else:
        color = "#FF1744"

    score_sign = "+" if score >= 0 else ""

    gauge_html = f"""
    <div style="text-align: center; margin: 20px 0;">
        <div style="
            width: {width}px;
            height: 20px;
            background: linear-gradient(to right, #FF1744, #FFD600, #00C853);
            border-radius: 10px;
            margin: 0 auto;
            position: relative;
        ">
            <div style="
                position: absolute;
                left: {normalized}%;
                top: -5px;
                width: 4px;
                height: 30px;
                background: white;
                border-radius: 2px;
                transform: translateX(-50%);
            "></div>
        </div>
        <div style="margin-top: 10px;">
            <span style="font-size: 0.9em; color: #888;">{label}</span>
            <span style="
                font-size: 1.5em;
                font-weight: 700;
                color: {color};
                margin-left: 10px;
            ">{score_sign}{score:.2f}</span>
        </div>
    </div>
    """

    st.markdown(gauge_html, unsafe_allow_html=True)


__all__ = [
    "render_module_card",
    "render_overview_bar",
    "render_score_gauge",
]
