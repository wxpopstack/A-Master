import sys
import os
import asyncio

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import SessionLocal
from services.data_provider import DataProvider
from logger_config import get_logger

logger = get_logger(__name__)

async def main():
    logger.info("开始执行获取股票基础信息脚本...")
    try:
        provider = DataProvider()
        await provider.fetch_and_save_all_stock_basic()
    except Exception as e:
        logger.error(f"脚本执行出错: {e}", exc_info=True)
    finally:
        logger.info("脚本执行结束")

if __name__ == "__main__":  
    asyncio.run(main())
