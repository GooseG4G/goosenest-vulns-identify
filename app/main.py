import argparse
import asyncio
import json
import logging
from pathlib import Path

from loop import get_event_loop
from tasks.osv.query import query_project_vulnerabilities
from tasks.project.scan import scan_project_task

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(levelname)s %(name)s: %(message)s",
)

logger = logging.getLogger(__name__)


async def main() -> None:
    parser = argparse.ArgumentParser(description="Scan a project")
    parser.add_argument("project", type=Path)
    parser.add_argument("--docker-binary", default="docker")
    arguments = parser.parse_args()

    project_result = scan_project_task(
        project=arguments.project,
        docker_binary=arguments.docker_binary,
    )

    osv_result = await query_project_vulnerabilities(project_result.images)

    print(json.dumps(
        {
            "project": project_result.model_dump(mode="json"),
            "osv": osv_result.model_dump(mode="json"),
        },
        ensure_ascii=False,
        indent=2,
    ))


if __name__ == "__main__":
    get_event_loop().run_until_complete(main())
