import unittest

from sqlalchemy.orm import configure_mappers

from app.database import models
from app.database.activity import ModelUsage
from app.database.model_settings import UserModelCredential, UserModelPreference
from app.database.postgres import Base


class ModelTests(unittest.TestCase):
    def test_tables_and_relationships(self) -> None:
        configure_mappers()
        self.assertTrue({"users", "chat_sessions", "chat_messages"} <= set(Base.metadata.tables))
        key = next(iter(models.ChatSession.__table__.c.user_id.foreign_keys))
        self.assertEqual(key.target_fullname, "users.id")
        self.assertTrue(models.User.__table__.c.email.unique)
        self.assertTrue(models.User.__table__.c.phone.unique)
        self.assertTrue({"user_model_preferences", "user_model_credentials"} <= set(Base.metadata.tables))
        self.assertTrue(UserModelPreference.__table__.c.user_id.primary_key)
        self.assertTrue(UserModelCredential.__table__.c.provider.primary_key)
        self.assertTrue({"provider", "model"} <= set(ModelUsage.__table__.c.keys()))
