"""
测试 baostock 数据获取功能
覆盖：行情数据、K线、基本面、财务报表等接口
"""

import sys
from datetime import datetime, timedelta

# ──────────────────────────────────────────────
# 辅助工具
# ──────────────────────────────────────────────

def ok(msg: str):
    print(f"  ✅ {msg}")

def fail(msg: str):
    print(f"  ❌ {msg}")

def section(title: str):
    print(f"\n{'='*50}")
    print(f"  {title}")
    print(f"{'='*50}")

# ──────────────────────────────────────────────
# 基础配置
# ──────────────────────────────────────────────

# 测试股票：国电南瑞（沪市）/ 铖昌科技（深市）
SYMBOL_SH = "sh.600406"   # 国电南瑞
SYMBOL_SZ = "sz.001270"   # 铖昌科技

END_DATE   = datetime.today().strftime("%Y-%m-%d")
START_DATE = (datetime.today() - timedelta(days=90)).strftime("%Y-%m-%d")

print(f"\n🔍 baostock 功能测试")
print(f"  测试区间: {START_DATE}  →  {END_DATE}")
print(f"  沪市标的: {SYMBOL_SH}")
print(f"  深市标的: {SYMBOL_SZ}")


# ──────────────────────────────────────────────
# 1. 登录 / 登出
# ──────────────────────────────────────────────

section("1. 登录 / 登出")

try:
    import baostock as bs
    ok("import baostock 成功")
except ImportError as e:
    fail(f"import baostock 失败: {e}")
    sys.exit(1)

try:
    lg = bs.login()
    if lg.error_code == "0":
        ok(f"login() 成功 | user_id: {lg.user_id}")
    else:
        fail(f"login() 失败: {lg.error_msg}")
        sys.exit(1)
except Exception as e:
    fail(f"login() 异常: {e}")
    sys.exit(1)


# ──────────────────────────────────────────────
# 2. 日线 K 线（历史行情）
# ──────────────────────────────────────────────

section("2. 日线 K 线 - query_history_k_data_plus")

fields = "date,code,open,high,low,close,volume,amount,turn,pctChg"

for symbol in [SYMBOL_SH, SYMBOL_SZ]:
    try:
        rs = bs.query_history_k_data_plus(
            symbol,
            fields,
            start_date=START_DATE,
            end_date=END_DATE,
            frequency="d",
            adjustflag="3",  # 不复权
        )
        rows = []
        while rs.next():
            rows.append(rs.get_row_data())

        if rs.error_code != "0":
            fail(f"[{symbol}] 查询错误: {rs.error_msg}")
        elif not rows:
            fail(f"[{symbol}] 返回空数据")
        else:
            last = dict(zip(rs.fields, rows[-1]))
            ok(
                f"[{symbol}] 获取 {len(rows)} 条 | "
                f"最新: {last['date']} | "
                f"收盘: {last['close']} | 涨跌幅: {last['pctChg']}%"
            )
    except Exception as e:
        fail(f"[{symbol}] 异常: {e}")


# ──────────────────────────────────────────────
# 3. 周线 K 线
# ──────────────────────────────────────────────

section("3. 周线 K 线 - frequency='w'")

try:
    rs = bs.query_history_k_data_plus(
        SYMBOL_SH,
        "date,code,open,high,low,close,volume",
        start_date=START_DATE,
        end_date=END_DATE,
        frequency="w",
        adjustflag="2",  # 前复权
    )
    rows = []
    while rs.next():
        rows.append(rs.get_row_data())

    if rs.error_code != "0":
        fail(f"周线查询错误: {rs.error_msg}")
    else:
        ok(f"[{SYMBOL_SH}] 周线获取 {len(rows)} 条")
except Exception as e:
    fail(f"周线异常: {e}")


# ──────────────────────────────────────────────
# 4. 股票基本信息
# ──────────────────────────────────────────────

section("4. 股票基本信息 - query_stock_basic")

