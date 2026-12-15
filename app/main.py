import logging
import sys

from loop import get_event_loop
from settings.settings import get_app_settings
from tasks.collect import collect_task
from tasks.report import report_task
from tasks.vulns.vulns import vulns_task
from tasks.issues.ports import ports_task
from tasks.issues.versions import versions_task

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(levelname)s %(name)s: %(message)s",
)

logger = logging.getLogger(__name__)


async def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")

    settings = get_app_settings()

    collect_result = collect_task(
        project_settings=settings.project,
        matcher_settings=settings.matchers,
        docker_settings=settings.docker,
    )
    vuln_results = await vulns_task(collect_result)
    version_results = versions_task(collect_result)
    port_results = ports_task(
        collect_result.docker,
        settings=settings.tasks.issues.ports,
    )

    report = report_task(
        vuln_results,
        issues=[*version_results, *port_results],
    )

    print(report)


if __name__ == "__main__":
    get_event_loop().run_until_complete(main())
