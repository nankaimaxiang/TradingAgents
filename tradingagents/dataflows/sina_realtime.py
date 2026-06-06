"""新浪财经实时行情数据模块（A股）

数据接口：https://hq.sinajs.cn/list=<代码>
- 无需 API Key，完全免费
- 延迟约 3 秒（近实时）
- 支持批量查询，一次最多约 800 只
- GBK 编码，需解码

字段说明（共 32 个字段，按索引）:
  0  股票名称
  1  今日开盘价
  2  昨日收盘价
  3  当前价格（最新成交价）
  4  今日最高价
  5  今日最低价
  6  买一价（竞买价）
  7  卖一价（竞卖价）
  8  成交量（手数，1手=100股）
  9  成交金额（元）
  10-19  买1~5的量和价（量,价,量,价,...）
  20-29  卖1~5的量和价
  30 日期（YYYY-MM-DD）
  31 时间（HH:MM:SS）
  32 状态码（00=正常）
"""

from __future__ import annotations

import logging
import urllib.request
from datetime import datetime
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

# 新浪行情字段名（按索引）
_FIELD_NAMES = [
    "name",          # 0  股票名称
    "open",          # 1  今日开盘价
    "prev_close",    # 2  昨日收盘价
    "price",         # 3  当前价格
    "high",          # 4  今日最高价
    "low",           # 5  今日最低价
    "bid",           # 6  买一价
    "ask",           # 7  卖一价
    "volume",        # 8  成交量（手）
    "amount",        # 9  成交金额（元）
    "bid1_vol", "bid1",   # 10-11 买一
    "bid2_vol", "bid2",   # 12-13 买二
    "bid3_vol", "bid3",   # 14-15 买三
    "bid4_vol", "bid4",   # 16-17 买四
    "bid5_vol", "bid5",   # 18-19 买五
    "ask1_vol", "ask1",   # 20-21 卖一
    "ask2_vol", "ask2",   # 22-23 卖二
    "ask3_vol", "ask3",   # 24-25 卖三
    "ask4_vol", "ask4",   # 26-27 卖四
    "ask5_vol", "ask5",   # 28-29 卖五
    "date",          # 30 日期
    "time",          # 31 时间
    "status",        # 32 状态码
]


def _to_sina_code(ticker: str) -> str:
    """将各种格式股票代码转换为新浪格式（如 sz001270, sh600519）。

    支持格式：
        001270.SZ / 001270.SH / 001270.SS → sz001270 / sh001270
        sz.001270 / sh.001270（baostock 格式）→ sz001270 / sh001270
        纯6位数字 → 按首位自动判断 sh/sz
    """
    t = ticker.strip()
    upper = t.upper()

    if upper.endswith(".SZ"):
        return f"sz{upper.split('.')[0]}"
    if upper.endswith((".SH", ".SS")):
        return f"sh{upper.split('.')[0]}"
    if t.lower().startswith("sh."):
        return f"sh{t[3:]}"
    if t.lower().startswith("sz."):
        return f"sz{t[3:]}"
    # 纯6位数字：6开头 → 上交所
    if t.isdigit() and len(t) == 6:
        return f"sh{t}" if t.startswith("6") else f"sz{t}"

    raise ValueError(f"无法识别的股票代码格式: {ticker!r}")


def fetch_realtime_quote(tickers: List[str]) -> Dict[str, dict]:
    """批量获取实时行情数据。

    Args:
        tickers: 股票代码列表（支持多种格式）

    Returns:
        字典，key 为原始 ticker（大写标准化），value 为行情字典：
        {
            "name": "铖昌科技",
            "price": 136.94,
            "open": 141.13,
            "prev_close": 145.80,
            "high": 144.00,
            "low": 135.10,
            "change": -8.86,
            "change_pct": -6.07,
            "volume": 7720248,       # 手（成交量）
            "amount": 1072845018.76, # 元（成交额）
            "bid": 136.94,           # 买一
            "ask": 136.98,           # 卖一
            "date": "2026-06-01",
            "time": "13:20:30",
            "market_cap_approx": None,  # 新浪不直接提供市值
            "raw": {...}             # 原始字段
        }
    """
    if not tickers:
        return {}

    # 转换所有代码
    sina_codes = []
    code_map: Dict[str, str] = {}  # sina_code → original_ticker
    for t in tickers:
        try:
            sc = _to_sina_code(t)
            sina_codes.append(sc)
            code_map[sc] = t
        except ValueError as e:
            logger.warning("跳过不支持的代码: %s", e)

    if not sina_codes:
        return {}

    url = f"https://hq.sinajs.cn/list={','.join(sina_codes)}"
    req = urllib.request.Request(
        url,
        headers={"Referer": "https://finance.sina.com.cn"},
    )

    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            raw = resp.read()
            text = raw.decode("gbk", errors="replace")
    except Exception as e:
        logger.error("新浪行情请求失败: %s", e)
        return {}

    result: Dict[str, dict] = {}
    for line in text.strip().split("\n"):
        line = line.strip()
        if not line:
            continue
        # 格式: var hq_str_sz001270="字段1,字段2,...";
        try:
            sina_code = line.split("=")[0].replace("var hq_str_", "").strip()
            data_str = line.split('"')[1]
            fields = data_str.split(",")
        except (IndexError, ValueError):
            continue

        if len(fields) < 31:
            logger.warning("行情数据字段不足（%d 个）: %s", len(fields), sina_code)
            continue

        # 安全转 float
        def _f(v: str) -> Optional[float]:
            try:
                return float(v) if v.strip() else None
            except (ValueError, AttributeError):
                return None

        price = _f(fields[3])
        prev_close = _f(fields[2])
        change = (price - prev_close) if (price is not None and prev_close is not None) else None
        change_pct = (change / prev_close * 100) if (change is not None and prev_close) else None

        raw_dict = {
            name: fields[i] if i < len(fields) else ""
            for i, name in enumerate(_FIELD_NAMES)
        }

        quote = {
            "name": fields[0],
            "price": price,
            "open": _f(fields[1]),
            "prev_close": prev_close,
            "high": _f(fields[4]),
            "low": _f(fields[5]),
            "change": round(change, 3) if change is not None else None,
            "change_pct": round(change_pct, 2) if change_pct is not None else None,
            "volume": _f(fields[8]),
            "amount": _f(fields[9]),
            "bid": _f(fields[6]),
            "ask": _f(fields[7]),
            "bid1": _f(fields[11]),   "bid1_vol": _f(fields[10]),
            "bid2": _f(fields[13]),   "bid2_vol": _f(fields[12]),
            "bid3": _f(fields[15]),   "bid3_vol": _f(fields[14]),
            "bid4": _f(fields[17]),   "bid4_vol": _f(fields[16]),
            "bid5": _f(fields[19]),   "bid5_vol": _f(fields[18]),
            "ask1": _f(fields[21]),   "ask1_vol": _f(fields[20]),
            "ask2": _f(fields[23]),   "ask2_vol": _f(fields[22]),
            "ask3": _f(fields[25]),   "ask3_vol": _f(fields[24]),
            "ask4": _f(fields[27]),   "ask4_vol": _f(fields[26]),
            "ask5": _f(fields[29]),   "ask5_vol": _f(fields[28]),
            "date": fields[30] if len(fields) > 30 else "",
            "time": fields[31] if len(fields) > 31 else "",
            "raw": raw_dict,
        }

        original = code_map.get(sina_code, sina_code)
        result[original] = quote

    return result


