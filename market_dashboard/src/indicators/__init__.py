"""
Indicators Module

Seven core market indicator modules:
1. Liquidity & Credit - The Engine
2. Market Structure - The Mechanics
3. Market Breadth - The Truth
4. Cross-Asset Canaries - Leading Indicators
5. Valuation Anchor - The Gravity
6. Asia Flow - Regional Pulse
7. Crypto Sentiment - Speculation Meter
"""

from .base import IndicatorModule, IndicatorValue, ModuleResult
from .liquidity import LiquidityModule, get_liquidity_module
from .structure import StructureModule, get_structure_module
from .breadth import BreadthModule, get_breadth_module
from .canaries import CanariesModule, get_canaries_module
from .valuation import ValuationModule, get_valuation_module
from .asia_flow import AsiaFlowModule, get_asia_flow_module
from .crypto import CryptoModule, get_crypto_module

__all__ = [
    # Base
    "IndicatorModule",
    "IndicatorValue",
    "ModuleResult",
    # Liquidity
    "LiquidityModule",
    "get_liquidity_module",
    # Structure
    "StructureModule",
    "get_structure_module",
    # Breadth
    "BreadthModule",
    "get_breadth_module",
    # Canaries
    "CanariesModule",
    "get_canaries_module",
    # Valuation
    "ValuationModule",
    "get_valuation_module",
    # Asia Flow
    "AsiaFlowModule",
    "get_asia_flow_module",
    # Crypto
    "CryptoModule",
    "get_crypto_module",
]


def get_all_modules():
    """获取所有指标模块的实例。"""
    return {
        "liquidity": get_liquidity_module(),
        "structure": get_structure_module(),
        "breadth": get_breadth_module(),
        "canaries": get_canaries_module(),
        "valuation": get_valuation_module(),
        "asia_flow": get_asia_flow_module(),
        "crypto": get_crypto_module(),
    }
