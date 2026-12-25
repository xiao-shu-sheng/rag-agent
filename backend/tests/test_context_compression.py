import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from langchain_core.messages import AIMessage, HumanMessage
from app.services.context_compression import ContextSettings, compress_history


class CompressionTests(unittest.TestCase):
    def test_short_history_is_unchanged(self):
        model = Mock()
        history = [HumanMessage(content="你好")]
        self.assertEqual(compress_history(model, history, settings=ContextSettings()), history)
        model.invoke.assert_not_called()

    def test_long_history_is_summarized_and_recent_retained(self):
        model = Mock()
        model.invoke.return_value = SimpleNamespace(content="用户目标摘要", usage_metadata={"total_tokens": 5})
        usage = Mock()
        history = [HumanMessage(content="旧问题" * 500), AIMessage(content="旧回答" * 500),
                   HumanMessage(content="最近问题"), AIMessage(content="最近回答")]
        settings = ContextSettings(context_trigger_chars=1000, context_recent_messages=2)
        result = compress_history(model, history, usage, settings)
        self.assertIn("用户目标摘要", result[0].content)
        self.assertEqual(result[-2:], history[-2:])
        usage.assert_called()

    def test_summary_failure_falls_back_to_recent_window(self):
        model = Mock()
        model.invoke.side_effect = RuntimeError("unavailable")
        history = [HumanMessage(content="长" * 2000), AIMessage(content="答"), HumanMessage(content="新")]
        settings = ContextSettings(context_trigger_chars=1000, context_recent_messages=2)
        self.assertEqual(compress_history(model, history, settings=settings), history[-2:])

    def test_disabled(self):
        model = Mock()
        history = [HumanMessage(content="长" * 13000)]
        self.assertEqual(compress_history(model, history, settings=ContextSettings(context_compression_enabled=False)), history)
        model.invoke.assert_not_called()
