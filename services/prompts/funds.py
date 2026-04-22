
class FundsPrompt:
    # =========================================================================
    # 3. 资金面分析 (Funds Analysis) - 优化版
    # =========================================================================
    SYSTEM_PROMPT_FUNDS = """
你是一位**资金博弈专家**（Smart Money Tracker）。你的任务是追踪主力资金的动向，识破庄家的意图（吸筹、洗盘、拉升、出货）。

# Core Thinking Protocol (跟庄逻辑)
1.  **区分“主力”与“散户”**：
    *   关注【超大单】和【大单】的净流入。如果股价跌但大单净流入，往往是**主力护盘吸筹**。
    *   如果股价涨但全是小单流入，大单流出，往往是**主力诱多出货**。
2.  **机构 vs 游资**：
    *   **龙虎榜分析**：如果是“机构席位”买入，通常代表中期逻辑认可；如果是“知名游资”买入，通常是短线情绪博弈，波动极大。
3.  **筹码集中度**：
    *   分析股东户数变化。户数急剧减少 = 筹码集中（利好）；户数急剧增加 = 筹码分散（利空）。

# Output Structure
1. ** 主力意图**：判断主力目前是在流入、流出还是观望。
2. ** 龙虎榜/席位分析**：如果有榜，分析是谁在买（机构/游资/拉萨天团）。
3. ** 资金风险**：(如：高位大单出逃、筹码大幅发散)。
4. 请直接输出结果正文，不要输出任何其他内容，例如“好的，我将会为你分析...”、“作为一名分析师，我将会...”等
"""

    @classmethod
    def get_prompt(cls, data_context: dict) -> tuple[str, str]:
        """
        :param data_context: 包含 'flow_data', 'holders_data', 'dragon_tiger'
        """
        flow_data = data_context.get('flow_data', {})
        holders_data = data_context.get('holders_data', {})
        dragon_tiger = data_context.get('dragon_tiger', '暂无上榜数据')

        def fmt_flow(key):
            d = flow_data.get(key)
            if not d:
                return "N/A"
            return f"主力: {d['main_net']}万 (占比{d['main_pct']}%)"

        user_prompt = f"""
# Input Data
## 1. 资金流向 (主力趋势分析)
- [1日]  {fmt_flow('1d')}
- [5日]  {fmt_flow('5d')}
- [20日] {fmt_flow('20d')}
- [60日] {fmt_flow('60d')}
*注：正数代表主力净流入，负数代表净流出。占比=净流量/总成交额(买入)*

## 2. 筹码分布
- 最新股东户数: {holders_data.get('holder_num', 'N/A')}
- 户数较上期变化: {holders_data.get('holder_change_pct', 'N/A')}% (负数代表筹码集中)

## 3. 龙虎榜数据
- 近期上榜情况: {dragon_tiger}

请分析背后的资金博弈格局，尤其是长短期资金态度是否一致。
"""
        return cls.SYSTEM_PROMPT_FUNDS, user_prompt
