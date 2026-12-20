from .settings.settings import WorkflowSettings

from workflow.tasks.matches import matches_task
from workflow.tasks.reports import report_task
from workflow.tasks.vulns import vulns_task
from workflow.tasks.versions.packages import package_versions_task
from workflow.tasks.versions.images import image_versions_task
from workflow.tasks.nginx import nginx_task
from workflow.tasks.secrets import secrets_task
from workflow.tasks.services import services_task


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
    nginx_results = nginx_task(matches_result)
    secrets_result = secrets_task(
        matches_result,
        settings.tasks.secrets.environment,
    )
    services_result = services_task(
        matches_result,
        secrets_result,
        settings.tasks.services,
    )

    report = report_task(
        vuln_results,
        issues=nginx_results,
        package_versions=package_versions,
        image_versions=image_versions,
        services=services_result,
    )

    return report
