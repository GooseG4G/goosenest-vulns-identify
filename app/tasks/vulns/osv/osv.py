import asyncio
import logging
from typing import Dict, List, Optional, Tuple

from integrations.scanner.docker.dockerfile.models import DockerfileScan
from integrations.scanner.docker.image.models import DockerImageScan
from integrations.osv import get_osv_client
from integrations.osv.query.models import OsvQueryPackage, OsvQueryRequest
from integrations.osv.query.batch.models import OsvBatchQueryRequest, OsvBatchQueryResponse
from integrations.osv.vulns.models import OsvVulnEntity
from integrations.scanner.requirements.models import RequirementsScan

from .models import (
    DockerfilePackageSource,
    DockerImagePackageSource,
    OsvPackageSource,
    OsvVulnerabilityMatch,
    OsvVulnerabilityResult,
    RequirementPackageSource,
)

logger = logging.getLogger(__name__)

__all__ = ["osv_vuln_task"]


async def osv_vuln_task(
    images: List[DockerImageScan],
    requirements: Optional[List[RequirementsScan]] = None,
    dockerfiles: Optional[List[DockerfileScan]] = None,
) -> OsvVulnerabilityResult:
    queries: Dict[Tuple[str, str, str], OsvQueryRequest] = {}
    sources: Dict[Tuple[str, str, str], List[OsvPackageSource]] = {}

    for requirement in requirements or []:
        for package in requirement.packages:
            if package.name is None or package.version is None:
                continue

            key = (
                "PyPI",
                package.name,
                package.version,
            )

            if key not in queries:
                queries[key] = OsvQueryRequest(
                    package=OsvQueryPackage(
                        name=package.name,
                        ecosystem="PyPI",
                    ),
                    version=package.version,
                )

                sources[key] = []

            source = RequirementPackageSource(
                file=requirement.path,
                line=package.line,
            )

            sources[key].append(source)

    for dockerfile in dockerfiles or []:
        for run in dockerfile.runs:
            for manager, ecosystem, scan in (
                ("apt", "Debian", run.apt),
                ("pip", "PyPI", run.pip),
            ):
                for package in scan.packages:
                    if package.name is None or package.version is None:
                        continue

                    key = (
                        ecosystem,
                        package.name,
                        package.version,
                    )

                    if key not in queries:
                        queries[key] = OsvQueryRequest(
                            package=OsvQueryPackage(
                                name=package.name,
                                ecosystem=ecosystem,
                            ),
                            version=package.version,
                        )

                        sources[key] = []

                    source = DockerfilePackageSource(
                        file=dockerfile.path,
                        line=run.line,
                        reference=run.reference,
                        manager=manager,
                    )

                    sources[key].append(source)

    for image in images:
        for package in image.apt.packages:
            key = (
                "Debian",
                package.name,
                package.version,
            )

            if key not in queries:
                queries[key] = OsvQueryRequest(
                    package=OsvQueryPackage(
                        name=package.name,
                        ecosystem="Debian",
                    ),
                    version=package.version,
                )

                sources[key] = []

            source = DockerImagePackageSource(
                image=image.image.reference,
                manager="apt",
            )

            sources[key].append(source)

        for package in image.pip.packages:
            key = (
                "PyPI",
                package.name,
                package.version,
            )

            if key not in queries:
                queries[key] = OsvQueryRequest(
                    package=OsvQueryPackage(
                        name=package.name,
                        ecosystem="PyPI",
                    ),
                    version=package.version,
                )

                sources[key] = []

            source = DockerImagePackageSource(
                image=image.image.reference,
                manager="pip",
            )

            sources[key].append(source)

    if not queries:
        result = OsvVulnerabilityResult()

        return result

    keys = list(queries)[:1000]
    batch = OsvBatchQueryRequest(
        queries=[queries[key] for key in keys],
    )
    client = get_osv_client()

    response = await client.post(
        "/v1/querybatch",
        json=batch.model_dump(exclude_none=True, by_alias=True),
    )

    response.raise_for_status()

    batch_result = OsvBatchQueryResponse.model_validate(response.json())
    vulnerability_ids = sorted({
        vulnerability.id
        for query_result in batch_result.results
        for vulnerability in query_result.vulns
    })

    detail_responses = await asyncio.gather(*(
        client.get(f"/v1/vulns/{vulnerability_id}")
        for vulnerability_id in vulnerability_ids
    ))

    vulnerabilities: Dict[str, OsvVulnEntity] = {}

    for detail_response in detail_responses:
        detail_response.raise_for_status()

        vulnerability = OsvVulnEntity.model_validate(
            detail_response.json()
        )

        vulnerabilities[vulnerability.id] = vulnerability

    matches: List[OsvVulnerabilityMatch] = []

    for key, query_result in zip(keys, batch_result.results):
        detailed_vulnerabilities = [
            vulnerabilities.get(vulnerability.id, vulnerability)
            for vulnerability in query_result.vulns
        ]

        query_result = query_result.model_copy(
            update={"vulns": detailed_vulnerabilities},
        )

        match = OsvVulnerabilityMatch(
            query=queries[key],
            sources=sources[key],
            result=query_result,
        )

        matches.append(match)

    result = OsvVulnerabilityResult(matches=matches)

    logger.info(
        "OSV queries completed: %d",
        len(batch.queries),
    )

    return result