def get_realtime_quote_str(
    ticker: str,
    *,
    include_orderbook: bool = False,
) -> str:
    """获取单只股票实时行情，返回格式化字符串（供 LLM Agent 使用）。

    Args:
        ticker: 股票代码（任意格式）
        include_orderbook: 是否输出五档买卖盘
    """
    quotes = fetch_realtime_quote([ticker])
    if not quotes:
        return f"无法获取 {ticker} 的实时行情数据"

    q = next(iter(quotes.values()))

    lines = [
        f"# 实时行情：{q['name']} ({ticker.upper()})",
        f"# 数据时间：{q['date']} {q['time']}",
        "",
        f"当前价格：{q['price']}",
        f"涨跌幅：{q['change_pct']:+.2f}%  涨跌额：{q['change']:+.3f}" if q['change_pct'] is not None else "",
        f"今日开盘：{q['open']}  昨日收盘：{q['prev_close']}",
        f"今日最高：{q['high']}  今日最低：{q['low']}",
        f"成交量：{int(q['volume']):,} 手  成交额：{q['amount']/1e8:.2f} 亿元" if q['volume'] and q['amount'] else "",
        f"买一：{q['bid']}  卖一：{q['ask']}",
    ]

    if include_orderbook:
        lines += [
            "",
            "## 五档买盘",
            f"买一：{q['bid1_vol']:.0f}手 @ {q['bid1']}" if q['bid1'] else "",
            f"买二：{q['bid2_vol']:.0f}手 @ {q['bid2']}" if q['bid2'] else "",
            f"买三：{q['bid3_vol']:.0f}手 @ {q['bid3']}" if q['bid3'] else "",
            f"买四：{q['bid4_vol']:.0f}手 @ {q['bid4']}" if q['bid4'] else "",
            f"买五：{q['bid5_vol']:.0f}手 @ {q['bid5']}" if q['bid5'] else "",
            "",
            "## 五档卖盘",
            f"卖一：{q['ask1_vol']:.0f}手 @ {q['ask1']}" if q['ask1'] else "",
            f"卖二：{q['ask2_vol']:.0f}手 @ {q['ask2']}" if q['ask2'] else "",
            f"卖三：{q['ask3_vol']:.0f}手 @ {q['ask3']}" if q['ask3'] else "",
            f"卖四：{q['ask4_vol']:.0f}手 @ {q['ask4']}" if q['ask4'] else "",
            f"卖五：{q['ask5_vol']:.0f}手 @ {q['ask5']}" if q['ask5'] else "",
        ]

    return "\n".join(l for l in lines if l is not None)


def get_realtime_snapshot_for_analysis(ticker: str) -> str:
    """获取实时行情快照，专为分析报告冒头使用，格式简洁。

    在分析开始时调用，将当日实时价格附加在报告顶部，
    使分析结论有明确的价格锚点。
    """
    quotes = fetch_realtime_quote([ticker])
    if not quotes:
        return f"⚠️ 无法获取 {ticker} 实时行情（可能盘后或接口不可用）"

    q = next(iter(quotes.values()))

    if q['price'] is None:
        return f"⚠️ {ticker} 行情数据异常（价格为空）"

    change_str = ""
    if q['change_pct'] is not None:
        arrow = "▲" if q['change_pct'] > 0 else ("▼" if q['change_pct'] < 0 else "—")
        change_str = f" {arrow} {q['change_pct']:+.2f}%"

    vol_str = ""
    if q['volume'] and q['amount']:
        vol_str = f"，成交 {int(q['volume']):,}手/{q['amount']/1e8:.1f}亿元"

    return (
        f"📊 **{q['name']}** 实时行情（{q['date']} {q['time']}）\n"
        f"当前价：**{q['price']}**{change_str}  |  "
        f"开/收：{q['open']}/{q['prev_close']}  |  "
        f"高/低：{q['high']}/{q['low']}{vol_str}"
    )
