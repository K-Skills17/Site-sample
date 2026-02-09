"""Tenacity retry decorators for HTTP and API calls."""

from __future__ import annotations

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
    before_sleep_log,
)
from loguru import logger


http_retry = retry(
    retry=retry_if_exception_type(
        (httpx.ConnectError, httpx.ReadTimeout, httpx.ConnectTimeout)
    ),
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=30),
    before_sleep=before_sleep_log(logger, "WARNING"),
    reraise=True,
)

api_retry = retry(
    retry=retry_if_exception_type(Exception),
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=15),
    before_sleep=before_sleep_log(logger, "WARNING"),
    reraise=True,
)
