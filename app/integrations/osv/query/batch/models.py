from typing import List
from pydantic import Field

from ..models import OsvQueryRequest, OsvQueryResponse

from ...models import OsvEntity


__all__ = [
    "OsvBatchQueryRequest",
    "OsvBatchQueryResponse",
]


class OsvBatchQueryRequest(OsvEntity):
    queries: List[OsvQueryRequest] = Field(
        ...,
        min_length=1,
        max_length=1000,
        description="OSV package version queries",
    )


class OsvBatchQueryResponse(OsvEntity):
    results: List[OsvQueryResponse] = Field(
        default_factory=list,
        description="Results matching batch query order",
    )
