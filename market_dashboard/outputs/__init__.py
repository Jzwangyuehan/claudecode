"""
Outputs Module

Dashboard and report generation:
- Streamlit application
- Morning report generator
- UI components
"""

from .morning_report import (
    MorningReportGenerator,
    generate_morning_report,
)

__all__ = [
    "MorningReportGenerator",
    "generate_morning_report",
]
