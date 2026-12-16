from typing import List

from pydantic import BaseModel, Field

__all__ = ["SecretsTaskSettingsEnvironment", "SecretsTaskSettings"]


class SecretsTaskSettingsEnvironment(BaseModel):
    match: List[str] = Field(
        default_factory=list,
        description="Patterns for secret environment variable names",
    )

    ignore: List[str] = Field(
        default_factory=list,
        description="Patterns for ignored environment variable names",
    )


class SecretsTaskSettings(BaseModel):
    environment: SecretsTaskSettingsEnvironment = Field(
        default_factory=SecretsTaskSettingsEnvironment,
        description="Secret environment variable matching settings",
    )
