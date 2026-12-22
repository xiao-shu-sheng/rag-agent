import unittest
from unittest.mock import MagicMock
from uuid import uuid4

from app.database.documents import Document
from app.services.document_index import index_document, split_document


class DocumentIndexTests(unittest.TestCase):
    def test_chunks_and_reindex(self) -> None:
        document = Document(id=uuid4(), name="recipe.md", content=("菜谱。" * 400).encode(),
                            source="default", owner_id=None, media_type="text/markdown")
        chunks = split_document(document)
        self.assertGreater(len(chunks), 1)
        self.assertEqual(chunks[0].metadata["document_id"], str(document.id))
        store = MagicMock()
        store.get.return_value = {"ids": [f"{document.id}:999"]}
        self.assertEqual(index_document(document, store), len(chunks))
        store.delete.assert_called_once_with(ids=[f"{document.id}:999"])

    def test_empty_document(self) -> None:
        document = Document(id=uuid4(), name="empty.txt", content=b" ",
                            source="default", owner_id=None)
        with self.assertRaises(ValueError):
            index_document(document, MagicMock())
