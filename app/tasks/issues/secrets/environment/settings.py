from typing import Any, Dict, List

from pydantic import BaseModel, Field, model_validator

__all__ = ["IssuesEnvironmentServiceSettings", "IssuesEnvironmentSettings"]


class IssuesEnvironmentServiceSettings(BaseModel):
    variables: List[str] = Field(
        default_factory=list,
        description="Secret environment variables allowed for the service",
    )

    @model_validator(mode="before")
    @classmethod
    def validate_variables(cls, value: Any) -> Any:
        if isinstance(value, list):
            return {"variables": value}

        return value


class IssuesEnvironmentSettings(BaseModel):
    match: List[str] = Field(
        default_factory=list,
        description="Patterns for secret environment variable names",
    )

    services: Dict[str, IssuesEnvironmentServiceSettings] = Field(
        default_factory=dict,
        description="Allowed secret environment variables by service",
    )

    @model_validator(mode="before")
    @classmethod
    def validate_services(cls, value: Any) -> Any:
        if not isinstance(value, dict):
            return value

        data = value.copy()
        services = data.get("services", {})

        if not isinstance(services, dict):
            return data

        services = services.copy()

        for name in value:
            if name in {"match", "services"}:
                continue

            if name in services:
                raise ValueError(f"Duplicate service settings: {name}")

            services[name] = data.pop(name)

        data["services"] = services

        return data
