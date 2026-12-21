from collections import defaultdict
from typing import DefaultDict, List

from ...tasks.packages.versions.models import PackageVersionResult
from ...tasks.packages.vulns.models import PackageVulnResult
from ...tasks.types import TaskResult

from .enums import PackageReportSection
from .versions import _format_package_version
from .vulns import _format_package_vuln


def _get_package_section(result: TaskResult) -> PackageReportSection:
    if isinstance(result, PackageVulnResult):
        return PackageReportSection.VULNS

    if isinstance(result, PackageVersionResult):
        return PackageReportSection.VERSIONS

    error_message = (
        f"Unsupported package result: "
        f"{type(result).__name__}"
    )

    raise TypeError(error_message)


def format_package_result(result: TaskResult) -> str:
    if isinstance(result, PackageVulnResult):
        return _format_package_vuln(result)

    if isinstance(result, PackageVersionResult):
        return _format_package_version(result)

    error_message = (
        f"Unsupported package result: "
        f"{type(result).__name__}"
    )

    raise TypeError(error_message)


def format_package_results(results: List[TaskResult]) -> str:
    sections: DefaultDict[PackageReportSection, List[TaskResult]] = defaultdict(list)

    for result in results:
        sections[_get_package_section(result)].append(result)

    titles = {
        PackageReportSection.VULNS: "Известные уязвимости",
        PackageReportSection.VERSIONS: "Незакреплённые версии",
    }

    lines: List[str] = []

    for section in titles:
        items = sections[section]

        if not items:
            continue

        content = [f"## {titles[section]}"]

        for item in items:
            content.extend(["", format_package_result(item)])

        if lines:
            lines.append("")

        lines.extend(content)

    return "\n".join(lines)
