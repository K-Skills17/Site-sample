"""Loguru configuration for console and file output."""

from __future__ import annotations

import sys
from typing import Any

from loguru import logger

from app.config import get_settings


def setup_logging() -> None:
    """Configure Loguru for both console (colored) and file output."""
    settings = get_settings()

    logger.remove()

    # Console handler - colored
    logger.add(
        sys.stderr,
        level=settings.log_level,
        format=(
            "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
            "<level>{message}</level>"
        ),
        colorize=True,
    )

    # File handler - daily rotation, 30-day retention
    logger.add(
        "logs/enrichment_{time:YYYY-MM-DD}.log",
        level="DEBUG",
        format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level: <8} | {name}:{function}:{line} - {message}",
        rotation="00:00",
        retention="30 days",
        compression="gz",
        encoding="utf-8",
    )


def log_enrichment_step(
    business_id: str,
    step: str,
    status: str,
    **kwargs: Any,
) -> None:
    """Log a structured enrichment pipeline step.

    Args:
        business_id: UUID of the business being enriched.
        step: Pipeline step name (e.g., "cnpj_validation").
        status: Step result ("started", "completed", "failed", "skipped").
        **kwargs: Additional context to log.
    """
    extra = " ".join(f"{k}={v}" for k, v in kwargs.items()) if kwargs else ""
    logger.info(f"[{business_id[:8]}] {step}: {status} {extra}".strip())