for symbol in [SYMBOL_SH, SYMBOL_SZ]:
    try:
        rs = bs.query_stock_basic(code=symbol)
        rows = []
        while rs.next():
            rows.append(dict(zip(rs.fields, rs.get_row_data())))

        if rs.error_code != "0":
            fail(f"[{symbol}] 查询错误: {rs.error_msg}")
        elif not rows:
            fail(f"[{symbol}] 无数据")
        else:
            info = rows[0]
            ok(
                f"[{symbol}] 名称: {info.get('code_name', 'N/A')} | "
                f"类型: {info.get('type', 'N/A')} | "
                f"上市日期: {info.get('ipoDate', 'N/A')}"
            )
    except Exception as e:
        fail(f"[{symbol}] 异常: {e}")


# ──────────────────────────────────────────────
# 5. 财务指标 - 盈利能力
# ──────────────────────────────────────────────

section("5. 盈利能力 - query_profit_data")

year, quarter = 2025, 4

try:
    rs = bs.query_profit_data(code=SYMBOL_SH, year=year, quarter=quarter)
    rows = []
    while rs.next():
        rows.append(dict(zip(rs.fields, rs.get_row_data())))

    if rs.error_code != "0":
        fail(f"盈利数据查询错误: {rs.error_msg}")
    elif not rows:
        print(f"  ⚠️  {SYMBOL_SH} {year}Q{quarter} 暂无盈利数据（可能未披露）")
    else:
        row = rows[0]
        ok(
            f"[{SYMBOL_SH}] {year}Q{quarter} | "
            f"ROE: {row.get('roeAvg', 'N/A')} | "
            f"净利润率: {row.get('netProfitMargin', 'N/A')}"
        )
except Exception as e:
    fail(f"盈利能力异常: {e}")


# ──────────────────────────────────────────────
# 6. 营运能力
# ──────────────────────────────────────────────

section("6. 营运能力 - query_operation_data")

try:
    rs = bs.query_operation_data(code=SYMBOL_SH, year=year, quarter=quarter)
    rows = []
    while rs.next():
        rows.append(dict(zip(rs.fields, rs.get_row_data())))

    if rs.error_code != "0":
        fail(f"营运数据查询错误: {rs.error_msg}")
    elif not rows:
        print(f"  ⚠️  {SYMBOL_SH} {year}Q{quarter} 暂无营运数据")
    else:
        row = rows[0]
        ok(
            f"[{SYMBOL_SH}] {year}Q{quarter} | "
            f"应收账款周转率: {row.get('NRTurnRatio', 'N/A')} | "
            f"存货周转率: {row.get('INVTurnRatio', 'N/A')}"
        )
except Exception as e:
    fail(f"营运能力异常: {e}")


# ──────────────────────────────────────────────
# 7. 偿债能力（资产负债表相关）
# ──────────────────────────────────────────────

section("7. 偿债能力 - query_balance_data")

try:
    rs = bs.query_balance_data(code=SYMBOL_SH, year=year, quarter=quarter)
    rows = []
    while rs.next():
        rows.append(dict(zip(rs.fields, rs.get_row_data())))

    if rs.error_code != "0":
        fail(f"偿债数据查询错误: {rs.error_msg}")
    elif not rows:
        print(f"  ⚠️  {SYMBOL_SH} {year}Q{quarter} 暂无偿债数据")
    else:
        row = rows[0]
        ok(
            f"[{SYMBOL_SH}] {year}Q{quarter} | "
            f"资产负债率: {row.get('liabilityToAsset', 'N/A')} | "
            f"流动比率: {row.get('currentRatio', 'N/A')}"
        )
except Exception as e:
    fail(f"偿债能力异常: {e}")


# ──────────────────────────────────────────────
# 8. 现金流量
# ──────────────────────────────────────────────

section("8. 现金流量 - query_cash_flow_data")

