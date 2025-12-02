import logging
import asyncio
import os
from typing import Callable, TypeVar, Any
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log,
)
import httpx
import openai
from src.utils.logger import logger

# Configuration
MAX_ATTEMPTS = int(os.getenv("RETRY_MAX_ATTEMPTS", "3"))
MIN_WAIT = float(os.getenv("RETRY_MIN_WAIT", "1.0"))
MAX_WAIT = float(os.getenv("RETRY_MAX_WAIT", "10.0"))

T = TypeVar("T")

def create_retry_decorator() -> Callable[[Callable[..., T]], Callable[..., T]]:
    """
    Creates a tenacity retry decorator with exponential backoff.
    Retries on network errors, rate limits, and server errors.
    """
    return retry(
        stop=stop_after_attempt(MAX_ATTEMPTS),
        wait=wait_exponential(multiplier=1, min=MIN_WAIT, max=MAX_WAIT),
        retry=retry_if_exception_type(
            (
                httpx.NetworkError,
                httpx.TimeoutException,
                httpx.HTTPStatusError,
                openai.APIConnectionError,
                openai.RateLimitError,
                openai.InternalServerError,
            )
        ),
        before_sleep=before_sleep_log(logger, logging.WARNING),
        reraise=True,
    )

async_retry = create_retry_decorator()

# Rate limiting (Basic semaphore for concurrency control, not strict rate/sec)
# For strict rate/sec, we'd need token bucket, but this helps prevent flooding.
CONCURRENCY_LIMIT = int(os.getenv("CONCURRENCY_LIMIT", "5"))
semaphore = asyncio.Semaphore(CONCURRENCY_LIMIT)

async def run_with_semaphore(coro):
    async with semaphore:
        return await coro
