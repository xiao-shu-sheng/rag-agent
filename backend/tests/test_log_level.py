import logging
import unittest

from app.observability import LoggingSettings, runtime_log_level


class LogLevelTests(unittest.TestCase):
    def test_environment_levels(self) -> None:
        self.assertEqual(runtime_log_level("development"), logging.DEBUG)
        self.assertEqual(runtime_log_level(" PRODUCTION "), logging.INFO)
        self.assertEqual(runtime_log_level("unknown"), logging.INFO)

    def test_environment_variable_overrides_default(self) -> None:
        from unittest.mock import patch
        with patch.dict("os.environ", {"ENVIRONMENT": "production"}):
            self.assertEqual(LoggingSettings(_env_file=None).environment, "production")
