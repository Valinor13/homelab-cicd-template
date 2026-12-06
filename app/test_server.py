import unittest

from app.server import (
    SECURITY_HEADERS,
    build_evaluations_payload,
    build_health_payload,
    render_landing_page,
)


class TestServer(unittest.TestCase):
    def test_health_payload_reports_ok(self) -> None:
        payload = build_health_payload()
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["brand"], "Native Homelabs")
        self.assertIn("Osiyo", payload["greeting"])
        self.assertIn("app", payload)
        self.assertIn("environment", payload)
        self.assertIn("version", payload)
        self.assertIn("seed_data_enabled", payload)

    def test_evaluations_payload_includes_all_gates(self) -> None:
        payload = build_evaluations_payload()
        self.assertEqual(payload["brand"], "Native Homelabs")
        check_ids = {item["id"] for item in payload["checks"]}
        self.assertIn("runtime_hardening", check_ids)
        self.assertIn("unit_and_compose", check_ids)
        self.assertIn("togaf_governance", check_ids)
        self.assertIn("sast_semgrep", check_ids)
        self.assertIn("trivy_scan", check_ids)
        self.assertIn("dast_zap", check_ids)

    def test_landing_page_renders_native_homelabs_porcupine_and_cacti(self) -> None:
        html = render_landing_page()
        self.assertIn("Native", html)
        self.assertIn("Homelabs", html)
        self.assertIn("Osiyo", html)
        self.assertIn("ᎣᏏᏲ", html)
        self.assertIn("Porcupine", html)
        self.assertIn('src="/mascot.jpg"', html)
        self.assertIn("Security Testing &amp; Evaluation Report Card", html)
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
