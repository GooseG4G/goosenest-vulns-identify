from typing import DefaultDict, Dict, List, Optional, Tuple, TypeAlias

from .enums import PostgresIssueType

from workflow.matchers.docker.models import DockerMatchImage
from workflow.matchers.models import MatchResult

__all__ = [
    "PostgresIssueItem",
    "PostgresSourcesByIssue",
]


PostgresIssueItem: TypeAlias = Tuple[
    Optional[DockerMatchImage],
    Dict[str, Optional[str]],
    Tuple[MatchResult, ...],
]

PostgresSourcesByIssue: TypeAlias = DefaultDict[
    PostgresIssueType,
    List[Tuple[MatchResult, ...]],
]
