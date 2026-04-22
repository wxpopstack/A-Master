"""
日志配置模块

提供统一的日志配置和 logger 获取方法
"""

import logging
import os
from pathlib import Path
from datetime import datetime

logger_inited = False

# 日志级别映射
LOG_LEVEL_MAP = {
    "DEBUG": logging.DEBUG,
    "INFO": logging.INFO,
    "WARNING": logging.WARNING,
    "ERROR": logging.ERROR,
    "CRITICAL": logging.CRITICAL
}


def setup_logging(
    log_level: str = None,
    log_dir: str = None,
    log_to_file: bool = True,
    log_to_console: bool = True
):
    """
    配置全局日志设置
    
    Args:
        log_level: 日志级别 (DEBUG/INFO/WARNING/ERROR/CRITICAL)
        log_dir: 日志文件目录
        log_to_file: 是否输出到文件
        log_to_console: 是否输出到控制台
    """
    global logger_inited
    if logger_inited:
        return
    
    # 从环境变量获取日志级别，默认为 INFO
    if log_level is None:
        log_level = os.getenv("LOG_LEVEL", "INFO").upper()
    
    # 从环境变量获取日志目录，默认为项目根目录下的 logs
    if log_dir is None:
        log_dir = os.getenv("LOG_DIR", "logs")
    
    # 确定日志级别
    level = LOG_LEVEL_MAP.get(log_level, logging.INFO)
    
    # 创建根 logger
    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    
    # 清除已存在的 handlers（避免重复配置）
    root_logger.handlers.clear()
    
    # 定义详细的日志格式
    # 格式：时间 | 级别 | 模块:函数:行号 | 消息
    formatter = logging.Formatter(
        fmt='%(asctime)s | %(levelname)-5s | %(name)s:%(funcName)s:%(lineno)d | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # 控制台处理器
    if log_to_console:
        console_handler = logging.StreamHandler()
        console_handler.setLevel(level)
        console_handler.setFormatter(formatter)
        root_logger.addHandler(console_handler)
    
    # 文件处理器
    if log_to_file:
        # 创建日志目录
        log_path = Path(log_dir)
        log_path.mkdir(parents=True, exist_ok=True)
        
        # 按日期生成日志文件名
        today = datetime.now().strftime('%Y-%m-%d')
        log_file = log_path / f"amaster_{today}.log"
        
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)
        
        # 同时创建一个错误日志文件（只记录 ERROR 及以上）
        error_log_file = log_path / f"amaster_error_{today}.log"
        error_handler = logging.FileHandler(error_log_file, encoding='utf-8')
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(formatter)
        root_logger.addHandler(error_handler)
    
    # 记录日志系统初始化信息
    root_logger.info(f"日志系统初始化完成 - 级别: {log_level}, 控制台输出: {log_to_console}, 文件输出: {log_to_file}")
    if log_to_file:
        root_logger.info(f"日志文件路径: {log_path.absolute()}")
    logger_inited = True

def get_logger(name: str = None) -> logging.Logger:
    """
    获取指定名称的 logger
    
    Args:
        name: logger 名称，通常使用模块的 __name__
        
    Returns:
        配置好的 Logger 实例
    """
    setup_logging()
    
    if name is None:
        name = __name__
    
    logger = logging.getLogger(name)
    
    # 记录 logger 创建（仅在 DEBUG 级别）
    if logger.isEnabledFor(logging.DEBUG):
        logger.info(f"创建 logger: {name}")
    
    return logger


# 模块级别的 logger
logger = get_logger(__name__)
