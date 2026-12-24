import logging
import sys

from datetime import datetime
from pathlib import Path

from loop import get_event_loop
from workflow.reports.export import render_html, render_pdf
from workflow.settings.settings import get_workflow_settings
from workflow.workflow import workflow

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(levelname)s %(name)s: %(message)s",
)

logger = logging.getLogger(__name__)
logging.getLogger("fontTools").setLevel(logging.WARNING)
logging.getLogger("weasyprint").setLevel(logging.WARNING)


def _save_report(
    project_root: Path,
    report: str,
) -> Path:
    reports_root = (
        project_root /
        "reports"
    )

    reports_root.mkdir(
        parents=True,
        exist_ok=True
    )

    timestamp = (
        datetime.now()
        .strftime("%Y-%m-%d_%H-%M-%S")
    )

    name = f"report-{timestamp}"

    markdown_path = (
        reports_root /
        f"{name}.md"
    )

    html_path = (
        reports_root /
        f"{name}.html"
    )

    pdf_path = (
        reports_root /
        f"{name}.pdf"
    )

    html = render_html(report)
    pdf = render_pdf(html)

    markdown_path.write_text(
        report,
        encoding="utf-8",
    )

    html_path.write_text(
        html,
        encoding="utf-8",
    )

    pdf_path.write_bytes(pdf)

    return markdown_path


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

    logger.info("Reports saved to %s (.md, .html, .pdf)",
                filepath.with_suffix(""))


if __name__ == "__main__":
    get_event_loop().run_until_complete(main())
