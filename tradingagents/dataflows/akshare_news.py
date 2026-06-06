"""akshare-based news data for mainland China A-shares.

Fix for pyarrow regex incompatibility in akshare's stock_news_em:
  pandas ≥ 2.x with pyarrow backend enabled causes ArrowInvalid for r"\\u3000"
  regex pattern.  Setting ``pd.options.future.infer_string = False`` before
  calling akshare reverts string storage to plain Python/NumPy strings and
  removes the pyarrow regex engine entirely for the duration of the call.
"""

from __future__ import annotations

import logging
from contextlib import contextmanager
from datetime import datetime, timedelta
from typing import Annotated

import pandas as pd

logger = logging.getLogger(__name__)


@contextmanager
def _disable_pyarrow_strings():
    """Temporarily disable pyarrow string backend to avoid RE incompatibility."""
    original = None
    try:
        original = pd.options.future.infer_string  # type: ignore[attr-defined]
        pd.options.future.infer_string = False      # type: ignore[attr-defined]
    except AttributeError:
        # Older pandas without this option – no-op
        original = None
    try:
        yield
    finally:
        if original is not None:
            try:
                pd.options.future.infer_string = original  # type: ignore[attr-defined]
            except AttributeError:
                pass


def _fetch_stock_news_em(symbol: str) -> pd.DataFrame:
    """
    Fetch stock news from EastMoney via akshare.
    Temporarily disables pyarrow string storage to avoid the ArrowInvalid
    regex error caused by r"\\u3000" in akshare's post-processing step.
    Uses a timeout of 30s to avoid hanging indefinitely on network issues.
    """
    import akshare as ak
    import concurrent.futures

    def _fetch():
        with _disable_pyarrow_strings():
            return ak.stock_news_em(symbol=symbol)

    executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
    future = executor.submit(_fetch)
    try:
        result = future.result(timeout=30)
        return result
    except concurrent.futures.TimeoutError:
        executor.shutdown(wait=False)
        raise TimeoutError(f"stock_news_em timed out after 30s for symbol={symbol}")
    finally:
        executor.shutdown(wait=False)


def get_news_akshare(
    ticker: Annotated[str, "Ticker symbol, e.g. '600118.SS' or '600118'"],
    start_date: Annotated[str, "Start date in yyyy-mm-dd format"],
    end_date: Annotated[str, "End date in yyyy-mm-dd format"],
) -> str:
    """
    Retrieve stock-specific news for A-shares via EastMoney (akshare).

    Parameters
    ----------
    ticker : str  e.g. "600118.SS" or "600118"
    start_date / end_date : str  "YYYY-MM-DD"
    """
    # Normalise: strip exchange suffix
    code = ticker.upper().replace(".SS", "").replace(".SZ", "").replace(".BJ", "")

    try:
        df = _fetch_stock_news_em(code)
    except Exception as e:
        logger.warning("akshare stock_news_em failed for %s: %s", ticker, e)
        return f"Error fetching news for {ticker} via akshare: {e}"

    if df.empty:
        return f"No news found for {ticker} (code={code}) via akshare/EastMoney"

    # Parse dates for optional filtering
    start_dt = datetime.strptime(start_date, "%Y-%m-%d")
    end_dt = datetime.strptime(end_date, "%Y-%m-%d") + timedelta(days=1)

    def _parse_dt(val: str):
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
            try:
                return datetime.strptime(str(val).strip()[:19], fmt)
            except ValueError:
                continue
        return None

    df["_dt"] = df["发布时间"].apply(_parse_dt)
    in_range = df[df["_dt"].apply(lambda d: d is not None and start_dt <= d <= end_dt)]
    # If date-filtered result is empty, use all available news
    filtered = in_range if not in_range.empty else df

    news_str = ""
    for _, row in filtered.head(30).iterrows():
        title = str(row.get("新闻标题", "")).strip()
        source = str(row.get("文章来源", "")).strip()
        link = str(row.get("新闻链接", "")).strip()
        content = str(row.get("新闻内容", ""))[:300].strip()
        pub_dt = str(row.get("发布时间", "")).strip()

        news_str += f"### {title}  (来源: {source}  时间: {pub_dt})\n"
        if content:
            news_str += f"{content}\n"
        if link:
            news_str += f"Link: {link}\n"
        news_str += "\n"

    if not news_str:
        return f"No news found for {ticker} between {start_date} and {end_date}"

    return (
        f"## {ticker} 新闻资讯  ({start_date} ~ {end_date}):\n\n"
        f"[数据来源: 东方财富/akshare  共 {len(filtered)} 条]\n\n"
        + news_str
    )


