import unittest
from unittest.mock import MagicMock
from uuid import uuid4

from langchain_core.documents import Document
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.checkpoint.memory import InMemorySaver
from langchain_core.language_models.fake_chat_models import FakeListChatModel

from app.services.rag import answer_question, retrieve, stream_answer


class RagTests(unittest.TestCase):
    def test_stream_answer(self) -> None:
        model = FakeListChatModel(responses=["你好世界"])
        events = list(stream_answer(model, "你好", [], [], checkpointer=InMemorySaver(), thread_id="one"))
        self.assertEqual("".join(value for kind, value in events if kind == "delta"), "你好世界")
        self.assertEqual([value for kind, value in events if kind == "answer"], ["你好世界"])

    def test_retrieval_and_answer(self) -> None:
        store = MagicMock()
        docs = [Document(page_content="材料为米饭", metadata={"name": "菜谱"})]
        store.similarity_search.return_value = docs
        self.assertEqual(retrieve(store, "材料？", uuid4()), docs)
        self.assertEqual(store.similarity_search.call_args.kwargs["k"], 3)
        model = MagicMock()
        model.invoke.return_value = AIMessage(content="使用米饭 [1]")
        self.assertEqual(answer_question(model, "材料？", [], docs), "使用米饭 [1]")

    def test_checkpoint_continues_thread(self) -> None:
        saver = InMemorySaver()
        model = MagicMock()
        model.invoke.return_value = AIMessage(content="回答")
        answer_question(model, "第一问", [], [], checkpointer=saver, thread_id="one")
        answer_question(model, "第二问", [HumanMessage(content="第一问"), AIMessage(content="回答")],
                        [], checkpointer=saver, thread_id="one")
        messages = model.invoke.call_args.args[0]
        self.assertEqual([m.content for m in messages[1:]], ["第一问", "回答", "第二问"])

    def test_uncommitted_checkpoint_is_discarded(self) -> None:
        saver = InMemorySaver()
        model = MagicMock()
        model.invoke.return_value = AIMessage(content="回答")
        answer_question(model, "未提交的问题", [], [], checkpointer=saver, thread_id="one")
        answer_question(model, "重试", [], [], checkpointer=saver, thread_id="one")
        self.assertEqual([m.content for m in model.invoke.call_args.args[0][1:]], ["重试"])
