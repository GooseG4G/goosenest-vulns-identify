from .settings.settings import WorkflowSettings

from workflow.tasks.matches import matches_task
from workflow.tasks.reports import report_task
from workflow.tasks.packages.vulns import vulns_task
from workflow.tasks.packages.versions import package_versions_task
from workflow.tasks.images.versions import image_versions_task
from workflow.tasks.issues.nginx import nginx_issue_task
from workflow.tasks.issues.postgres import postgres_issue_task
from workflow.tasks.services import services_task
from workflow.tasks.git import git_task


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

    report = report_task(
        vuln_results,
        issues=nginx_results,
        postgres_issues=postgres_results,
        package_versions=package_versions,
        image_versions=image_versions,
        services=services_result,
        git=git_result,
    )

    return report
