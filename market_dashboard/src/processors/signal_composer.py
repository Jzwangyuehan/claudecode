"""
Signal Composer Module

负责将多个指标的信号合成为模块级别的综合信号，
并最终生成整体市场态势评分。
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from ..utils.logger import get_logger
from .normalizer import NormalizedValue

logger = get_logger(__name__)


@dataclass
class ModuleSignal:
    """
    模块级别信号。

    Attributes:
        module_name: 模块名称
        module_name_cn: 模块中文名称
        icon: 模块图标
        score: 综合得分 (-1 to 1)
        signal: 信号类型 (bullish, neutral, bearish)
        indicators: 各指标的标准化值
        weights: 各指标权重
        timestamp: 时间戳
        metadata: 额外元数据
    """

    module_name: str
    module_name_cn: str
    icon: str
    score: float
    signal: str
    indicators: Dict[str, NormalizedValue]
    weights: Dict[str, float]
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

    @property
    def score_display(self) -> str:
        """获取显示用的分数字符串。"""
        sign = "+" if self.score >= 0 else ""
        return f"{sign}{self.score:.1f}"

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典。"""
        return {
            "module_name": self.module_name,
            "module_name_cn": self.module_name_cn,
            "icon": self.icon,
            "score": self.score,
            "signal": self.signal,
            "traffic_light": self.traffic_light,
            "indicators": {k: v.to_dict() for k, v in self.indicators.items()},
            "weights": self.weights,
            "timestamp": self.timestamp.isoformat(),
            "metadata": self.metadata,
        }


