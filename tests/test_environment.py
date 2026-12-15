import unittest
from pathlib import Path
from unittest.mock import patch

from app.environment import AppEnvironment


class EnvironmentTests(unittest.TestCase):
    def test_settings_path_defaults_to_settings_yaml(self):
        with patch.dict("os.environ", {}, clear=True):
            environment = AppEnvironment(_env_file=None)

        self.assertEqual(environment.settings_path, Path("settings.yaml"))

    def test_settings_path_can_be_configured(self):
        with patch.dict("os.environ", {"SETTINGS_PATH": "config/custom.yaml"}, clear=True):
            environment = AppEnvironment(_env_file=None)

        self.assertEqual(environment.settings_path, Path("config/custom.yaml"))


if __name__ == "__main__":
    unittest.main()
