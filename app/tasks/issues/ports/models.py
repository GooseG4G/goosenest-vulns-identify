from pydantic import Field

from ..models import IssueResult

__all__ = ["PortIssue"]


class PortIssue(IssueResult):
    service: str = Field(..., description="Compose service name")
    published: int = Field(..., description="Published host port")
    target: int = Field(..., description="Container port")
    protocol: str = Field(..., description="Transport protocol")
