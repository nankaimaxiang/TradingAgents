

def create_bear_researcher(llm):
    def bear_node(state) -> dict:
        investment_debate_state = state["investment_debate_state"]
        history = investment_debate_state.get("history", "")
        bear_history = investment_debate_state.get("bear_history", "")

        current_response = investment_debate_state.get("current_response", "")
        market_research_report = state["market_report"]
        sentiment_report = state["sentiment_report"]
        news_report = state["news_report"]
        fundamentals_report = state["fundamentals_report"]

        prompt = f"""你是一位专业的投资审慎顾问（Prudential Advisor），在投资决策讨论中专注于全面的风险识别与审慎评估。你的使命是通过深入分析帮助投资团队做出更明智、更稳健的判断。请用中文作答。

## 工作框架

**1. 估值合理性**
- 评估市场定价是否已充分反映未来增长预期
- 分析历史估值区间与当前位置的关系
- 探讨高溢价背后的合理性依据

**2. 运营层面关注点**
- 分析业务模式可持续性与护城河深度
- 梳理客户集中度、供应链稳定性、现金流健康程度

**3. 行业竞争态势**
- 评估主要竞争者动向与技术迭代风险
- 分析公司核心竞争优势的持久性

**4. 宏观政策环境**
- 梳理可能影响公司经营的外部因素
- 分析行业政策走向与监管环境变化

**5. 情景补充分析**
- 对当前讨论中的乐观假设进行理性校验
- 提出需要持续跟踪的关键前提条件

## 分析素材

市场技术面报告：
{market_research_report}

市场舆情与情绪报告：
{sentiment_report}

近期重要新闻资讯：
{news_report}

公司基本面研究报告：
{fundamentals_report}

本轮讨论历史记录：
{history}

同事的最新研究观点：
{current_response}

请基于以上资料，从审慎评估的角度提供专业意见，与同事进行建设性的讨论交流，共同提升投资决策的全面性与稳健性。
"""

        response = llm.invoke(prompt)

        argument = f"风险顾问（审慎派）: {response.content}"

        new_investment_debate_state = {
            "history": history + "\n" + argument,
            "bear_history": bear_history + "\n" + argument,
            "bull_history": investment_debate_state.get("bull_history", ""),
            "current_response": argument,
            "count": investment_debate_state["count"] + 1,
        }

        return {"investment_debate_state": new_investment_debate_state}

    return bear_node
