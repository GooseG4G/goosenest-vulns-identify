from functools import lru_cache
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

__all__ = ["SecretFileSettings", "get_secret_file_settings"]


class SecretFileSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
        frozen=True,
        populate_by_name=True,
    )

    match: List[str] = Field(
        default=[
            "*.key",
            "*.priv",
            "*.pem",
            "*.p12",
            "*.pfx",
            "*password*",
            "*secret*",
            "*token*",
            "*credential*",
            "id_rsa",
            "id_ed25519",
            "id_ecdsa",
            "id_dsa",
        ],
        alias="SECRET_FILE_MATCH",
        description="Git patterns for matching files",
    )

    ignore: List[str] = Field(
        default_factory=list,
        alias="SECRET_FILE_IGNORE",
        description="Git patterns for ignored paths",
    )

@lru_cache(maxsize=1)
def get_secret_file_settings() -> SecretFileSettings:
    return SecretFileSettings()
