#!/usr/bin/env python3
"""
Market Dashboard - Mobile Access Startup Script
市场仪表盘 - 手机访问启动脚本 (跨平台版本)
"""

import socket
import subprocess
import sys
from pathlib import Path


def get_local_ip():
    """获取本机局域网IP地址"""
    try:
        # 创建一个UDP socket
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "your-computer-ip"


def main():
    local_ip = get_local_ip()

    print("=" * 50)
    print("  Market Situation Awareness Dashboard")
    print("  市场态势感知系统")
    print("=" * 50)
    print()
    print("Starting server with LAN access enabled...")
    print()
    print("📱 Access from your phone (手机访问):")
    print(f"   http://{local_ip}:8501")
    print()
    print("💻 Access from this computer (本机访问):")
    print("   http://localhost:8501")
    print()
    print("=" * 50)
    print()

    # 切换到脚本所在目录
    script_dir = Path(__file__).parent

    # 启动Streamlit
    subprocess.run([
        sys.executable, "-m", "streamlit", "run",
        str(script_dir / "app.py"),
        "--server.address", "0.0.0.0",
        "--server.port", "8501",
    ])


if __name__ == "__main__":
    main()
