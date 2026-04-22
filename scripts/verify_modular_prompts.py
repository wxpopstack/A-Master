import sys
import os
import asyncio

# Add project root to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.analyzers.news import NewsAnalyzer
from services.analyzers.funds import FundsAnalyzer
from services.analyzers.technical import TechnicalAnalyzer
from services.analyzers.fundamental import FundamentalAnalyzer
from services.data_provider import DataProvider
from logger_config import get_logger

logger = get_logger(__name__)


async def verify_stock(data_provider, code, latest_trade_date):
    print(f"\n{'='*20} Verifying {code} {'='*20}")

    try:
        # Initialize analyzers
        fundamental_analyzer = FundamentalAnalyzer(data_provider)
        technical_analyzer = TechnicalAnalyzer(data_provider)
        funds_analyzer = FundsAnalyzer(data_provider)
        news_analyzer = NewsAnalyzer(data_provider)

        print(f"--- Fundamental Analysis Prompt ---")
        system_role, user_prompt = await fundamental_analyzer.get_prompt(code, latest_trade_date)
        print(system_role)
        print(user_prompt)

        print(f"\n--- Technical Analysis Prompt ---")
        system_role, user_prompt = await technical_analyzer.get_prompt(code, latest_trade_date)
        print(system_role)
        print(user_prompt)

        print(f"\n--- Funds Analysis Prompt ---")
        system_role, user_prompt = await funds_analyzer.get_prompt(code, latest_trade_date)
        print(system_role)
        print(user_prompt)

        print(f"\n--- News Analysis Prompt ---")
        system_role, user_prompt = await news_analyzer.get_prompt(code, latest_trade_date)
        print(system_role)
        print(user_prompt)

    except Exception as e:
        print(f"Error verifying {code}: {e}")
        import traceback
        traceback.print_exc()


async def main():
    dp = DataProvider()
    # 获取最新交易日期
    latest_trade_date = await dp.get_latest_trade_date()
    # await verify_stock(dp, "600519.SH", latest_trade_date)
    # await verify_stock(dp, "000547.SZ", latest_trade_date)
    # await verify_stock(dp, "003018.SZ", latest_trade_date)
    await verify_stock(dp, "000901.SZ", latest_trade_date)

if __name__ == "__main__":
    asyncio.run(main())
