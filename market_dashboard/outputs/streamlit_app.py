"""
Market Situation Awareness Dashboard - Main Streamlit Application

主仪表盘应用，在晨会前5分钟瞬间看清全球市场全貌。
"""

import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any

import streamlit as st

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.indicators import get_all_modules
from src.processors import (
    SignalComposer,
    SummaryGenerator,
    AnomalyDetector,
    sparkline,
)
from src.utils.logger import get_logger

from components.traffic_light import render_signal_row
from components.sparkline import render_sparkline
from components.thermometer_card import (
    render_module_card,
    render_overview_bar,
    render_score_gauge,
)
from components.alert_panel import (
    render_alert_panel,
    render_alert_summary,
)

logger = get_logger(__name__)


# 缓存数据获取
@st.cache_data(ttl=300)  # 5分钟缓存
def fetch_all_data():
    """获取所有模块数据。"""
    modules = get_all_modules()
    results = {}

    for name, module in modules.items():
        try:
            results[name] = module.calculate()
        except Exception as e:
            logger.warning(f"Failed to calculate {name}: {e}")
            results[name] = None

    return results


def calculate_overall_situation(module_results: Dict[str, Any]) -> Dict[str, Any]:
    """
    计算整体市场态势。

    Args:
        module_results: 各模块计算结果

    Returns:
        整体态势字典
    """
    composer = SignalComposer()

    # 过滤有效结果
    valid_results = {k: v for k, v in module_results.items() if v is not None}

    if not valid_results:
        return {
            "overall_score": 0,
            "overall_signal": "neutral",
            "module_signals": {},
        }

    # 计算整体得分
    total_weight = 0
    weighted_sum = 0
    weights = SignalComposer.DEFAULT_MODULE_WEIGHTS

    for name, result in valid_results.items():
        weight = weights.get(name, 1.0)
        weighted_sum += result.score * weight
        total_weight += weight

    overall_score = weighted_sum / total_weight if total_weight > 0 else 0

    # 判断信号
    if overall_score > 0.3:
        overall_signal = "bullish"
    elif overall_score < -0.3:
        overall_signal = "bearish"
    else:
        overall_signal = "neutral"

    return {
        "overall_score": overall_score,
        "overall_signal": overall_signal,
        "module_results": valid_results,
    }


