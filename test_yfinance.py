import yfinance as yf
print("测试 yfinance 下载 NVDA 数据...")
try:
    data = yf.download("NVDA", start="2024-03-01", end="2024-05-10", progress=False, auto_adjust=True)
    if data.empty:
        print("❌ 返回空数据")
    else:
        print(f"✅ 成功！获取到 {len(data)} 条记录")
        print(data.tail(3))
except Exception as e:
    print(f"❌ 失败: {type(e).__name__}: {e}")
