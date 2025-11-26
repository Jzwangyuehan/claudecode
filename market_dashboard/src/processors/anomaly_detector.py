"""
Anomaly Detector Module

负责检测市场异常和触发警报。
基于预定义的规则检测危险信号和机会信号。
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Tuple, Union

import numpy as np
import pandas as pd

from ..utils.logger import get_logger
from .normalizer import NormalizedValue

logger = get_logger(__name__)


class AlertLevel(Enum):
    """警报级别枚举。"""

    CRITICAL = "critical"     # 极高风险
    HIGH = "high"             # 高风险
    MEDIUM = "medium"         # 中等风险
    OPPORTUNITY = "opportunity"  # 机会信号


@dataclass
class Alert:
    """
    警报数据类。

    Attributes:
        id: 警报唯一标识
        name: 警报名称
        name_cn: 警报中文名称
        level: 警报级别
        message: 警报消息
        indicator: 触发指标
        value: 触发值
        threshold: 阈值
        timestamp: 触发时间
        metadata: 额外元数据
    """

    id: str
    name: str
    name_cn: str
    level: AlertLevel
    message: str
    indicator: str
    value: float
    threshold: float
    timestamp: datetime
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def icon(self) -> str:
        """获取警报图标。"""
        icons = {
            AlertLevel.CRITICAL: "🔴🔴",
            AlertLevel.HIGH: "🔴",
            AlertLevel.MEDIUM: "🟡",
            AlertLevel.OPPORTUNITY: "🟢",
        }
        return icons.get(self.level, "⚪")

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典。"""
        return {
            "id": self.id,
            "name": self.name,
            "name_cn": self.name_cn,
            "level": self.level.value,
            "icon": self.icon,
            "message": self.message,
            "indicator": self.indicator,
            "value": self.value,
            "threshold": self.threshold,
            "timestamp": self.timestamp.isoformat(),
            "metadata": self.metadata,
        }


@dataclass
class AlertRule:
    """
    警报规则。

    Attributes:
        id: 规则ID
        name: 规则名称
        name_cn: 规则中文名称
        level: 警报级别
        indicator: 监控指标
        condition: 条件类型 (>, <, >=, <=, ==, change_>等)
        threshold: 阈值
        message_template: 消息模板
        enabled: 是否启用
    """

    id: str
    name: str
    name_cn: str
    level: AlertLevel
    indicator: str
    condition: str
    threshold: float
    message_template: str
    enabled: bool = True


