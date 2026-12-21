from typing import TypeAlias, Union

from .nginx.models import NginxIssueResult
from .postgres.models import PostgresIssueResult

__all__ = ["IssueTaskResult"]


IssueTaskResult: TypeAlias = Union[
    NginxIssueResult,
    PostgresIssueResult,
]
