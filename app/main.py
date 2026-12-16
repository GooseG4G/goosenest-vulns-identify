import logging
import sys

from loop import get_event_loop
from settings.settings import get_app_settings
from tasks.matches import matches_task
from tasks.report import report_task
from tasks.vulns import vulns_task
from tasks.versions.packages import package_versions_task
from tasks.versions.images import image_versions_task
from tasks.nginx import nginx_task
from tasks.secrets import secrets_task
from tasks.services import services_task

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(levelname)s %(name)s: %(message)s",
)

logger = logging.getLogger(__name__)


async def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")

    settings = get_app_settings()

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

    print(report)


if __name__ == "__main__":
    get_event_loop().run_until_complete(main())
