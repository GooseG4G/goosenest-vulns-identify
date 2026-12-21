from enum import StrEnum

__all__ = ["NginxIssueType"]


class NginxIssueType(StrEnum):
    HTTP_WITHOUT_HTTPS_REDIRECT = "http_without_https_redirect"
