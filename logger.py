from __future__ import annotations

import logging
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from loguru import logger as loguru_logger

LOG_DIR_NAME = "logs"
DEBUG_ENV_VAR = "DEBUG"

PROJECT_ROOT = Path(__file__).resolve().parent
load_dotenv(PROJECT_ROOT / ".env", override=False)


def setup_logger() -> None:
    log_dir = PROJECT_ROOT / LOG_DIR_NAME
    log_dir.mkdir(parents=True, exist_ok=True)

    loguru_logger.remove()

    debug_enabled = os.getenv(DEBUG_ENV_VAR, "false").lower() == "true"
    file_level = "DEBUG" if debug_enabled else "INFO"
    stdout_level = "DEBUG" if debug_enabled else "INFO"

    loguru_logger.add(
        sink=log_dir / "{time:YYYY-MM-DD}.log",
        rotation="00:00",
        retention="7 days",
        encoding="utf-8",
        level=file_level,
        format=(
            "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
            "<level>{message}</level>"
        ),
    )

    loguru_logger.add(
        sys.stdout,
        level=stdout_level,
        format=(
            "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
            "<level>{message}</level>"
        ),
    )

    noisy_levels = {
        "uvicorn": logging.INFO,
        "uvicorn.error": logging.INFO,
        "uvicorn.access": logging.WARNING,
        "h11": logging.WARNING,
        "websockets": logging.WARNING,
        "websockets.server": logging.WARNING,
        "websockets.client": logging.WARNING,
    }
    for name, level in noisy_levels.items():
        logging.getLogger(name).setLevel(level)

    if not debug_enabled:
        logging.getLogger("uvicorn.access").disabled = True


setup_logger()
logger = loguru_logger
