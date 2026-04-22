"""Mock LLM 提供商 - 用于测试和演示"""

from .base_provider import BaseLLMProvider


class MockLLMProvider(BaseLLMProvider):
    """Mock LLM 提供商，返回预设的模拟结果"""
    
    async def analyze(self, prompt: str, system_role: str = "You are a helpful assistant.") -> str:
        """
        根据 prompt 内容返回不同的 Mock 结果
        
        Args:
            prompt: 用户输入的提示词
            system_role: 系统角色设定（Mock 模式下不使用）
            
        Returns:
            模拟的分析结果
        """
        # 根据 prompt 内容简单返回不同的 Mock 结果
        if "财务" in prompt or "financial" in prompt.lower():
            return "【Mock 基本面分析】\n该公司营收稳步增长，净利润同比上升 15%，显示出良好的盈利能力。PE 估值处于历史低位，具有较高的安全边际。"
        elif "技术" in prompt or "technical" in prompt.lower():
            return "【Mock 技术面分析】\n股价站上 60 日均线，MACD 出现金叉，短期趋势向好。RSI 指标未超买，仍有上涨空间。"
        elif "股东" in prompt or "holder" in prompt.lower():
            return "【Mock 资金面分析】\n机构持股比例增加，显示主力资金正在流入。前十大股东中新增两家社保基金。"
        elif "综合" in prompt or "summary" in prompt.lower():
            return "【Mock 综合投资建议】\n**综合评分：8.5/10**\n\n综合基本面和技术面分析，该股具备中长期投资价值。建议在回调时分批买入。\n\n**风险提示：** 宏观经济波动可能影响消费需求。"
        else:
            return "【Mock 分析结果】\n这是一个模拟的分析结果。"

    async def analyze_stream(self, prompt: str, system_role: str = "You are a helpful assistant."):
        """
        Mock 流式分析
        
        Args:
            prompt: 用户输入的提示词
            system_role: 系统角色设定
            
        Yields:
            模拟的分析结果片段
        """
        import asyncio
        
        # 获取完整的 Mock 响应
        full_response = await self.analyze(prompt, system_role)
        
        # 模拟流式输出，按字符或小片段返回
        chunk_size = 5
        for i in range(0, len(full_response), chunk_size):
            yield full_response[i:i+chunk_size]
            await asyncio.sleep(0.05) # 模拟网络延迟
