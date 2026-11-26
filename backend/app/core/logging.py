"""
Backend Centralized Logging Configuration.
"""
import logging
from logging.handlers import RotatingFileHandler
from .config import LOGS_DIR


def setup_logger(name: str = "backend", log_file: str = "backend.log", level=logging.INFO) -> logging.Logger:
    """Setup and return a logger instance with rotating file and console handlers."""
    logger = logging.getLogger(name)
    logger.setLevel(level)

    if not logger.handlers:
        fmt = logging.Formatter("[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S")

        # Console handler
        ch = logging.StreamHandler()
        ch.setFormatter(fmt)
        logger.addHandler(ch)

        # File handler
        log_path = LOGS_DIR / log_file
        fh = RotatingFileHandler(log_path, maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8")
        fh.setFormatter(fmt)
        logger.addHandler(fh)

    return logger

