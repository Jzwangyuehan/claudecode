# 🎯 Market Situation Awareness Dashboard
# 市场态势感知系统

> 在晨会前5分钟，瞬间看清全球市场全貌

## 📖 简介

这是一个为量化金融从业者设计的实时市场监控仪表盘，按照**"资金—情绪—结构—估值"**的逻辑传导链条设计。

## 🏗️ 七大核心模块

| 模块 | 图标 | 说明 |
|------|------|------|
| 流动性与信用 | 💧 | The Engine - 市场的燃料 |
| 市场结构 | 🔧 | The Mechanics - 市场的骨架 |
| 市场广度 | 📈 | The Truth - 市场的真实度 |
| 跨资产金丝雀 | 🦅 | Leading Indicators - 领先指标 |
| 估值锚点 | ⚖️ | The Gravity - 价格贵不贵 |
| 亚洲资金 | 🌏 | Regional Pulse - 亚洲市场脉搏 |
| 加密情绪 | ₿ | Speculation Meter - 投机情绪 |

## 🚀 快速开始

### 1. 环境准备

```bash
# 克隆项目
git clone <repository-url>
cd market_dashboard

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或 venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt
```

### 2. 配置API密钥

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑 .env 文件，填入你的API密钥
# 必需：
# - FRED_API_KEY: 从 https://fred.stlouisfed.org/docs/api/api_key.html 获取
# - CG_API_KEY: 从 https://www.coingecko.com/en/api/pricing 获取（可选，免费版有限制）
```

### 3. 运行仪表盘

```bash
streamlit run app.py
```

浏览器将自动打开 http://localhost:8501

## 📊 数据源

| 来源 | 数据类型 | 说明 |
|------|----------|------|
| Yahoo Finance | 股票、ETF、期货、汇率 | 免费，实时 |
| FRED API | 美联储数据、利率、流动性 | 免费，需API Key |
| AkShare | A股、港股通、北向南向 | 免费，中国市场 |
| CoinGecko | 加密货币 | 免费版有限制 |
| 手动更新 | GEX/DIX、市场广度 | 从SqueezeMetrics等获取 |

## 📁 项目结构

```
market_dashboard/
├── app.py                    # Streamlit入口
├── config/
│   ├── indicators.yaml       # 指标配置
│   ├── alerts.yaml           # 警报规则
│   └── display.yaml          # 显示配置
├── src/
│   ├── data_sources/         # 数据采集层
│   ├── processors/           # 数据处理层
│   ├── indicators/           # 七大指标模块
│   └── utils/                # 工具函数
├── outputs/
│   ├── streamlit_app.py      # 主仪表盘
│   ├── morning_report.py     # 晨报生成
│   └── components/           # UI组件
└── tests/                    # 测试文件
```

## ⚠️ 警报规则

### 🔴🔴 极高风险 (Critical)
- VIX期限结构倒挂 (VIX3M/VIX < 0.95)
- 负Gamma + 高VIX
- 信用利差飙升
- 净流动性骤降

### 🔴 高风险 (High)
- VIX > 30
- 北向净流出 > 100亿
- AUD/JPY日跌 > 1.5%
- BTC 24h跌 > 10%

### 🟢 机会信号 (Opportunity)
- S&P下跌 + DIX上升（机构吸筹）
- VIX > 35 + Put/Call极高（极度恐慌）
- 南向净买入 > 150亿

## 🔧 配置说明

### 指标配置 (config/indicators.yaml)
定义每个指标的：
- 数据源和获取方式
- 方向（正向/负向）
- 权重
- 阈值

### 警报配置 (config/alerts.yaml)
定义触发警报的：
- 条件和阈值
- 警报级别
- 消息模板

### 显示配置 (config/display.yaml)
定义UI的：
- 颜色主题
- 布局
- Sparkline设置

## 📈 Sparkline说明

使用Unicode字符展示7天趋势：
```
▁▂▃▄▅▆▇█
```
- `▁▂▃▄▅▆▇` = 持续上升
- `▇▆▅▄▃▂▁` = 持续下降
- `▃▄▅▄▃▄▅` = 震荡

## 🔴🟡🟢 信号灯说明

基于Z-Score标准化：
- 🟢 绿灯：指标处于有利区间
- 🟡 黄灯：指标处于中性区间
- 🔴 红灯：指标处于危险区间

## 📋 手动更新数据

某些数据需要手动更新：

### GEX/DIX (SqueezeMetrics)
1. 访问 https://squeezemetrics.com/monitor/dix
2. 下载数据或手动记录
3. 更新 `data/external/gex_dix.csv`

### 市场广度数据
1. 访问 https://finviz.com 或 https://stockcharts.com
2. 获取50MA%、200MA%、新高新低等数据
3. 更新 `data/external/breadth.csv`

## 🛠️ 开发

```bash
# 运行测试
pytest

# 代码格式化
black src/
isort src/

# 类型检查
mypy src/
```

## 📄 License

MIT License

## 🙏 致谢

- Yahoo Finance API
- FRED (Federal Reserve Economic Data)
- AkShare
- CoinGecko
- SqueezeMetrics
