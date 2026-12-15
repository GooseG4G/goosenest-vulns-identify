from enum import StrEnum

__all__ = ["CrossplaneStatus"]


class CrossplaneStatus(StrEnum):
    OK = "ok"
    FAILED = "failed"
