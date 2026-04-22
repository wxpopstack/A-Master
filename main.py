from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from config import settings
from logger_config import setup_logging, get_logger

# 初始化日志系统（在应用启动时首先配置）
setup_logging(
    log_level=settings.LOG_LEVEL,
    log_dir=settings.LOG_DIR,
    log_to_file=settings.LOG_TO_FILE,
    log_to_console=settings.LOG_TO_CONSOLE
)

# 获取当前模块的 logger
logger = get_logger(__name__)

logger.info("=" * 80)
logger.info(f"正在启动 {settings.PROJECT_NAME} v{settings.VERSION}")
logger.info("=" * 80)

# 确保数据库表已创建
from database import engine, Base
import models # 必须导入 models 以便 Base 能够识别所有表结构
Base.metadata.create_all(bind=engine)
logger.info("数据库表结构初始化完成")

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="AI 智能诊股系统后端 API"
)

logger.info(f"FastAPI 应用创建成功 - 标题: {settings.PROJECT_NAME}")

# CORS 配置
origins = [
    "*", # 允许所有源，方便开发
]

logger.info(f"配置 CORS 中间件 - 允许的源: {origins}")

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

logger.info("CORS 中间件配置完成")

from routers import analyze

app.include_router(analyze.router, prefix="/api", tags=["analyze"])
logger.info("路由注册完成 - 分析路由: /api/analyze")

# 挂载静态文件
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
async def read_root():
    """根路径 - 返回前端页面"""
    return FileResponse("static/index.html")

@app.get("/health")
def health_check():
    """健康检查端点"""
    logger.info("收到健康检查请求")
    return {"status": "ok"}

logger.info("应用启动完成，准备接受请求")
logger.info("=" * 80)

