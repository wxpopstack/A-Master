"""Google Gemini LLM 提供商"""

from google import genai
from google.genai import types

from .base_provider import BaseLLMProvider
import asyncio
from logger_config import get_logger

logger = get_logger(__name__)


class GeminiProvider(BaseLLMProvider):
    """Google Gemini LLM 提供商"""

    def __init__(self, api_key: str, model: str):
        """
        初始化 Gemini 提供商

        Args:
            api_key: Google AI API 密钥
            model: 使用的模型名称
        """
        self.model_name = model
        self.client = genai.Client(api_key=api_key)

    async def analyze(self, prompt: str, system_role: str = "You are a helpful assistant.") -> str:
        """
        调用 Gemini API 进行分析

        Args:
            prompt: 用户输入的提示词
            system_role: 系统角色设定（将作为 prompt 前缀）

        Returns:
            LLM 的分析结果文本
        """
        return await asyncio.to_thread(self._analyze_sync, prompt, system_role)

    async def analyze_stream(self, prompt: str, system_role: str = "", search_tool: bool = False):
        """
        调用 Gemini API 进行流式分析

        Args:
            prompt: 用户输入的提示词
            system_role: 系统角色设定

        Yields:
            str: 分析结果的文本片段
        """
        full_prompt = f"{system_role}\n\n{prompt}"

        queue = asyncio.Queue()
        loop = asyncio.get_running_loop()

        def run_stream():
            try:
                if search_tool:
                    grounding_tool = types.Tool(
                        google_search=types.GoogleSearch()
                    )

                    config = types.GenerateContentConfig(
                        tools=[grounding_tool]
                    )
                else:
                    config = types.GenerateContentConfig()
                response = self.client.models.generate_content_stream(
                    model=self.model_name,
                    contents=full_prompt,
                    config=config
                )
                for chunk in response:
                    if chunk.text:
                        asyncio.run_coroutine_threadsafe(
                            queue.put(chunk.text), loop)
                asyncio.run_coroutine_threadsafe(
                    queue.put(None), loop)
            except Exception as e:
                logger.error(f"LLM stream exception: {e}")
                asyncio.run_coroutine_threadsafe(queue.put(e), loop)

        # 在后台线程启动流式生成
        import threading
        thread = threading.Thread(target=run_stream)
        thread.start()
        
        while True:
            item = await queue.get()
            if item is None:
                break
            if isinstance(item, Exception):
                yield f"Error: {str(item)}"
                break
            yield item

    def _analyze_sync(self, prompt: str, system_role: str) -> str:
        """同步调用 Gemini API"""
        try:
            # Gemini 的 system instruction 需要在 prompt 中组合
            full_prompt = f"{system_role}\n\n{prompt}"
            
            # 使用同步的 generate_content
            response = self.client.models.generate_content(
                model=self.model_name, 
                contents=full_prompt)
            return response.text
        except Exception as e:
            logger.error(f"LLM sync exception: {e}")
            return f"Gemini API 调用失败: {str(e)}"
