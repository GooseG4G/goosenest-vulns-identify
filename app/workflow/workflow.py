from typing import List

from .settings.settings import WorkflowSettings
from .tasks.types import TaskResult

from .reports import report_task
from .tasks.matches import matches_task
from .tasks.packages.vulns import vulns_task
from .tasks.packages.versions import package_versions_task
from .tasks.images.versions import image_versions_task
from .tasks.issues.nginx import nginx_issue_task
from .tasks.issues.postgres import postgres_issue_task
from .tasks.services import services_task
from .tasks.git import git_task


__all__ = ["workflow"]


async def workflow(settings: WorkflowSettings) -> str:
    matches_result = matches_task(
        project_settings=settings.project,
        matcher_settings=settings.matchers,
        docker_settings=settings.docker,
    )

    vuln_results = await vulns_task(matches_result)
    package_versions = package_versions_task(matches_result)
    image_versions = image_versions_task(matches_result)
    nginx_results = nginx_issue_task(matches_result)
    postgres_results = postgres_issue_task(matches_result)

    services_result = services_task(
        matches_result,
        settings.tasks.services,
        settings.secrets.environment,
    )

    git_result = git_task(
        matches_result,
        settings.project,
        settings.git,
        settings.matchers.secrets.content,
    )

    results: List[TaskResult] = [
        *vuln_results,
        *package_versions,
        *image_versions,
        *nginx_results,
        postgres_results,
        *services_result,
        git_result,
    ]

    report = report_task(results)
    return report
