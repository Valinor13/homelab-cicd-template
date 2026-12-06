import unittest

from app.server import build_health_payload, render_landing_page


class TestServer(unittest.TestCase):
    def test_health_payload_reports_ok(self) -> None:
        payload = build_health_payload()
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["brand"], "Vann Home Labs")
        self.assertIn("app", payload)
        self.assertIn("environment", payload)
        self.assertIn("version", payload)
        self.assertIn("seed_data_enabled", payload)

    def test_landing_page_renders_vann_home_labs_brand(self) -> None:
        html = render_landing_page()
        self.assertIn("Vann", html)
        self.assertIn("Home Labs", html)
        self.assertIn("Template Online", html)
        self.assertIn("<svg", html)


if __name__ == "__main__":
    unittest.main()
