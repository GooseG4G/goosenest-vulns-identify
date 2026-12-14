import logging
import sys

from loop import get_event_loop
from tasks.collect import collect_task
from tasks.report import report_task
from tasks.vulns.vulns import vulns_task

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(levelname)s %(name)s: %(message)s",
)

logger = logging.getLogger(__name__)


async def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")

    collect_result = collect_task()
    vuln_results = await vulns_task(collect_result)
    report = report_task(vuln_results)

    print(report)


if __name__ == "__main__":
    get_event_loop().run_until_complete(main())
