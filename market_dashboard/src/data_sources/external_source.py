"""
External Data Source Module

处理需要手动更新或从外部文件读取的数据：
- GEX (Gamma Exposure) / DIX (Dark Index) from SqueezeMetrics
- 市场广度数据 (50MA%, 200MA%, New High-Low, McClellan)
- Put/Call Ratio from CBOE
- CAPE Ratio
"""

import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import pandas as pd

from ..utils.logger import get_logger
from ..utils.time_utils import now, parse_date
from .base import (
    DataFetchError,
    DataPoint,
    DataSource,
    TimeSeries,
)

logger = get_logger(__name__)


class ExternalDataSource(DataSource):
    """
    外部数据源。

    处理需要手动更新的数据，数据存储在CSV文件中。

    数据文件格式：
    - 日期列：date 或 timestamp
    - 数值列：根据指标不同

    文件路径：
    - data/external/gex_dix.csv: GEX和DIX数据
    - data/external/breadth.csv: 市场广度数据
    - data/external/put_call.csv: Put/Call Ratio
    - data/external/valuation.csv: 估值数据 (CAPE等)
    """

    # 默认数据目录
    DEFAULT_DATA_DIR = "data/external"

    # 数据文件配置
    FILE_CONFIG = {
        "gex": {
            "file": "gex_dix.csv",
            "column": "gex",
            "unit": "billion",
            "description": "Gamma Exposure from SqueezeMetrics",
        },
        "dix": {
            "file": "gex_dix.csv",
            "column": "dix",
            "unit": "percent",
            "description": "Dark Index from SqueezeMetrics",
        },
        "pct_above_50ma": {
            "file": "breadth.csv",
            "column": "pct_above_50ma",
            "unit": "percent",
            "description": "Percent of stocks above 50-day MA",
        },
        "pct_above_200ma": {
            "file": "breadth.csv",
            "column": "pct_above_200ma",
            "unit": "percent",
            "description": "Percent of stocks above 200-day MA",
        },
        "new_high_low": {
            "file": "breadth.csv",
            "column": "new_high_low",
            "unit": "count",
            "description": "New Highs minus New Lows",
        },
        "mcclellan": {
            "file": "breadth.csv",
            "column": "mcclellan",
            "unit": "points",
            "description": "McClellan Oscillator",
        },
        "put_call_ratio": {
            "file": "put_call.csv",
            "column": "put_call_ratio",
            "unit": "ratio",
            "description": "CBOE Put/Call Ratio",
        },
        "cape": {
            "file": "valuation.csv",
            "column": "cape",
            "unit": "ratio",
            "description": "Shiller CAPE Ratio",
        },
        "forward_pe": {
            "file": "valuation.csv",
            "column": "forward_pe",
            "unit": "ratio",
            "description": "S&P 500 Forward P/E",
        },
        "buffett_indicator": {
            "file": "valuation.csv",
            "column": "buffett_indicator",
            "unit": "percent",
            "description": "Total Market Cap / GDP",
        },
    }

    def __init__(
        self,
        data_dir: Optional[Union[str, Path]] = None,
        timeout: int = 30,
        max_retries: int = 3,
    ):
        """
        初始化外部数据源。

        Args:
            data_dir: 数据文件目录，默认为 data/external
            timeout: 超时时间（秒）
            max_retries: 最大重试次数
        """
        super().__init__(
            name="external",
            timeout=timeout,
            max_retries=max_retries,
        )

        if data_dir is None:
            # 相对于项目根目录
            self.data_dir = Path(__file__).parent.parent.parent / self.DEFAULT_DATA_DIR
        else:
            self.data_dir = Path(data_dir)

        # 确保数据目录存在
        self.data_dir.mkdir(parents=True, exist_ok=True)

        # 创建示例数据文件（如果不存在）
        self._create_sample_files()

    def _create_sample_files(self) -> None:
        """创建示例数据文件模板。"""
        # GEX/DIX示例
        gex_dix_file = self.data_dir / "gex_dix.csv"
        if not gex_dix_file.exists():
            sample_data = pd.DataFrame({
                "date": pd.date_range(end=datetime.now(), periods=30, freq="D"),
                "gex": [0.0] * 30,  # 需要手动填入
                "dix": [45.0] * 30,  # 需要手动填入
            })
            sample_data.to_csv(gex_dix_file, index=False)
            self._logger.info(f"Created sample file: {gex_dix_file}")

        # 市场广度示例
        breadth_file = self.data_dir / "breadth.csv"
        if not breadth_file.exists():
            sample_data = pd.DataFrame({
                "date": pd.date_range(end=datetime.now(), periods=30, freq="D"),
                "pct_above_50ma": [50.0] * 30,
                "pct_above_200ma": [50.0] * 30,
                "new_high_low": [0] * 30,
                "mcclellan": [0.0] * 30,
            })
            sample_data.to_csv(breadth_file, index=False)
            self._logger.info(f"Created sample file: {breadth_file}")

        # Put/Call Ratio示例
        put_call_file = self.data_dir / "put_call.csv"
        if not put_call_file.exists():
            sample_data = pd.DataFrame({
                "date": pd.date_range(end=datetime.now(), periods=30, freq="D"),
                "put_call_ratio": [0.8] * 30,
            })
            sample_data.to_csv(put_call_file, index=False)
            self._logger.info(f"Created sample file: {put_call_file}")

        # 估值数据示例
        valuation_file = self.data_dir / "valuation.csv"
        if not valuation_file.exists():
            sample_data = pd.DataFrame({
                "date": pd.date_range(end=datetime.now(), periods=30, freq="D"),
                "cape": [30.0] * 30,
                "forward_pe": [20.0] * 30,
                "buffett_indicator": [150.0] * 30,
            })
            sample_data.to_csv(valuation_file, index=False)
            self._logger.info(f"Created sample file: {valuation_file}")

    def _read_csv(self, filename: str) -> pd.DataFrame:
        """
        读取CSV文件。

        Args:
            filename: 文件名

        Returns:
            DataFrame

        Raises:
            DataFetchError: 文件读取失败
        """
        file_path = self.data_dir / filename
        if not file_path.exists():
            raise DataFetchError(f"Data file not found: {file_path}")

        try:
            df = pd.read_csv(file_path)

            # 标准化日期列
            date_columns = ["date", "timestamp", "Date", "Timestamp"]
            for col in date_columns:
                if col in df.columns:
                    df["timestamp"] = pd.to_datetime(df[col])
                    break

            if "timestamp" not in df.columns:
                raise DataFetchError(f"No date column found in {filename}")

            df = df.set_index("timestamp")
            df = df.sort_index()

            return df

        except Exception as e:
            raise DataFetchError(f"Failed to read {filename}: {e}") from e

    def fetch(
        self,
        indicator: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        **kwargs,
    ) -> TimeSeries:
        """
        获取外部数据。

        Args:
            indicator: 指标名称 (gex, dix, pct_above_50ma, etc.)
            start_date: 开始日期
            end_date: 结束日期
            **kwargs: 额外参数

        Returns:
            TimeSeries对象

        Raises:
            DataFetchError: 数据获取失败
        """
        indicator_lower = indicator.lower()

        if indicator_lower not in self.FILE_CONFIG:
            raise DataFetchError(f"Unknown indicator: {indicator}")

        config = self.FILE_CONFIG[indicator_lower]

        if end_date is None:
            end_date = now()
        if start_date is None:
            start_date = end_date - timedelta(days=30)

        self._logger.info(f"Fetching external data: {indicator}")

        try:
            df = self._read_csv(config["file"])

            # 获取指定列
            column = config["column"]
            if column not in df.columns:
                raise DataFetchError(
                    f"Column '{column}' not found in {config['file']}"
                )

            # 过滤日期范围
            mask = (df.index >= pd.Timestamp(start_date)) & (
                df.index <= pd.Timestamp(end_date)
            )
            df = df.loc[mask]

            # 提取数据列
            result_df = pd.DataFrame({"value": df[column]})
            result_df = result_df.dropna()

            return TimeSeries(
                data=result_df,
                indicator=indicator_lower.upper(),
                source=self.name,
                start_date=start_date,
                end_date=end_date,
                metadata={
                    "unit": config["unit"],
                    "description": config["description"],
                    "file": config["file"],
                },
            )

        except Exception as e:
            self._logger.error(f"Failed to fetch {indicator}: {e}")
            raise DataFetchError(f"Failed to fetch {indicator}: {e}") from e

    def fetch_latest(
        self,
        indicator: str,
        **kwargs,
    ) -> DataPoint:
        """
        获取指标最新数据点。

        Args:
            indicator: 指标名称
            **kwargs: 额外参数

        Returns:
            DataPoint对象

        Raises:
            DataFetchError: 数据获取失败
        """
        ts = self.fetch(
            indicator,
            start_date=now() - timedelta(days=30),
            end_date=now(),
        )
        dp = ts.to_datapoint()
        if dp is None:
            raise DataFetchError(f"No data for {indicator}")
        return dp

    def update_data(
        self,
        indicator: str,
        date: Union[str, datetime],
        value: float,
    ) -> None:
        """
        更新或添加数据点。

        Args:
            indicator: 指标名称
            date: 日期
            value: 数值
        """
        indicator_lower = indicator.lower()

        if indicator_lower not in self.FILE_CONFIG:
            raise DataFetchError(f"Unknown indicator: {indicator}")

        config = self.FILE_CONFIG[indicator_lower]
        file_path = self.data_dir / config["file"]

        # 解析日期
        if isinstance(date, str):
            date = parse_date(date)

        try:
            if file_path.exists():
                df = pd.read_csv(file_path)
                df["date"] = pd.to_datetime(df["date"])
            else:
                df = pd.DataFrame(columns=["date", config["column"]])

            # 更新或添加数据
            date_str = date.strftime("%Y-%m-%d")
            mask = df["date"].dt.strftime("%Y-%m-%d") == date_str

            if mask.any():
                df.loc[mask, config["column"]] = value
            else:
                new_row = pd.DataFrame({
                    "date": [date],
                    config["column"]: [value],
                })
                df = pd.concat([df, new_row], ignore_index=True)

            # 排序并保存
            df = df.sort_values("date")
            df.to_csv(file_path, index=False)
            self._logger.info(f"Updated {indicator}: {date_str} = {value}")

        except Exception as e:
            self._logger.error(f"Failed to update {indicator}: {e}")
            raise DataFetchError(f"Failed to update {indicator}: {e}") from e

    def bulk_update(
        self,
        indicator: str,
        data: Dict[Union[str, datetime], float],
    ) -> None:
        """
        批量更新数据。

        Args:
            indicator: 指标名称
            data: {日期: 数值} 字典
        """
        for date, value in data.items():
            self.update_data(indicator, date, value)

    def get_data_status(self) -> Dict[str, Dict[str, Any]]:
        """
        获取所有数据文件的状态。

        Returns:
            数据状态字典，包含每个指标的最新日期和数据点数量
        """
        status = {}

        for indicator, config in self.FILE_CONFIG.items():
            try:
                ts = self.fetch(indicator)
                status[indicator] = {
                    "available": True,
                    "latest_date": ts.latest_timestamp.strftime("%Y-%m-%d")
                    if ts.latest_timestamp
                    else None,
                    "latest_value": ts.latest_value,
                    "count": len(ts.data),
                    "file": config["file"],
                }
            except Exception as e:
                status[indicator] = {
                    "available": False,
                    "error": str(e),
                    "file": config["file"],
                }

        return status

    def is_available(self) -> bool:
        """
        检查外部数据源是否可用（数据目录是否存在）。

        Returns:
            是否可用
        """
        return self.data_dir.exists()

    def get_update_instructions(self) -> str:
        """
        获取数据更新说明。

        Returns:
            更新说明文本
        """
        instructions = """
# 外部数据更新说明

## GEX/DIX数据 (SqueezeMetrics)
来源: https://squeezemetrics.com/monitor/dix
文件: data/external/gex_dix.csv
更新频率: 每日

## 市场广度数据
来源: https://finviz.com 或 https://stockcharts.com
文件: data/external/breadth.csv
包含:
- pct_above_50ma: 50日均线上方股票百分比
- pct_above_200ma: 200日均线上方股票百分比
- new_high_low: 新高减新低数量
- mcclellan: McClellan Oscillator

## Put/Call Ratio
来源: https://www.cboe.com/market_statistics/
文件: data/external/put_call.csv

## 估值数据
来源: https://www.multpl.com/shiller-pe
文件: data/external/valuation.csv
包含:
- cape: Shiller CAPE Ratio
- forward_pe: Forward P/E
- buffett_indicator: 巴菲特指标

## 更新方法
可以直接编辑CSV文件，或使用代码:

```python
from src.data_sources.external_source import get_external_source

source = get_external_source()
source.update_data("gex", "2024-01-15", 2.5)
source.update_data("dix", "2024-01-15", 45.2)
```
"""
        return instructions


# 单例实例
_external_source: Optional[ExternalDataSource] = None


def get_external_source() -> ExternalDataSource:
    """获取外部数据源单例。"""
    global _external_source
    if _external_source is None:
        _external_source = ExternalDataSource()
    return _external_source


__all__ = ["ExternalDataSource", "get_external_source"]
