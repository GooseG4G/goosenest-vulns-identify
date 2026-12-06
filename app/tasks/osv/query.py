import logging
from typing import List

from integrations.docker.image.models import DockerImageResult
from integrations.osv.models import (
    OsvBatchQuery,
    OsvBatchResult,
    OsvPackage,
    OsvQuery,
)
from integrations.osv.osv import get_osv_client

logger = logging.getLogger(__name__)

__all__ = ["query_project_vulnerabilities"]


async def query_project_vulnerabilities(
    images: List[DockerImageResult],
) -> OsvBatchResult:
    queries: List[OsvQuery] = []

    for image in images:
        for package in image.apt.packages:
            queries.append(OsvQuery(
                package=OsvPackage(
                    name=package.name,
                    ecosystem="Debian",
                ),
                version=package.version,
            ))

        for package in image.pip.packages:
            queries.append(OsvQuery(
                package=OsvPackage(
                    name=package.name,
                    ecosystem="PyPI",
                ),
                version=package.version,
            ))

    if not queries:
        return OsvBatchResult(results=[])

    batch = OsvBatchQuery(queries=queries[:1000])
    client = get_osv_client()
    response = await client.post(
        "/querybatch",
        json=batch.model_dump(exclude_none=True),
    )
    response.raise_for_status()

    result = OsvBatchResult.model_validate(response.json())
    logger.info("OSV queries completed: %d", len(batch.queries))

    return result
