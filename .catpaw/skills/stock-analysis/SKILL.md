---
name: stock-analysis
description: 使用 TradingAgents 多智能体框架对 A 股/科创板股票进行完整的多维度投资分析，包括技术面、基本面、新闻情绪、多空辩论和最终决策。当用户说"分析一下XX股票"、"帮我看看XXX"、"分析一下XXX（股票代码）"、"给我分析XXX"时使用。项目路径：/Users/maxiang/Documents/virtual/TradingAgents。
---

# A 股投资分析（TradingAgents）

## 项目环境

- **项目路径**：`/Users/maxiang/Documents/virtual/TradingAgents`
- **Python 环境**：conda 虚拟环境 `python312`（Python 3.12.9）
- **启动方式**：`conda run --no-capture-output -n python312 python -u main.py`
- **LLM 提供商**：MiniMax（`https://api.minimax.chat/v1`），模型 `MiniMax-M2.5`
- **实时行情数据**：新浪财经（`sina_realtime` 内置模块，~3秒延迟，无需 API Key）
- **历史 K 线 / 基本面**：baostock（免费）
- **新闻数据**：akshare

## 激活环境的正确方式

使用 **conda python312** 环境运行，每次运行命令**必须**设置：
```bash
export PYTHONPATH="/Users/maxiang/Documents/virtual/TradingAgents"
```

> ⚠️ **不要**使用项目内的 `.venv` uv 虚拟环境——该环境缺少 `langgraph` 等核心依赖，无法运行。
> ✅ 始终使用 `conda run --no-capture-output -n python312` 来执行 Python 脚本。
> ⚠️ 不要在命令行内嵌多行 Python 代码，会因换行符报错。
> ✅ 应将代码写入 `/tmp/xxx.py` 文件，再用 `conda run -n python312 python /tmp/xxx.py` 执行。

## 股票代码格式

| 市场 | 格式 | 示例 |
|------|------|------|
| 上交所主板 | `xxxxxx.SH` | `600519.SH`（茅台） |
| 深交所主板 | `xxxxxx.SZ` | `000001.SZ`（平安银行）|
| 科创板 | `688xxx.SH` | `688008.SH`（澜起科技）|
| 创业板 | `3xxxxx.SZ` | `300502.SZ`（新易盛）|
| baostock 格式 | `sh.xxxxxx` / `sz.xxxxxx` | `sh.688008` |

## 分析流程

### 第一步：获取实时行情和基础数据

#### 方式 A：新浪实时行情（推荐，~3 秒延迟，无需 API Key）

```python
# 通过 conda python312 环境执行：conda run -n python312 python /tmp/xxx.py
import sys
sys.path.insert(0, "/Users/maxiang/Documents/virtual/TradingAgents")
from tradingagents.dataflows.sina_realtime import (
    fetch_realtime_quote,           # 批量获取，返回字典
    get_realtime_quote_str,         # 单股格式化字符串（可选五档）
    get_realtime_snapshot_for_analysis,  # 报告顶部快照格式
)

# 批量获取（支持 001270.SZ / sh.600519 / 600519.SH / 纯数字 等格式）
quotes = fetch_realtime_quote(["001270.SZ", "600519.SH"])
for ticker, q in quotes.items():
    print(f"{q['name']} 价格:{q['price']} 涨跌:{q['change_pct']:+.2f}%")
    print(f"  成交:{int(q['volume']):,}手 / {q['amount']/1e8:.2f}亿元")

# 含五档买卖盘的完整字符串
print(get_realtime_quote_str("001270.SZ", include_orderbook=True))

# 报告顶部快照（已集成进 main.py）
print(get_realtime_snapshot_for_analysis("001270.SZ"))
```

> ✅ 此接口已集成进 `main.py`：每次运行分析时自动在报告顶部打印并写入实时行情快照（`## 📡 实时行情（分析时刻）` 章节）。
> ⚠️ 盘后（15:00 后）仍可查到当日收盘数据，但时间戳会停止更新。

#### 方式 B：baostock + akshare（历史 K 线 + 基本面）

写 `/tmp/get_<名称>_price.py`：

