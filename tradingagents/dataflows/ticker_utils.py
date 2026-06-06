"""Ticker normalization helpers for multi-market data vendors."""

from __future__ import annotations

import re
from typing import Optional

# Shanghai Composite / CSI 300 style benchmark on baostock
A_SHARE_BENCHMARK_BS = "sh.000300"


def is_a_share_ticker(ticker: str) -> bool:
    """Return True if *ticker* looks like a mainland China A-share symbol."""
    if not ticker or not isinstance(ticker, str):
        return False
    t = ticker.strip()
    upper = t.upper()
    if upper.endswith((".SS", ".SZ", ".SH")):
        return True
    if re.fullmatch(r"(sh|sz)\.\d{6}", t, re.IGNORECASE):
        return True
    if re.fullmatch(r"\d{6}", t):
        return True
    return False


def to_baostock_code(ticker: str) -> str:
    """Convert Yahoo-style or bare codes to baostock format (e.g. ``sh.600118``)."""
    if not is_a_share_ticker(ticker):
        raise ValueError(f"Not an A-share ticker: {ticker!r}")

    t = ticker.strip()
    if re.fullmatch(r"(sh|sz)\.\d{6}", t, re.IGNORECASE):
        prefix, code = t.lower().split(".", 1)
        return f"{prefix}.{code}"

    upper = t.upper()
    if upper.endswith((".SS", ".SH")):
        return f"sh.{upper.split('.')[0]}"
    if upper.endswith(".SZ"):
        return f"sz.{upper.split('.')[0]}"

    if re.fullmatch(r"\d{6}", t):
        return f"sh.{t}" if t.startswith("6") else f"sz.{t}"

    raise ValueError(f"Cannot convert ticker to baostock code: {ticker!r}")


def a_share_benchmark_ticker(*, for_yfinance: bool = False) -> str:
    """Benchmark index for A-share alpha: CSI 300."""
    if for_yfinance:
        return "000300.SS"
    return A_SHARE_BENCHMARK_BS


def ohlcv_vendor_from_config(config: Optional[dict] = None) -> str:
    """Resolve which vendor supplies OHLCV (used by indicators + memory)."""
    if config is None:
        from .config import get_config

        config = get_config()
    tool_vendors = config.get("tool_vendors", {})
    if "get_stock_data" in tool_vendors:
        return tool_vendors["get_stock_data"]
    vendors = config.get("data_vendors", {})
    return vendors.get("technical_indicators") or vendors.get(
        "core_stock_apis", "yfinance"
    )
