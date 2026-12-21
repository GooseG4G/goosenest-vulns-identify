from collections import defaultdict
from typing import DefaultDict, List

from ..tasks.git.models import GitTaskResult
from ..tasks.images.types import ImageTaskResult
from ..tasks.issues.types import IssueTaskResult
from ..tasks.packages.types import PackageTaskResult
from ..tasks.services.models import ServiceTaskResult
from ..tasks.types import TaskResult

from .enums import ReportSection
from .git import format_git_results
from .images.images import format_image_results
from .issues.issues import format_issue_results
from .packages.packages import format_package_results
from .services import format_service_results

__all__ = ["report_task"]


def _get_section(result: TaskResult) -> ReportSection:
    if isinstance(result, PackageTaskResult):
        return ReportSection.PACKAGES

    if isinstance(result, ImageTaskResult):
        return ReportSection.IMAGES

    if isinstance(result, IssueTaskResult):
        return ReportSection.ISSUES

    if isinstance(result, ServiceTaskResult):
        return ReportSection.SERVICES

    if isinstance(result, GitTaskResult):
        return ReportSection.GIT

    error_message = (
        f"Unsupported task result: "
        f"{type(result).__name__}"
    )

    raise TypeError(error_message)


def _format_section(section: ReportSection, items: List[TaskResult]) -> str:
    if section == ReportSection.PACKAGES:
        return format_package_results(items)

    if section == ReportSection.IMAGES:
        return format_image_results(items)

    if section == ReportSection.ISSUES:
        return format_issue_results(items)

    if section == ReportSection.SERVICES:
        return format_service_results(items)

    if section == ReportSection.GIT:
        return format_git_results(items)

    error_message = (
        f"Unsupported report section: "
        f"{section}"
    )

    raise ValueError(error_message)


def report_task(results: List[TaskResult]) -> str:
    sections: DefaultDict[ReportSection, List[TaskResult]] = defaultdict(list)

    for result in results:
        sections[_get_section(result)].append(result)

    titles = {
        ReportSection.PACKAGES: "Пакеты",
        ReportSection.IMAGES: "Образы",
        ReportSection.ISSUES: "Недостатки конфигурации",
        ReportSection.SERVICES: "Сервисы",
        ReportSection.GIT: "Репозиторий Git",
    }

    lines: List[str] = []

    for section in titles:
        items = sections[section]

        line = _format_section(
            section,
            items
        )

        if not line:
            continue

        if lines:
            lines.append("")

        content = [
            f"# {titles[section]}",
            "",
            line,
        ]
        lines.extend(content)

    return "\n".join(lines)
