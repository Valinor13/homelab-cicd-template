"""Minimal starter HTTP service with a /healthz endpoint.

Replace everything in app/ with your real application (any language/runtime).
"""

from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os


APP_NAME = os.environ.get("APP_NAME", "homelab-sample-app")
APP_ENV = os.environ.get("APP_ENV", "dev")
APP_VERSION = os.environ.get("APP_VERSION", "0.1.0-dev")
SEED_DATA = os.environ.get("SEED_DATA", "false").lower() == "true"
PORT = int(os.environ.get("PORT", "8080"))


def build_health_payload() -> dict:
    return {
        "status": "ok",
        "app": APP_NAME,
        "environment": APP_ENV,
        "version": APP_VERSION,
    }


class Handler(BaseHTTPRequestHandler):
    def _send_json(self, status_code: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path in ("/healthz", "/health"):
            self._send_json(200, build_health_payload())
            return
        if self.path == "/":
            self._send_json(
                200,
                {
                    "message": f"Hello from {APP_NAME}",
                    "environment": APP_ENV,
                    "version": APP_VERSION,
                    "seed_data_enabled": SEED_DATA,
                },
            )
            return
        self._send_json(404, {"error": "not_found"})

    def log_message(self, format: str, *args) -> None:
        # Structured single-line stdout logging for container logs
        print(f"[{APP_ENV}] {self.address_string()} - {format % args}", flush=True)


def main() -> None:
    server = HTTPServer(("0.0.0.0", PORT), Handler)
    print(f"Starting {APP_NAME} ({APP_VERSION}) in {APP_ENV} on :{PORT}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
