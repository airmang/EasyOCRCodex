"""공통 로깅 설정."""
from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from typing import Dict

from app.common.config import DEFAULT_LOG_PATH, LOG_DIR

_LOGGERS: Dict[str, logging.Logger] = {}
_IS_INITIALISED = False


def _initialise() -> None:
    global _IS_INITIALISED
    if _IS_INITIALISED:
        return
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    file_handler = RotatingFileHandler(DEFAULT_LOG_PATH, maxBytes=1_048_576, backupCount=3, encoding="utf-8")
    formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    root_logger = logging.getLogger("school_ocr")
    root_logger.setLevel(logging.DEBUG)
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)
    root_logger.propagate = False

    _IS_INITIALISED = True


def get_logger(name: str) -> logging.Logger:
    """모듈별 로거 반환."""
    if name in _LOGGERS:
        return _LOGGERS[name]
    _initialise()
    logger = logging.getLogger(f"school_ocr.{name}")
    logger.setLevel(logging.DEBUG)
    if not logger.handlers:
        parent = logging.getLogger("school_ocr")
        for handler in parent.handlers:
            logger.addHandler(handler)
        logger.propagate = False
    _LOGGERS[name] = logger
    return logger
