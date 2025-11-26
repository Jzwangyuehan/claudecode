"""
Logging Configuration Module

提供统一的日志配置和日志记录器。
使用loguru替代标准logging，提供更好的格式化和功能。
"""

import sys
from pathlib import Path
from typing import Optional

from loguru import logger

# 移除默认处理器
logger.remove()


def setup_logger(
    level: str = "INFO",
    log_file: Optional[Path] = None,
    rotation: str = "10 MB",
    retention: str = "7 days",
) -> None:
    """
    配置日志记录器。

    Args:
        level: 日志级别 (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: 日志文件路径，如果为None则只输出到控制台
        rotation: 日志轮换大小
        retention: 日志保留时间
    """
    # 控制台输出格式
    console_format = (
        "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
        "<level>{message}</level>"
    )

    # 添加控制台处理器
    logger.add(
        sys.stderr,
        format=console_format,
        level=level,
        colorize=True,
        backtrace=True,
        diagnose=True,
    )

    # 如果指定了日志文件，添加文件处理器
    if log_file:
        file_format = (
            "{time:YYYY-MM-DD HH:mm:ss} | "
            "{level: <8} | "
            "{name}:{function}:{line} | "
            "{message}"
        )
        logger.add(
            log_file,
            format=file_format,
            level=level,
            rotation=rotation,
            retention=retention,
            compression="zip",
            encoding="utf-8",
        )


def get_logger(name: str) -> "logger":
    """
    获取指定名称的日志记录器。

    Args:
        name: 日志记录器名称（通常使用模块名）

    Returns:
        配置好的日志记录器实例
    """
    return logger.bind(name=name)


# 默认初始化
setup_logger()

# 导出
__all__ = ["logger", "setup_logger", "get_logger"]
