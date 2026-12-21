from enum import StrEnum

__all__ = ["PackageReportSection"]


class PackageReportSection(StrEnum):
    VULNS = "vulns"
    VERSIONS = "versions"
