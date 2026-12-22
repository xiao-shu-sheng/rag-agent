import unittest

from app.observability import response_summary


class LoggingTests(unittest.TestCase):
    def test_summary_omits_private_content(self) -> None:
        result = response_summary({"status": "ok", "access_token": "secret",
                                   "content": "private", "email": "private"})
        self.assertEqual(result, {"status": "ok"})

    def test_list_summary(self) -> None:
        result = response_summary([{"index_status": "ready", "name": "private"}])
        self.assertEqual(result, {"count": 1, "sample": [{"index_status": "ready"}]})
