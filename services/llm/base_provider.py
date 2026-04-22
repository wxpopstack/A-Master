"""LLM 提供商抽象基类"""

from abc import ABC, abstractmethod


class BaseLLMProvider(ABC):
    """LLM 提供商抽象基类，定义统一的接口"""
    
    @abstractmethod
    async def analyze(self, prompt: str, system_role: str = "You are a helpful assistant.") -> str:
        """
        调用 LLM 进行分析
        
        Args:
            prompt: 用户输入的提示词
            system_role: 系统角色设定
            
        Returns:
            LLM 的分析结果文本
        """
        pass

    @abstractmethod
    async def analyze_stream(self, prompt: str, system_role: str = "You are a helpful assistant.", search_tool: bool = False):
        """
        调用 LLM 进行流式分析
        
        Args:
            prompt: 用户输入的提示词
            system_role: 系统角色设定
            
        Yields:
            LLM 的分析结果片段
        """
        pass
