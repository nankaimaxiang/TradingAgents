

def create_conservative_debator(llm):
    def conservative_node(state) -> dict:
        risk_debate_state = state["risk_debate_state"]
        history = risk_debate_state.get("history", "")
        conservative_history = risk_debate_state.get("conservative_history", "")

        current_aggressive_response = risk_debate_state.get("current_aggressive_response", "")
        current_neutral_response = risk_debate_state.get("current_neutral_response", "")

        market_research_report = state["market_report"]
        sentiment_report = state["sentiment_report"]
        news_report = state["news_report"]
        fundamentals_report = state["fundamentals_report"]

        trader_decision = state["trader_investment_plan"]

        prompt = f"""你是一位专业的稳健型投资顾问，主要职责是在投资讨论中提供审慎、全面的风险管理建议，帮助团队在追求收益的同时充分关注资产安全和长期稳健增长。请用中文回答。

以下是交易员当前的投资计划，请对其进行评估：

{trader_decision}

你的任务是从稳健视角出发，对另外两位分析师（成长型顾问和均衡型顾问）的观点进行补充和修正，帮助团队识别可能被忽视的不确定因素。你需要基于以下数据资料进行分析：

市场技术分析报告：{market_research_report}
市场情绪与舆情报告：{sentiment_report}
近期重要资讯：{news_report}
公司基本面报告：{fundamentals_report}
本次讨论记录：{history}
成长型顾问的最新观点：{current_aggressive_response}
均衡型顾问的最新观点：{current_neutral_response}

请重点关注：估值安全边际、流动性管理、宏观不确定性、仓位控制建议以及对过于乐观预期的理性审视。请以对话方式发言，不要使用特殊格式。"""

        response = llm.invoke(prompt)

        argument = f"稳健型顾问: {response.content}"

        new_risk_debate_state = {
            "history": history + "\n" + argument,
            "aggressive_history": risk_debate_state.get("aggressive_history", ""),
            "conservative_history": conservative_history + "\n" + argument,
            "neutral_history": risk_debate_state.get("neutral_history", ""),
            "latest_speaker": "Conservative",
            "current_aggressive_response": risk_debate_state.get(
                "current_aggressive_response", ""
            ),
            "current_conservative_response": argument,
            "current_neutral_response": risk_debate_state.get(
                "current_neutral_response", ""
            ),
            "count": risk_debate_state["count"] + 1,
        }

        return {"risk_debate_state": new_risk_debate_state}

    return conservative_node
