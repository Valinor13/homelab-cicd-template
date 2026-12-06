import unittest

from app.server import SECURITY_HEADERS, build_health_payload, render_landing_page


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
        self.assertIn('href="/styles.css"', html)
        self.assertIn('src="/app.js"', html)

    def test_security_headers_enforce_strict_csp(self) -> None:
        csp = SECURITY_HEADERS["Content-Security-Policy"]
        self.assertNotIn("unsafe-inline", csp)
        self.assertEqual(SECURITY_HEADERS["X-Content-Type-Options"], "nosniff")
        self.assertEqual(SECURITY_HEADERS["X-Frame-Options"], "DENY")


if __name__ == "__main__":
    unittest.main()
