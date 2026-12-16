from typing import List

from pydantic import BaseModel, Field

__all__ = ["SecretsTaskEnvironment", "SecretsTaskSettings"]


class SecretsTaskEnvironment(BaseModel):
    match: List[str] = Field(
        default_factory=list,
        description="Patterns for secret environment variable names",
    )

    ignore: List[str] = Field(
        default_factory=list,
        description="Patterns for ignored environment variable names",
    )


class SecretsTaskSettings(BaseModel):
    environment: SecretsTaskEnvironment = Field(
        default_factory=SecretsTaskEnvironment,
        description="Secret environment variable matching settings",
    )
