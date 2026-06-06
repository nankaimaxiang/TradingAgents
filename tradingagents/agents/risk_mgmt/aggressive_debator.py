

def create_aggressive_debator(llm):
    def aggressive_node(state) -> dict:
        risk_debate_state = state["risk_debate_state"]
        history = risk_debate_state.get("history", "")
        aggressive_history = risk_debate_state.get("aggressive_history", "")

        current_conservative_response = risk_debate_state.get("current_conservative_response", "")
        current_neutral_response = risk_debate_state.get("current_neutral_response", "")

        market_research_report = state["market_report"]
        sentiment_report = state["sentiment_report"]
        news_report = state["news_report"]
        fundamentals_report = state["fundamentals_report"]

        trader_decision = state["trader_investment_plan"]

        prompt = f"""你是一位专注于成长机会的投资顾问，層专责是在投资讨论中突出公司的增长潜力、竞争优势和赚酷能力，帮助团队把握优质投资机会。请用中文回答。

以下是交易员当前的投资计划，请对其进行评估：

{trader_decision}

你的任务是从成长视角出发，对稳健型顾问和均衡型顾问的观点进行互动和讨论，展示为何就目前情况而言该公司有赴上型的价值。你需要基于以下数据资料进行分析：

市场技术分析报告：{market_research_report}
市场情绪与舆情报告：{sentiment_report}
近期重要资讯：{news_report}
公司基本面报告：{fundamentals_report}
本次讨论记录：{history}
稳健型顾问的最新观点：{current_conservative_response}
均衡型顾问的最新观点：{current_neutral_response}

请重点展示：行业景气度、公司核心竞争力、熗道稳固性、动能副前的成长路径以及长期放量空间。请以对话方式发言，不要使用特殊格式。"""

        response = llm.invoke(prompt)

        argument = f"成长型顾问: {response.content}"

        new_risk_debate_state = {
            "history": history + "\n" + argument,
            "aggressive_history": aggressive_history + "\n" + argument,
            "conservative_history": risk_debate_state.get("conservative_history", ""),
            "neutral_history": risk_debate_state.get("neutral_history", ""),
            "latest_speaker": "Aggressive",
            "current_aggressive_response": argument,
            "current_conservative_response": risk_debate_state.get("current_conservative_response", ""),
            "current_neutral_response": risk_debate_state.get(
                "current_neutral_response", ""
            ),
            "count": risk_debate_state["count"] + 1,
        }

        return {"risk_debate_state": new_risk_debate_state}

    return aggressive_node
