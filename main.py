from tradingagents.graph.trading_graph import TradingAgentsGraph
from tradingagents.default_config import DEFAULT_CONFIG

from dotenv import load_dotenv
import os
import json
from datetime import datetime
from pathlib import Path
import baostock as bs

from tradingagents.dataflows.sina_realtime import (
    get_realtime_snapshot_for_analysis,
    fetch_realtime_quote,
)

# Load environment variables from .env file
load_dotenv()

# Create a custom config
config = DEFAULT_CONFIG.copy()

# ---- MiniMax 配置（通过 OpenAI 兼容接口接入）----
config["llm_provider"] = "minimax"
config["deep_think_llm"] = "MiniMax-M2.7-highspeed"
config["quick_think_llm"] = "MiniMax-M2.7-highspeed"
config["backend_url"] = "https://api.minimax.chat/v1"
# --------------------------------------------------

config["max_debate_rounds"] = 2
config["max_risk_discuss_rounds"] = 2
config["output_language"] = "Chinese"

config["data_vendors"] = {
    "core_stock_apis": "baostock",
    "technical_indicators": "baostock",
    "fundamental_data": "baostock",
    "news_data": "akshare",
}

# ── 目标股票配置 ──────────────────────────────────
TICKER = "000725.SZ"       # 京东方A
TRADE_DATE = "2026-06-20"  # 分析日期
# ─────────────────────────────────────────────────