def detect_alerts(module_results: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    检测警报。

    Args:
        module_results: 各模块计算结果

    Returns:
        警报列表
    """
    detector = AnomalyDetector()

    # 构建指标值字典
    indicator_values = {}

    for name, result in module_results.items():
        if result is None:
            continue
        for ind_name, ind_value in result.indicators.items():
            indicator_values[ind_name] = {
                "value": ind_value.value,
                "previous": None,  # 简化处理
                "weekly": None,
            }

    # 检测警报
    alerts = detector.detect(indicator_values)

    # 转换为字典列表
    return [alert.to_dict() for alert in alerts]


def render_header():
    """渲染页面头部。"""
    now = datetime.now()

    st.markdown(
        f"""
        <div style="
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 10px 0;
            border-bottom: 1px solid #333;
            margin-bottom: 20px;
        ">
            <div>
                <span style="font-size: 1.5em;">🎯</span>
                <span style="font-size: 1.3em; font-weight: 700; margin-left: 10px;">
                    Market Situation Awareness Dashboard
                </span>
            </div>
            <div style="color: #888;">
                📅 {now.strftime('%Y-%m-%d %H:%M')}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_overview_section(situation: Dict[str, Any]):
    """渲染综合态势一览。"""
    st.subheader("📊 综合态势一览")

    module_results = situation.get("module_results", {})

    # 准备模块数据
    modules_data = []
    module_config = {
        "liquidity": {"name": "流动性", "icon": "💧"},
        "structure": {"name": "结构", "icon": "🔧"},
        "breadth": {"name": "广度", "icon": "📈"},
        "canaries": {"name": "金丝雀", "icon": "🦅"},
        "valuation": {"name": "估值", "icon": "⚖️"},
        "asia_flow": {"name": "亚洲", "icon": "🌏"},
        "crypto": {"name": "加密", "icon": "₿"},
    }

    for name, result in module_results.items():
        if result is None:
            continue
        config = module_config.get(name, {"name": name, "icon": "📊"})

        # 获取第一个指标的sparkline（简化）
        sparkline_str = ""
        for ind_name, ind in result.indicators.items():
            if ind.sparkline:
                sparkline_str = ind.sparkline.chars
                break

        modules_data.append({
            "name": config["name"],
            "icon": config["icon"],
            "score": result.score,
            "signal": result.signal,
            "sparkline": sparkline_str,
        })

    render_overview_bar(modules_data)

    # 整体得分仪表盘
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        render_score_gauge(
            situation["overall_score"],
            label="综合市场态势",
        )


def render_alerts_section(alerts: List[Dict[str, Any]]):
    """渲染警报区域。"""
    st.subheader("⚠️ 实时警报")
    render_alert_panel(alerts, title="活跃警报", max_alerts=5)


def render_module_detail(name: str, result: Any, col):
    """渲染模块详情。"""
    if result is None:
        col.warning(f"{name} 数据不可用")
        return

    with col:
        # 获取第一个指标的sparkline
        sparkline_str = ""
        for ind_name, ind in result.indicators.items():
            if ind.sparkline:
                sparkline_str = ind.sparkline.chars
                break

        # 渲染模块卡片
        render_module_card(
            icon=result.icon,
            name=result.module_name_cn,
            score=result.score,
            signal=result.signal,
            sparkline=sparkline_str,
        )

        # 渲染各指标
        for ind_name, ind in result.indicators.items():
            emoji = {"bullish": "🟢", "neutral": "🟡", "bearish": "🔴"}.get(
                ind.signal, "⚪"
            )
            spark = ind.sparkline_str if ind.sparkline_str else ""

            st.markdown(
                f"""
                <div style="
                    display: flex;
                    justify-content: space-between;
                    padding: 6px 0;
                    border-bottom: 1px solid #333;
                    font-size: 0.9em;
                ">
                    <span style="color: #888;">{ind.name_cn}</span>
                    <span>
                        <code>{ind.format_value()}</code>
                        <span style="margin-left: 8px;">{emoji}</span>
                        <code style="color: #666; margin-left: 8px;">{spark}</code>
                    </span>
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_detail_panels(module_results: Dict[str, Any]):
    """渲染详细面板。"""
    st.subheader("📋 详细指标")

    # 第一行：流动性 + 结构
    col1, col2 = st.columns(2)
    render_module_detail("liquidity", module_results.get("liquidity"), col1)
    render_module_detail("structure", module_results.get("structure"), col2)

    # 第二行：广度 + 金丝雀
    col3, col4 = st.columns(2)
    render_module_detail("breadth", module_results.get("breadth"), col3)
    render_module_detail("canaries", module_results.get("canaries"), col4)

    # 第三行：估值 + 亚洲/加密
    col5, col6 = st.columns(2)
    render_module_detail("valuation", module_results.get("valuation"), col5)

    # 亚洲和加密合并显示
    with col6:
        st.markdown("### 🌏 亚洲 + ₿ 加密")

        asia = module_results.get("asia_flow")
        crypto = module_results.get("crypto")

        if asia:
            for ind_name, ind in list(asia.indicators.items())[:3]:
                emoji = {"bullish": "🟢", "neutral": "🟡", "bearish": "🔴"}.get(
                    ind.signal, "⚪"
                )
                st.markdown(f"{emoji} **{ind.name_cn}**: {ind.format_value()}")

        if crypto:
            for ind_name, ind in list(crypto.indicators.items())[:3]:
                emoji = {"bullish": "🟢", "neutral": "🟡", "bearish": "🔴"}.get(
                    ind.signal, "⚪"
                )
                st.markdown(f"{emoji} **{ind.name_cn}**: {ind.format_value()}")


def render_summary_section(situation: Dict[str, Any], alerts: List[Dict[str, Any]]):
    """渲染总结区域。"""
    st.subheader("📝 一句话总结")

    generator = SummaryGenerator()

    # 生成总结
    overall_score = situation["overall_score"]

    # 简单的模板总结
    if overall_score > 0.5:
        sentiment = "整体市场环境健康"
    elif overall_score > 0:
        sentiment = "市场环境偏向积极"
    elif overall_score > -0.5:
        sentiment = "市场环境趋于谨慎"
    else:
        sentiment = "市场环境偏向消极"

    # 各模块亮点
    module_results = situation.get("module_results", {})
    bullish_modules = []
    bearish_modules = []

    module_names = {
        "liquidity": "流动性",
        "structure": "市场结构",
        "breadth": "市场广度",
        "canaries": "跨资产",
        "valuation": "估值",
        "asia_flow": "亚洲资金",
        "crypto": "加密市场",
    }

    for name, result in module_results.items():
        if result is None:
            continue
        if result.signal == "bullish":
            bullish_modules.append(module_names.get(name, name))
        elif result.signal == "bearish":
            bearish_modules.append(module_names.get(name, name))

    summary_parts = [sentiment]

    if bullish_modules:
        summary_parts.append(f"{'、'.join(bullish_modules)}表现积极")
    if bearish_modules:
        summary_parts.append(f"{'、'.join(bearish_modules)}需要关注")

    # 警报摘要
    critical_alerts = [a for a in alerts if a.get("level") in ("critical", "high")]
    if critical_alerts:
        summary_parts.append(f"注意{len(critical_alerts)}个高风险警报")

    summary = "。".join(summary_parts) + "。"

    st.markdown(
        f"""
        <div style="
            background: #1E1E1E;
            border-radius: 8px;
            padding: 16px;
            border-left: 4px solid #4A90D9;
        ">
            <p style="font-size: 1.05em; line-height: 1.6; margin: 0;">
                "{summary}"
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_footer():
    """渲染页面底部。"""
    st.markdown("---")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        if st.button("📊 详细指标"):
            st.session_state["view"] = "detail"

    with col2:
        if st.button("📈 30日趋势"):
            st.session_state["view"] = "trend"

    with col3:
        if st.button("📋 晨报导出"):
            st.session_state["view"] = "export"

    with col4:
        if st.button("⚙️ 设置"):
            st.session_state["view"] = "settings"


def main():
    """主函数。"""
    # 自定义CSS
    st.markdown(
        """
        <style>
        .stApp {
            background-color: #121212;
        }
        .stMarkdown {
            color: #E0E0E0;
        }
        code {
            background-color: #2D2D2D;
            padding: 2px 6px;
            border-radius: 4px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    # 渲染头部
    render_header()

    # 加载数据（带缓存）
    with st.spinner("加载市场数据..."):
        module_results = fetch_all_data()

    # 计算整体态势
    situation = calculate_overall_situation(module_results)

    # 检测警报
    alerts = detect_alerts(module_results)

    # 渲染各区域
    render_overview_section(situation)

    st.markdown("---")

    render_alerts_section(alerts)

    st.markdown("---")

    render_detail_panels(situation.get("module_results", {}))

    st.markdown("---")

    render_summary_section(situation, alerts)

    render_footer()

    # 自动刷新
    st.markdown(
        """
        <script>
        setTimeout(function() {
            window.location.reload();
        }, 300000);  // 5分钟刷新
        </script>
        """,
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
