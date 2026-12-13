import asyncio
import json
import logging
import sys

from loop import get_event_loop
from tasks.collect import collect_task
from tasks.vulns.osv import osv_vuln_task

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(levelname)s %(name)s: %(message)s",
)

logger = logging.getLogger(__name__)


async def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")

    collect_result = collect_task()

    osv_result = await osv_vuln_task(
        images=collect_result.docker.images,
        requirements=collect_result.requirements,
        dockerfiles=collect_result.docker.dockerfiles,
    )

    result_json = {
        "project": collect_result.model_dump(mode="json"),
        "osv": osv_result.model_dump(mode="json"),
    }

    print(json.dumps(result_json, ensure_ascii=False, indent=2,))


if __name__ == "__main__":
    get_event_loop().run_until_complete(main())
