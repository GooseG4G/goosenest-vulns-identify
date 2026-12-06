from datetime import timedelta
from functools import lru_cache

from pydantic import Field, HttpUrl
from pydantic_settings import BaseSettings, SettingsConfigDict

__all__ = [
    "OsvSettings", 
    "get_osv_settings"
]


class OsvSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
        populate_by_name=True,
    )

    base_url: HttpUrl = Field(
        default="https://api.osv.dev/v1",
        alias="OSV_BASE_URL",
        description="OSV API base URL",
    )

    transport_timeout: timedelta = Field(
        default=timedelta(seconds=30),
        alias="OSV_TRANSPORT_TIMEOUT",
        description="OSV transport timeout",
    )


@lru_cache(maxsize=1)
def get_osv_settings() -> OsvSettings:
    return OsvSettings()
