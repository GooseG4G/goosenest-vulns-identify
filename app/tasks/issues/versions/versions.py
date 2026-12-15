from typing import List

from .models import VersionIssue

from ...collect.models import CollectResult

from integrations.scanner.docker.models import DockerImage

__all__ = ["versions_task"]


def _is_unpinned_image(image: DockerImage) -> bool:
    if image.error is not None:
        return False

    if image.digest is not None:
        return False

    return image.tag is None or image.tag.lower() == "latest"


def versions_task(collect_result: CollectResult) -> List[VersionIssue]:
    results: List[VersionIssue] = []

    for requirement in collect_result.requirements:
        for package in requirement.packages:
            if package.error is not None or package.pinned is not False:
                continue

            result = VersionIssue(
                type="requirement",
                description="Requirement version is not pinned",
                reference=package.reference or package.name or "",
                path=requirement.path,
                line=package.line,
            )
            results.append(result)

    for dockerfile in collect_result.docker.dockerfiles:
        for stage in dockerfile.stages:
            if stage.image is None or not _is_unpinned_image(stage.image):
                continue

            result = VersionIssue(
                type="dockerfile_image",
                description="Dockerfile base image version is not pinned",
                reference=stage.image.reference,
                path=dockerfile.path,
                line=stage.line,
            )
            results.append(result)

        for run in dockerfile.runs:
            for manager, scan in (("apt", run.apt), ("pip", run.pip)):
                if scan.error is not None:
                    continue

                for package in scan.packages:
                    if package.error is not None or package.pinned is not False:
                        continue

                    result = VersionIssue(
                        type=f"dockerfile_{manager}",
                        description="Dockerfile package version is not pinned",
                        reference=package.reference or package.name or "",
                        path=dockerfile.path,
                        line=run.line,
                    )
                    results.append(result)

    for compose in collect_result.docker.compose:
        if compose.config is None or compose.error is not None:
            continue

        for name, service in compose.config.services.items():
            if service.image is None or not _is_unpinned_image(service.image):
                continue

            result = VersionIssue(
                type="compose_image",
                description="Compose image version is not pinned",
                reference=service.image.reference,
                path=compose.path,
                service=name,
            )
            results.append(result)

    return results
