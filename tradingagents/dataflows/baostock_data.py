"""Baostock data vendor for mainland China A-shares (free, no API key)."""

from __future__ import annotations

import logging
import threading
from contextlib import contextmanager
from datetime import datetime
from typing import Annotated, Generator, List, Optional

import pandas as pd
from dateutil.relativedelta import relativedelta

from .config import get_config
from .ticker_utils import to_baostock_code
from .utils import safe_ticker_component

logger = logging.getLogger(__name__)

# baostock uses a process-level socket; concurrent login/logout from multiple
# LangGraph tool nodes causes "logout failed" / connection corruption.
# Serialise all baostock sessions with a global lock.
_baostock_lock = threading.Lock()


class BaostockDataError(RuntimeError):
    """Raised when baostock cannot satisfy a data request."""


@contextmanager
def baostock_session() -> Generator:
    import baostock as bs

    with _baostock_lock:
        lg = bs.login()
        if lg.error_code != "0":
            raise BaostockDataError(f"baostock login failed: {lg.error_msg}")
        try:
            yield bs
        finally:
            bs.logout()


def _query_to_dataframe(bs, query_result) -> pd.DataFrame:
    if query_result.error_code != "0":
        raise BaostockDataError(
            f"baostock query failed [{query_result.error_code}]: {query_result.error_msg}"
        )
    rows: List[list] = []
    while query_result.next():
        rows.append(query_result.get_row_data())
    if not rows:
        return pd.DataFrame(columns=query_result.fields)
    return pd.DataFrame(rows, columns=query_result.fields)


