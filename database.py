from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from config import settings
from logger_config import get_logger

logger = get_logger(__name__)

# 仅在非 Mock 模式或明确配置了数据库时尝试连接
# 这里我们始终定义 Base，但在 connect 时可以做判断
# 为了简化，我们假设即使是 Mock 模式，代码结构也保持一致，只是不调用 DB

logger.info(f"正在创建数据库引擎 - URL: {settings.MYSQL_URL.split('@')[-1]}")  # 隐藏密码
engine = create_engine(settings.MYSQL_URL, echo=False, pool_pre_ping=True)
logger.info("数据库引擎创建成功")

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
logger.info("数据库会话工厂创建成功")

Base = declarative_base()

def get_db():
    """获取数据库会话"""
    logger.info("创建新的数据库会话")
    db = SessionLocal()
    try:
        yield db
        logger.info("数据库会话使用完成")
    finally:
        db.close()
        logger.info("数据库会话已关闭")