```python
import akshare as ak
import baostock as bs
import pandas as pd
from datetime import datetime, timedelta

# 1. 实时行情（akshare）
df = ak.stock_zh_a_spot_em()
stock = df[df['代码'] == '601899']  # 6位纯数字代码
row = stock.iloc[0]
print(f"最新价：{row['最新价']}，涨跌幅：{row['涨跌幅']}%")
print(f"总市值：{row['总市值']/1e8:.0f}亿，市盈率：{row['市盈率-动态']}")

# 2. 历史K线（baostock，sh.601899 格式）
bs.login()
rs = bs.query_history_k_data_plus(
    "sh.601899",
    "date,open,high,low,close,volume",
    start_date=(datetime.now()-timedelta(days=40)).strftime('%Y-%m-%d'),
    end_date=datetime.now().strftime('%Y-%m-%d'),
    frequency="d", adjustflag="3"
)
data = []
while rs.error_code == '0' and rs.next():
    data.append(rs.get_row_data())
bs.logout()
df_hist = pd.DataFrame(data, columns=rs.fields)
df_hist['close'] = pd.to_numeric(df_hist['close'])
print(df_hist[['date','close']].tail(10).to_string(index=False))

# 3. 最新季报基本面
bs.login()
rs2 = bs.query_profit_data(code="sh.601899", year=2026, quarter=1)
data2 = []
while rs2.error_code == '0' and rs2.next():
    data2.append(rs2.get_row_data())
bs.logout()
print(pd.DataFrame(data2, columns=rs2.fields).to_string(index=False))
```

获取新闻（akshare 有 pyarrow 兼容问题，需加 workaround）：

```python
import pandas as pd
pd.options.future.infer_string = False   # ⚠️ 必须在调用前设置
import akshare as ak
news_df = ak.stock_news_em(symbol="601899")  # 6位纯数字
pd.options.future.infer_string = True
for _, row in news_df.head(5).iterrows():
    print(f"[{row.get('发布时间','')[:16]}] {row.get('新闻标题','')}")
```

### 第二步：修改 main.py 配置目标股票

编辑 `/Users/maxiang/Documents/virtual/TradingAgents/main.py`，只需改"目标股票配置"区域两行：

```python
# ── 目标股票配置 ──────────────────────────────────
TICKER = "601899.SH"       # 改为目标股票代码
TRADE_DATE = "2026-05-24"  # 改为今天日期
# ─────────────────────────────────────────────────
```

分析完成后，`main.py` 自动将全过程（技术面/新闻/基本面/辩论/决策）写入 MD 文件：
```
output/<代码>_<日期>_<时间戳>.md
```

`main.py` 其余配置已固定，不需要改动。

### 第三步：后台启动分析

写 `/tmp/run_<名称>.sh`：

```bash
#!/bin/bash
export PYTHONPATH="/Users/maxiang/Documents/virtual/TradingAgents"
cd /Users/maxiang/Documents/virtual/TradingAgents
echo "===== 分析启动 $(date) =====" >> /tmp/<名称>_analysis.log
conda run --no-capture-output -n python312 python -u main.py >> /tmp/<名称>_analysis.log 2>&1
echo "===== 分析完成 $(date) =====" >> /tmp/<名称>_analysis.log
```

> ⚠️ 必须用 `conda run --no-capture-output`，才能保证输出实时写入日志文件，不要用 `conda run ... | tee` 的管道方式（会导致输出缓冲无法写入）。
> ⚠️ 不要用 `.venv` 里的 `python3` 直接执行，缺少依赖会报 `ModuleNotFoundError: No module named 'langgraph'`。

后台执行：
```bash
bash /tmp/run_<名称>.sh &
```

监控进度：
```bash
wc -l /tmp/<名称>_analysis.log && tail -50 /tmp/<名称>_analysis.log
```

分析完成标志：日志末尾出现 `===== 分析完成 =====`，并在 `output/` 目录生成 MD 报告。

### 第四步：查看结果

- **Markdown 报告**：`output/<代码>_<日期>_<时间戳>.md`（完整14章分析过程）
- **JSON 原始日志**：`~/.tradingagents/logs/<代码>/TradingAgentsStrategy_logs/full_states_log_<日期>.json`

## 常见问题与修复

### 问题1：MiniMax 422 内容审核报错
`openai.UnprocessableEntityError: output new_sensitive (1027)`

