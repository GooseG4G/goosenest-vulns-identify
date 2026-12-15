from typing import Any

from pydantic import BaseModel, model_validator

__all__ = ["MatcherSettings"]


class MatcherSettings(BaseModel):
    @model_validator(mode="before")
    @classmethod
    def validate_match(cls, value: Any) -> Any:
        if isinstance(value, list):
            return {"match": value}

        return value
