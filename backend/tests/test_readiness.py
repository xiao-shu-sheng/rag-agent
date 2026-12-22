import unittest

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.database.postgres import get_db
from app.main import app


class ReadinessTests(unittest.TestCase):
    def test_missing_business_tables(self) -> None:
        engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
        def database():
            with Session(engine) as db:
                yield db
        app.dependency_overrides[get_db] = database
        try:
            with TestClient(app) as client:
                self.assertEqual(client.get("/ready").status_code, 503)
        finally:
            app.dependency_overrides.pop(get_db, None)
            engine.dispose()

    def test_database_unavailable(self) -> None:
        def unavailable():
            raise OperationalError("connection", {}, Exception("unavailable"))

        app.dependency_overrides[get_db] = unavailable
        try:
            with TestClient(app) as client:
                self.assertEqual(client.get("/ready").status_code, 503)
        finally:
            app.dependency_overrides.pop(get_db, None)