# ── 股票背景知识补充（注入给所有 Agent）────────────
# 用于补充公开数据/新闻中未能覆盖的重要业务背景
# 留空字符串则不注入，不影响框架正常运行
STOCK_EXTRA_CONTEXT = {
    "600707.SH": """
【彩虹股份核心业务背景 - 请务必在分析中纳入此信息】

公司主营：玻璃基板（液晶玻璃基板）、光伏玻璃、特种玻璃，隶属中国电子信息产业集团（CEC），是国内稀缺的液晶玻璃基板核心供应商。

【玻璃基板赛道 - 核心投资逻辑】
1. 玻璃基板是LCD面板的核心材料，占面板成本约15-20%，全球市场长期由美国康宁、日本旭硝子、日本电气硝子（NEG）三巨头垄断，中国市场严重依赖进口。
2. 彩虹股份是国内唯一实现G8.5代液晶玻璃基板量产的本土企业，打破了国际垄断，已供货TCL科技、京东方等国内面板龙头。
3. AI时代显示需求分化：OLED/MiniLED高端显示持续放量，玻璃基板规格不断升级（G10.5+），彩虹有望切入高世代基板市场。

【2026年5月重要催化剂】
- 玻璃基板板块5月21日集体高开涨停，市场关注国产替代加速逻辑。
- 京东方A宣布与康宁加深合作（5月21日），引发市场对玻璃基板国产化替代紧迫性的讨论，利好彩虹股份。
- 彩虹股份近5日（5月21日-5月26日）股价从约8元涨至11.88元，累计涨幅约+48%，成交量持续放大。

【财务现状与问题】
- 2025年全年营收约112.9亿元，净利润4.34亿元（净利率3.85%）
- 2026Q1净利润556万元，同比大幅下滑-98.28%（受价格压力和竞争加剧影响）
- 2024年净利润12.3亿元，2025年大幅下滑-64.7%，业绩趋势令人担忧
- ROE仅0.025%（2026Q1），盈利能力极弱
- 资产负债率约39%，财务结构尚可
- 现金流/净利润=9.65（CFOToNP），现金流健康
- 总股本358.8亿股，流通市值超400亿元（按当前价11.88元）

【国产替代进度与竞争格局】
- 玻璃基板G8.5代国产化率仍不足10%，进口替代空间巨大
- 彩虹G8.5代基板已量产，技术指标对标旭硝子，价格低约20-30%
- 主要风险：G8.5以上高世代基板技术仍在攻关中，短期难以替代康宁G10.5

【近期风险提示】
- 2026Q1业绩暴雷（净利润同比-98.28%）说明基本面仍承压
- 近期上涨主要为板块情绪驱动（玻璃基板概念炒作），业绩支撑不足
- 大股东咸阳城投4月23日解除部分质押，但仍有60.47%质押风险
- 短期涨幅过快（2周+48%），技术面RSI高达81.4，超买明显
- 流通市值超400亿，大市值股拉升需要持续资金入场
""",
    "000725.SZ": """
【京东方A核心业务背景 - 请务必在分析中纳入此信息】

公司主营：全球最大的显示面板制造商之一，主营液晶显示器（LCD）、有机发光二极管显示器（OLED）、Mini LED、柔性显示等各类显示模组，同时布局物联网解决方案和传感器业务。总部北京，2005年在深交所上市（000725.SZ）。

【显示面板赛道 - 核心投资逻辑】
1. 全球显示面板双寡头：京东方与TCL科技旗下华星光电构成中国显示面板的双寡头，在大尺寸LCD市场全球市占率合计超50%，韩国三星和LG已大幅退出LCD市场，中国企业主导全球液晶面板供给。
2. OLED高端化进程：京东方已向苹果供应OLED面板（iPhone 15/16系列），是苹果首家非韩系OLED供应商，打破三星/LG垄断，高端化路线加速。
3. AI+IoT新增量：边缘AI显示、车载显示（汽车高阶智能驾驶舱）、XR/MR设备面板是未来3-5年核心增量赛道。
4. Mini LED背光技术升级：用于高亮度/高对比度电视与专业显示，京东方在这一领域积极布局，与苹果Pro Display等高端产品对接。

【2026年5月重要事件】
- 5月21日：京东方宣布与美国康宁深化战略合作（玻璃基板领域），成为本轮显示面板+玻璃基板板块集体涨停的催化剂。
- 近5个交易日（5月21日-5月27日）股价从约4.26元快速拉升至5.72元，累计涨幅约+34%，成交量创近年新高（5月22日单日成交601亿元）。
- 5月21日涨停（+10.09%），5月22日再涨停（+10.02%），5月26日再涨停（+9.49%），三连板+近期强势整理形态。

【财务状况（2025年全年）】
- 营收：约2045亿元（全年），净利润约50亿元，净利率约2.46%
- ROE：4.38%（2025年全年，处于历史偏低水平）
- 净利润同比增长：+21.28%（2025年全年改善明显，2024年净利润约41.2亿元）
- 总股本373亿股，流通市值超2000亿元（当前价5.72元）
- 资产负债率约52.5%（偿债能力一般，但现金流健康）
- 现金流/净利润=9.71（CFOToNP极高，说明利润质量高，盈利转化为现金能力强）
- 流动比率1.40，速动比率1.13，财务稳健

【OLED进展（核心增长引擎）】
- 成都B7工厂（6代柔性OLED）：为苹果iPhone稳定供货，2025年开始规模量产
- 重庆B15工厂（8.6代OLED）：用于大尺寸OLED（iPad/笔记本），2026年量产爬坡
- 2025年OLED收入占比持续提升，预计2026年OLED毛利率高于LCD约10-15个百分点

【玻璃基板封装载板（Glass Substrate for Packaging）— 重要新兴赛道】
⚠️ 这是京东方与康宁合作的核心新方向，与传统"液晶玻璃基板"是完全不同的产品，请务必区分：

▶ 什么是玻璃基板封装载板（Glass Core Substrate）？
- 用于先进芯片封装（替代传统有机树脂基板PCB），是下一代AI芯片封装的关键材料
- 与英特尔、AMD、高通等合作的新型封装载板，要求极低CTE（热膨胀系数）、超高平整度（<1μm），只有专业玻璃企业才能生产
- 全球目前仅少数企业具备量产能力：康宁（Corning）、AGC（旭硝子）、日本电气硝子、肖特（SCHOTT）
- 玻璃封装基板相比传统有机基板优势：翘曲度更低（适合HBM堆叠）、布线更精细（L/S<1μm）、热稳定性更好、允许更高密度互连

▶ 京东方与康宁合作的4个领域（2026年5月21日签署备忘录）：
1. **玻璃封装基板**（Glass Substrate for IC Packaging）：AI芯片先进封装用，是最重要方向
2. **钙钛矿太阳能电池基板**：新能源领域
3. **玻璃中介层**（Glass Interposer）：2.5D封装用，替代硅中介层，成本更低
4. **汽车显示用特种玻璃**：车载超薄弯曲玻璃

▶ 为什么玻璃基板封装是AI时代的重大机遇？
- AI GPU（H100/H200/B200/B300）和HBM内存的高密度封装对基板要求越来越高，传统有机ABF基板已接近物理极限
- 英特尔已宣布2025-2026年将在高端处理器封装中引入玻璃基板（Intel 18A工艺配套）
- 台积电SoIC、三星I-Cube等先进封装路线也在评估玻璃中介层
- 玻璃基板单价远高于传统ABF基板（高10-20倍），市场空间巨大

▶ 京东方的潜在优势与挑战：
- 优势：具备超大面积玻璃加工能力（来自面板业务积累的G10.5线设备）、与康宁合作引入核心材料技术
- 挑战：玻璃封装基板技术壁垒极高，京东方目前仍处于研发/合作早期，量产时间表未明确
- 短期（1-2年）内贡献业绩有限，更多是主题/概念估值重塑

【CPO（共封装光学，Co-Packaged Optics）— 颠覆性技术趋势】
⚠️ CPO是AI数据中心互连革命，与京东方的关联是间接但重要的：

▶ 什么是CPO？
- CPO = 将光学收发器（Transceiver）直接封装到交换机芯片旁边，用光纤取代铜缆实现片间高速通信
- 相比传统可插拔光模块（Pluggable Optics）：能耗降低30-60%，带宽密度提升3-5倍，传输延迟极低
- CPO是应对AI数据中心"铜缆墙"问题的根本解决方案（10万+GPU的集群对互连带宽需求爆炸式增长）
- 英伟达、博通、英特尔、台积电、Marvell均已宣布CPO路线图，预计2025-2027年进入规模量产

▶ CPO的基板需求：玻璃基板是CPO的核心材料之一
- CPO需要在玻璃基板或硅光子平台上集成波导、光栅耦合器、电光调制器等光学元件
- **玻璃中介层（Glass Interposer）**：用于CPO中电光芯片的混合集成，要求极高精度光刻和通孔（TGV, Through-Glass Via）加工能力
- TGV（通孔玻璃）是CPO玻璃基板的核心技术，全球仅AGC、康宁、肖特等少数企业有商业化产品
- 京东方与康宁合作的"玻璃中介层"方向，正是切入CPO供应链的关键入口

▶ CPO与京东方的关联逻辑：
1. 直接关联：若京东方能借助康宁合作实现TGV玻璃中介层量产，将直接受益于CPO产业链
2. 间接关联：CPO推动AI数据中心规模扩张 → 算力需求增加 → 带动显示设备需求（监控/管理终端）
3. 显示+封装双赛道叙事：京东方本轮涨停的故事从"显示面板"升级为"AI基础设施材料供应商"

▶ CPO市场规模预测：
- 2025年全球CPO模块市场约5亿美元，2028年预计超过100亿美元（CAGR约150%）
- 数据中心光互连材料（含玻璃基板）是CPO产业链中增速最快的细分

【竞争与风险】
- 核心风险1：LCD面板价格周期性波动（2024年价格下行周期压力较大）
- 核心风险2：OLED大规模扩产需要持续大额资本开支，债务有所增加
- 核心风险3：苹果供应链集中度风险，苹果订单变动直接影响OLED产线利用率
- 核心风险4：玻璃基板封装和CPO玻璃中介层业务仍处早期，2026年贡献业绩有限，存在预期落空风险
- 竞争格局：国内TCL华星（CSOT）是最主要竞争对手，韩国三星在OLED和高端领域仍有技术优势
- 技术迭代风险：MicroOLED、Micro LED等下一代技术尚需攻关；玻璃基板封装竞争对手（AGC/肖特）实力强劲

【近期涨幅逻辑分析（修订版）】
- 与康宁合作（玻璃基板封装+CPO中介层）→ 估值重塑：从"显示面板龙头"升级为"AI基础设施材料供应商"
- 2025年财报净利润大幅增长 → 基本面改善支撑
- 苹果OLED订单放量预期 → 高端化叙事
- CPO+玻璃基板封装是市场给予的"期权价值"：若能落地量产，潜在市值空间远超当前估值
- 短线已有大幅涨幅（近7交易日+34%），技术面RSI高达87.56，超买明显，短线回调风险较大
- 综合来看：本轮上涨已不完全是情绪驱动，背后有实质性的产业趋势支撑，但节奏上需等待回调
""",
    "001270.SZ": """
【铖昌科技核心业务背景 - 请务必在分析中纳入此信息】

公司主营：射频/微波T/R（发射/接收）模块及相控阵天线系统，主要客户为中国军队（雷达、电子战、导弹制导）和部分民用航空雷达，是国内相控阵T/R组件核心民营供应商之一，2022年1月登陆深交所。

【主业赛道 - 核心投资逻辑】
1. T/R组件是有源相控阵雷达的核心部件（占整机成本40-60%），技术壁垒极高，国内供应商稀缺。相控阵技术正快速向陆基/海基/机载/星载全面扩展，军品需求长期稳健。
2. 公司技术优势：自研GaAs/GaN MMIC芯片+封装集成，实现T/R组件从芯片到模块全链国产化。是国内少数掌握Ka/Ku频段毫米波T/R组件量产能力的企业。
3. 防务电子下游需求：解放军新式相控阵雷达（歼-20火控、地面防空系统、反无人机系统）和卫星互联网（LEO）快速放量，T/R组件需求长期支撑。

【2025-2026财务状况】
- 2024年营收约5.3亿元，净利润约1.1亿元（净利率约20%）
- 2025年业绩出现下滑压力，受军品交付节奏影响，收入增速放缓
- 2026Q1业绩仍承压，市场担忧军品采购周期延迟
- 公司历史毛利率较高（约45-55%），是典型的高壁垒军工企业

【近期催化剂（2026年5月）】
- 军工电子板块随国防预算提升预期持续受到关注
- AI+低空经济+无人机防御系统需求加速，相控阵T/R组件迎来新应用场景
- 卫星互联网（"千帆星座"等LEO计划）加速推进，毫米波相控阵天线是核心部件

【竞争格局】
- 国内竞争对手：国睿科技、华测导航、铖昌科技、亚光科技等，但铖昌是纯民营、纯自研，稀缺性较强
- 军品客户集中度高，存在单一大客户依赖风险

【主要风险】
- 军品采购批次性强，收入和利润波动较大，不稳定
- 中小盘流动性有限，股价弹性大但波动风险高
- 估值历史上较高（PE 50-100x），对业绩兑现要求高
""",
    "600584.SH": """
【长电科技核心业务背景 - 请务必在分析中纳入此信息】

公司主营：半导体封装测试，全球第三大IC封测企业（仅次于日月光/安靠），收入约390亿元（2025年），在先进封装领域具备全面布局：2.5D/3D封装、Chiplet、Fan-Out、Flip Chip、SiP系统级封装等。

【先进封装赛道 - 核心逻辑】
1. 先进封装是在摩尔定律物理极限后，半导体性能提升的核心路径。台积电CoWoS、三星HBM均属此范畴。长电科技是国内唯一具备CoWoS类似"2.5D先进封装"量产能力的企业，对标台积电与日月光。
2. AI算力爆发直接拉动先进封装需求：AI GPU（H100/B200级别）和HBM内存均需大面积先进封装，单颗芯片封装成本是传统封装的5-10倍，量价齐升。
3. 国产算力芯片（华为昇腾、寒武纪、海光等）全部依赖国内封测企业，长电科技是华为最重要的封测合作伙伴之一。

【华为韬定律 - 2026年5月25日重大事件】
- 2026年5月25日，华为正式发布"韬定律"（Huawei's Tao's Law）：通过先进封装技术（Chiplet异构集成 + 3D堆叠）实现每18个月算力翻倍，宣称绕过光刻机限制实现算力持续提升。
- 韬定律的核心：不依赖制程缩小，而通过封装架构创新（多Die堆叠、光互联、存算一体）提升算力。
- 直接受益逻辑：韬定律路径要求大量先进封装产能支撑，长电科技作为华为核心封测合作伙伴，将直接受益于华为昇腾系列芯片（910C/910D）及未来Chiplet路线的封测需求激增。
- 华为910C已出货，采用CoWoS类先进封装，长电科技参与其中，2026下半年订单有望大幅放量。

【Chiplet异构集成 - 中期核心增量】
- Chiplet将多个小芯片（不同制程、不同功能）通过先进封装集成为一个系统，可绕开7nm/5nm制程限制，是中国芯片突围的关键战略。
- 国内主要Chiplet客户：华为（昇腾/鲲鹏）、寒武纪、龙芯、平头哥、飞腾等。
- 长电科技XDFOI（eXtreme Dimension Fan-Out Integration）技术是国内先进封装的旗舰产品，正在向2.5D/3D方向演进。

【2025年/2026Q1财务亮点】
- 2025年全年营收389亿元，净利润15.7亿元，净利率4.04%
- 2026Q1净利润2.89亿元，同比+42.74%（大幅改善）
- 毛利率14.15%（2025年），处于历史低位，随先进封装占比提升有望显著改善

【近期股价催化剂】
- 5月25日单日涨停（+10%），收80.17元
- 近5个交易日：从58元涨至80元，累计+38%，成交量持续放大
- 华为韬定律发布（2026-05-25）是本轮上涨核心催化剂

【竞争格局与护城河】
- 全球排名：封测行业第三（日月光/安靠/长电），市占率约10%
- 国内绝对龙头，华天科技、通富微电为主要竞争对手，但在先进封装技术差距较大
- 韩国三星/SK海力士的HBM先进封装受出口管制，国内AI需求必须用国内企业

【潜在风险】
- 传统封测（消费电子）利润率低，受手机/PC需求周期波动影响大
- 先进封装扩产需要大额资本开支，现金流压力较大
- 目前PE估值偏高（约80-100倍），需要业绩兑现支撑估值
- 短线已有大幅涨幅（近2周+50%），追高风险较大
""",
}
# ────────────────────────────────────────────────

