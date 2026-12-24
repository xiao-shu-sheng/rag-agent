import json
import unittest
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import patch

from pydantic import SecretStr

from app.services.web_search import WebSearchError, search_web


class WebSearchTests(unittest.TestCase):
    def test_search_results(self) -> None:
        response = BytesIO(json.dumps({"organic_results": [
            {"title": "资料", "link": "https://example.com/a", "snippet": "摘要"},
            {"title": "其他", "link": "file:///a", "snippet": "忽略"},
        ]}).encode())
        with patch("app.services.web_search.SearchSettings",
                   return_value=SimpleNamespace(serp_api_key=SecretStr("test"))), \
             patch("app.services.web_search.urlopen", return_value=response):
            results = search_web("问题")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].metadata["url"], "https://example.com/a")

    def test_missing_key(self) -> None:
        with patch("app.services.web_search.SearchSettings",
                   return_value=SimpleNamespace(serp_api_key=None)):
            with self.assertRaises(WebSearchError):
                search_web("问题")
