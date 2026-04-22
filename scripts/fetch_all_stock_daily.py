import sys
import os
import asyncio
import time
import argparse

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import SessionLocal
from services.data_provider import DataProvider
from logger_config import get_logger

logger = get_logger(__name__)

async def main():
    parser = argparse.ArgumentParser(description="全量获取股票历史行情")
    parser.add_argument("--start-index", type=int, default=0, help="从第几个股票开始 (0-based)")
    args = parser.parse_args()

    logger.info(f"开始执行全量获取股票历史行情脚本 (Start Index: {args.start_index})...")
    # db = SessionLocal() # 移除
    try:
        provider = DataProvider() # 不再传递 db

        # 1. 获取所有股票列表
        stocks = await provider.get_all_stocks_basic()
        total_stocks = len(stocks)
        logger.info(f"共获取到 {total_stocks} 只股票")

        if args.start_index >= total_stocks:
            logger.warning(f"Start index {args.start_index} 超出股票总数 {total_stocks}")
            return

        # 2. 逐个同步
        for i, stock in enumerate(stocks):
            if i < args.start_index:
                continue

            code = stock['ts_code']
            name = stock['name']
            logger.info(f"[{i+1}/{total_stocks}] 正在处理: {code} - {name}")

            try:
                await provider.fetch_and_save_daily_history(code)
            except Exception as e:
                logger.error(f"处理股票 {code} - {name} 失败: {e}", exc_info=True)

            # 避免触发频率限制
            # time.sleep(0.5)

    except Exception as e:
        logger.error(f"脚本执行出错: {e}", exc_info=True)
    finally:
        # db.close() # 移除
        logger.info("脚本执行结束")

if __name__ == "__main__":
    asyncio.run(main())
