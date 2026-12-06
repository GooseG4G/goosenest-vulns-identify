from httpx import AsyncClient
from functools import lru_cache

from .settings import get_osv_settings

__all__ = [
    "get_osv_client",
]


@lru_cache(maxsize=1)
def get_osv_client() -> AsyncClient:
    settings = get_osv_settings()

    base_url = (
        str(settings.base_url)
        .rstrip("/")
    )

    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
    }

    timeout = (
        settings.transport_timeout
        .total_seconds()
    )

    client = AsyncClient(
        base_url=base_url,
        headers=headers,
        timeout=timeout,
    )

    return client
