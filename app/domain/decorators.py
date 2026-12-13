import asyncio
import functools
import logging
import time
from collections.abc import Callable
from typing import Any, TypeVar

F = TypeVar("F", bound=Callable[..., Any])
logger = logging.getLogger(__name__)


def timed(func: F) -> F:
    if asyncio.iscoroutinefunction(func):
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            started = time.perf_counter()
            try:
                return await func(*args, **kwargs)
            finally:
                logger.info("function_timing name=%s duration_ms=%.2f",
                            func.__name__, (time.perf_counter() - started) * 1000)
        return async_wrapper  # type: ignore[return-value]

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        started = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            logger.info("function_timing name=%s duration_ms=%.2f",
                        func.__name__, (time.perf_counter() - started) * 1000)
    return wrapper  # type: ignore[return-value]


def retry(*, attempts: int = 3, delay_seconds: float = 0.25,
          exceptions: tuple[type[Exception], ...] = (Exception,)) -> Callable[[F], F]:
    if attempts < 1:
        raise ValueError("attempts must be at least 1")

    def decorator(func: F) -> F:
        if asyncio.iscoroutinefunction(func):
            @functools.wraps(func)
            async def async_wrapper(*args, **kwargs):
                for attempt in range(1, attempts + 1):
                    try:
                        return await func(*args, **kwargs)
                    except exceptions:
                        if attempt == attempts:
                            raise
                        await asyncio.sleep(delay_seconds * (2 ** (attempt - 1)))
            return async_wrapper  # type: ignore[return-value]

        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(1, attempts + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions:
                    if attempt == attempts:
                        raise
                    time.sleep(delay_seconds * (2 ** (attempt - 1)))
        return wrapper  # type: ignore[return-value]
    return decorator
