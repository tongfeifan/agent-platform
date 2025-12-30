import logging
import os
import sys
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path

def setup_logging(service_name: str) -> None:
    """
    配置全局日志，包括控制台输出和按小时滚动的文件输出。
    
    Args:
        service_name: 服务名称，用于确定日志文件名
    """
    log_level_str = os.getenv("LOG_LEVEL", os.getenv("UVICORN_LOG_LEVEL", "INFO")).upper()
    log_level = getattr(logging, log_level_str, logging.INFO)
    log_format = "%(levelname)s %(asctime)s [%(name)s] %(message)s"
    
    # 获取根日志记录器
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    
    # 清除现有的 handlers，防止重复打印
    if root_logger.hasHandlers():
        root_logger.handlers.clear()
    
    # 创建格式化器
    formatter = logging.Formatter(log_format)
    
    # 1. 控制台 Handler (stdout)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)
    
    # 2. 文件 Handler (每日滚动)
    # 尝试在项目根目录或当前工作目录创建 logs 文件夹
    log_dir = Path("logs")
    try:
        log_dir.mkdir(exist_ok=True)
    except Exception:
        # 如果当前目录不可写，尝试在 /tmp 目录下创建
        log_dir = Path("/tmp/agent-platform/logs")
        log_dir.mkdir(parents=True, exist_ok=True)
        
    log_file = log_dir / f"{service_name}.log"
    
    file_handler = TimedRotatingFileHandler(
        filename=str(log_file),
        when="H",
        interval=1,
        backupCount=36,  # 保留过去 36 小时
        encoding="utf-8"
    )
    file_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)
    
    # 记录初始化信息
    logging.info(f"Logging initialized. Level: {log_level_str}, File: {log_file}")
    
    # 接管 uvicorn 的日志
    for logger_name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        l = logging.getLogger(logger_name)
        # 清除 uvicorn 默认的 handlers
        if l.hasHandlers():
            l.handlers.clear()
        # 让它向上传播到根日志记录器，从而使用我们配置的 handlers
        l.propagate = True