@dataclass
class MarketSituation:
    """
    整体市场态势。

    Attributes:
        overall_score: 总体得分 (-1 to 1)
        overall_signal: 总体信号
        module_signals: 各模块信号
        alerts: 触发的警报列表
        summary: AI生成的摘要
        timestamp: 时间戳
    """

    overall_score: float
    overall_signal: str
    module_signals: Dict[str, ModuleSignal]
    alerts: List[Dict[str, Any]]
    summary: str
    timestamp: datetime

    @property
    def traffic_light(self) -> str:
        """获取交通灯emoji。"""
        lights = {
            "bullish": "🟢",
            "neutral": "🟡",
            "bearish": "🔴",
        }
        return lights.get(self.overall_signal, "⚪")

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典。"""
        return {
            "overall_score": self.overall_score,
            "overall_signal": self.overall_signal,
            "traffic_light": self.traffic_light,
            "module_signals": {k: v.to_dict() for k, v in self.module_signals.items()},
            "alerts": self.alerts,
            "summary": self.summary,
            "timestamp": self.timestamp.isoformat(),
        }


class SignalComposer:
    """
    信号合成器。

    负责：
    1. 将指标级别的信号合成为模块级别的信号
    2. 将模块级别的信号合成为整体市场态势
    3. 生成文字摘要
    """

    # 模块权重配置
    DEFAULT_MODULE_WEIGHTS = {
        "liquidity": 0.20,      # 流动性最重要
        "structure": 0.15,      # 市场结构
        "breadth": 0.15,        # 市场广度
        "canaries": 0.15,       # 领先指标
        "valuation": 0.15,      # 估值
        "asia_flow": 0.10,      # 亚洲资金
        "crypto": 0.10,         # 加密情绪
    }

    # 模块配置
    MODULE_CONFIG = {
        "liquidity": {
            "name_cn": "流动性与信用",
            "icon": "💧",
        },
        "structure": {
            "name_cn": "市场结构",
            "icon": "🔧",
        },
        "breadth": {
            "name_cn": "市场广度",
            "icon": "📈",
        },
        "canaries": {
            "name_cn": "跨资产金丝雀",
            "icon": "🦅",
        },
        "valuation": {
            "name_cn": "估值锚点",
            "icon": "⚖️",
        },
        "asia_flow": {
            "name_cn": "亚洲资金",
            "icon": "🌏",
        },
        "crypto": {
            "name_cn": "加密情绪",
            "icon": "₿",
        },
    }

    def __init__(
        self,
        module_weights: Optional[Dict[str, float]] = None,
    ):
        """
        初始化信号合成器。

        Args:
            module_weights: 模块权重字典
        """
        self.module_weights = module_weights or self.DEFAULT_MODULE_WEIGHTS
        self._logger = get_logger(__name__)

    def compose_module_signal(
        self,
        module_name: str,
        indicators: Dict[str, NormalizedValue],
        weights: Dict[str, float],
        timestamp: Optional[datetime] = None,
    ) -> ModuleSignal:
        """
        合成模块级别信号。

        Args:
            module_name: 模块名称
            indicators: 各指标的标准化值
            weights: 各指标权重
            timestamp: 时间戳

        Returns:
            ModuleSignal对象
        """
        if timestamp is None:
            timestamp = datetime.now()

        # 计算加权得分
        total_weight = 0
        weighted_sum = 0

        for name, nv in indicators.items():
            weight = weights.get(name, 1.0)
            weighted_sum += nv.signal_strength * weight
            total_weight += weight

        score = weighted_sum / total_weight if total_weight > 0 else 0

        # 判断信号
        if score > 0.3:
            signal = "bullish"
        elif score < -0.3:
            signal = "bearish"
        else:
            signal = "neutral"

        # 获取模块配置
        config = self.MODULE_CONFIG.get(module_name, {})

        return ModuleSignal(
            module_name=module_name,
            module_name_cn=config.get("name_cn", module_name),
            icon=config.get("icon", "📊"),
            score=score,
            signal=signal,
            indicators=indicators,
            weights=weights,
            timestamp=timestamp,
        )

    def compose_market_situation(
        self,
        module_signals: Dict[str, ModuleSignal],
        alerts: Optional[List[Dict[str, Any]]] = None,
        timestamp: Optional[datetime] = None,
    ) -> MarketSituation:
        """
        合成整体市场态势。

        Args:
            module_signals: 各模块信号
            alerts: 触发的警报列表
            timestamp: 时间戳

        Returns:
            MarketSituation对象
        """
        if timestamp is None:
            timestamp = datetime.now()

        if alerts is None:
            alerts = []

        # 计算整体得分
        total_weight = 0
        weighted_sum = 0

        for module_name, signal in module_signals.items():
            weight = self.module_weights.get(module_name, 1.0)
            weighted_sum += signal.score * weight
            total_weight += weight

        overall_score = weighted_sum / total_weight if total_weight > 0 else 0

        # 判断整体信号
        if overall_score > 0.3:
            overall_signal = "bullish"
        elif overall_score < -0.3:
            overall_signal = "bearish"
        else:
            overall_signal = "neutral"

        # 生成摘要
        summary = self._generate_summary(module_signals, alerts, overall_score)

        return MarketSituation(
            overall_score=overall_score,
            overall_signal=overall_signal,
            module_signals=module_signals,
            alerts=alerts,
            summary=summary,
            timestamp=timestamp,
        )

    def _generate_summary(
        self,
        module_signals: Dict[str, ModuleSignal],
        alerts: List[Dict[str, Any]],
        overall_score: float,
    ) -> str:
        """
        生成市场态势摘要。

        Args:
            module_signals: 各模块信号
            alerts: 警报列表
            overall_score: 整体得分

        Returns:
            摘要文本
        """
        parts = []

        # 整体态势
        if overall_score > 0.5:
            parts.append("整体市场环境较为健康")
        elif overall_score > 0:
            parts.append("市场环境偏向积极")
        elif overall_score > -0.5:
            parts.append("市场环境趋于谨慎")
        else:
            parts.append("市场环境偏向消极")

        # 各模块亮点
        bullish_modules = []
        bearish_modules = []

        for name, signal in module_signals.items():
            config = self.MODULE_CONFIG.get(name, {})
            module_cn = config.get("name_cn", name)
            if signal.signal == "bullish":
                bullish_modules.append(module_cn)
            elif signal.signal == "bearish":
                bearish_modules.append(module_cn)

        if bullish_modules:
            parts.append(f"{'、'.join(bullish_modules)}表现积极")

        if bearish_modules:
            parts.append(f"{'、'.join(bearish_modules)}需要关注")

        # 关键警报
        critical_alerts = [a for a in alerts if a.get("level") in ("critical", "high")]
        if critical_alerts:
            alert_names = [a.get("name", "未知") for a in critical_alerts[:3]]
            parts.append(f"注意：{', '.join(alert_names)}")

        return "。".join(parts) + "。"

    def get_key_divergences(
        self,
        module_signals: Dict[str, ModuleSignal],
    ) -> List[Dict[str, Any]]:
        """
        检测关键背离。

        Args:
            module_signals: 各模块信号

        Returns:
            背离列表
        """
        divergences = []

        # 检测流动性与市场表现背离
        liquidity = module_signals.get("liquidity")
        canaries = module_signals.get("canaries")

        if liquidity and canaries:
            if liquidity.signal == "bearish" and canaries.signal == "bullish":
                divergences.append({
                    "type": "liquidity_divergence",
                    "description": "流动性收紧但风险资产表现良好，可能是'无油之车'",
                    "severity": "warning",
                })
            elif liquidity.signal == "bullish" and canaries.signal == "bearish":
                divergences.append({
                    "type": "liquidity_support",
                    "description": "流动性充裕但风险资产表现疲弱，可能有买入机会",
                    "severity": "opportunity",
                })

        # 检测广度与指数背离
        breadth = module_signals.get("breadth")
        if breadth:
            # 如果广度信号看跌但其他模块看涨
            bullish_count = sum(
                1 for s in module_signals.values() if s.signal == "bullish"
            )
            if breadth.signal == "bearish" and bullish_count >= 4:
                divergences.append({
                    "type": "breadth_divergence",
                    "description": "市场广度恶化但其他指标看涨，可能是顶部背离",
                    "severity": "warning",
                })

        return divergences


class SummaryGenerator:
    """
    摘要生成器。

    生成更详细的市场分析摘要。
    """

    def __init__(self):
        """初始化摘要生成器。"""
        self._logger = get_logger(__name__)

    def generate_morning_brief(
        self,
        situation: MarketSituation,
    ) -> str:
        """
        生成晨会简报。

        Args:
            situation: 市场态势

        Returns:
            晨会简报文本
        """
        lines = []

        # 标题
        lines.append(f"# 市场态势简报 {situation.timestamp.strftime('%Y-%m-%d %H:%M')}")
        lines.append("")

        # 整体评估
        score_sign = "+" if situation.overall_score >= 0 else ""
        lines.append(f"## 整体评估: {situation.traffic_light} {score_sign}{situation.overall_score:.2f}")
        lines.append("")
        lines.append(situation.summary)
        lines.append("")

        # 各模块评分
        lines.append("## 模块评分")
        lines.append("")
        lines.append("| 模块 | 信号 | 得分 |")
        lines.append("|------|------|------|")

        for name, signal in situation.module_signals.items():
            score_sign = "+" if signal.score >= 0 else ""
            lines.append(
                f"| {signal.icon} {signal.module_name_cn} | "
                f"{signal.traffic_light} | {score_sign}{signal.score:.2f} |"
            )

        lines.append("")

        # 警报
        if situation.alerts:
            lines.append("## 活跃警报")
            lines.append("")
            for alert in situation.alerts:
                icon = {"critical": "🔴🔴", "high": "🔴", "medium": "🟡", "opportunity": "🟢"}.get(
                    alert.get("level", "medium"), "⚪"
                )
                lines.append(f"- {icon} {alert.get('message', '未知警报')}")
            lines.append("")

        return "\n".join(lines)

    def generate_key_points(
        self,
        situation: MarketSituation,
        max_points: int = 5,
    ) -> List[str]:
        """
        生成关键要点。

        Args:
            situation: 市场态势
            max_points: 最大要点数

        Returns:
            关键要点列表
        """
        points = []

        # 按得分排序模块
        sorted_modules = sorted(
            situation.module_signals.items(),
            key=lambda x: abs(x[1].score),
            reverse=True,
        )

        # 添加最显著的模块
        for name, signal in sorted_modules[:3]:
            if abs(signal.score) > 0.3:
                direction = "看涨" if signal.score > 0 else "看跌"
                points.append(f"{signal.icon} {signal.module_name_cn}: {direction}")

        # 添加关键警报
        for alert in situation.alerts[:max_points - len(points)]:
            if alert.get("level") in ("critical", "high"):
                points.append(f"⚠️ {alert.get('name', '警报')}: {alert.get('message', '')}")

        return points[:max_points]


__all__ = [
    "ModuleSignal",
    "MarketSituation",
    "SignalComposer",
    "SummaryGenerator",
]
