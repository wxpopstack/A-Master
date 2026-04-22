import os
from dotenv import load_dotenv
import logging

# 加载 .env 文件
load_dotenv()

# 获取模块级别的 logger（配置文件加载阶段使用基础 logger）
logger = logging.getLogger(__name__)

class Config:
    # 基础配置
    PROJECT_NAME = "A-Master Stock Analyzer"
    VERSION = "0.1.0"
    # 好像不需要手工设置代理，系统会自动走代理
    # os.environ['HTTP_PROXY'] = 'http://192.168.54.253:1082'
    # os.environ['HTTPS_PROXY'] = 'https://192.168.54.253:1082'
    # 功能开关
    USE_MOCK_TUSHARE = os.getenv("USE_MOCK_TUSHARE", "False").lower() == "true"
    USE_MOCK_LLM = os.getenv("USE_MOCK_LLM", "True").lower() == "true"
    
    # 数据库配置
    MYSQL_URL = os.getenv("MYSQL_URL", "mysql+pymysql://root:flyvideo@localhost:3306/amaster")
    
    # API Keys
    TUSHARE_TOKEN = os.getenv("TUSHARE_TOKEN", "")
    
    LLM_PROVIDER = os.getenv("LLM_PROVIDER", "gemini") # openai or gemini
    
    # OpenAI Config
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o")
    
    # Gemini Config
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    # GEMINI_MODEL = os.getenv("GEMINI_MODEL", "models/gemini-3-pro-preview")
    
    # 日志配置
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")  # DEBUG/INFO/WARNING/ERROR/CRITICAL
    LOG_DIR = os.getenv("LOG_DIR", "logs")  # 日志文件目录
    LOG_TO_FILE = os.getenv("LOG_TO_FILE", "True").lower() == "true"  # 是否输出到文件
    LOG_TO_CONSOLE = os.getenv("LOG_TO_CONSOLE", "True").lower() == "true"  # 是否输出到控制台

settings = Config()

# 记录配置加载信息（使用基础 logger，因为此时日志系统可能还未初始化）
logger.info("配置文件加载完成")
logger.info(f"项目名称: {settings.PROJECT_NAME}")
logger.info(f"版本: {settings.VERSION}")
logger.info(f"Mock 模式 - Tushare: {settings.USE_MOCK_TUSHARE}, LLM: {settings.USE_MOCK_LLM}")
logger.info(f"LLM 提供商: {settings.LLM_PROVIDER}")
logger.info(f"日志级别: {settings.LOG_LEVEL}")