try:
    rs = bs.query_cash_flow_data(code=SYMBOL_SH, year=year, quarter=quarter)
    rows = []
    while rs.next():
        rows.append(dict(zip(rs.fields, rs.get_row_data())))

    if rs.error_code != "0":
        fail(f"现金流查询错误: {rs.error_msg}")
    elif not rows:
        print(f"  ⚠️  {SYMBOL_SH} {year}Q{quarter} 暂无现金流数据")
    else:
        row = rows[0]
        ok(
            f"[{SYMBOL_SH}] {year}Q{quarter} | "
            f"经营性现金流/营收: {row.get('CAToAsset', 'N/A')} | "
            f"经营性现金流/净利润: {row.get('NiToTotalRevenue', 'N/A')}"
        )
except Exception as e:
    fail(f"现金流量异常: {e}")


# ──────────────────────────────────────────────
# 9. 成长能力
# ──────────────────────────────────────────────

section("9. 成长能力 - query_growth_data")

try:
    rs = bs.query_growth_data(code=SYMBOL_SH, year=year, quarter=quarter)
    rows = []
    while rs.next():
        rows.append(dict(zip(rs.fields, rs.get_row_data())))

    if rs.error_code != "0":
        fail(f"成长数据查询错误: {rs.error_msg}")
    elif not rows:
        print(f"  ⚠️  {SYMBOL_SH} {year}Q{quarter} 暂无成长数据")
    else:
        row = rows[0]
        ok(
            f"[{SYMBOL_SH}] {year}Q{quarter} | "
            f"营收增长率: {row.get('YOYRevenue', 'N/A')} | "
            f"净利润增长率: {row.get('YOYNI', 'N/A')}"
        )
except Exception as e:
    fail(f"成长能力异常: {e}")


# ──────────────────────────────────────────────
# 10. 使用项目封装的 TradingAgents 接口
# ──────────────────────────────────────────────

section("10. TradingAgents 封装接口测试")

try:
    from tradingagents.dataflows.baostock_data import (
        fetch_ohlcv_dataframe,
        get_YFin_data_online,
        get_fundamentals,
    )
    ok("导入 TradingAgents baostock 模块成功")

    # 10-a: fetch_ohlcv_dataframe
    try:
        df = fetch_ohlcv_dataframe("600406", START_DATE, END_DATE)
        if df.empty:
            fail("fetch_ohlcv_dataframe 返回空 DataFrame")
        else:
            ok(
                f"fetch_ohlcv_dataframe | {len(df)} 条 | "
                f"列: {list(df.columns)} | "
                f"最新收盘: {df['Close'].iloc[-1]:.2f}"
            )
    except Exception as e:
        fail(f"fetch_ohlcv_dataframe 异常: {e}")

    # 10-b: get_YFin_data_online（返回 CSV 文本）
    try:
        csv_text = get_YFin_data_online("001270", START_DATE, END_DATE)
        lines = [l for l in csv_text.splitlines() if not l.startswith("#") and l.strip()]
        ok(f"get_YFin_data_online | 数据行数（含表头）: {len(lines)}")
        if len(lines) > 1:
            ok(f"  表头: {lines[0]}")
            ok(f"  首条: {lines[1]}")
    except Exception as e:
        fail(f"get_YFin_data_online 异常: {e}")

    # 10-c: get_fundamentals
    try:
        fund_text = get_fundamentals("600406", curr_date=END_DATE)
        lines = [l for l in fund_text.splitlines() if l.strip()]
        ok(f"get_fundamentals | 输出行数: {len(lines)}")
        # 打印前几行供肉眼核查
        for l in lines[:5]:
            print(f"    {l}")
    except Exception as e:
        fail(f"get_fundamentals 异常: {e}")

except ImportError as e:
    fail(f"导入 TradingAgents 模块失败: {e}")


# ──────────────────────────────────────────────
# 11. 登出
# ──────────────────────────────────────────────

section("11. 登出")

try:
    bs.logout()
    ok("logout() 成功")
except Exception as e:
    fail(f"logout() 异常: {e}")


# ──────────────────────────────────────────────
# 汇总
# ──────────────────────────────────────────────

print(f"\n{'='*50}")
print("  测试完成 🎉")
print(f"{'='*50}\n")
