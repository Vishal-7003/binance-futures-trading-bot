"""Centralized logging configuration.

Logs go to both the console (human-readable) and a rotating log file
(structured, includes every API request/response/error) so the
assignment's "log files from at least one MARKET and one LIMIT order"
requirement is satisfied automatically just by running the CLI.
"""
from __future__ import annotations

import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

LOG_DIR = Path(__file__).resolve().parent.parent / "logs"
LOG_FILE = LOG_DIR / "trading_bot.log"


def setup_logger(name: str = "trading_bot", level: int = logging.INFO) -> logging.Logger:
    """Create (or return) a configured logger.

    - File handler: DEBUG+ , rotates at 2MB, keeps 3 backups, full detail.
    - Console handler: INFO+ , concise, for interactive feedback.
    """
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger(name)
    if logger.handlers:
        # Already configured (e.g. re-imported) - avoid duplicate handlers.
        return logger

    logger.setLevel(logging.DEBUG)

    file_fmt = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    console_fmt = logging.Formatter(fmt="[%(levelname)s] %(message)s")

    file_handler = RotatingFileHandler(
        LOG_FILE, maxBytes=2 * 1024 * 1024, backupCount=3, encoding="utf-8"
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(file_fmt)

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(console_fmt)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger
