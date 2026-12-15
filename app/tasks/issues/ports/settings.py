from typing import Any, Dict, List

from pydantic import BaseModel, Field, model_validator

__all__ = ["PortServiceSettings", "PortsSettings"]


class PortServiceSettings(BaseModel):
    publish: List[int] = Field(
        default_factory=list,
        description="Published ports allowed for the service",
    )

    @model_validator(mode="before")
    @classmethod
    def validate_publish(cls, value: Any) -> Any:
        if isinstance(value, list):
            return {"publish": value}

        return value


class PortsSettings(BaseModel):
    services: Dict[str, PortServiceSettings] = Field(
        default_factory=dict,
        description="Allowed published ports by Compose service",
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
            if name == "services":
                continue

            if name in services:
                raise ValueError(f"Duplicate service settings: {name}")

            services[name] = data.pop(name)

        data["services"] = services

        return data