# 查询股票中文名称
def get_stock_name(ticker: str) -> str:
    """通过 baostock 查询股票中文名称，失败则返回空字符串"""
    try:
        # 将 600406.SH → sh.600406，001270.SZ → sz.001270
        parts = ticker.split(".")
        if len(parts) == 2:
            bs_code = f"{parts[1].lower()}.{parts[0]}"
        else:
            return ""
        bs.login()
        rs = bs.query_stock_basic(code=bs_code)
        name = ""
        while rs.error_code == "0" and rs.next():
            row = rs.get_row_data()
            if len(row) >= 2:
                name = row[1]
                break
        bs.logout()
        return name
    except Exception:
        return ""

STOCK_NAME = get_stock_name(TICKER)

# ── 获取实时行情快照（必须在 patch 前执行，以便注入 Agent 上下文）──
print(f"\n{'='*60}")
print(f"📡 获取实时行情：{TICKER}")
print(f"{'='*60}")
REALTIME_SNAPSHOT = get_realtime_snapshot_for_analysis(TICKER)
print(REALTIME_SNAPSHOT)

# 获取实时行情结构化数据
_realtime_quotes = fetch_realtime_quote([TICKER])
REALTIME_QUOTE = _realtime_quotes.get(TICKER) if _realtime_quotes else None

