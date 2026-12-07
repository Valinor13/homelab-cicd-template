import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import server


class ApiStubHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        body = b'{"message":"hello from stub"}'
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args) -> None:
        return


class TestWebServer(unittest.TestCase):
    def test_page_shows_api_message(self) -> None:
        self.assertIn("hello from api", server.render_page("hello from api"))

    def test_page_escapes_message(self) -> None:
        self.assertNotIn("<script>", server.render_page("<script>"))

    def test_page_notes_unavailable_api(self) -> None:
        self.assertIn("API unavailable", server.render_page(None))

    def test_read_api_url_uses_baked_file(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            url_file = Path(directory) / "api_url.txt"
            url_file.write_text("http://example.internal:9000", encoding="utf-8")
            original = server.API_URL_FILE
            server.API_URL_FILE = url_file
            try:
                self.assertEqual(server.read_api_url(), "http://example.internal:9000")
            finally:
                server.API_URL_FILE = original

    def test_read_api_url_falls_back_to_default(self) -> None:
        original = server.API_URL_FILE
        server.API_URL_FILE = Path("/nonexistent/api_url.txt")
        try:
            self.assertEqual(server.read_api_url(), server.DEFAULT_API_URL)
        finally:
            server.API_URL_FILE = original

    def test_fetch_returns_none_for_unreachable_api(self) -> None:
        self.assertIsNone(server.fetch_api_message("http://127.0.0.1:1"))

    def test_fetch_rejects_non_http_scheme(self) -> None:
        self.assertIsNone(server.fetch_api_message("file:///etc/passwd"))

    def test_fetch_reads_message_from_api(self) -> None:
        httpd = HTTPServer(("127.0.0.1", 0), ApiStubHandler)
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            url = f"http://127.0.0.1:{httpd.server_address[1]}"
            self.assertEqual(server.fetch_api_message(url), "hello from stub")
        finally:
            httpd.shutdown()
            httpd.server_close()
            thread.join()


if __name__ == "__main__":
    unittest.main()
