from enum import StrEnum

__all__ = [
    "ReportSection",
]


class ReportSection(StrEnum):
    PACKAGES = "packages"
    IMAGES = "images"
    ISSUES = "issues"
    SERVICES = "services"
    GIT = "git"
