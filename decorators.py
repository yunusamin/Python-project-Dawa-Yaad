"""Reusable decorators for retrying, timing, and logging sync/async functions."""

import asyncio
import functools
import inspect
import time


def retry(times: int = 3, delay: float = 2):
    """Retry a function up to `times` attempts if it raises an exception."""

    def decorator(func):
        if inspect.iscoroutinefunction(func):
            @functools.wraps(func)
            async def async_wrapper(*args, **kwargs):
                for attempt in range(1, times + 1):
                    try:
                        return await func(*args, **kwargs)
                    except Exception as err:
                        print(f"[retry] {func.__name__} failed (attempt {attempt}/{times}): {err}")
                        if attempt == times:
                            raise
                        await asyncio.sleep(delay)

            return async_wrapper

        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            for attempt in range(1, times + 1):
                try:
                    return func(*args, **kwargs)
                except Exception as err:
                    print(f"[retry] {func.__name__} failed (attempt {attempt}/{times}): {err}")
                    if attempt == times:
                        raise
                    time.sleep(delay)

        return sync_wrapper

    return decorator


def timer(func):
    """Measure and print how long a sync or async function takes to run."""
    if inspect.iscoroutinefunction(func):
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            start = time.perf_counter()
            try:
                return await func(*args, **kwargs)
            finally:
                elapsed = time.perf_counter() - start
                print(f"[timer] {func.__name__} took {elapsed:.3f}s")

        return async_wrapper

    @functools.wraps(func)
    def sync_wrapper(*args, **kwargs):
        start = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            elapsed = time.perf_counter() - start
            print(f"[timer] {func.__name__} took {elapsed:.3f}s")

    return sync_wrapper


def log_calls(func):
    """Log when a sync or async function is called and what it returns."""
    if inspect.iscoroutinefunction(func):
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            print(f"[log_calls] Calling {func.__name__} with args={args}, kwargs={kwargs}")
            result = await func(*args, **kwargs)
            print(f"[log_calls] {func.__name__} returned {result!r}")
            return result

        return async_wrapper

    @functools.wraps(func)
    def sync_wrapper(*args, **kwargs):
        print(f"[log_calls] Calling {func.__name__} with args={args}, kwargs={kwargs}")
        result = func(*args, **kwargs)
        print(f"[log_calls] {func.__name__} returned {result!r}")
        return result

    return sync_wrapper


if __name__ == "__main__":
    @log_calls
    @timer
    @retry(times=2, delay=0.1)
    def sync_greet(name: str) -> str:
        return f"Salam, {name}!"

    @log_calls
    @timer
    @retry(times=2, delay=0.1)
    async def async_greet(name: str) -> str:
        await asyncio.sleep(0.05)
        return f"Assalam-o-Alaikum, {name}!"

    print(sync_greet("Ammi"))
    print(asyncio.run(async_greet("Abbu")))