class AnomalyDetector:
    """
    异常检测器。

    检测市场异常并生成警报。
    """

    def __init__(self):
        """初始化异常检测器。"""
        self._logger = get_logger(__name__)
        self._rules: List[AlertRule] = []
        self._active_alerts: Dict[str, Alert] = {}
        self._alert_history: List[Alert] = []
        self._cooldown: Dict[str, datetime] = {}
        self._cooldown_minutes = 30

        # 加载默认规则
        self._load_default_rules()

    def _load_default_rules(self) -> None:
        """加载默认警报规则。"""
        default_rules = [
            # 极高风险 (Critical)
            AlertRule(
                id="vix_term_inversion",
                name="VIX Term Structure Inversion",
                name_cn="VIX期限结构倒挂",
                level=AlertLevel.CRITICAL,
                indicator="vix_term_structure",
                condition="<",
                threshold=0.95,
                message_template="VIX3M/VIX = {value:.2f}，期限结构严重倒挂！",
            ),
            AlertRule(
                id="credit_spread_spike",
                name="Credit Spread Spike",
                name_cn="信用利差飙升",
                level=AlertLevel.CRITICAL,
                indicator="credit_spread",
                condition="daily_change_>",
                threshold=20,  # bps
                message_template="信用利差日增{change:.0f}bp，债市出现恐慌！",
            ),
            AlertRule(
                id="net_liquidity_crash",
                name="Net Liquidity Crash",
                name_cn="净流动性骤降",
                level=AlertLevel.CRITICAL,
                indicator="fed_net_liquidity",
                condition="weekly_pct_change_<",
                threshold=-5,
                message_template="Fed净流动性周降{change:.1f}%，流动性危机！",
            ),

            # 高风险 (High)
            AlertRule(
                id="vix_spike",
                name="VIX Spike",
                name_cn="VIX飙升",
                level=AlertLevel.HIGH,
                indicator="vix_level",
                condition=">",
                threshold=30,
                message_template="VIX={value:.1f}，市场进入恐慌模式",
            ),
            AlertRule(
                id="northbound_retreat",
                name="Northbound Retreat",
                name_cn="北向大撤退",
                level=AlertLevel.HIGH,
                indicator="northbound_daily",
                condition="<",
                threshold=-100,
                message_template="北向净流出{value:.0f}亿元，外资加速撤离！",
            ),
            AlertRule(
                id="audjpy_crash",
                name="AUD/JPY Crash",
                name_cn="AUD/JPY暴跌",
                level=AlertLevel.HIGH,
                indicator="audjpy",
                condition="daily_pct_change_<",
                threshold=-1.5,
                message_template="AUD/JPY日跌{change:.2f}%，全球风险情绪恶化！",
            ),
            AlertRule(
                id="btc_crash",
                name="BTC Crash",
                name_cn="BTC崩盘",
                level=AlertLevel.HIGH,
                indicator="btc_24h_change",
                condition="<",
                threshold=-10,
                message_template="BTC 24h跌{value:.1f}%，风险资产遭抛售！",
            ),

            # 中等风险 (Medium)
            AlertRule(
                id="vix_term_warning",
                name="VIX Term Warning",
                name_cn="VIX期限结构预警",
                level=AlertLevel.MEDIUM,
                indicator="vix_term_structure",
                condition="<",
                threshold=1.02,
                message_template="VIX3M/VIX={value:.2f}，接近倒挂临界点",
            ),
            AlertRule(
                id="erp_low",
                name="Low ERP",
                name_cn="ERP过低",
                level=AlertLevel.MEDIUM,
                indicator="equity_risk_premium",
                condition="<",
                threshold=1.0,
                message_template="ERP={value:.2f}%，股票相对债券吸引力极低",
            ),
            AlertRule(
                id="dxy_spike",
                name="DXY Spike",
                name_cn="美元急升",
                level=AlertLevel.MEDIUM,
                indicator="dxy",
                condition="daily_pct_change_>",
                threshold=1.0,
                message_template="美元指数日涨{change:.2f}%，全球流动性收紧",
            ),
            AlertRule(
                id="cape_elevated",
                name="CAPE Elevated",
                name_cn="CAPE过高",
                level=AlertLevel.MEDIUM,
                indicator="cape",
                condition=">",
                threshold=32,
                message_template="Shiller CAPE={value:.1f}，历史高位区间",
            ),

            # 机会信号 (Opportunity)
            AlertRule(
                id="extreme_fear",
                name="Extreme Fear",
                name_cn="极度恐慌",
                level=AlertLevel.OPPORTUNITY,
                indicator="vix_level",
                condition=">",
                threshold=35,
                message_template="VIX={value:.1f}，极度恐慌往往是底部",
            ),
            AlertRule(
                id="southbound_surge",
                name="Southbound Surge",
                name_cn="南向大买入",
                level=AlertLevel.OPPORTUNITY,
                indicator="southbound_daily",
                condition=">",
                threshold=150,
                message_template="南向净买入{value:.0f}亿元，内资大举南下",
            ),
            AlertRule(
                id="northbound_surge",
                name="Northbound Surge",
                name_cn="北向大买入",
                level=AlertLevel.OPPORTUNITY,
                indicator="northbound_daily",
                condition=">",
                threshold=100,
                message_template="北向净买入{value:.0f}亿元，外资积极做多",
            ),
            AlertRule(
                id="mcclellan_oversold",
                name="McClellan Oversold",
                name_cn="McClellan超卖",
                level=AlertLevel.OPPORTUNITY,
                indicator="mcclellan",
                condition="<",
                threshold=-100,
                message_template="McClellan={value:.0f}，严重超卖，反弹概率上升",
            ),
            AlertRule(
                id="crypto_fear_extreme",
                name="Crypto Extreme Fear",
                name_cn="加密极度恐慌",
                level=AlertLevel.OPPORTUNITY,
                indicator="fear_greed_index",
                condition="<",
                threshold=20,
                message_template="Fear & Greed={value:.0f}，极度恐慌",
            ),
        ]

        self._rules.extend(default_rules)

    def add_rule(self, rule: AlertRule) -> None:
        """
        添加警报规则。

        Args:
            rule: 警报规则
        """
        self._rules.append(rule)

    def remove_rule(self, rule_id: str) -> bool:
        """
        移除警报规则。

        Args:
            rule_id: 规则ID

        Returns:
            是否成功移除
        """
        for i, rule in enumerate(self._rules):
            if rule.id == rule_id:
                self._rules.pop(i)
                return True
        return False

    def check_condition(
        self,
        rule: AlertRule,
        current_value: float,
        previous_value: Optional[float] = None,
        weekly_values: Optional[List[float]] = None,
    ) -> Tuple[bool, Dict[str, float]]:
        """
        检查规则条件是否满足。

        Args:
            rule: 警报规则
            current_value: 当前值
            previous_value: 前一个值（用于变化率计算）
            weekly_values: 过去一周的值（用于周变化率计算）

        Returns:
            (是否触发, 变量字典) 元组
        """
        condition = rule.condition
        threshold = rule.threshold
        variables = {"value": current_value}

        # 简单比较
        if condition == ">":
            return current_value > threshold, variables
        elif condition == "<":
            return current_value < threshold, variables
        elif condition == ">=":
            return current_value >= threshold, variables
        elif condition == "<=":
            return current_value <= threshold, variables
        elif condition == "==":
            return current_value == threshold, variables

        # 日变化
        elif condition.startswith("daily_change_"):
            if previous_value is None:
                return False, variables
            change = current_value - previous_value
            variables["change"] = change
            op = condition.replace("daily_change_", "")
            if op == ">":
                return change > threshold, variables
            elif op == "<":
                return change < threshold, variables

        # 日变化百分比
        elif condition.startswith("daily_pct_change_"):
            if previous_value is None or previous_value == 0:
                return False, variables
            change = (current_value - previous_value) / abs(previous_value) * 100
            variables["change"] = change
            op = condition.replace("daily_pct_change_", "")
            if op == ">":
                return change > threshold, variables
            elif op == "<":
                return change < threshold, variables

        # 周变化百分比
        elif condition.startswith("weekly_pct_change_"):
            if weekly_values is None or len(weekly_values) < 5:
                return False, variables
            week_ago = weekly_values[0]
            if week_ago == 0:
                return False, variables
            change = (current_value - week_ago) / abs(week_ago) * 100
            variables["change"] = change
            op = condition.replace("weekly_pct_change_", "")
            if op == ">":
                return change > threshold, variables
            elif op == "<":
                return change < threshold, variables

        return False, variables

    def detect(
        self,
        indicator_values: Dict[str, Dict[str, Any]],
    ) -> List[Alert]:
        """
        检测异常并生成警报。

        Args:
            indicator_values: 指标值字典
                格式: {
                    "indicator_name": {
                        "value": float,
                        "previous": float (optional),
                        "weekly": List[float] (optional),
                    }
                }

        Returns:
            触发的警报列表
        """
        triggered_alerts = []
        current_time = datetime.now()

        for rule in self._rules:
            if not rule.enabled:
                continue

            # 检查冷却时间
            if rule.id in self._cooldown:
                cooldown_end = self._cooldown[rule.id]
                if current_time < cooldown_end:
                    continue

            # 获取指标值
            indicator_data = indicator_values.get(rule.indicator)
            if indicator_data is None:
                continue

            current_value = indicator_data.get("value")
            if current_value is None:
                continue

            previous_value = indicator_data.get("previous")
            weekly_values = indicator_data.get("weekly")

            # 检查条件
            triggered, variables = self.check_condition(
                rule,
                current_value,
                previous_value,
                weekly_values,
            )

            if triggered:
                # 生成警报消息
                try:
                    message = rule.message_template.format(**variables)
                except KeyError:
                    message = f"{rule.name_cn}: {current_value}"

                alert = Alert(
                    id=f"{rule.id}_{current_time.timestamp()}",
                    name=rule.name,
                    name_cn=rule.name_cn,
                    level=rule.level,
                    message=message,
                    indicator=rule.indicator,
                    value=current_value,
                    threshold=rule.threshold,
                    timestamp=current_time,
                    metadata={"rule_id": rule.id, "variables": variables},
                )

                triggered_alerts.append(alert)
                self._active_alerts[rule.id] = alert
                self._alert_history.append(alert)

                # 设置冷却时间
                self._cooldown[rule.id] = current_time + timedelta(
                    minutes=self._cooldown_minutes
                )

                self._logger.info(f"Alert triggered: {rule.name_cn}")

        return triggered_alerts

    def detect_compound_alerts(
        self,
        indicator_values: Dict[str, Dict[str, Any]],
    ) -> List[Alert]:
        """
        检测复合警报（多条件联动）。

        Args:
            indicator_values: 指标值字典

        Returns:
            复合警报列表
        """
        compound_alerts = []
        current_time = datetime.now()

        # 负Gamma + 高VIX
        gex = indicator_values.get("gex", {}).get("value")
        vix = indicator_values.get("vix_level", {}).get("value")

        if gex is not None and vix is not None:
            if gex < 0 and vix > 25:
                alert = Alert(
                    id=f"negative_gamma_high_vix_{current_time.timestamp()}",
                    name="Negative Gamma + High VIX",
                    name_cn="负Gamma + 高VIX",
                    level=AlertLevel.CRITICAL,
                    message=f"GEX={gex:.1f}B + VIX={vix:.1f}，市场极度脆弱！",
                    indicator="compound",
                    value=gex,
                    threshold=0,
                    timestamp=current_time,
                    metadata={"gex": gex, "vix": vix},
                )
                compound_alerts.append(alert)

        # DIX背离（市场下跌但DIX上升）
        dix = indicator_values.get("dix", {}).get("value")
        spy_change = indicator_values.get("spy", {}).get("daily_pct_change")

        if dix is not None and spy_change is not None:
            if spy_change < -0.5 and dix > 45:
                alert = Alert(
                    id=f"dix_divergence_{current_time.timestamp()}",
                    name="DIX Divergence",
                    name_cn="DIX背离",
                    level=AlertLevel.OPPORTUNITY,
                    message=f"市场下跌{spy_change:.2f}%但DIX={dix:.1f}%上升，机构可能在吸筹",
                    indicator="compound",
                    value=dix,
                    threshold=45,
                    timestamp=current_time,
                    metadata={"dix": dix, "spy_change": spy_change},
                )
                compound_alerts.append(alert)

        return compound_alerts

    def get_active_alerts(
        self,
        level: Optional[AlertLevel] = None,
    ) -> List[Alert]:
        """
        获取活跃警报。

        Args:
            level: 筛选指定级别

        Returns:
            活跃警报列表
        """
        alerts = list(self._active_alerts.values())
        if level:
            alerts = [a for a in alerts if a.level == level]
        return sorted(alerts, key=lambda a: a.timestamp, reverse=True)

    def get_alert_history(
        self,
        days: int = 7,
        level: Optional[AlertLevel] = None,
    ) -> List[Alert]:
        """
        获取历史警报。

        Args:
            days: 回溯天数
            level: 筛选指定级别

        Returns:
            历史警报列表
        """
        cutoff = datetime.now() - timedelta(days=days)
        alerts = [a for a in self._alert_history if a.timestamp >= cutoff]
        if level:
            alerts = [a for a in alerts if a.level == level]
        return sorted(alerts, key=lambda a: a.timestamp, reverse=True)

    def clear_active_alerts(self) -> None:
        """清除所有活跃警报。"""
        self._active_alerts.clear()

    def set_cooldown(self, minutes: int) -> None:
        """
        设置警报冷却时间。

        Args:
            minutes: 冷却时间（分钟）
        """
        self._cooldown_minutes = minutes


__all__ = [
    "AlertLevel",
    "Alert",
    "AlertRule",
    "AnomalyDetector",
]
