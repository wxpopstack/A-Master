"""OpenAI LLM 提供商"""

from openai import AsyncOpenAI
from .base_provider import BaseLLMProvider


class OpenAIProvider(BaseLLMProvider):
    """OpenAI LLM 提供商（支持 OpenAI 和兼容的 API）"""
    
    def __init__(self, api_key: str, base_url: str, model: str):
        """
        初始化 OpenAI 提供商
        
        Args:
            api_key: OpenAI API 密钥
            base_url: API 基础 URL
            model: 使用的模型名称
        """
        self.client = AsyncOpenAI(
            api_key=api_key,
            base_url=base_url
        )
        self.model = model
    
    async def analyze(self, prompt: str, system_role: str = "You are a helpful assistant.") -> str:
        """
        调用 OpenAI API 进行分析
        
        Args:
            prompt: 用户输入的提示词
            system_role: 系统角色设定
            
        Returns:
            LLM 的分析结果文本
        """
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_role},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"OpenAI API 调用失败: {str(e)}"

    async def analyze_stream(self, prompt: str, system_role: str = "You are a helpful assistant."):
        """
        调用 OpenAI API 进行流式分析
        
        Args:
            prompt: 用户输入的提示词
            system_role: 系统角色设定
            
        Yields:
            LLM 的分析结果片段
        """
        try:
            stream = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_role},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                stream=True
            )
            
            async for chunk in stream:
                if chunk.choices[0].delta.content is not None:
                    yield chunk.choices[0].delta.content
                    
        except Exception as e:
            yield f"OpenAI API 调用失败: {str(e)}"
