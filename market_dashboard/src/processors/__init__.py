"""
Data Processors Module

Handles data transformation and signal generation:
- Z-Score normalization
- Signal composition
- Anomaly detection
- Sparkline generation
"""

from .normalizer import (
    Normalizer,
    NormalizedValue,
    MultiIndicatorNormalizer,
)
from .signal_composer import (
    ModuleSignal,
    MarketSituation,
    SignalComposer,
    SummaryGenerator,
)
from .anomaly_detector import (
    AlertLevel,
    Alert,
    AlertRule,
    AnomalyDetector,
)
from .sparkline_gen import (
    SPARKLINE_CHARS,
    Sparkline,
    SparklineGenerator,
    sparkline,
    sparkline_with_trend,
)

__all__ = [
    # Normalizer
    "Normalizer",
    "NormalizedValue",
    "MultiIndicatorNormalizer",
    # Signal Composer
    "ModuleSignal",
    "MarketSituation",
    "SignalComposer",
    "SummaryGenerator",
    # Anomaly Detector
    "AlertLevel",
    "Alert",
    "AlertRule",
    "AnomalyDetector",
    # Sparkline
    "SPARKLINE_CHARS",
    "Sparkline",
    "SparklineGenerator",
    "sparkline",
    "sparkline_with_trend",
]
