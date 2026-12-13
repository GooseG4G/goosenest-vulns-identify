from pathlib import Path
from typing import List, Literal, Optional, Union

from pydantic import BaseModel, Field

from integrations.osv.query.models import OsvQueryRequest
from integrations.osv.query.models import OsvQueryResponse

__all__ = [
    "DockerfilePackageSource",
    "DockerImagePackageSource",
    "OsvPackageSource",
    "OsvVulnerabilityMatch",
    "OsvVulnerabilityResult",
    "RequirementPackageSource",
]


class RequirementPackageSource(BaseModel):
    type: Literal["requirements"] = Field(
        default="requirements",
        description="Package source type",
    )

    file: Path = Field(
        ...,
        description="Requirements file containing the package",
    )

    line: int = Field(
        ...,
        description="One-based package line number",
    )


class DockerfilePackageSource(BaseModel):
    type: Literal["dockerfile"] = Field(
        default="dockerfile",
        description="Package source type",
    )

    file: Path = Field(
        ...,
        description="Dockerfile containing the package installation",
    )

    line: int = Field(
        ...,
        description="One-based RUN instruction line number",
    )

    reference: Optional[str] = Field(
        default=None,
        description="Original RUN instruction",
    )

    manager: Literal["apt", "pip"] = Field(
        default="apt",
        description="Package manager used by the instruction",
    )


class DockerImagePackageSource(BaseModel):
    type: Literal["docker_image"] = Field(
        default="docker_image",
        description="Package source type",
    )

    image: str = Field(
        ...,
        description="Scanned Docker image reference",
    )

    manager: Literal["apt", "pip", "apk"] = Field(
        ...,
        description="Package manager that owns the installed package",
    )


OsvPackageSource = Union[
    RequirementPackageSource,
    DockerfilePackageSource,
    DockerImagePackageSource,
]


class OsvVulnerabilityMatch(BaseModel):
    query: OsvQueryRequest = Field(
        ...,
        description="Package version query sent to OSV",
    )

    sources: List[OsvPackageSource] = Field(
        default_factory=list,
        description="Locations where the package was discovered",
    )

    result: OsvQueryResponse = Field(
        ...,
        description="Vulnerabilities returned for the query",
    )


class OsvVulnerabilityResult(BaseModel):
    matches: List[OsvVulnerabilityMatch] = Field(
        default_factory=list,
        description="OSV results associated with package queries",
    )
