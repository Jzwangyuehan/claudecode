"""
Morning Report Generator

晨报生成模块，生成Markdown格式的市场晨报。
"""

import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

sys.path.insert(0, str(Path(__file__).parent.parent))

from jinja2 import Template

from src.indicators import get_all_modules, ModuleResult
from src.processors import SignalComposer, AnomalyDetector
from src.utils.logger import get_logger

logger = get_logger(__name__)


# 晨报Markdown模板
MORNING_REPORT_TEMPLATE = """# 🎯 市场态势晨报

**日期**: {{ date }}
**生成时间**: {{ time }}

---

## 📊 整体市场态势

| 指标 | 数值 |
|------|------|
| 综合得分 | {{ overall_score }} |
| 综合信号 | {{ overall_signal }} |

---

## 📈 模块评分一览

| 模块 | 图标 | 信号 | 得分 | 趋势 |
|------|------|------|------|------|
{% for m in modules -%}
| {{ m.name }} | {{ m.icon }} | {{ m.traffic_light }} | {{ m.score }} | {{ m.sparkline }} |
{% endfor %}

---

## ⚠️ 活跃警报

{% if alerts %}
{% for alert in alerts -%}
- {{ alert.icon }} **{{ alert.name }}**: {{ alert.message }}
{% endfor %}
{% else %}
暂无活跃警报
{% endif %}

---

## 📋 详细指标

{% for module in module_details %}
### {{ module.icon }} {{ module.name }}

| 指标 | 数值 | 信号 | 趋势 |
|------|------|------|------|
{% for ind in module.indicators -%}
| {{ ind.name }} | {{ ind.value }} | {{ ind.traffic_light }} | {{ ind.sparkline }} |
{% endfor %}

{% endfor %}

---

## 📝 一句话总结

> {{ summary }}

---

## 🔍 关键要点

{% for point in key_points -%}
- {{ point }}
{% endfor %}

---

*本报告由 Market Situation Awareness Dashboard 自动生成*
*数据仅供参考，不构成投资建议*
"""


