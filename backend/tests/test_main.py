import unittest

from app.main import app, health


class HealthTests(unittest.TestCase):
    def test_health_response(self) -> None:
        self.assertEqual(health(), {"status": "ok"})

    def test_health_route_registered(self) -> None:
        self.assertTrue(any(getattr(route, "path", None) == "/health" for route in app.routes))


if __name__ == "__main__":
    unittest.main()
