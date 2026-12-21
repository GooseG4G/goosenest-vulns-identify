import logging
import sys

from datetime import datetime
from pathlib import Path

from loop import get_event_loop
from workflow.settings.settings import get_workflow_settings
from workflow.workflow import workflow

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(levelname)s %(name)s: %(message)s",
)

logger = logging.getLogger(__name__)


def _save_report(
    project_root: Path,
    report: str,
) -> Path:
    reports_root = project_root / "reports"
    reports_root.mkdir(parents=True, exist_ok=True)

    timestamp = (
        datetime.now()
        .strftime("%Y-%m-%d_%H-%M-%S")
    )
    name = f"report-{timestamp}"
    index = 0

    while True:
        suffix = (
            f"-{index}" if index
            else ""
        )
        filepath = reports_root / f"{name}{suffix}.md"

        try:
            with filepath.open("x", encoding="utf-8") as stream:
                stream.write(report)

            return filepath

        except FileExistsError:
            index += 1


async def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")

    settings = get_workflow_settings()

    ignore = [
        *settings.project.ignore,
        "/reports/",
    ]

    project = settings.project.model_copy(
        update={"ignore": ignore},
    )

    settings = settings.model_copy(
        update={"project": project},
    )

    report = await workflow(settings)

    filepath = _save_report(
        project.root,
        report,
    )

    logger.info("Report saved to %s", filepath)


if __name__ == "__main__":
    get_event_loop().run_until_complete(main())
