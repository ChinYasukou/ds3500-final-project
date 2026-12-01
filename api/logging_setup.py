"""Application logs for local troubleshooting; request query values are omitted."""

import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path
from time import perf_counter

PROJECT_ROOT = Path(__file__).resolve().parents[1]
logger = logging.getLogger("nba_dashboard")


def configure_logging() -> None:
    """Configure one console and one rotating file handler, safely on restart."""
    directory = Path(os.environ.get("NBA_LOG_DIR", PROJECT_ROOT / "logs"))
    directory.mkdir(parents=True, exist_ok=True)
    level = os.environ.get("NBA_LOG_LEVEL", "INFO").upper()
    if level not in ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"):
        level = "INFO"
    logger.setLevel(level)
    for handler in list(logger.handlers):
        if getattr(handler, "nba_handler", False):
            handler.close()
            logger.removeHandler(handler)
    formatter = logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
    for handler in (
        logging.StreamHandler(),
        RotatingFileHandler(directory / "nba.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8"),
    ):
        handler.nba_handler = True
        handler.setFormatter(formatter)
        logger.addHandler(handler)


async def log_request(request, call_next):
    """Record route/status/timing, preserving normal responses and exceptions."""
    started = perf_counter()
    try:
        response = await call_next(request)
    except Exception as error:
        logger.error(
            "request_failed method=%s path=%s duration_ms=%.1f error_type=%s",
            request.method, request.url.path, (perf_counter() - started) * 1000,
            type(error).__name__,
        )
        raise
    logger.info(
        "request method=%s path=%s status=%s duration_ms=%.1f",
        request.method, request.url.path, response.status_code,
        (perf_counter() - started) * 1000,
    )
    return response