# 构建注入 Agent 的实时价格文本
if REALTIME_QUOTE and REALTIME_QUOTE.get("price"):
    q = REALTIME_QUOTE
    _change_str = f"{q['change_pct']:+.2f}%" if q.get("change_pct") is not None else "N/A"
    _vol_str = f"{int(q['volume']):,}手/{q['amount']/1e8:.1f}亿元" if q.get("volume") and q.get("amount") else "N/A"
    REALTIME_CONTEXT = f"""
⚠️ 【实时行情 - 分析时刻 {q['date']} {q['time']}】
当前价格（TODAY LIVE）: {q['price']} 元（{_change_str}，今日实时数据）
今日开盘: {q['open']}  昨日收盘: {q['prev_close']}
今日最高: {q['high']}  今日最低: {q['low']}
成交量: {_vol_str}
买一/卖一: {q['bid']} / {q['ask']}

⚠️ 重要提示：上述为今日实时成交价格，baostock历史K线数据截至昨日（{q['prev_close']}元为昨收价）。
请以今日实时价格 {q['price']} 元作为当前价格基准进行分析，而非baostock返回的昨日收盘价。""".strip()
else:
    REALTIME_CONTEXT = ""
    print("⚠️ 实时行情获取失败，Agent将使用baostock历史数据（昨收价）进行分析")
# ─────────────────────────────────────────────────

# ── 将背景知识 + 实时行情注入 build_instrument_context ──────
# monkey-patch：在原有 ticker 上下文后附加实时行情 + STOCK_EXTRA_CONTEXT 中定义的补充信息
import tradingagents.agents.utils.agent_utils as _agent_utils

_original_build_instrument_context = _agent_utils.build_instrument_context

def _patched_build_instrument_context(ticker: str) -> str:
    base = _original_build_instrument_context(ticker)
    parts = [base]
    # 注入实时行情（仅对当前分析标的生效）
    if ticker == TICKER and REALTIME_CONTEXT:
        parts.append(REALTIME_CONTEXT)
    # 注入行业背景知识
    extra = STOCK_EXTRA_CONTEXT.get(ticker, "")
    if extra:
        parts.append(extra.strip())
    return "\n\n".join(parts)

_agent_utils.build_instrument_context = _patched_build_instrument_context

# 同步替换所有已经 import 了旧函数的 agent 模块
import tradingagents.agents.analysts.fundamentals_analyst as _fa
import tradingagents.agents.analysts.market_analyst as _ma
import tradingagents.agents.analysts.news_analyst as _na
import tradingagents.agents.analysts.social_media_analyst as _sa
import tradingagents.agents.managers.research_manager as _rm
import tradingagents.agents.managers.portfolio_manager as _pm
import tradingagents.agents.trader.trader as _tr