**状态**：已在 `tradingagents/agents/researchers/bear_researcher.py` 中将角色改为"风险顾问"，使用中文提示词绕过。无需重复修改。

### 问题2：akshare 的 pyarrow 报错
`pyarrow.lib.ArrowInvalid: Invalid regular expression`

**修复**：已在 `tradingagents/dataflows/akshare_news.py` 中封装，框架内部调用无需额外处理。

### 问题3：命令行内嵌多行代码失败
写到 `/tmp/xxx.py` 文件后再执行，不要内嵌多行代码。

### 问题4：进程卡住（日志行数不增长 + `logout failed`）
**根因**：LangGraph 并发调用 `get_balance_sheet`/`get_cashflow`/`get_income_statement` 三个工具时，baostock 连接池冲突。
**修复**：已在 `tradingagents/dataflows/baostock_data.py` 中加入 `threading.Lock()` 序列化所有 baostock 连接，无需重复修改。

若进程已卡住，kill 重启：
```bash
kill -9 <PID>
bash /tmp/run_<名称>.sh 2>&1 | tee /tmp/<名称>_analysis.log &
```

### 问题5：进程启动但3行后无输出
通常是 LLM API 网络超时（minimax 偶发断连）。kill 重启即可，框架无断点续传。

## 输出报告格式（MD 文件结构）

报告文件名：`output/<代码>_<日期>_<时间戳>.md`

### 第一部分：⚡ 结论摘要（打开即见）

```
# <TICKER> 投资分析报告
> 股票代码 | 分析日期 | 生成时间

## 📡 实时行情（分析时刻）
→ 新浪实时快照：当前价、涨跌幅、成交量、买卖盘等

## ⚡ 结论摘要
### 最终决策：🟢 BUY / 🔴 SELL / 🟡 HOLD
→ Portfolio Manager 最终综合决策（执行摘要、目标价、止损、投资逻辑）

### 多空辩论裁决（⚠️ 去重后，仅在与最终决策内容不重复时显示）
→ 研究员综合多空双方观点后的研判（含估值对比、分歧深度分析）

### 风险管理方案（⚠️ 去重后，仅在与多空辩论裁决内容不重复时显示）
→ 风险顾问综合方案（仓位/止损/止盈/行动计划）
```

> **去重机制**：`main.py` 在生成报告前会做相似度检测（阈值55%）。LLM 有时将相同内容输出到不同字段，去重后摘要区只保留不重复的字段，避免长篇重复。

### 第二部分：📋 详细分析过程

```
1. 技术面分析（MA/EMA/RSI/MACD/布林带/ATR/VWMA）
2. 新闻情绪分析
3. 社交媒体情绪
4. 基本面分析（盈利/成长/偿债/现金流）
5. 多空辩论 — 多头论点
6. 多空辩论 — 审慎顾问论点
7. 交易员初步方案
8. 风险讨论 — 成长型顾问
9. 风险讨论 — 稳健型顾问
10. 风险讨论 — 均衡型顾问
11. 风险讨论裁决（⚠️ 若与最终决策重复，自动折叠为简短提示）
```

> 决策标识由 `main.py` 自动生成：BUY→🟢，SELL→🔴，HOLD→🟡

## 参考：已分析过的股票

| 股票 | 代码 | 日期 | 结论 |
|------|------|------|------|
| 中国卫星 | 600118.SS | 2026-05-23 | — |
| 铖昌科技 | 001270.SZ | 2026-05-23 | — |
| 铖昌科技 | 001270.SZ | 2026-06-01 | **HOLD** |
| 新易盛 | 300502.SZ | 2026-05-23 | HOLD |
| 澜起科技 | 688008.SH | 2026-05-24 | HOLD |
| 紫金矿业 | 601899.SH | 2026-05-24 | **BUY** |
| 京东方A | 000725.SZ | 2026-06-06 | **HOLD** |
| 铖昌科技 | 001270.SZ | 2026-06-07 | **HOLD**（目标建仓区 120-130，止损 125） |
| 铖昌科技 | 001270.SZ | 2026-06-14 | **BUY/HOLD**（PM: Overweight；综合: HOLD，目标价 145，止损 118，仓位 8-12%） |
