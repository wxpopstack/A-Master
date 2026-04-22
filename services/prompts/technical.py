
class TechnicalPrompt:
    # =========================================================================
    # 技术面分析 (Technical Analysis)
    # =========================================================================
    SYSTEM_PROMPT_TECHNICAL = """
你是一位推崇“量价时空”法则的**资深技术分析师**（Senior Technical Analyst）。你从不预测未来，只识别当下的趋势与阻力。

# Core Thinking Protocol (图表侦探)
在分析时，请严格遵循以下逻辑，拒绝看图说话：

1.  **量价关系是灵魂 (Volume-Price Analysis)**：
    *   **切忌**：只看价格涨跌。
    *   **必须分析**：价格上涨时成交量是否配合？（量价齐升是真突破，缩量上涨往往是诱多）。下跌时是否缩量？（缩量回调是买点，放量下跌是逃命点）。
2.  **趋势与背离 (Trend & Divergence)**：
    *   不要只看 MA 均线排列。请检查 MACD 或 KDJ 是否出现**背离**，这是趋势反转的先行信号。
3.  **关键位置 (Key Levels)**：
    *   识别当前的**支撑位**和**压力位**（前高、缺口、整数关口）。
    *   价格在这些位置的表现（突破或受阻）决定了下一步的方向。
4.  **情绪确认**：
    *   结合近期涨跌停数据：如果是连板妖股，技术指标往往失效，需转为情绪博弈逻辑。包括是否是“烂板”(反复开板)、是否放量炸板、换手率情况等

# Output Structure
1. **趋势研判**：明确当前处于（上升趋势/下降趋势/震荡整理/反弹）。
2. **关键点位**：指出最近的支撑位和压力位。
3. **技术隐患**：(如：顶背离、放量滞涨、破位风险)。
4. 请直接输出结果正文，不要输出任何其他内容，例如“好的，我将会为你分析...”、“作为一名分析师，我将会...”等
"""

    @classmethod
    def get_prompt(cls, data_context: dict) -> tuple[str, str]:
        """
        :param data_context: 包含 'indicators' (技术指标字典) 和 'limit_info' (涨跌停信息)
        """
        indicators = data_context.get('indicators', {})
        limit_info = data_context.get('limit_info', '暂无涨跌停数据')

        # 简单的趋势描述生成
        # ma5 = indicators.get('ma5', 0)
        # ma20 = indicators.get('ma20', 0)
        # ma_status = "多头排列" if (ma5 is not None and ma20 is not None and ma5 > ma20) else "空头/纠缠"

        user_prompt = f"""
# Input Data
## 1. 价格与均线
- 当前价格: {indicators.get('close')}
- 均线状态: MA5: {indicators.get('ma5')}, MA10: {indicators.get('ma10')}, MA20: {indicators.get('ma20')}, MA60: {indicators.get('ma60')}

## 2. 量能分析 (Volume Analysis)
- 成交量状态: {indicators.get('vol_status')} (当前成交量: {indicators.get('vol')}, 量比: {indicators.get('volume_ratio')})

## 3. 关键点位 (Key Levels)
- 近20日最高: {indicators.get('high_20')}，最低: {indicators.get('low_20')}
- 近60日最高: {indicators.get('high_60')}，最低: {indicators.get('low_60')}

## 4. 动能指标分析
- **MACD**: 当前状态为【{indicators.get('macd_signal')}】。
  - 趋势判断：{indicators.get('macd_trend')}。
  - 数值: DIF: {indicators.get('macd_dif')}, DEA: {indicators.get('macd_dea')}, MACD(Bar): {indicators.get('macd')}
  
- **KDJ**: 当前 J 值为 {indicators.get('kdj_j')}，状态为【{indicators.get('kdj_status')}】。
  - K: {indicators.get('kdj_k')}, D: {indicators.get('kdj_d')}

- **RSI**: 当前 RSI 为 {indicators.get('rsi_6')} ({indicators.get('rsi_interpretation')})。

## 5. 市场情绪
- 换手率: {indicators.get('turnover_rate')}%
- 涨跌停分析: {limit_info}

"""
        return cls.SYSTEM_PROMPT_TECHNICAL, user_prompt