def get_global_news_akshare(
    curr_date: Annotated[str, "Current date in yyyy-mm-dd format"],
    look_back_days: Annotated[int, "Number of days to look back"] = 7,
    limit: Annotated[int, "Maximum number of articles to return"] = 10,
) -> str:
    """
    Retrieve macro/market news via akshare (财联社快讯 or 央视财经).

    Tries multiple akshare sources in order:
      1. stock_info_global_cls  (财联社全球快讯)
      2. news_cctv              (央视财经)
    """
    import akshare as ak

    curr_dt = datetime.strptime(curr_date, "%Y-%m-%d")
    start_dt = curr_dt - timedelta(days=look_back_days)

    # ── Source 1: 财联社全球快讯 ──────────────────────────────────────────
    try:
        import concurrent.futures
        executor1 = concurrent.futures.ThreadPoolExecutor(max_workers=1)
        future = executor1.submit(ak.stock_info_global_cls)
        try:
            df = future.result(timeout=15)
        except concurrent.futures.TimeoutError:
            executor1.shutdown(wait=False)
            raise TimeoutError("stock_info_global_cls timed out after 15s")
        finally:
            executor1.shutdown(wait=False)
        if not df.empty:
            def _parse_cls_dt(row):
                date_str = str(row.get("发布日期", "")).strip()
                time_str = str(row.get("发布时间", "")).strip()
                try:
                    return datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M:%S")
                except ValueError:
                    try:
                        return datetime.strptime(date_str, "%Y-%m-%d")
                    except ValueError:
                        return None

            df["_dt"] = df.apply(_parse_cls_dt, axis=1)
            mask = df["_dt"].apply(
                lambda d: d is not None and start_dt <= d <= curr_dt + timedelta(days=1)
            )
            filtered = df[mask] if mask.any() else df.head(limit)

            news_str = ""
            for _, row in filtered.head(limit).iterrows():
                pub_date = str(row.get("发布日期", "")).strip()
                pub_time = str(row.get("发布时间", "")).strip()
                title = str(row.get("标题", "")).strip()
                content = str(row.get("内容", ""))[:300].strip()
                news_str += f"### [{pub_date} {pub_time}] {title}\n"
                if content and content != title:
                    news_str += f"{content}\n"
                news_str += "\n"

            if news_str:
                return (
                    f"## 市场宏观要闻 (近 {look_back_days} 天, 截至 {curr_date}):\n"
                    f"[数据来源: 财联社全球快讯/akshare]\n\n"
                    + news_str
                )
    except Exception as e:
        logger.debug("stock_info_global_cls failed: %s", e)

    # ── Source 2: 央视财经 ────────────────────────────────────────────────
    try:
        import concurrent.futures
        executor2 = concurrent.futures.ThreadPoolExecutor(max_workers=1)
        future2 = executor2.submit(ak.news_cctv, date=curr_dt.strftime("%Y%m%d"))
        try:
            df2 = future2.result(timeout=15)
        except concurrent.futures.TimeoutError:
            executor2.shutdown(wait=False)
            raise TimeoutError("news_cctv timed out after 15s")
        finally:
            executor2.shutdown(wait=False)
        if not df2.empty:
            news_str = ""
            for _, row in df2.head(limit).iterrows():
                title = str(row.iloc[0])[:200]
                news_str += f"### {title}\n\n"
            return (
                f"## 央视财经要闻 ({curr_date}):\n"
                f"[数据来源: 央视财经/akshare]\n\n"
                + news_str
            )
    except Exception as e2:
        logger.debug("news_cctv failed: %s", e2)

    return f"Unable to fetch global news via akshare for {curr_date}"
