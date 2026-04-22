import json
import re
from .data_provider import DataProvider
from .llm_client import LLMClient
from logger_config import get_logger
from .analyzers.fundamental import FundamentalAnalyzer
from .analyzers.technical import TechnicalAnalyzer
from .analyzers.funds import FundsAnalyzer
from .analyzers.news import NewsAnalyzer
from .prompts import SummaryPrompt

logger = get_logger(__name__)

# --- System Prompts ---


class StockAnalyzer:
    def __init__(self):
        self.data_provider = DataProvider()
        self.llm_client = LLMClient()
        
        # Initialize modular analyzers
        self.fundamental_analyzer = FundamentalAnalyzer(self.data_provider)
        self.technical_analyzer = TechnicalAnalyzer(self.data_provider)
        self.funds_analyzer = FundsAnalyzer(self.data_provider)
        self.news_analyzer = NewsAnalyzer(self.data_provider)
        
        logger.info("StockAnalyzer 初始化完成")

    def _extract_json(self, text: str) -> dict:
        """从 LLM 输出中提取 JSON 块"""
        try:
            match = re.search(r"```json\s*(.*?)\s*```", text, re.DOTALL)
            if match:
                return json.loads(match.group(1))
            return {}
        except Exception as e:
            logger.warning(f"JSON 提取失败: {e}")
            return {}

    async def analyze_fundamental(self, code: str, latest_trade_date: str):
        """基本面分析 Agent (同步接口)"""
        content = ""
        async for chunk in self.analyze_fundamental_stream(code, latest_trade_date):
            content += chunk
        return content

    async def analyze_fundamental_stream(self, code: str, latest_trade_date: str):
        """基本面分析 Agent (流式)"""
        logger.info(f"开始基本面分析(流式) - 代码: {code}")
        
        # 1. 生成 Prompt
        system_role, user_prompt = await self.fundamental_analyzer.get_prompt(code, latest_trade_date)
        
        # 2. LLM 分析
        async for chunk in self.llm_client.analyze_stream(user_prompt, system_role=system_role, stock_code=code, diagnosis_type="fundamental"):
            yield chunk

    async def analyze_technical(self, code: str, latest_trade_date: str):
        content = ""
        async for chunk in self.analyze_technical_stream(code, latest_trade_date):
            content += chunk
        return content

    async def analyze_technical_stream(self, code: str, latest_trade_date: str):
        """技术面分析 Agent (流式)"""
        logger.info(f"开始技术面分析(流式) - 代码: {code}")
        
        # 1. 生成 Prompt
        system_role, user_prompt = await self.technical_analyzer.get_prompt(code, latest_trade_date)
        
        # 2. LLM 分析
        async for chunk in self.llm_client.analyze_stream(user_prompt, system_role=system_role, stock_code=code, diagnosis_type="technical"):
            yield chunk

    async def analyze_funds(self, code: str, latest_trade_date: str):
        content = ""
        async for chunk in self.analyze_funds_stream(code, latest_trade_date):
            content += chunk
        return content

    async def analyze_funds_stream(self, code: str, latest_trade_date: str):
        """资金面分析 Agent (流式)"""
        logger.info(f"开始资金面分析(流式) - 代码: {code}")
        
        # 1. 生成 Prompt
        system_role, user_prompt = await self.funds_analyzer.get_prompt(code, latest_trade_date)
            
        # 2. LLM 分析
        async for chunk in self.llm_client.analyze_stream(user_prompt, system_role=system_role, stock_code=code, diagnosis_type="funds"):
            yield chunk

    async def analyze_news(self, code: str, latest_trade_date: str):
        content = ""
        async for chunk in self.analyze_news_stream(code, latest_trade_date):
            content += chunk
        return content

    async def analyze_news_stream(self, code: str, latest_trade_date: str):
        """行业与舆情 Agent (流式)"""
        logger.info(f"开始行业与舆情分析(流式) - 代码: {code}")
        
        # 1. 生成 Prompt
        system_role, user_prompt = await self.news_analyzer.get_prompt(code, latest_trade_date)
        
        # 2. LLM 分析
        async for chunk in self.llm_client.analyze_stream(user_prompt, system_role=system_role, stock_code=code, diagnosis_type="news", search_tool=True):
            yield chunk

    async def summarize(self, code: str, reports: dict):
        content = ""
        async for chunk in self.summarize_stream(code, reports):
            content += chunk
        return content

    async def summarize_stream(self, code: str, reports: dict):
        """最终汇总 Agent (流式)"""
        logger.info(f"开始生成最终汇总报告(流式) - 代码: {code}")
        
        # 提取各 Agent 的结构化数据
        structured_data = {}
        for key, report in reports.items():
            structured_data[key] = self._extract_json(report)
        
        # 构建汇总 Prompt
        system_role, user_prompt = SummaryPrompt.get_prompt(reports)
        
        async for chunk in self.llm_client.analyze_stream(user_prompt, system_role=system_role, stock_code=code, diagnosis_type="summary"):
            yield chunk