for _mod in [_fa, _ma, _na, _sa, _rm, _pm, _tr]:
    if hasattr(_mod, "build_instrument_context"):
        setattr(_mod, "build_instrument_context", _patched_build_instrument_context)
# ─────────────────────────────────────────────────

# 初始化
ta = TradingAgentsGraph(debug=True, config=config)

print(f"\n{'='*60}")
print(f"开始分析：{TICKER}  日期：{TRADE_DATE}")
print(f"{'='*60}\n")

final_state, decision = ta.propagate(TICKER, TRADE_DATE)

print("\n" + "="*60)
print("最终决策 / FINAL DECISION")
print("="*60)
print(decision)

# ── 生成 Markdown 报告 ───────────────────────────
import re as _re

def _clean(text: str) -> str:
    """清洗 LLM 输出：去除 <think>...</think> 推理过程、多余空行。"""
    if not isinstance(text, str):
        return text
    # 去除 <think>...</think>（支持多行、嵌套）
    text = _re.sub(r"<think>.*?</think>", "", text, flags=_re.DOTALL | _re.IGNORECASE)
    # 将连续 3+ 个空行压缩为 2 个
    text = _re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _similarity_ratio(a: str, b: str) -> float:
    """计算两段文本的相似度（0~1）。
    
    取较短文本中随机抽样的若干行，检查有多少比例的行出现在较长文本中，
    作为近似相似度。速度快、无需额外依赖。
    """
    if not a or not b:
        return 0.0
    lines_a = [l.strip() for l in a.splitlines() if len(l.strip()) > 20]
    lines_b = set(l.strip() for l in b.splitlines() if len(l.strip()) > 20)
    if not lines_a or not lines_b:
        return 0.0
    # 最多采样 40 行
    sample = lines_a[:40]
    matched = sum(1 for l in sample if l in lines_b)
    return matched / len(sample)

output_dir = Path(__file__).parent / "output"
output_dir.mkdir(exist_ok=True)

safe_ticker = TICKER.replace(".", "_").replace("/", "_")
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
# 文件名加入股票名称（如有）
name_part = f"_{STOCK_NAME}" if STOCK_NAME else ""
report_path = output_dir / f"{safe_ticker}{name_part}_{TRADE_DATE}_{timestamp}.md"

s = final_state  # 简写

# 提取各阶段内容并清洗
market_report        = _clean(s.get("market_report", "（无数据）"))
sentiment_report     = _clean(s.get("sentiment_report", "（无数据）"))
news_report          = _clean(s.get("news_report", "（无数据）"))
fundamentals_report  = _clean(s.get("fundamentals_report", "（无数据）"))
invest_debate        = s.get("investment_debate_state", {})
bull_history         = _clean(invest_debate.get("bull_history", "（无数据）"))
bear_history         = _clean(invest_debate.get("bear_history", "（无数据）"))
invest_judge         = _clean(invest_debate.get("judge_decision", "（无数据）"))
trader_plan          = _clean(s.get("trader_investment_plan", "（无数据）"))
risk_debate          = s.get("risk_debate_state", {})
aggressive_history   = _clean(risk_debate.get("aggressive_history", "（无数据）"))
conservative_history = _clean(risk_debate.get("conservative_history", "（无数据）"))
neutral_history      = _clean(risk_debate.get("neutral_history", "（无数据）"))
risk_judge           = _clean(risk_debate.get("judge_decision", "（无数据）"))
investment_plan      = _clean(s.get("investment_plan", "（无数据）"))
final_decision_raw   = _clean(s.get("final_trade_decision", "（无数据）"))

now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

