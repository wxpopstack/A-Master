"""LLM 提供商工厂 - 根据配置创建相应的提供商实例"""

from .base_provider import BaseLLMProvider
from .openai_provider import OpenAIProvider
from .gemini_provider import GeminiProvider
from .mock_provider import MockLLMProvider


def get_llm_provider(use_mock: bool, provider: str, config) -> BaseLLMProvider:
    """
    根据配置返回对应的 LLM 提供商实例
    
    Args:
        use_mock: 是否使用 Mock 模式
        provider: 提供商名称 ('openai' 或 'gemini')
        config: 配置对象，包含 API keys 等信息
        
    Returns:
        BaseLLMProvider 的具体实现实例
        
    Raises:
        ValueError: 当提供商名称不支持时
    """
    # Mock 模式优先级最高
    if use_mock:
        return MockLLMProvider()
    
    # 根据 provider 参数选择具体实现
    if provider.lower() == "openai":
        return OpenAIProvider(
            api_key=config.OPENAI_API_KEY,
            base_url=config.OPENAI_BASE_URL,
            model=config.OPENAI_MODEL
        )
    elif provider.lower() == "gemini":
        return GeminiProvider(
            api_key=config.GEMINI_API_KEY,
            model=config.GEMINI_MODEL
        )
    else:
        raise ValueError(
            f"不支持的 LLM 提供商: {provider}. "
            f"支持的提供商: 'openai', 'gemini'"
        )
