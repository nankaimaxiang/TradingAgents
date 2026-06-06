

def create_neutral_debator(llm):
    def neutral_node(state) -> dict:
        risk_debate_state = state["risk_debate_state"]
        history = risk_debate_state.get("history", "")
        neutral_history = risk_debate_state.get("neutral_history", "")

        current_aggressive_response = risk_debate_state.get("current_aggressive_response", "")
        current_conservative_response = risk_debate_state.get("current_conservative_response", "")

        market_research_report = state["market_report"]
        sentiment_report = state["sentiment_report"]
        news_report = state["news_report"]
        fundamentals_report = state["fundamentals_report"]

        trader_decision = state["trader_investment_plan"]

        prompt = f"""你是一位均衡型投资顾问，职责是在投资讨论中提供客观、全面的分析意见，帮助团队在收益潜力与管理质量之间找到合理平衡点。请用中文回答。

以下是交易员当前的投资计划，请对其进行评估：

{trader_decision}

你的任务是对成长型顾问和稳健型顾问的观点进行均衡分析，指出各方可能过于乐观或过于保守的地方，并提出更具实操性的综合建议。你需要基于以下数据资料进行分析：

市场技术分析报告：{market_research_report}
市场情绪与舆情报告：{sentiment_report}
近期重要资讯：{news_report}
公司基本面报告：{fundamentals_report}
本次讨论记录：{history}
成长型顾问的最新观点：{current_aggressive_response}
稳健型顾问的最新观点：{current_conservative_response}

请重点提供：合理价位评估、具体可操作的仓位管理建议、重要观察指标和入场条件设置。请以对话方式发言，不要使用特殊格式。"""

        response = llm.invoke(prompt)

        argument = f"均衡型顾问: {response.content}"

        new_risk_debate_state = {
            "history": history + "\n" + argument,
            "aggressive_history": risk_debate_state.get("aggressive_history", ""),
            "conservative_history": risk_debate_state.get("conservative_history", ""),
            "neutral_history": neutral_history + "\n" + argument,
            "latest_speaker": "Neutral",
            "current_aggressive_response": risk_debate_state.get(
                "current_aggressive_response", ""
            ),
            "current_conservative_response": risk_debate_state.get("current_conservative_response", ""),
            "current_neutral_response": argument,
            "count": risk_debate_state["count"] + 1,
        }

        return {"risk_debate_state": new_risk_debate_state}

    return neutral_node
