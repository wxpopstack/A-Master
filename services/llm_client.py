"""LLM 客户端 - 使用工厂模式支持多种 LLM 提供商"""

from .llm.provider_factory import get_llm_provider
from config import settings
from logger_config import get_logger
import time

logger = get_logger(__name__)


class LLMClient:
    """LLM 客户端，统一的 LLM 调用接口"""
    
    def __init__(self):
        """初始化 LLM 客户端，根据配置自动选择提供商"""
        logger.info(f"初始化 LLMClient - Provider: {settings.LLM_PROVIDER}, Mock: {settings.USE_MOCK_LLM}")
        self.provider = get_llm_provider(
            use_mock=settings.USE_MOCK_LLM,
            provider=settings.LLM_PROVIDER,
            config=settings
        )

    async def analyze(self, prompt: str, system_role: str = "You are a helpful financial analyst.", stock_code: str = None, diagnosis_type: str = None):
        """
        调用 LLM 进行分析
        
        Args:
            prompt: 用户输入的提示词
            system_role: 系统角色设定
            stock_code: 股票代码 (用于日志记录)
            diagnosis_type: 诊断类型 (用于日志记录)
            
        Returns:
            LLM 的分析结果文本
        """
        start_time = time.time()
        logger.info(f"LLM 请求开始 - System Role: {system_role}")
        # 截取 Prompt 前 100 个字符用于日志
        prompt_preview = prompt[:100] + "..." if len(prompt) > 100 else prompt
        logger.info(f"Prompt 预览: {prompt_preview}")
        
        # 记录输入日志
        if stock_code and diagnosis_type:
            try:
                import os
                from datetime import datetime
                
                log_dir = "logs/llm_debug"
                os.makedirs(log_dir, exist_ok=True)
                
                current_time = datetime.now().strftime("%Y%m%d_%H%M%S")
                input_filename = f"{stock_code}_{diagnosis_type}_{current_time}_input.txt"
                input_path = os.path.join(log_dir, input_filename)
                
                with open(input_path, "w", encoding="utf-8") as f:
                    f.write(f"System Role: {system_role}\n\n")
                    f.write(f"Prompt:\n{prompt}")
                    
                logger.info(f"已记录 LLM 输入日志: {input_path}")
            except Exception as e:
                logger.error(f"记录 LLM 输入日志失败: {e}")
        
        try:
            result = await self.provider.analyze(prompt, system_role)
            duration = time.time() - start_time
            logger.info(f"LLM 请求完成 - 耗时: {duration:.2f}s, 响应长度: {len(result)}")
            
            # 记录输出日志
            if stock_code and diagnosis_type:
                try:
                    # 重新获取时间以确保对应（虽然通常是一次请求）或者沿用输入时间？
                    # 用户要求：{股票代码}_{诊断类型}_{日期时间}_output_{cost_time}.txt
                    # 使用之前的 current_time 保证配对，或者重新生成？
                    # 既然是 output 文件，通常希望和 input 对应。但如果执行时间很长，时间戳可能会变。
                    # 为了方便对应，最好使用相同的 timestamp，或者在文件名中包含 input 的 timestamp。
                    # 这里简单起见，使用当前的 timestamp，因为用户要求的是 {日期时间}，通常指生成文件的时间。
                    # 但为了配对，最好还是用 start_time 对应的字符串？
                    # 让我们再次看用户需求：
                    # 输入: {股票代码}_{诊断类型}_{日期时间}_input.txt
                    # 输出: {股票代码}_{诊断类型}_{日期时间}_output_{cost_time}.txt
                    # 这里的 {日期时间} 应该是同一组请求的标识。
                    # 所以我应该复用 current_time。
                    
                    cost_time_str = f"{duration:.2f}s"
                    output_filename = f"{stock_code}_{diagnosis_type}_{current_time}_output_{cost_time_str}.txt"
                    output_path = os.path.join(log_dir, output_filename)
                    
                    with open(output_path, "w", encoding="utf-8") as f:
                        f.write(result)
                        
                    logger.info(f"已记录 LLM 输出日志: {output_path}")
                except Exception as e:
                    logger.error(f"记录 LLM 输出日志失败: {e}")
            
            return result
        except Exception as e:
            logger.error(f"LLM 请求失败: {e}", exc_info=True)
            raise
    async def analyze_stream(self, prompt: str, system_role: str = "", stock_code: str = None, diagnosis_type: str = None, search_tool: bool = False):
        """
        调用 LLM 进行流式分析
        
        Args:
            prompt: 用户输入的提示词
            stock_code: 股票代码 (用于日志记录)
            diagnosis_type: 诊断类型 (用于日志记录)
            
        Yields:
            str: 分析结果的文本片段
        """
        start_time = time.time()
        logger.info(f"LLM 流式请求开始 - diagnosis_type: {diagnosis_type}")
        prompt_preview = prompt[:100] + "..." if len(prompt) > 100 else prompt
        logger.info(f"Prompt 预览: {prompt_preview}")
        
        # 记录输入日志
        log_dir = "logs/llm_debug"
        current_time = None
        if stock_code and diagnosis_type:
            try:
                import os
                from datetime import datetime
                
                os.makedirs(log_dir, exist_ok=True)
                
                current_time = datetime.now().strftime("%Y%m%d_%H%M%S")
                input_filename = f"{stock_code}_{current_time}_{diagnosis_type}_input.txt"
                input_path = os.path.join(log_dir, input_filename)
                full_prompt = f"{system_role}\n\n{prompt}"
                with open(input_path, "w", encoding="utf-8") as f:
                    f.write(full_prompt)
                logger.info(f"已记录 LLM 输入日志: {input_path}")
            except Exception as e:
                logger.error(f"记录 LLM 输入日志失败: {e}")
        
        full_response = []
        try:
            # 调用 Provider 的流式接口
            async for chunk in self.provider.analyze_stream(prompt, system_role):
                yield chunk
                full_response.append(chunk)
            
            duration = time.time() - start_time
            full_text = "".join(full_response)
            logger.info(f"LLM 流式请求完成 - 耗时: {duration:.2f}s, 响应长度: {len(full_text)}")
            
            # 记录输出日志
            if stock_code and diagnosis_type and current_time:
                try:
                    cost_time_str = f"{duration:.2f}s"
                    output_filename = f"{stock_code}_{current_time}_{diagnosis_type}_output_{cost_time_str}.txt"
                    output_path = os.path.join(log_dir, output_filename)
                    
                    with open(output_path, "w", encoding="utf-8") as f:
                        f.write(full_text)
                        
                    logger.info(f"已记录 LLM 输出日志: {output_path}")
                except Exception as e:
                    logger.error(f"记录 LLM 输出日志失败: {e}")
            
        except Exception as e:
            logger.error(f"LLM 流式请求失败: {e}", exc_info=True)
            yield f"Error: {str(e)}"
