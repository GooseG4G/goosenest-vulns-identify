from pydantic import BaseModel, Field

from .secrets import SecretIssuesSettings

from tasks.issues.ports.settings import PortsSettings

__all__ = ["IssuesSettings"]


class IssuesSettings(BaseModel):
    ports: PortsSettings = Field(
        default_factory=PortsSettings,
        description="Allowed published ports by service",
    )

    secrets: SecretIssuesSettings = Field(
        default_factory=SecretIssuesSettings,
        description="Secret checks",
    )
