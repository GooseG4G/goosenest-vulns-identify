from enum import StrEnum

__all__ = ["IssueReportSection"]


class IssueReportSection(StrEnum):
    NGINX = "nginx"
    POSTGRES = "postgres"
