"""
Data Sources Module

Provides unified interfaces for fetching market data from various sources:
- Yahoo Finance (yfinance)
- FRED API
- AkShare (China/Asia markets)
- CoinGecko (Crypto)
- External sources (GEX/DIX manual updates)
"""

from .base import (
    DataSource,
    DataSourceError,
    DataFetchError,
    DataValidationError,
    RateLimitError,
    DataPoint,
    TimeSeries,
)
from .yahoo_source import YahooFinanceSource, get_yahoo_source
from .fred_source import FREDSource, get_fred_source
from .akshare_source import AkShareSource, get_akshare_source, AKSHARE_AVAILABLE
from .coingecko_source import CoinGeckoSource, get_coingecko_source
from .external_source import ExternalDataSource, get_external_source

__all__ = [
    # Base classes and types
    "DataSource",
    "DataSourceError",
    "DataFetchError",
    "DataValidationError",
    "RateLimitError",
    "DataPoint",
    "TimeSeries",
    # Yahoo Finance
    "YahooFinanceSource",
    "get_yahoo_source",
    # FRED
    "FREDSource",
    "get_fred_source",
    # AkShare
    "AkShareSource",
    "get_akshare_source",
    "AKSHARE_AVAILABLE",
    # CoinGecko
    "CoinGeckoSource",
    "get_coingecko_source",
    # External
    "ExternalDataSource",
    "get_external_source",
]
