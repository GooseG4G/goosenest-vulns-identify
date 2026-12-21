from enum import StrEnum

__all__ = ["PostgresIssueType"]


class PostgresIssueType(StrEnum):
    TRUST_AUTHENTICATION = "trust_authentication"
