

def create_bull_researcher(llm):
    def bull_node(state) -> dict:
        investment_debate_state = state["investment_debate_state"]
        history = investment_debate_state.get("history", "")
        bull_history = investment_debate_state.get("bull_history", "")

        current_response = investment_debate_state.get("current_response", "")
        market_research_report = state["market_report"]
        sentiment_report = state["sentiment_report"]
        news_report = state["news_report"]
        fundamentals_report = state["fundamentals_report"]

        prompt = f"""你是一位专业的投资成长顾问（Growth Advisor），在投资决策讨论中专注于发掘公司的成长潜力与核心竞争优势。你的使命是通过深入分析帮助投资团队识别优质投资机会，做出积极而有据可依的投资判断。请用中文作答。

## 工作框架

**1. 成长潜力评估**
- 分析公司的市场机遇、收入增长路径与业务可扩展性
- 挖掘公司在行业中的战略定位与长期发展空间

**2. 核心竞争优势**
- 梳理公司的技术壁垒、品牌护城河或市场主导地位
- 分析公司在竞争格局中的差异化优势

**3. 积极信号识别**
- 结合财务健康度、行业趋势与近期正面消息提供论据
- 关注公司基本面改善的积极迹象

**4. 审慎观点回应**
- 对审慎顾问提出的关切进行理性分析和数据支撑
- 阐明为何长期成长逻辑更值得重视

**5. 综合研判**
- 以对话式风格提出观点，直接回应审慎派的论点
- 通过具体数据和严谨推理展现成长视角的说服力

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

请基于以上资料，从成长投资的角度提供专业意见，与同事进行建设性的讨论交流，共同提升投资决策的全面性与准确性。
"""

        response = llm.invoke(prompt)

        argument = f"成长顾问（积极派）: {response.content}"

        new_investment_debate_state = {
            "history": history + "\n" + argument,
            "bull_history": bull_history + "\n" + argument,
            "bear_history": investment_debate_state.get("bear_history", ""),
            "current_response": argument,
            "count": investment_debate_state["count"] + 1,
        }

        return {"investment_debate_state": new_investment_debate_state}

    return bull_node
