import tempfile
import unittest
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.database.postgres import Base
from app.services.default_documents import import_markdown
import app.database.models


class DefaultDocumentTests(unittest.TestCase):
    def test_import_reuses_existing_source(self) -> None:
        engine = create_engine("sqlite://")
        Base.metadata.create_all(engine)
        with tempfile.TemporaryDirectory() as directory, Session(engine) as db:
            path = Path(directory) / "recipe.md"
            path.write_text("菜谱", encoding="utf-8")
            first = import_markdown(db, path, "recipes/recipe.md")
            second = import_markdown(db, path, "recipes/recipe.md")
            self.assertEqual(first.id, second.id)
            self.assertEqual(first.content.decode(), "菜谱")
        engine.dispose()
