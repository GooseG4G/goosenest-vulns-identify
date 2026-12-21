import unittest

from workflow.matchers.packages.enums import PackageManager
from workflow.tasks.images.versions.models import ImageVersionResult
from workflow.tasks.issues.postgres.models import PostgresIssueResult
from workflow.tasks.packages.versions.models import PackageVersionResult
from workflow.tasks.packages.vulns.models import PackageVulnResult
from workflow.reports import report_task
from workflow.reports.images.images import format_image_results
from workflow.reports.issues.issues import format_issue_results
from workflow.reports.packages.packages import format_package_results
from workflow.reports.services import format_service_results
from workflow.reports.git import format_git_results


class ReportTaskTests(unittest.TestCase):
    def test_groups_mixed_results_by_section(self):
        results = [
            ImageVersionResult(name="nginx"),
            PackageVulnResult(id="CVE-1"),
            PackageVersionResult(name="requests", manager=PackageManager.PIP),
            ImageVersionResult(name="postgres"),
            PostgresIssueResult(),
        ]

        report = report_task(results)

        self.assertEqual(report.count("# Пакеты"), 1)
        self.assertEqual(report.count("# Образы"), 1)
        self.assertEqual(report.count("## Известные уязвимости"), 1)
        self.assertEqual(report.count("## Незакреплённые версии"), 2)
        self.assertNotIn("# Недостатки конфигурации", report)
        self.assertLess(report.index("CVE-1"), report.index("## Незакреплённые версии"))
        self.assertLess(report.index("requests"), report.index("# Образы"))
        self.assertIn("### nginx", report)
        self.assertIn("### requests", report)
        self.assertIn("### postgres", report)

    def test_unknown_result_is_not_silently_skipped(self):
        with self.assertRaisesRegex(TypeError, "Unsupported task result"):
            report_task([object()])

    def test_section_formatters_reject_other_result_types(self):
        image = ImageVersionResult(name="nginx")
        package = PackageVersionResult(name="requests", manager=PackageManager.PIP)

        for formatter in (format_package_results, format_issue_results, format_service_results, format_git_results):
            with self.subTest(formatter=formatter.__name__):
                with self.assertRaises(TypeError):
                    formatter([image])

        with self.assertRaises(TypeError):
            format_image_results([package])
