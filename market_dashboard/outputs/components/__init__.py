"""
UI Components Module

Reusable Streamlit components:
- Thermometer cards
- Sparkline charts
- Traffic light indicators
- Alert panels
"""

from .traffic_light import (
    render_traffic_light,
    traffic_light_badge,
    render_signal_row,
)
from .sparkline import (
    SPARK_CHARS,
    generate_sparkline,
    render_sparkline,
    sparkline_with_label,
    mini_chart,
)
from .thermometer_card import (
    render_module_card,
    render_overview_bar,
    render_score_gauge,
)
from .alert_panel import (
    render_alert,
    render_alert_panel,
    render_alert_summary,
    create_alert_notification,
)

__all__ = [
    # Traffic Light
    "render_traffic_light",
    "traffic_light_badge",
    "render_signal_row",
    # Sparkline
    "SPARK_CHARS",
    "generate_sparkline",
    "render_sparkline",
    "sparkline_with_label",
    "mini_chart",
    # Thermometer Card
    "render_module_card",
    "render_overview_bar",
    "render_score_gauge",
    # Alert Panel
    "render_alert",
    "render_alert_panel",
    "render_alert_summary",
    "create_alert_notification",
]
