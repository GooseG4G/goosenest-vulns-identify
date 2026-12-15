from typing import Any

from pydantic import BaseModel, Field, model_validator

__all__ = ["DockerSettings"]


class DockerSettings(BaseModel):
    binary: str = Field(
        default="docker",
        description="Docker CLI executable",
    )

    @model_validator(mode="before")
    @classmethod
    def validate_docker(cls, value: Any) -> Any:
        if isinstance(value, str):
            return {"binary": value}

        return value
