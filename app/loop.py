import asyncio
from functools import lru_cache

__all__ = ["get_event_loop"]


@lru_cache(maxsize=1)
def get_event_loop() -> asyncio.AbstractEventLoop:
    return asyncio.new_event_loop()
