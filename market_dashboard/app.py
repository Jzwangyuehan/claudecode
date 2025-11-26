#!/usr/bin/env python3
"""
Market Situation Awareness Dashboard
市场态势感知系统 - Streamlit入口

在晨会前5分钟，瞬间看清全球市场全貌。
按照"资金—情绪—结构—估值"的逻辑传导链条设计。
"""

import streamlit as st

# 必须在最开始设置页面配置
st.set_page_config(
    page_title="Market Situation Awareness Dashboard",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="collapsed",
)

import sys
from pathlib import Path

# 添加src到路径
sys.path.insert(0, str(Path(__file__).parent / "src"))

from outputs.streamlit_app import main

if __name__ == "__main__":
    main()
