import unittest

from app.server import build_health_payload


class TestServer(unittest.TestCase):
    def test_health_payload_reports_ok(self) -> None:
        payload = build_health_payload()
        self.assertEqual(payload["status"], "ok")
        self.assertIn("app", payload)
        self.assertIn("environment", payload)
        self.assertIn("version", payload)


if __name__ == "__main__":
    unittest.main()