class MorningReportGenerator:
    """
    晨报生成器。

    生成Markdown格式的市场晨报，可导出为文件或发送通知。
    """

    def __init__(self):
        """初始化晨报生成器。"""
        self._logger = get_logger(__name__)
        self.template = Template(MORNING_REPORT_TEMPLATE)

    def generate(
        self,
        module_results: Optional[Dict[str, ModuleResult]] = None,
        alerts: Optional[List[Dict[str, Any]]] = None,
    ) -> str:
        """
        生成晨报。

        Args:
            module_results: 模块结果字典，如果为None则自动获取
            alerts: 警报列表，如果为None则自动检测

        Returns:
            Markdown格式的晨报文本
        """
        self._logger.info("Generating morning report")

        # 获取模块数据
        if module_results is None:
            module_results = self._fetch_all_data()

        # 检测警报
        if alerts is None:
            alerts = self._detect_alerts(module_results)

        # 计算整体态势
        overall = self._calculate_overall(module_results)

        # 准备模板数据
        template_data = self._prepare_template_data(
            module_results, alerts, overall
        )

        # 渲染模板
        report = self.template.render(**template_data)

        return report

    def _fetch_all_data(self) -> Dict[str, ModuleResult]:
        """获取所有模块数据。"""
        modules = get_all_modules()
        results = {}

        for name, module in modules.items():
            try:
                results[name] = module.calculate()
            except Exception as e:
                self._logger.warning(f"Failed to calculate {name}: {e}")

        return results

    def _detect_alerts(
        self,
        module_results: Dict[str, ModuleResult],
    ) -> List[Dict[str, Any]]:
        """检测警报。"""
        detector = AnomalyDetector()

        indicator_values = {}
        for name, result in module_results.items():
            if result is None:
                continue
            for ind_name, ind_value in result.indicators.items():
                indicator_values[ind_name] = {
                    "value": ind_value.value,
                }

        alerts = detector.detect(indicator_values)
        return [a.to_dict() for a in alerts]

    def _calculate_overall(
        self,
        module_results: Dict[str, ModuleResult],
    ) -> Dict[str, Any]:
        """计算整体态势。"""
        valid_results = {k: v for k, v in module_results.items() if v is not None}

        if not valid_results:
            return {
                "score": 0,
                "signal": "neutral",
                "traffic_light": "🟡",
            }

        weights = SignalComposer.DEFAULT_MODULE_WEIGHTS
        total_weight = 0
        weighted_sum = 0

        for name, result in valid_results.items():
            weight = weights.get(name, 1.0)
            weighted_sum += result.score * weight
            total_weight += weight

        score = weighted_sum / total_weight if total_weight > 0 else 0

        if score > 0.3:
            signal = "bullish"
            traffic_light = "🟢"
        elif score < -0.3:
            signal = "bearish"
            traffic_light = "🔴"
        else:
            signal = "neutral"
            traffic_light = "🟡"

        return {
            "score": score,
            "signal": signal,
            "traffic_light": traffic_light,
        }

    def _prepare_template_data(
        self,
        module_results: Dict[str, ModuleResult],
        alerts: List[Dict[str, Any]],
        overall: Dict[str, Any],
    ) -> Dict[str, Any]:
        """准备模板数据。"""
        now = datetime.now()

        # 模块数据
        modules = []
        module_details = []

        for name, result in module_results.items():
            if result is None:
                continue

            traffic_light = {
                "bullish": "🟢",
                "neutral": "🟡",
                "bearish": "🔴",
            }.get(result.signal, "⚪")

            score_sign = "+" if result.score >= 0 else ""

            # 获取sparkline
            sparkline = ""
            for ind_name, ind in result.indicators.items():
                if ind.sparkline:
                    sparkline = ind.sparkline.chars
                    break

            modules.append({
                "name": result.module_name_cn,
                "icon": result.icon,
                "traffic_light": traffic_light,
                "score": f"{score_sign}{result.score:.2f}",
                "sparkline": sparkline,
            })

            # 详细指标
            indicators = []
            for ind_name, ind in result.indicators.items():
                ind_light = {
                    "bullish": "🟢",
                    "neutral": "🟡",
                    "bearish": "🔴",
                }.get(ind.signal, "⚪")

                indicators.append({
                    "name": ind.name_cn,
                    "value": ind.format_value(),
                    "traffic_light": ind_light,
                    "sparkline": ind.sparkline_str if ind.sparkline_str else "",
                })

            module_details.append({
                "name": result.module_name_cn,
                "icon": result.icon,
                "indicators": indicators,
            })

        # 生成总结
        summary = self._generate_summary(module_results, alerts, overall)

        # 关键要点
        key_points = self._generate_key_points(module_results, alerts)

        # 整体得分显示
        overall_score_sign = "+" if overall["score"] >= 0 else ""

        return {
            "date": now.strftime("%Y-%m-%d"),
            "time": now.strftime("%H:%M:%S"),
            "overall_score": f"{overall['traffic_light']} {overall_score_sign}{overall['score']:.2f}",
            "overall_signal": overall["signal"],
            "modules": modules,
            "alerts": alerts[:5],  # 最多5条
            "module_details": module_details,
            "summary": summary,
            "key_points": key_points,
        }

    def _generate_summary(
        self,
        module_results: Dict[str, ModuleResult],
        alerts: List[Dict[str, Any]],
        overall: Dict[str, Any],
    ) -> str:
        """生成总结。"""
        score = overall["score"]

        if score > 0.5:
            sentiment = "整体市场环境健康"
        elif score > 0:
            sentiment = "市场环境偏向积极"
        elif score > -0.5:
            sentiment = "市场环境趋于谨慎"
        else:
            sentiment = "市场环境偏向消极"

        # 各模块状态
        bullish_modules = []
        bearish_modules = []

        for name, result in module_results.items():
            if result is None:
                continue
            if result.signal == "bullish":
                bullish_modules.append(result.module_name_cn)
            elif result.signal == "bearish":
                bearish_modules.append(result.module_name_cn)

        parts = [sentiment]

        if bullish_modules:
            parts.append(f"{'、'.join(bullish_modules)}表现积极")
        if bearish_modules:
            parts.append(f"{'、'.join(bearish_modules)}需要关注")

        critical_alerts = [a for a in alerts if a.get("level") in ("critical", "high")]
        if critical_alerts:
            parts.append(f"注意{len(critical_alerts)}个高风险警报")

        return "。".join(parts) + "。"

    def _generate_key_points(
        self,
        module_results: Dict[str, ModuleResult],
        alerts: List[Dict[str, Any]],
    ) -> List[str]:
        """生成关键要点。"""
        points = []

        # 按得分排序模块
        sorted_modules = sorted(
            [(n, r) for n, r in module_results.items() if r is not None],
            key=lambda x: abs(x[1].score),
            reverse=True,
        )

        # 添加最显著的模块
        for name, result in sorted_modules[:3]:
            if abs(result.score) > 0.3:
                direction = "看涨" if result.score > 0 else "看跌"
                points.append(f"{result.icon} {result.module_name_cn}: {direction}")

        # 添加关键警报
        for alert in alerts[:3]:
            if alert.get("level") in ("critical", "high"):
                points.append(f"⚠️ {alert.get('name_cn', alert.get('name', '警报'))}")

        return points[:5]

    def save(
        self,
        report: str,
        filepath: Optional[str] = None,
    ) -> str:
        """
        保存晨报到文件。

        Args:
            report: 晨报文本
            filepath: 保存路径，如果为None则使用默认路径

        Returns:
            保存的文件路径
        """
        if filepath is None:
            now = datetime.now()
            filename = f"morning_report_{now.strftime('%Y%m%d_%H%M')}.md"
            filepath = str(Path(__file__).parent.parent / "reports" / filename)

        # 确保目录存在
        Path(filepath).parent.mkdir(parents=True, exist_ok=True)

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(report)

        self._logger.info(f"Report saved to {filepath}")
        return filepath

    def generate_and_save(self) -> str:
        """生成并保存晨报。"""
        report = self.generate()
        return self.save(report)


def generate_morning_report() -> str:
    """
    便捷函数：生成晨报。

    Returns:
        Markdown格式的晨报
    """
    generator = MorningReportGenerator()
    return generator.generate()


def main():
    """命令行入口。"""
    import argparse

    parser = argparse.ArgumentParser(description="Generate morning market report")
    parser.add_argument(
        "-o", "--output",
        help="Output file path",
        default=None,
    )
    parser.add_argument(
        "--print",
        action="store_true",
        help="Print report to stdout",
    )

    args = parser.parse_args()

    generator = MorningReportGenerator()
    report = generator.generate()

    if args.print:
        print(report)

    if args.output:
        generator.save(report, args.output)
    elif not args.print:
        filepath = generator.save(report)
        print(f"Report saved to: {filepath}")


if __name__ == "__main__":
    main()
