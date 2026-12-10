"""Small helpers: a retry decorator and a timing context manager."""

from __future__ import annotations

import functools
import logging
import time
from contextlib import contextmanager
from typing import Callable, Iterator, TypeVar

T = TypeVar("T")
log = logging.getLogger("matchreport")


def retry(times: int = 3, delay_s: float = 1.0) -> Callable[[Callable[..., T]], Callable[..., T]]:
    """Decorator: call the wrapped function again if it raises, up to `times` attempts."""

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> T:
            for attempt in range(1, times + 1):
                try:
                    return func(*args, **kwargs)
                except Exception as exc:  # noqa: BLE001 - we re-raise on the last attempt
                    if attempt == times:
                        raise
                    log.warning("%s failed (%s), retry %d/%d", func.__name__, exc, attempt, times)
                    time.sleep(delay_s * attempt)
            raise RuntimeError("unreachable")

        return wrapper

    return decorator


@contextmanager
def timed(label: str) -> Iterator[None]:
    """Context manager that logs how long the block inside it took."""
    start = time.perf_counter()
    try:
        yield
    finally:
        log.info("%s took %.2f s", label, time.perf_counter() - start)
