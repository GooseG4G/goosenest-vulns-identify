import re

from functools import lru_cache
from typing import List, Pattern

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

__all__ = ["NginxSettings", "get_nginx_settings"]


class NginxSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
        populate_by_name=True,
    )

    include: List[Pattern[str]] = Field(
        default_factory=lambda: [
            re.compile(r"(^|/)nginx/nginx\.conf$"),
            re.compile(r"(^|/)nginx/conf\.d/[^/]+\.conf$"),
        ],
        alias="NGINX_INCLUDE",
        description="Regular expressions for Nginx configuration file paths",
    )


@lru_cache(maxsize=1)
def get_nginx_settings() -> NginxSettings:
    return NginxSettings()
