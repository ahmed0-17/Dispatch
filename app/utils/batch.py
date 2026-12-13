import asyncio
from collections.abc import Awaitable, Callable, Sequence
from typing import TypeVar
from app.domain.models import BatchResult

T = TypeVar("T")
R = TypeVar("R")


async def process_batch(items: Sequence[T], processor: Callable[[T], Awaitable[R]],
                        *, concurrency: int = 5) -> BatchResult:
    if concurrency < 1:
        raise ValueError("concurrency must be at least 1")
    semaphore = asyncio.Semaphore(concurrency)

    async def run(item: T):
        async with semaphore:
            try:
                return True, await processor(item)
            except Exception as exc:
                return False, f"{type(exc).__name__}: {exc}"

    outcomes = await asyncio.gather(*(run(item) for item in items))
    results = [value for ok, value in outcomes if ok]
    errors = [value for ok, value in outcomes if not ok]
    return BatchResult(len(results), len(errors), results, errors)
