from pathlib import Path
from typing import List, Optional

from pydantic import BaseModel, Field

__all__ = [
    "RequirementError",
    "RequirementPackage",
    "RequirementResult",
]


class RequirementError(BaseModel):
    type: str = Field(
        ...,
        description="Type of error encountered while reading or parsing the file",
    )

    message: str = Field(
        ...,
        description="Description of the error",
    )


class RequirementPackage(BaseModel):
    name: Optional[str] = Field(
        default=None,
        description="Package name",
    )

    line: int = Field(
        ...,
        description="One-based line number in the requirements file",
    )

    specifier: List[str] = Field(
        default_factory=list,
        description="Package version constraints",
    )

    version: Optional[str] = Field(
        default=None,
        description="Exact package version when pinned",
    )

    pinned: Optional[bool] = Field(
        default=None,
        description="Whether the package is pinned to an exact version, when determined",
    )

    error: Optional[RequirementError] = Field(
        default=None,
        description="Error encountered while parsing the package",
    )



class RequirementResult(BaseModel):
    file: Path = Field(
        ...,
        description="Path to the requirements file",
    )

    packages: List[RequirementPackage] = Field(
        default_factory=list,
        description="Packages parsed from the requirements file",
    )

    error: Optional[RequirementError] = Field(
        default=None,
        description="Error encountered while reading or parsing the file",
    )
