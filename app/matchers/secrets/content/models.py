from typing import List, Optional
from pydantic import BaseModel, Field

from .enums import SecretType
from ...files.models import FileMatch

__all__ = [
    "SecretMatch", 
    "SecretsMatch",
]


class SecretMatch(BaseModel):
    reference: Optional[str] = Field(
        default=None,
        description="Original line containing the potential secret, when available",
    )

    line: Optional[int] = Field(
        default=None,
        description="One-based line number, when available",
    )

    type: Optional[SecretType] = Field(
        default=None,
        description="Type of potential secret, when recognized",
    )


class SecretsMatch(FileMatch):
    matches: List[SecretMatch] = Field(
        default_factory=list,
        description="Potential secrets found in the file",
    )
