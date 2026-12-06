import logging
from pathlib import Path
from typing import List

from integrations.docker.dockerfile.dockerfile import get_dockerfile_scanner
from integrations.docker.compose.compose import get_docker_compose_scanner
from integrations.docker.image.image import get_docker_image_scanner
from integrations.requirements.requirements import get_requirements_scanner

from .models import ProjectScanResult

logger = logging.getLogger(__name__)

__all__ = ["scan_project_task"]


def scan_project_task(
    project: Path,
    docker_binary: str = "docker",
) -> ProjectScanResult:
    project = project.resolve()

    logger.info(
        "project.scan Started project scan for %s",
        project,
    )

    requirement_results = get_requirements_scanner().exec(project)
    dockerfile_results = get_dockerfile_scanner().exec(project)
    compose_results = get_docker_compose_scanner(
        docker_binary=docker_binary,
    ).exec(project)

    image_references = sorted({
        stage.image.reference
        for result in dockerfile_results
        for stage in result.stages
        if stage.image is not None
    })

    image_references = sorted({
        *image_references,
        *{
            service.image.reference
            for result in compose_results
            if result.config is not None
            for service in result.config.services.values()
            if service.image is not None
        },
    })

    image_results = get_docker_image_scanner(
        docker_binary=docker_binary,
    ).exec(image_references)

    result = ProjectScanResult(
        project=project,
        requirements=requirement_results,
        dockerfiles=dockerfile_results,
        compose=compose_results,
        images=image_results,
    )

    logger.info(
        "project.scan Finished project scan for %s with %d images",
        project,
        len(image_results),
    )

    return result
