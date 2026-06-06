import logging
from typing import Annotated

logger = logging.getLogger(__name__)

# Import from vendor-specific modules
# yfinance 相关模块使用懒加载包装，避免未安装时报错
def _lazy_yfinance(func_name):
    """返回一个懒加载包装函数，只在实际调用时才 import yfinance 相关模块。"""
    def wrapper(*args, **kwargs):
        from . import y_finance as _yf_mod
        return getattr(_yf_mod, func_name)(*args, **kwargs)
    wrapper.__name__ = func_name
    return wrapper

def _lazy_yfinance_news(func_name):
    def wrapper(*args, **kwargs):
        from . import yfinance_news as _yfn_mod
        return getattr(_yfn_mod, func_name)(*args, **kwargs)
    wrapper.__name__ = func_name
    return wrapper

get_YFin_data_online = _lazy_yfinance("get_YFin_data_online")
get_stock_stats_indicators_window = _lazy_yfinance("get_stock_stats_indicators_window")
get_yfinance_fundamentals = _lazy_yfinance("get_fundamentals")
get_yfinance_balance_sheet = _lazy_yfinance("get_balance_sheet")
get_yfinance_cashflow = _lazy_yfinance("get_cashflow")
get_yfinance_income_statement = _lazy_yfinance("get_income_statement")
get_yfinance_insider_transactions = _lazy_yfinance("get_insider_transactions")
get_news_yfinance = _lazy_yfinance_news("get_news_yfinance")
get_global_news_yfinance = _lazy_yfinance_news("get_global_news_yfinance")
from .akshare_news import get_news_akshare, get_global_news_akshare
from .alpha_vantage import (
    get_stock as get_alpha_vantage_stock,
    get_indicator as get_alpha_vantage_indicator,
    get_fundamentals as get_alpha_vantage_fundamentals,
    get_balance_sheet as get_alpha_vantage_balance_sheet,
    get_cashflow as get_alpha_vantage_cashflow,
    get_income_statement as get_alpha_vantage_income_statement,
    get_insider_transactions as get_alpha_vantage_insider_transactions,
    get_news as get_alpha_vantage_news,
    get_global_news as get_alpha_vantage_global_news,
)
from .alpha_vantage_common import AlphaVantageRateLimitError
from .baostock_data import (
    BaostockDataError,
    get_YFin_data_online as get_baostock_stock_data,
    get_stock_stats_indicators_window as get_baostock_indicators,
    get_fundamentals as get_baostock_fundamentals,
    get_balance_sheet as get_baostock_balance_sheet,
    get_cashflow as get_baostock_cashflow,
    get_income_statement as get_baostock_income_statement,
    get_insider_transactions as get_baostock_insider_transactions,
)

# Configuration and routing logic
from .config import get_config

# Tools organized by category
TOOLS_CATEGORIES = {
    "core_stock_apis": {
        "description": "OHLCV stock price data",
        "tools": [
            "get_stock_data"
        ]
    },
    "technical_indicators": {
        "description": "Technical analysis indicators",
        "tools": [
            "get_indicators"
        ]
    },
    "fundamental_data": {
        "description": "Company fundamentals",
        "tools": [
            "get_fundamentals",
            "get_balance_sheet",
            "get_cashflow",
            "get_income_statement"
        ]
    },
    "news_data": {
        "description": "News and insider data",
        "tools": [
            "get_news",
            "get_global_news",
            "get_insider_transactions",
        ]
    }
}

VENDOR_LIST = [
    "yfinance",
    "alpha_vantage",
    "baostock",
    "akshare",
]

# Mapping of methods to their vendor-specific implementations
VENDOR_METHODS = {
    # core_stock_apis
    "get_stock_data": {
        "alpha_vantage": get_alpha_vantage_stock,
        "yfinance": get_YFin_data_online,
        "baostock": get_baostock_stock_data,
    },
    # technical_indicators
    "get_indicators": {
        "alpha_vantage": get_alpha_vantage_indicator,
        "yfinance": get_stock_stats_indicators_window,
        "baostock": get_baostock_indicators,
    },
    # fundamental_data
    "get_fundamentals": {
        "alpha_vantage": get_alpha_vantage_fundamentals,
        "yfinance": get_yfinance_fundamentals,
        "baostock": get_baostock_fundamentals,
    },
    "get_balance_sheet": {
        "alpha_vantage": get_alpha_vantage_balance_sheet,
        "yfinance": get_yfinance_balance_sheet,
        "baostock": get_baostock_balance_sheet,
    },
    "get_cashflow": {
        "alpha_vantage": get_alpha_vantage_cashflow,
        "yfinance": get_yfinance_cashflow,
        "baostock": get_baostock_cashflow,
    },
    "get_income_statement": {
        "alpha_vantage": get_alpha_vantage_income_statement,
        "yfinance": get_yfinance_income_statement,
        "baostock": get_baostock_income_statement,
    },
    # news_data
    "get_news": {
        "alpha_vantage": get_alpha_vantage_news,
        "yfinance": get_news_yfinance,
        "akshare": get_news_akshare,
    },
    "get_global_news": {
        "yfinance": get_global_news_yfinance,
        "alpha_vantage": get_alpha_vantage_global_news,
        "akshare": get_global_news_akshare,
    },
    "get_insider_transactions": {
        "alpha_vantage": get_alpha_vantage_insider_transactions,
        "yfinance": get_yfinance_insider_transactions,
        "baostock": get_baostock_insider_transactions,
    },
}

def get_category_for_method(method: str) -> str:
    """Get the category that contains the specified method."""
    for category, info in TOOLS_CATEGORIES.items():
        if method in info["tools"]:
            return category
    raise ValueError(f"Method '{method}' not found in any category")

def get_vendor(category: str, method: str = None) -> str:
    """Get the configured vendor for a data category or specific tool method.
    Tool-level configuration takes precedence over category-level.
    """
    config = get_config()

    # Check tool-level configuration first (if method provided)
    if method:
        tool_vendors = config.get("tool_vendors", {})
        if method in tool_vendors:
            return tool_vendors[method]

    # Fall back to category-level configuration
    return config.get("data_vendors", {}).get(category, "default")

def route_to_vendor(method: str, *args, **kwargs):
    """Route method calls to appropriate vendor implementation with fallback support."""
    category = get_category_for_method(method)
    vendor_config = get_vendor(category, method)
    primary_vendors = [v.strip() for v in vendor_config.split(',')]

    if method not in VENDOR_METHODS:
        raise ValueError(f"Method '{method}' not supported")

    # Build fallback chain: primary vendors first, then remaining available vendors
    all_available_vendors = list(VENDOR_METHODS[method].keys())
    fallback_vendors = primary_vendors.copy()
    for vendor in all_available_vendors:
        if vendor not in fallback_vendors:
            fallback_vendors.append(vendor)

    for vendor in fallback_vendors:
        if vendor not in VENDOR_METHODS[method]:
            continue

        vendor_impl = VENDOR_METHODS[method][vendor]
        impl_func = vendor_impl[0] if isinstance(vendor_impl, list) else vendor_impl

        try:
            return impl_func(*args, **kwargs)
        except (AlphaVantageRateLimitError, BaostockDataError) as e:
            logger.warning(
                "Vendor '%s' failed for '%s': %s; trying next vendor",
                vendor,
                method,
                e,
            )
            continue

    raise RuntimeError(f"No available vendor for '{method}'")