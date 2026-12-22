import unittest
from uuid import uuid4

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.database.models import User
from app.database.postgres import Base
from app.services.sessions import create_session, delete_session, list_events, list_messages, list_sessions


class SessionServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)
        self.first = User(
            id=uuid4(),
            username="first@example.com",
            email="first@example.com",
            phone="13800000001",
            password_hash="test",
        )
        self.second = User(
            id=uuid4(),
            username="second@example.com",
            email="second@example.com",
            phone="13800000002",
            password_hash="test",
        )
        self.db.add_all([self.first, self.second])
        self.db.commit()

    def tearDown(self) -> None:
        self.db.close()
        self.engine.dispose()

    def test_create_and_list_sessions(self) -> None:
        session = create_session(self.db, self.first.id, "示例")
        self.assertEqual([item.id for item in list_sessions(self.db, self.first.id)], [session.id])
        self.assertEqual(list_sessions(self.db, self.second.id), [])
        self.assertEqual(list_messages(self.db, self.second.id, session.id), [])

    def test_delete_keeps_events(self) -> None:
        session = create_session(self.db, self.first.id)
        self.assertFalse(delete_session(self.db, self.second.id, session.id))
        self.assertTrue(delete_session(self.db, self.first.id, session.id))
        self.assertEqual(list_sessions(self.db, self.first.id), [])
        self.assertEqual({event.action for event in list_events(self.db, self.first.id)},
                         {"create", "delete"})
        self.assertEqual(list_events(self.db, self.second.id), [])