# ── 三方投票决定最终 badge ────────────────────────────────────────────────
# 来源：
#   vote_pm    = Portfolio Manager 输出（process_signal 已提取单词）
#   vote_inv   = 多空辩论裁判裁决（invest_judge）
#   vote_risk  = 风险讨论裁判裁决（risk_judge）
# 分类规则：SELL/UNDERWEIGHT → -1；HOLD/NEUTRAL → 0；BUY/OVERWEIGHT → +1
# 最终取三票的多数方；平局时以 PM 投票结果为准。
# ────────────────────────────────────────────────────────────────────────

def _classify_vote(text: str) -> int:
    """将文本中的决策词映射为 -1 / 0 / +1。

    优先策略：
    1. 匹配 "Rating/Recommendation/Decision: <词>" 等显式标签行（避免正文提及干扰）
    2. 仅在无标签时才扫描全文（取第一个命中词）
    """
    # 匹配常见标签行：Rating / Recommendation / Decision
    # 支持前后 **加粗** 包裹，冒号或连字符分隔
    # 示例：**Rating**: Hold  /  **Recommendation**: Hold  /  Rating: **Buy**
    _label_re = _re.compile(
        r'\*{0,2}(?:rating|recommendation|decision)\*{0,2}\s*[:\-]\s*\*{0,2}(\w+)\*{0,2}',
        _re.IGNORECASE
    )
    for line in text.splitlines():
        m = _label_re.search(line)
        if m:
            word = m.group(1).upper()
            if word in ('SELL', 'UNDERWEIGHT'):
                return -1
            if word in ('BUY', 'OVERWEIGHT'):
                return 1
            if word in ('HOLD', 'NEUTRAL'):
                return 0

    # 无标签时逐行扫描，取第一个完整单词命中
    for line in text.splitlines():
        for token in _re.findall(r'\b\w+\b', line.upper()):
            if token in ('SELL', 'UNDERWEIGHT'):
                return -1
            if token in ('BUY', 'OVERWEIGHT'):
                return 1

    return 0  # 默认 HOLD

vote_pm   = _classify_vote(decision)
vote_inv  = _classify_vote(invest_judge)
vote_risk = _classify_vote(risk_judge)

vote_total = vote_pm + vote_inv + vote_risk

if vote_total > 0:
    consensus = "BUY"
elif vote_total < 0:
    consensus = "SELL"
else:
    # 平局：以 PM 为准
    if vote_pm > 0:
        consensus = "BUY"
    elif vote_pm < 0:
        consensus = "SELL"
    else:
        consensus = "HOLD"

print(f"\n📊 三方投票 → PM:{vote_pm:+d} 辩论裁判:{vote_inv:+d} 风险裁判:{vote_risk:+d} → 综合:{vote_total:+d} → {consensus}")

if consensus == "SELL":
    decision_badge = "🔴 **SELL（卖出）**"
elif consensus == "BUY":
    decision_badge = "🟢 **BUY（买入）**"
else:
    decision_badge = "🟡 **HOLD（持仓观望）**"

title_name = f"{STOCK_NAME}（{TICKER}）" if STOCK_NAME else TICKER

# ── 结论摘要区：去重检测 ──────────────────────────────────────────────
# LLM 有时会将相同内容输出到不同状态字段，导致报告中同一内容出现多次。
# 下面做三组相似度检测，决定摘要区是否展示某字段，以及详细区是否简化。
#
# 字段语义：
#   final_decision_raw  = Portfolio Manager 最终综合决策
#   invest_judge        = 多空辩论裁判裁决
#   investment_plan     = 风险顾问综合方案（仓位/止损/止盈/行动计划）
#   risk_judge          = 风险讨论裁判裁决
# ─────────────────────────────────────────────────────────────────────
_DEDUP_THRESHOLD = 0.55  # 相似度 ≥ 此值视为高度重复

# 检测1：investment_plan 是否与 invest_judge 高度重复
_plan_judge_sim = _similarity_ratio(investment_plan, invest_judge)
_plan_is_dup = _plan_judge_sim >= _DEDUP_THRESHOLD

# 检测2：risk_judge 是否与 final_decision_raw 高度重复
_risk_final_sim = _similarity_ratio(risk_judge, final_decision_raw)
_risk_is_dup = _risk_final_sim >= _DEDUP_THRESHOLD

# 检测3：invest_judge 是否与 final_decision_raw 高度重复
_judge_final_sim = _similarity_ratio(invest_judge, final_decision_raw)
_judge_is_dup = _judge_final_sim >= _DEDUP_THRESHOLD

