"""
Alert Panel Component

警报面板组件，用于显示市场警报。
"""

import streamlit as st
from datetime import datetime
from typing import Dict, List, Optional, Any


def render_alert(
    alert: Dict[str, Any],
    compact: bool = False,
) -> None:
    """
    渲染单个警报。

    Args:
        alert: 警报数据
        compact: 是否紧凑模式
    """
    level = alert.get("level", "medium")
    icon = alert.get("icon", "⚪")
    name = alert.get("name_cn", alert.get("name", "警报"))
    message = alert.get("message", "")
    timestamp = alert.get("timestamp", "")

    # 级别颜色
    colors = {
        "critical": "#DC143C",
        "high": "#FF4500",
        "medium": "#FFD700",
        "opportunity": "#32CD32",
    }

    bg_colors = {
        "critical": "#3D0A0A",
        "high": "#3D1A0A",
        "medium": "#3D3D0A",
        "opportunity": "#0A3D0A",
    }

    color = colors.get(level, "#9E9E9E")
    bg_color = bg_colors.get(level, "#1E1E1E")

    if compact:
        st.markdown(
            f"""
            <div style="
                padding: 8px 12px;
                background: {bg_color};
                border-left: 3px solid {color};
                border-radius: 4px;
                margin-bottom: 8px;
            ">
                <span>{icon}</span>
                <span style="margin-left: 8px;">{message}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f"""
            <div style="
                padding: 12px 16px;
                background: {bg_color};
                border-left: 4px solid {color};
                border-radius: 8px;
                margin-bottom: 12px;
            ">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <div>
                        <span style="font-size: 1.2em;">{icon}</span>
                        <span style="font-weight: 600; margin-left: 8px;">{name}</span>
                    </div>
                    <span style="color: #666; font-size: 0.8em;">{timestamp}</span>
                </div>
                <div style="margin-top: 8px; color: #B0B0B0;">
                    {message}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_alert_panel(
    alerts: List[Dict[str, Any]],
    title: str = "实时警报",
    max_alerts: int = 5,
    collapsible: bool = True,
) -> None:
    """
    渲染警报面板。

    Args:
        alerts: 警报列表
        title: 面板标题
        max_alerts: 最大显示数量
        collapsible: 是否可折叠
    """
    if not alerts:
        st.info("暂无警报")
        return

    # 按级别排序
    level_order = {"critical": 0, "high": 1, "medium": 2, "opportunity": 3}
    sorted_alerts = sorted(
        alerts,
        key=lambda x: level_order.get(x.get("level", "medium"), 99),
    )

    # 限制数量
    display_alerts = sorted_alerts[:max_alerts]

    # 统计
    critical_count = sum(1 for a in alerts if a.get("level") == "critical")
    high_count = sum(1 for a in alerts if a.get("level") == "high")
    opportunity_count = sum(1 for a in alerts if a.get("level") == "opportunity")

    # 标题带统计
    title_html = f"""
    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px;">
        <span style="font-size: 1.1em; font-weight: 600;">⚠️ {title}</span>
        <span style="font-size: 0.85em;">
            {"🔴🔴 " + str(critical_count) if critical_count else ""}
            {"🔴 " + str(high_count) if high_count else ""}
            {"🟢 " + str(opportunity_count) if opportunity_count else ""}
        </span>
    </div>
    """

    st.markdown(title_html, unsafe_allow_html=True)

    if collapsible:
        with st.expander("展开查看", expanded=True):
            for alert in display_alerts:
                render_alert(alert)
    else:
        for alert in display_alerts:
            render_alert(alert)

    # 显示更多
    if len(alerts) > max_alerts:
        st.caption(f"还有 {len(alerts) - max_alerts} 条警报...")


def render_alert_summary(
    alerts: List[Dict[str, Any]],
) -> str:
    """
    生成警报摘要文本。

    Args:
        alerts: 警报列表

    Returns:
        摘要文本
    """
    if not alerts:
        return "暂无活跃警报"

    critical = [a for a in alerts if a.get("level") == "critical"]
    high = [a for a in alerts if a.get("level") == "high"]
    opportunities = [a for a in alerts if a.get("level") == "opportunity"]

    parts = []

    if critical:
        parts.append(f"🔴🔴 {len(critical)}个极高风险警报")
    if high:
        parts.append(f"🔴 {len(high)}个高风险警报")
    if opportunities:
        parts.append(f"🟢 {len(opportunities)}个机会信号")

    return "，".join(parts)


def create_alert_notification(
    alert: Dict[str, Any],
) -> None:
    """
    创建警报通知（使用Streamlit toast）。

    Args:
        alert: 警报数据
    """
    level = alert.get("level", "medium")
    message = alert.get("message", "新警报")

    if level in ("critical", "high"):
        st.toast(f"⚠️ {message}", icon="🔴")
    elif level == "opportunity":
        st.toast(f"💡 {message}", icon="🟢")
    else:
        st.toast(message, icon="🟡")


__all__ = [
    "render_alert",
    "render_alert_panel",
    "render_alert_summary",
    "create_alert_notification",
]
