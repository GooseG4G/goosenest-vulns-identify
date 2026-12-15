import logging
from typing import Optional

from integrations.scanner.docker import DockerSettings, get_docker_settings
from integrations.scanner.docker.compose import get_docker_compose_scanner
from integrations.scanner.docker.dockerfile import get_dockerfile_scanner
from integrations.scanner.docker.image import get_docker_image_scanner
from integrations.scanner.requirements import get_requirements_scanner
from integrations.scanner.nginx import get_nginx_scanner
from settings import ProjectSettings, get_project_settings

from .models import CollectResult, DockerCollect

__all__ = ["collect_task"]

logger = logging.getLogger(__name__)


def collect_task(
    project_settings: Optional[ProjectSettings] = None,
    docker_settings: Optional[DockerSettings] = None,
) -> CollectResult:
    project_settings = (
        project_settings if project_settings is not None
        else get_project_settings()
    )

    docker_settings = (
        docker_settings if docker_settings is not None
        else get_docker_settings()
    )

    project_root = (
        project_settings.project_root
        .resolve()
    )

    ignore = project_settings.ignore
    docker_binary = docker_settings.binary

    logger.info(
        "🔄 Collecting project %s",
        project_root,
    )

    docker_compose_results = (
        get_docker_compose_scanner(docker_binary=docker_binary)
        .exec(project_root, ignore=ignore)
    )

    dockerfile_results = (
        get_dockerfile_scanner().exec(
            project_root=project_root,
            ignore=ignore,
        )
    )

    requirement_results = (
        get_requirements_scanner().exec(
            project_root=project_root,
            ignore=ignore,
        )
    )

    nginx_results = (
        get_nginx_scanner().exec(
            project_root=project_root,
            ignore=ignore,
        )
    )

    docker_compose_images = {
        service.image.reference: service.image
        for result in docker_compose_results
        if result.config is not None
        for service in result.config.services.values()
        if service.image is not None
    }

    dockerfile_images = {
        stage.image.reference: stage.image
        for result in dockerfile_results
        for stage in result.stages
        if stage.image is not None
    }

    docker_images_by_reference = {
        **docker_compose_images,
        **dockerfile_images,
    }

    docker_images = [
        docker_images_by_reference[reference]
        for reference in sorted(docker_images_by_reference)
    ]

    docker_image_results = (
        get_docker_image_scanner(docker_binary=docker_binary)
        .exec(docker_images)
    )

    result = CollectResult(
        project=project_root,
        requirements=requirement_results,
        nginx=nginx_results,
        docker=DockerCollect(
            compose=docker_compose_results,
            dockerfiles=dockerfile_results,
            images=docker_image_results,
        ),
    )

    logger.info(
        "✅ Project %s collected",
        project_root,
    )

    return result
