from typing import List, Optional
from pydantic import BaseModel, Field

from .enums import SecretContentType
from ...models import FileMatch

__all__ = [
    "SecretMatchContent",
    "SecretsContentMatch",
]


class SecretMatchContent(BaseModel):
    reference: Optional[str] = Field(
        default=None,
        description="Original line containing the potential secret, when available",
    )

    line: Optional[int] = Field(
        default=None,
        description="One-based line number, when available",
    )

    type: Optional[SecretContentType] = Field(
        default=None,
        description="Type of potential secret, when recognized",
    )


class SecretsContentMatch(FileMatch):
    matches: List[SecretMatchContent] = Field(
        default_factory=list,
        description="Potential secrets found in the file",
    )
