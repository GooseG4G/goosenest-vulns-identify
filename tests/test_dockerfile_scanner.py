import re
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

from workflow.matchers.docker.dockerfile.dockerfile import get_dockerfile_matcher
from workflow.matchers.docker.dockerfile.settings import DockerfileMatcherSettings


class DockerfileMatcherTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.matcher = get_dockerfile_matcher(DockerfileMatcherSettings())

    def scan(self, source):
        (self.root / "Dockerfile").write_text(source, encoding="utf-8")
        return self.matcher(self.root)[0]

    def packages(self, result):
        return [
            package for run in result.runs
            for package in run.apt.packages
        ]

    def test_invalid_image_error_is_saved_on_stage(self):
        result = self.scan("FROM invalid image\nFROM python:3.12\n")

        self.assertIsNotNone(result.stages[0].error)
        self.assertEqual(result.stages[0].reference, "FROM invalid image")
        self.assertEqual(result.stages[0].line, 1)
        self.assertIsNone(result.stages[0].image)
        self.assertIsNone(result.stages[1].error)
        self.assertEqual(result.stages[1].image.reference, "python:3.12")

    def test_stages_and_multiline_install(self):
        result = self.scan(
            "FROM --platform=linux/amd64 debian:12 AS base\n"
            "RUN apt-get update && apt-get install -y curl=1:2.3-4 \\\n"
            " ca-certificates $PACKAGES\n"
            "FROM base AS final\n"
            'RUN ["apt-get", "install", "nano"]\n'
        )
        self.assertIsNone(result.error)
        self.assertEqual(
            [item.reference for item in result.stages],
            [
                "FROM --platform=linux/amd64 debian:12 AS base",
                "FROM base AS final",
            ],
        )
        self.assertEqual(result.stages[0].image.name, "debian")
        self.assertEqual(result.stages[0].image.tag, "12")
        self.assertIsNone(result.stages[1].image)
        packages = self.packages(result)
        self.assertEqual([item.name for item in packages], ["curl", "ca-certificates", "nano"])
        self.assertEqual(packages[0].version, "1:2.3-4")
        self.assertTrue(packages[0].pinned)
        self.assertFalse(packages[1].pinned)
        self.assertEqual(result.runs[0].line, 2)
        self.assertEqual(
            [run.reference for run in result.runs],
            [
                "RUN apt-get update && apt-get install -y curl=1:2.3-4  ca-certificates $PACKAGES",
                'RUN ["apt-get", "install", "nano"]',
            ],
        )

    def test_stage_sources_and_aliases(self):
        result = self.scan(
            "FROM python:3.12 AS base\n"
            "FROM base AS final\n"
            "FROM final\n"
            "FROM nginx:1.27\n"
        )
        self.assertIsNone(result.error)
        self.assertEqual([stage.alias for stage in result.stages], ["base", "final", None, None])
        self.assertIsNone(result.stages[1].image)
        self.assertIsNone(result.stages[2].image)
        self.assertEqual(result.stages[3].image.name, "nginx")
        self.assertEqual(result.stages[3].image.tag, "1.27")

    def test_package_values_are_extracted_without_validation(self):
        result = self.scan("FROM debian:12\nRUN apt install bad=good vim\nRUN apt install nano\n")
        self.assertIsNone(result.error)
        packages = self.packages(result)
        self.assertEqual([item.name for item in packages], ["bad", "vim", "nano"])
        self.assertEqual(packages[0].version, "good")
        self.assertTrue(packages[0].pinned)

    def test_from_scratch_variable_and_digest(self):
        digest = "sha256:" + "a" * 64
        result = self.scan(
            "FROM scratch AS empty\n"
            "FROM $BASE AS dynamic\n"
            f"FROM registry.example/team/app:1@{digest} AS final\n"
        )
        self.assertIsNone(result.error)
        self.assertIsNone(result.stages[0].image)
        self.assertEqual(result.stages[0].reference, "FROM scratch AS empty")
        self.assertIsNone(result.stages[1].image)
        self.assertEqual(result.stages[1].reference, "FROM $BASE AS dynamic")
        self.assertEqual(result.stages[2].image.registry, "registry.example")
        self.assertEqual(result.stages[2].image.namespace, "team")
        self.assertEqual(result.stages[2].image.digest, digest)

    def test_invalid_from_does_not_stop_later_stage(self):
        result = self.scan("FROM debian:12 WRONG base\nFROM scratch\n")
        self.assertIsNotNone(result.stages[0].error)
        self.assertEqual(result.stages[1].reference, "FROM scratch")

    def test_conditional_packages_and_invalid_declarations(self):
        result = self.scan(
            "FROM debian:12\n"
            "RUN echo apt install fake\n"
            "RUN apt install $(cat packages)\n"
            "RUN if true; then apt install fake; fi\n"
            "RUN apt install -o option=value fake\n"
            "RUN apt install $PACKAGES curl=1.* vim\n"
        )
        packages = self.packages(result)
        self.assertEqual([item.name for item in packages], ["fake", None, "vim"])
        self.assertEqual(packages[1].reference, "curl=1.*")
        self.assertIsNotNone(packages[1].error)

    def test_shell_ast_handles_quotes_and_command_boundaries(self):
        result = self.scan(
            "FROM debian:12\n"
            'RUN echo "if; apt install fake && then" && apt-get -y install "curl=7.88.1"; apt install nano\n'
        )
        packages = self.packages(result)
        self.assertEqual([item.name for item in packages], ["curl", "nano"])
        self.assertEqual(packages[0].version, "7.88.1")

    def test_commands_in_operators_functions_and_redirects(self):
        result = self.scan(
            "FROM debian:12\n"
            "RUN apt install curl || apt install wget; apt install nano & wait\n"
            "RUN echo input | apt install vim > /tmp/log\n"
            "RUN setup() { apt install git; }\n"
        )
        self.assertIsNone(result.error)
        self.assertEqual(
            [item.name for item in self.packages(result)],
            ["curl", "wget", "nano", "vim", "git"],
        )

    def test_json_shell_commands_are_not_expanded(self):
        import json

        for executable in ("sh", "bash", "/bin/sh", "/usr/bin/bash"):
            with self.subTest(executable=executable):
                arguments = [executable, "-c", "apt update && apt install curl", "apt install fake"]
                result = self.scan("FROM debian:12\nRUN " + json.dumps(arguments) + "\n")
                self.assertEqual(self.packages(result), [])

    def test_shell_form_with_explicit_shell(self):
        result = self.scan(
            "FROM debian:12\n"
            'RUN sh -c "bash -c \'apt install curl\'"\n'
        )
        self.assertEqual(self.packages(result), [])

    def test_shell_error_is_scoped_to_run(self):
        result = self.scan(
            "FROM debian:12\n"
            'RUN apt install "unterminated\n'
            "RUN apt install nano\n"
        )
        self.assertIsNone(result.error)
        self.assertEqual(result.runs[0].error.type, "ValueError")
        self.assertEqual([item.name for item in result.runs[1].apt.packages], ["nano"])

    def test_unknown_option_does_not_return_partial_arguments(self):
        result = self.scan(
            "FROM debian:12\n"
            "RUN apt install curl -o option=value fake && apt install nano\n"
        )
        self.assertEqual([item.name for item in self.packages(result)], [])
        self.assertIn("Unexpected apt option: -o", result.runs[0].apt.error.message)

    def test_manager_error_discards_earlier_packages_and_keeps_other_manager(self):
        result = self.scan(
            "FROM python:3.12\n"
            "RUN apt install curl && apt install -o bad nano && pip install requests==2.0\n"
            "RUN pip install flask==3.0 && pip install -r requirements.txt && apt install wget\n"
        )
        self.assertEqual(result.runs[0].apt.packages, [])
        self.assertIsNotNone(result.runs[0].apt.error)
        self.assertEqual(result.runs[0].pip.packages[0].name, "requests")
        self.assertEqual(result.runs[1].pip.packages, [])
        self.assertIsNotNone(result.runs[1].pip.error)
        self.assertEqual(result.runs[1].apt.packages[0].name, "wget")

    def test_pip_and_apt_are_scanned_separately(self):
        result = self.scan(
            "FROM python:3.12\n"
            'RUN apt install curl=7.0 && pip install "requests==2.32.0" "flask>=3.0"\n'
            'RUN python -m pip install django==5.0\n'
            'RUN ["pip3", "install", "click==8.1"]\n'
        )
        run = result.runs[0]
        self.assertEqual([(item.name, item.version) for item in run.apt.packages], [("curl", "7.0")])
        self.assertEqual([(item.name, item.version) for item in run.pip.packages], [("requests", "2.32.0"), ("flask", None)])
        self.assertEqual(run.pip.packages[1].specifier, [">=3.0"])
        self.assertEqual(result.runs[1].pip.packages[0].name, "django")
        self.assertEqual(result.runs[2].pip.packages[0].name, "click")

    def test_invalid_pip_declaration_is_reported_per_package(self):
        result = self.scan(
            "FROM python:3.12\n"
            "RUN apt install curl && pip install requests==2.0 invalid@@\n"
        )
        run = result.runs[0]
        self.assertEqual([package.name for package in run.apt.packages], ["curl"])
        self.assertIsNone(run.pip.error)
        self.assertEqual(run.pip.packages[0].name, "requests")
        self.assertEqual(run.pip.packages[1].reference, "invalid@@")
        self.assertIsNotNone(run.pip.packages[1].error)

    def test_pip_declaration_errors_do_not_stop_other_packages(self):
        result = self.scan(
            "FROM python:3.12\n"
            'RUN pip install "broken==2.0,>=3.0" requests==2.0\n'
        )
        packages = result.runs[0].pip.packages
        self.assertEqual(packages[0].reference, "broken==2.0,>=3.0")
        self.assertIsNotNone(packages[0].error)
        self.assertEqual(packages[1].name, "requests")
        self.assertIsNone(result.runs[0].pip.error)

    def test_pip_install_flags_are_skipped(self):
        result = self.scan(
            "FROM python:3.12\n"
            "RUN pip install --no-cache-dir requests==2.32.0 --no-deps\n"
        )
        packages = result.runs[0].pip.packages
        self.assertEqual([(package.name, package.version) for package in packages], [("requests", "2.32.0")])

    def test_pip_global_flags_before_install(self):
        result = self.scan(
            "FROM python:3.12\n"
            "RUN python -m pip --isolated install --no-cache-dir requests==2.0\n"
            "RUN pip --unknown install flask==3.0\n"
        )
        self.assertEqual(result.runs[0].pip.packages[0].name, "requests")
        self.assertIn("Unexpected pip option: --unknown", result.runs[1].pip.error.message)

    def test_pip_unsupported_options_do_not_create_partial_results(self):
        result = self.scan(
            "FROM python:3.12\n"
            "RUN pip install requests==2.0 -r requirements.txt && apt install curl\n"
        )
        self.assertEqual(result.runs[0].pip.packages, [])
        self.assertIn("Unexpected pip option: -r", result.runs[0].pip.error.message)
        self.assertEqual(result.runs[0].apt.packages[0].name, "curl")

    def test_missing_install_command_has_empty_packages(self):
        result = self.scan(
            "FROM python:3.12\n"
            "RUN apt-get update && pip --version\n"
            "RUN pip install -r requirements.txt\n"
        )
        self.assertEqual(result.runs[0].apt.packages, [])
        self.assertEqual(result.runs[0].pip.packages, [])
        self.assertEqual(result.runs[1].apt.packages, [])
        self.assertEqual(result.runs[1].pip.packages, [])
        self.assertIn("Unexpected pip option: -r", result.runs[1].pip.error.message)

    def test_custom_path_pattern_and_file_error(self):
        scanner = get_dockerfile_matcher(
            DockerfileMatcherSettings(),
            match=["custom"],
        )
        (self.root / "custom").write_bytes(bytes([255]))
        result = scanner(self.root)[0]
        self.assertIsNotNone(result.error)


if __name__ == "__main__":
    unittest.main()