print(f"\n📊 去重检测 → investment_plan≈invest_judge: {_plan_judge_sim:.0%}({'重复，跳过' if _plan_is_dup else '保留'})"
      f"  risk_judge≈final_decision: {_risk_final_sim:.0%}({'重复，简化' if _risk_is_dup else '保留'})"
      f"  invest_judge≈final_decision: {_judge_final_sim:.0%}({'重复，简化' if _judge_is_dup else '保留'})")

# ── 构建摘要区（去重后） ──────────────────────────────────────────────
# 规则：
#  ① 顶部"最终决策"：始终展示 final_decision_raw
#  ② "多空辩论裁决"：若 invest_judge 与 final_decision_raw 高度重复，则跳过；否则展示
#  ③ "风险管理方案"：若 investment_plan 与 invest_judge 高度重复，则跳过；否则展示
# ─────────────────────────────────────────────────────────────────────
_summary_sections = []

if not _judge_is_dup:
    _summary_sections.append(
        "### 多空辩论裁决\n\n" + invest_judge + "\n\n---"
    )

if not _plan_is_dup:
    _summary_sections.append(
        "### 风险管理方案\n\n" + investment_plan + "\n\n---"
    )

_summary_block = ("\n\n" + "\n\n".join(_summary_sections)) if _summary_sections else ""

# ── 构建详细区 "风险讨论裁决" 节（去重后） ────────────────────────────
# 若 risk_judge 与 final_decision_raw 高度重复，仅展示简短提示；否则完整展示
if _risk_is_dup:
    _risk_judge_block = (
        "> 风险讨论裁决内容与顶部【最终决策】高度一致，已折叠。"
        " 请参阅报告顶部「⚡ 结论摘要 → 最终决策」章节。"
    )
else:
    _risk_judge_block = risk_judge

# ── 目录编号（固定，无论去重与否详细区章节编号不变）────────────────────
_toc = """\
1. [技术面分析](#1-技术面分析)
2. [新闻情绪分析](#2-新闻情绪分析)
3. [社交媒体情绪](#3-社交媒体情绪)
4. [基本面分析](#4-基本面分析)
5. [多空辩论 — 多头论点](#5-多空辩论--多头论点)
6. [多空辩论 — 审慎顾问论点](#6-多空辩论--审慎顾问论点)
7. [交易员初步方案](#7-交易员初步方案)
8. [风险讨论 — 成长型顾问](#8-风险讨论--成长型顾问)
9. [风险讨论 — 稳健型顾问](#9-风险讨论--稳健型顾问)
10. [风险讨论 — 均衡型顾问](#10-风险讨论--均衡型顾问)
11. [风险讨论裁决](#11-风险讨论裁决)"""

_name_meta = ("  ｜  **股票名称**：" + STOCK_NAME) if STOCK_NAME else ""

md_content = f"""# {title_name} 投资分析报告

> **股票代码**：{TICKER}{_name_meta} ｜ **分析日期**：{TRADE_DATE} ｜ **生成时间**：{now_str}

---

## 📡 实时行情（分析时刻）

{REALTIME_SNAPSHOT}

---

## ⚡ 结论摘要

### 最终决策：{decision_badge}

{final_decision_raw}

---
{_summary_block}

## 📋 目录（详细分析过程）

{_toc}

---

## 1. 技术面分析

{market_report}

---

## 2. 新闻情绪分析

{news_report}

---

## 3. 社交媒体情绪

{sentiment_report}

---

## 4. 基本面分析

{fundamentals_report}

---

## 5. 多空辩论 — 多头论点

{bull_history}

---

## 6. 多空辩论 — 审慎顾问论点

{bear_history}

---

## 7. 交易员初步方案

{trader_plan}

---

## 8. 风险讨论 — 成长型顾问

{aggressive_history}

---

## 9. 风险讨论 — 稳健型顾问

{conservative_history}

---

## 10. 风险讨论 — 均衡型顾问

{neutral_history}

---

## 11. 风险讨论裁决

{_risk_judge_block}

---

*本报告由 TradingAgents 多智能体框架自动生成，仅供参考，不构成投资建议。投资有风险，入市需谨慎。*
"""

with open(report_path, "w", encoding="utf-8") as f:
    f.write(md_content)

print(f"\n{'='*60}")
print(f"📄 分析报告已保存至：{report_path}")
print(f"{'='*60}\n")
