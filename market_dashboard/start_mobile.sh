#!/bin/bash
# Market Dashboard - Mobile Access Startup Script
# 市场仪表盘 - 手机访问启动脚本

# Get local IP address
if command -v hostname &> /dev/null; then
    LOCAL_IP=$(hostname -I | awk '{print $1}')
elif command -v ip &> /dev/null; then
    LOCAL_IP=$(ip route get 1 | awk '{print $7;exit}')
else
    LOCAL_IP="your-computer-ip"
fi

echo "=============================================="
echo "  Market Situation Awareness Dashboard"
echo "  市场态势感知系统"
echo "=============================================="
echo ""
echo "Starting server with LAN access enabled..."
echo ""
echo "Access from your phone:"
echo "  http://${LOCAL_IP}:8501"
echo ""
echo "Or from this computer:"
echo "  http://localhost:8501"
echo ""
echo "=============================================="
echo ""

cd "$(dirname "$0")"
streamlit run app.py --server.address 0.0.0.0 --server.port 8501
