from typing import Any, Dict, List

from pydantic import BaseModel, Field, model_validator

__all__ = ["IssuesSecretFileServiceSettings", "IssuesSecretFilesSettings"]


class IssuesSecretFileServiceSettings(BaseModel):
    files: List[str] = Field(
        default_factory=list,
        description="Secret files allowed for the service",
    )

    @model_validator(mode="before")
    @classmethod
    def validate_files(cls, value: Any) -> Any:
        if isinstance(value, list):
            return {"files": value}

        return value


class IssuesSecretFilesSettings(BaseModel):
    services: Dict[str, IssuesSecretFileServiceSettings] = Field(
        default_factory=dict,
        description="Allowed secret files by service",
    )
