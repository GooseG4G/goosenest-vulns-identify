from collections import defaultdict
from typing import DefaultDict, List

from ...tasks.issues.nginx.models import NginxIssueResult
from ...tasks.issues.postgres.models import PostgresIssueResult
from ...tasks.types import TaskResult

from .enums import IssueReportSection
from .nginx import _format_nginx_issue
from .postgres import _format_postgres_issue


def _get_issue_section(result: TaskResult) -> IssueReportSection:
    if isinstance(result, NginxIssueResult):
        return IssueReportSection.NGINX

    if isinstance(result, PostgresIssueResult):
        return IssueReportSection.POSTGRES

    error_message = (
        f"Unsupported issue result: "
        f"{type(result).__name__}"
    )

    raise TypeError(error_message)


def format_issue_result(result: TaskResult) -> str:
    if isinstance(result, NginxIssueResult):
        return _format_nginx_issue(result)

    if isinstance(result, PostgresIssueResult):
        return _format_postgres_issue(result)

    error_message = (
        f"Unsupported issue result: "
        f"{type(result).__name__}"
    )

    raise TypeError(error_message)


def format_issue_results(results: List[TaskResult]) -> str:
    sections: DefaultDict[IssueReportSection, List[TaskResult]] = defaultdict(list)

    for result in results:
        sections[_get_issue_section(result)].append(result)

    titles = {
        IssueReportSection.NGINX: "Nginx",
        IssueReportSection.POSTGRES: "PostgreSQL",
    }

    lines: List[str] = []

    for section in titles:
        items = sections[section]
        formatted_items: List[str] = []

        for item in items:
            formatted = format_issue_result(item)

            if not formatted:
                continue

            formatted_items.append(formatted)

        if not formatted_items:
            continue

        if lines:
            lines.append("")

        content = [f"## {titles[section]}"]

        for formatted in formatted_items:
            content.extend(["", formatted])

        lines.extend(content)

    return "\n".join(lines)
