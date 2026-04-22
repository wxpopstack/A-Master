from ..data_provider import DataProvider
from logger_config import get_logger

logger = get_logger(__name__)

from ..prompts import NewsPrompt

class NewsAnalyzer:
    def __init__(self, data_provider: DataProvider):
        self.data_provider = data_provider

    async def get_prompt(self, code: str, latest_trade_date: str) -> tuple[str, str]:
        """获取行业与舆情分析的 Prompt"""
        basic_info_df = await self.data_provider.get_stock_basic(code)
        basic_info = basic_info_df.iloc[0].to_dict() if not basic_info_df.empty else {}
        return NewsPrompt.get_prompt(basic_info)