def fetch_ohlcv_dataframe(
    symbol: str,
    start_date: str,
    end_date: str,
    *,
    adjustflag: str = "3",
) -> pd.DataFrame:
    """
    Download daily OHLCV from baostock.

    adjustflag: 1=后复权 2=前复权 3=不复权 (baostock docs; 3 used for raw prices)
    """
    code = to_baostock_code(symbol)
    fields = "date,code,open,high,low,close,volume,amount,turn,pctChg"

    with baostock_session() as bs:
        rs = bs.query_history_k_data_plus(
            code,
            fields,
            start_date=start_date,
            end_date=end_date,
            frequency="d",
            adjustflag=adjustflag,
        )
        df = _query_to_dataframe(bs, rs)

    if df.empty:
        return df

    df = df.rename(
        columns={
            "date": "Date",
            "open": "Open",
            "high": "High",
            "low": "Low",
            "close": "Close",
            "volume": "Volume",
        }
    )
    for col in ["Open", "High", "Low", "Close", "Volume"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df = df.dropna(subset=["Date", "Close"])
    keep = ["Date", "Open", "High", "Low", "Close", "Volume"]
    return df[[c for c in keep if c in df.columns]]


def get_YFin_data_online(
    symbol: Annotated[str, "ticker symbol of the company"],
    start_date: Annotated[str, "Start date in yyyy-mm-dd format"],
    end_date: Annotated[str, "End date in yyyy-mm-dd format"],
) -> str:
    """Baostock implementation matching the yfinance ``get_YFin_data_online`` signature."""
    datetime.strptime(start_date, "%Y-%m-%d")
    datetime.strptime(end_date, "%Y-%m-%d")

    data = fetch_ohlcv_dataframe(symbol, start_date, end_date)
    if data.empty:
        return (
            f"No data found for symbol '{symbol}' between {start_date} and {end_date}"
        )

    out = data[["Date", "Open", "High", "Low", "Close", "Volume"]].copy()
    out["Date"] = out["Date"].dt.strftime("%Y-%m-%d")
    for col in ["Open", "High", "Low", "Close"]:
        out[col] = out[col].round(2)

    csv_string = out.to_csv(index=False)
    header = f"# Stock data for {symbol.upper()} (baostock {to_baostock_code(symbol)}) from {start_date} to {end_date}\n"
    header += f"# Total records: {len(out)}\n"
    header += f"# Data retrieved on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
    return header + csv_string


def get_stock_stats_indicators_window(
    symbol: Annotated[str, "ticker symbol of the company"],
    indicator: Annotated[str, "technical indicator to get the analysis and report of"],
    curr_date: Annotated[str, "The current trading date you are trading on, YYYY-mm-dd"],
    look_back_days: Annotated[int, "how many days to look back"],
) -> str:
    """Reuse yfinance indicator formatting; OHLCV comes from baostock via ``load_ohlcv``."""
    from .y_finance import get_stock_stats_indicators_window as yf_indicators

    return yf_indicators(symbol, indicator, curr_date, look_back_days)


def _latest_year_quarter(curr_date: Optional[str]) -> tuple[int, int]:
    if curr_date:
        dt = datetime.strptime(curr_date, "%Y-%m-%d")
    else:
        dt = datetime.now()
    month = dt.month
    quarter = (month - 1) // 3 + 1
    year = dt.year
    if month <= 4:
        quarter = max(1, quarter - 1)
        if quarter == 0:
            year -= 1
            quarter = 4
    return year, quarter


def _fundamental_table(bs, query_fn, code: str, year: int, quarter: int) -> pd.DataFrame:
    rs = query_fn(code=code, year=year, quarter=quarter)
    return _query_to_dataframe(bs, rs)


def get_fundamentals(
    ticker: Annotated[str, "ticker symbol of the company"],
    curr_date: Annotated[str, "current date (not used for yfinance)"] = None,
) -> str:
    code = to_baostock_code(ticker)
    year, quarter = _latest_year_quarter(curr_date)
    lines: List[str] = []

    with baostock_session() as bs:
        basic = _query_to_dataframe(bs, bs.query_stock_basic(code=code))
        if not basic.empty:
            row = basic.iloc[0]
            for col in basic.columns:
                val = row[col]
                if val and str(val).strip():
                    lines.append(f"{col}: {val}")

        for label, fn in [
            ("Profitability (季频盈利能力)", bs.query_profit_data),
            ("Operation (季频营运能力)", bs.query_operation_data),
            ("Growth (季频成长能力)", bs.query_growth_data),
            ("Balance (季频偿债能力)", bs.query_balance_data),
            ("Cash Flow (季频现金流量)", bs.query_cash_flow_data),
        ]:
            try:
                df = _fundamental_table(bs, fn, code, year, quarter)
                if not df.empty:
                    lines.append(f"\n## {label} (year={year}, quarter={quarter})")
                    for col in df.columns:
                        val = df.iloc[0][col]
                        if val and str(val).strip():
                            lines.append(f"{col}: {val}")
            except BaostockDataError as e:
                logger.warning("%s for %s: %s", label, code, e)

    if not lines:
        return f"No fundamentals data found for symbol '{ticker}' via baostock"

    header = f"# Company Fundamentals for {ticker.upper()} (baostock {code})\n"
    header += f"# Data retrieved on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
    return header + "\n".join(lines)


def _financial_report(
    ticker: str,
    curr_date: Optional[str],
    query_fn_name: str,
    title: str,
) -> str:
    code = to_baostock_code(ticker)
    year, quarter = _latest_year_quarter(curr_date)

    with baostock_session() as bs:
        query_fn = getattr(bs, query_fn_name)
        df = _fundamental_table(bs, query_fn, code, year, quarter)

    if df.empty:
        return f"No {title} data found for symbol '{ticker}'"

    csv_string = df.to_csv(index=False)
    header = f"# {title} for {ticker.upper()} (baostock {code}, {year}Q{quarter})\n"
    header += f"# Data retrieved on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
    return header + csv_string


def get_balance_sheet(
    ticker: Annotated[str, "ticker symbol of the company"],
    freq: Annotated[str, "frequency of data: 'annual' or 'quarterly'"] = "quarterly",
    curr_date: Annotated[str, "current date in YYYY-MM-DD format"] = None,
) -> str:
    return _financial_report(
        ticker, curr_date, "query_balance_data", "Balance / Solvency (偿债能力)"
    )


def get_cashflow(
    ticker: Annotated[str, "ticker symbol of the company"],
    freq: Annotated[str, "frequency of data: 'annual' or 'quarterly'"] = "quarterly",
    curr_date: Annotated[str, "current date in YYYY-MM-DD format"] = None,
) -> str:
    return _financial_report(
        ticker, curr_date, "query_cash_flow_data", "Cash Flow (现金流量)"
    )


def get_income_statement(
    ticker: Annotated[str, "ticker symbol of the company"],
    freq: Annotated[str, "frequency of data: 'annual' or 'quarterly'"] = "quarterly",
    curr_date: Annotated[str, "current date in YYYY-MM-DD format"] = None,
) -> str:
    return _financial_report(
        ticker, curr_date, "query_profit_data", "Profitability (盈利能力)"
    )


def get_insider_transactions(ticker: Annotated[str, "ticker symbol of the company"]) -> str:
    return (
        f"# Insider Transactions for {ticker.upper()}\n\n"
        "Baostock does not provide insider transaction feeds. "
        "For A-shares, check exchange disclosure (巨潮资讯) or switch "
        "`news_data` / this tool to another vendor if needed."
    )


def get_close_series(
    symbol: str,
    start_date: str,
    end_date: str,
) -> pd.Series:
    """Close prices indexed by datetime (for portfolio memory / alpha)."""
    df = fetch_ohlcv_dataframe(symbol, start_date, end_date)
    if df.empty or len(df) < 2:
        raise BaostockDataError(f"Insufficient price data for {symbol}")
    s = df.set_index("Date")["Close"].astype(float)
    return s.sort_index()
