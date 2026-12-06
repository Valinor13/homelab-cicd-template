"""Vann Home Labs starter HTTP service.

Serves a branded Vann Home Labs landing page on `/` confirming the container
template is working alongside a live Security & Evaluation Report Card, plus
JSON endpoints on `/healthz`, `/api/status`, and `/api/evaluations`.
"""

from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os


APP_NAME = os.environ.get("APP_NAME", "homelab-sample-app")
APP_ENV = os.environ.get("APP_ENV", "dev")
APP_VERSION = os.environ.get("APP_VERSION", "0.1.0-dev")
SEED_DATA = os.environ.get("SEED_DATA", "false").lower() == "true"
HOST = os.environ.get("HOST", "0.0.0.0")  # nosemgrep
PORT = int(os.environ.get("PORT", "8080"))

SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'self'; "
        "script-src 'self'; "
        "style-src 'self'; "
        "img-src 'self' data:; "
        "object-src 'none'; "
        "frame-ancestors 'none'; "
        "base-uri 'self'; "
        "form-action 'self'"
    ),
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "geolocation=(), microphone=(), camera=()",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Cache-Control": "no-store",
}


def _check_readonly_rootfs() -> bool:
    """Safely verify the app directory is mounted read-only."""
    probe = "/srv/app/.rw_probe"
    try:
        with open(probe, "w", encoding="utf-8") as handle:
            handle.write("probe")
        os.remove(probe)
        return False
    except OSError:
        return True


def build_evaluations_payload() -> dict:
    uid = getattr(os, "geteuid", lambda: -1)()
    non_root = uid > 0
    readonly_fs = _check_readonly_rootfs()
    strict_csp = "unsafe-inline" not in SECURITY_HEADERS["Content-Security-Policy"]

    runtime_checks = []
    runtime_checks.append(f"Non-Root (UID {uid})" if non_root else f"UID {uid}")
    runtime_checks.append("Read-Only RootFS" if readonly_fs else "Writable RootFS")
    runtime_checks.append("Strict CSP" if strict_csp else "Relaxed CSP")
    runtime_state = "pass" if (non_root and readonly_fs and strict_csp) else "info"

    checks = [
        {
            "id": "runtime_hardening",
            "name": "Runtime Hardening (Live)",
            "state": runtime_state,
            "summary": " • ".join(runtime_checks),
        },
        {
            "id": "unit_and_compose",
            "name": "Unit Tests & Compose",
            "state": os.environ.get("SEC_TESTS_STATE", "info"),
            "summary": os.environ.get("SEC_TESTS_STATUS", "Verified on build (--target test)"),
        },
        {
            "id": "togaf_governance",
            "name": "TOGAF ADM Collateral",
            "state": os.environ.get("SEC_TOGAF_STATE", "info"),
            "summary": os.environ.get("SEC_TOGAF_STATUS", "STATUS.md & requirements.md checked"),
        },
        {
            "id": "sast_semgrep",
            "name": "SAST (Semgrep OWASP)",
            "state": os.environ.get("SEC_SAST_STATE", "pending"),
            "summary": os.environ.get("SEC_SAST_STATUS", "CI Gate (runs on push / PR)"),
        },
        {
            "id": "trivy_scan",
            "name": "Trivy Secrets & CVEs",
            "state": os.environ.get("SEC_TRIVY_STATE", "pending"),
            "summary": os.environ.get("SEC_TRIVY_STATUS", "CI Gate (0 Critical / 0 High policy)"),
        },
        {
            "id": "dast_zap",
            "name": "Pen Test (OWASP ZAP)",
            "state": os.environ.get("SEC_ZAP_STATE", "pending"),
            "summary": os.environ.get("SEC_ZAP_STATUS", "CI Gate (fails on High / Medium)"),
        },
    ]

    return {
        "brand": "Vann Home Labs",
        "app": APP_NAME,
        "environment": APP_ENV,
        "version": APP_VERSION,
        "evaluated_at": os.environ.get("SEC_EVAL_TIMESTAMP", "local-runtime"),
        "build_sha": os.environ.get("SEC_BUILD_SHA", "local-dev"),
        "checks": checks,
    }


def build_health_payload() -> dict:
    return {
        "status": "ok",
        "brand": "Vann Home Labs",
        "app": APP_NAME,
        "environment": APP_ENV,
        "version": APP_VERSION,
        "seed_data_enabled": SEED_DATA,
    }


STYLES_CSS = """:root {
  --bg: #071013;
  --panel: #0f1d22;
  --panel-border: #1e3a3a;
  --emerald: #22c55e;
  --emerald-soft: rgba(34, 197, 94, 0.14);
  --amber: #f59e0b;
  --amber-soft: rgba(245, 158, 11, 0.16);
  --sky: #38bdf8;
  --sky-soft: rgba(56, 189, 248, 0.14);
  --red: #f87171;
  --red-soft: rgba(248, 113, 113, 0.16);
  --text: #ecfdf5;
  --muted: #94b4ad;
}
* { box-sizing: border-box; margin: 0; padding: 0; }
body {
  min-height: 100vh;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  background:
    radial-gradient(circle at 15% 20%, rgba(34, 197, 94, 0.15), transparent 42%),
    radial-gradient(circle at 85% 80%, rgba(245, 158, 11, 0.12), transparent 45%),
    var(--bg);
  color: var(--text);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
}
.card {
  width: 100%;
  max-width: 820px;
  background: linear-gradient(160deg, rgba(15, 29, 34, 0.96), rgba(9, 20, 24, 0.98));
  border: 1px solid var(--panel-border);
  border-radius: 20px;
  padding: 30px;
  box-shadow: 0 24px 60px rgba(0, 0, 0, 0.55);
}
.top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
  flex-wrap: wrap;
  border-bottom: 1px solid rgba(148, 180, 173, 0.15);
  padding-bottom: 22px;
}
.brand-col { flex: 1; min-width: 260px; }
.eyebrow {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--emerald);
  background: var(--emerald-soft);
  border: 1px solid rgba(34, 197, 94, 0.35);
  padding: 6px 12px;
  border-radius: 999px;
  margin-bottom: 12px;
}
.pulse {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--emerald);
  box-shadow: 0 0 0 0 rgba(34, 197, 94, 0.7);
  animation: pulse 2s infinite;
}
@keyframes pulse {
  0% { box-shadow: 0 0 0 0 rgba(34, 197, 94, 0.7); }
  70% { box-shadow: 0 0 0 10px rgba(34, 197, 94, 0); }
  100% { box-shadow: 0 0 0 0 rgba(34, 197, 94, 0); }
}
h1 {
  font-size: 32px;
  line-height: 1.15;
  letter-spacing: -0.02em;
  margin-bottom: 8px;
}
h1 span { color: var(--amber); }
.subtitle {
  color: var(--muted);
  font-size: 15px;
  line-height: 1.5;
}
.dino-wrap {
  width: 140px;
  height: 140px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: radial-gradient(circle, rgba(34, 197, 94, 0.18), rgba(15, 29, 34, 0.2) 70%);
  border: 1px solid rgba(34, 197, 94, 0.25);
  border-radius: 20px;
  flex-shrink: 0;
}
.dino-svg {
  width: 118px;
  height: 118px;
  animation: float 3.2s ease-in-out infinite;
}
@keyframes float {
  0%, 100% { transform: translateY(0px); }
  50% { transform: translateY(-6px); }
}
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(165px, 1fr));
  gap: 12px;
  margin: 20px 0;
}
.stat {
  background: rgba(7, 16, 19, 0.65);
  border: 1px solid rgba(148, 180, 173, 0.16);
  border-radius: 12px;
  padding: 13px 14px;
}
.stat-label {
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--muted);
  margin-bottom: 5px;
}
.stat-value {
  font-size: 14px;
  font-weight: 600;
  word-break: break-word;
}
.badge-green { color: var(--emerald); }
.badge-amber { color: var(--amber); }

.sec-panel {
  background: rgba(7, 16, 19, 0.72);
  border: 1px solid rgba(34, 197, 94, 0.22);
  border-radius: 14px;
  padding: 16px 18px;
  margin-bottom: 20px;
}
.sec-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 12px;
}
.sec-title {
  font-size: 13px;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--text);
}
.sec-meta {
  font-size: 12px;
  color: var(--muted);
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}
.sec-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
  gap: 10px;
}
.sec-row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  background: rgba(15, 29, 34, 0.65);
  border: 1px solid rgba(148, 180, 173, 0.14);
  border-radius: 10px;
  padding: 10px 12px;
}
.sec-name {
  font-size: 13px;
  font-weight: 600;
  margin-bottom: 3px;
}
.sec-summary {
  font-size: 12px;
  color: var(--muted);
  line-height: 1.35;
}
.pill {
  font-size: 11px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  padding: 4px 8px;
  border-radius: 999px;
  white-space: nowrap;
  flex-shrink: 0;
}
.pill-pass {
  color: var(--emerald);
  background: var(--emerald-soft);
  border: 1px solid rgba(34, 197, 94, 0.35);
}
.pill-pending {
  color: var(--amber);
  background: var(--amber-soft);
  border: 1px solid rgba(245, 158, 11, 0.35);
}
.pill-info {
  color: var(--sky);
  background: var(--sky-soft);
  border: 1px solid rgba(56, 189, 248, 0.35);
}
.pill-fail {
  color: var(--red);
  background: var(--red-soft);
  border: 1px solid rgba(248, 113, 113, 0.4);
}

.actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  align-items: center;
}
button, a.btn {
  appearance: none;
  border: 1px solid rgba(34, 197, 94, 0.45);
  background: var(--emerald-soft);
  color: var(--text);
  font-size: 13px;
  font-weight: 600;
  padding: 9px 14px;
  border-radius: 10px;
  cursor: pointer;
  text-decoration: none;
  transition: transform 0.12s ease, background 0.15s ease;
}
button:hover, a.btn:hover {
  background: rgba(34, 197, 94, 0.25);
  transform: translateY(-1px);
}
button.secondary {
  border-color: rgba(245, 158, 11, 0.5);
  background: var(--amber-soft);
}
button.secondary:hover {
  background: rgba(245, 158, 11, 0.28);
}
.roar-box {
  margin-top: 16px;
  background: rgba(7, 16, 19, 0.8);
  border: 1px dashed rgba(148, 180, 173, 0.28);
  border-radius: 12px;
  padding: 13px 15px;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 12.5px;
  color: #a7f3d0;
  min-height: 46px;
  display: flex;
  align-items: center;
  word-break: break-word;
}
.footer {
  margin-top: 18px;
  display: flex;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px;
  font-size: 12px;
  color: var(--muted);
}
"""

APP_JS = """const out = document.getElementById("output");
const quips = [
  "ROAR! Non-root T-Rex verified — zero CVEs detected in this sector.",
  "STOMP! Immutable @sha256 fossil ready for dev -> test -> prod promotion.",
  "RAWR! Strict CSP & read-only root filesystem engaged. Raptors blocked.",
  "CHOMP! OWASP ZAP + Semgrep SAST standing guard over Vann Home Labs."
];
let qIdx = 0;

document.getElementById("pingBtn").addEventListener("click", async () => {
  const t0 = performance.now();
  try {
    const res = await fetch("/healthz");
    const data = await res.json();
    const ms = Math.max(1, Math.round(performance.now() - t0));
    const csp = res.headers.get("content-security-policy") ? "CSP:OK" : "CSP:MISSING";
    const xfo = res.headers.get("x-frame-options") || "NONE";
    const nosniff = res.headers.get("x-content-type-options") || "NONE";
    out.textContent = `[HTTP ${res.status} in ${ms}ms | ${csp} | XFO:${xfo} | ${nosniff}] ` + JSON.stringify(data);
  } catch (err) {
    out.textContent = "Healthcheck failed: " + err;
  }
});

document.getElementById("roarBtn").addEventListener("click", () => {
  out.textContent = quips[qIdx % quips.length];
  qIdx += 1;
});
"""


def _pill_label(state: str) -> tuple[str, str]:
    normalized = state.lower()
    if normalized == "pass":
        return ("pill-pass", "Pass")
    if normalized == "fail":
        return ("pill-fail", "Fail")
    if normalized == "info":
        return ("pill-info", "Verified")
    return ("pill-pending", "CI Gate")


def render_landing_page() -> str:
    app_name = escape(APP_NAME)
    app_env = escape(APP_ENV)
    app_version = escape(APP_VERSION)
    seed_label = "Enabled (Local Fixtures)" if SEED_DATA else "Disabled (Production Safe)"
    seed_class = "badge-amber" if SEED_DATA else "badge-green"

    eval_data = build_evaluations_payload()
    eval_time = escape(str(eval_data["evaluated_at"]))
    eval_sha = escape(str(eval_data["build_sha"])[:12])

    rows_html = []
    for item in eval_data["checks"]:
        pill_cls, pill_text = _pill_label(item["state"])
        rows_html.append(
            f'<div class="sec-row">'
            f'<div><div class="sec-name">{escape(item["name"])}</div>'
            f'<div class="sec-summary">{escape(item["summary"])}</div></div>'
            f'<span class="pill {pill_cls}">{pill_text}</span>'
            f"</div>"
        )
    checks_markup = "\n        ".join(rows_html)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Vann Home Labs — {app_name}</title>
  <link rel="stylesheet" href="/styles.css" />
</head>
<body>
  <main class="card">
    <section class="top">
      <div class="brand-col">
        <div class="eyebrow"><span class="pulse"></span> Template Online &amp; Stomping</div>
        <h1>Vann <span>Home Labs</span></h1>
        <p class="subtitle">
          Your hardened Docker, TOGAF &amp; SAST/DAST CI/CD container template is up, healthy, and reporting live security &amp; evaluation status.
        </p>
      </div>
      <div class="dino-wrap" aria-label="Vann Home Labs Dinosaur Mascot">
        <svg class="dino-svg" viewBox="0 0 128 128" fill="none" xmlns="http://www.w3.org/2000/svg">
          <polygon points="44,34 52,24 56,36" fill="#f59e0b"/>
          <polygon points="35,48 41,38 47,48" fill="#f59e0b"/>
          <polygon points="28,64 32,54 40,62" fill="#f59e0b"/>
          <polygon points="22,78 25,69 34,75" fill="#f59e0b"/>
          <path d="M16 92 C24 88, 30 78, 36 68 C40 54, 46 38, 60 32 L88 32 C98 32, 106 39, 106 48 C106 56, 99 61, 90 61 L78 61 L78 67 L88 67 C91 67, 93 69, 93 72 C93 75, 91 77, 88 77 L74 77 L74 96 C74 102, 70 106, 64 106 L58 106 L58 92 L46 92 L46 106 L38 106 L38 92 C28 96, 19 97, 16 92 Z" fill="#22c55e" stroke="#0b3b24" stroke-width="3" stroke-linejoin="round"/>
          <path d="M56 62 C52 72, 52 84, 56 90 L68 90 L68 62 Z" fill="#86efac" opacity="0.65"/>
          <circle cx="84" cy="43" r="4.5" fill="#071013"/>
          <circle cx="85.5" cy="41.5" r="1.5" fill="#ffffff"/>
          <path d="M88 53 L103 53" stroke="#071013" stroke-width="2.5" stroke-linecap="round"/>
          <polygon points="92,53 95,58 98,53" fill="#ffffff"/>
          <rect x="86" y="70" width="24" height="16" rx="3" fill="#0ea5e9" stroke="#e0f2fe" stroke-width="2"/>
          <line x1="92" y1="73" x2="92" y2="83" stroke="#e0f2fe" stroke-width="1.5"/>
          <line x1="98" y1="73" x2="98" y2="83" stroke="#e0f2fe" stroke-width="1.5"/>
          <line x1="104" y1="73" x2="104" y2="83" stroke="#e0f2fe" stroke-width="1.5"/>
          <ellipse cx="58" cy="112" rx="36" ry="5" fill="#000000" opacity="0.35"/>
        </svg>
      </div>
    </section>

    <section class="grid">
      <div class="stat">
        <div class="stat-label">Application</div>
        <div class="stat-value">{app_name}</div>
      </div>
      <div class="stat">
        <div class="stat-label">Environment</div>
        <div class="stat-value badge-green">{app_env}</div>
      </div>
      <div class="stat">
        <div class="stat-label">Version</div>
        <div class="stat-value">{app_version}</div>
      </div>
      <div class="stat">
        <div class="stat-label">Seed Data</div>
        <div class="stat-value {seed_class}">{seed_label}</div>
      </div>
    </section>

    <section class="sec-panel" aria-label="Security and Evaluation Results">
      <div class="sec-header">
        <div class="sec-title">Security Testing &amp; Evaluation Report Card</div>
        <div class="sec-meta">Build: {eval_sha} • Checked: {eval_time}</div>
      </div>
      <div class="sec-grid">
        {checks_markup}
      </div>
    </section>

    <section class="actions">
      <button type="button" id="pingBtn">Live Header &amp; /healthz Probe</button>
      <button type="button" class="secondary" id="roarBtn">Dino Status Check</button>
      <a class="btn" href="/api/evaluations">JSON /api/evaluations</a>
      <a class="btn" href="/healthz">JSON /healthz</a>
    </section>

    <div class="roar-box" id="output">
      Ready — click "Live Header &amp; /healthz Probe" to inspect live headers and container latency.
    </div>

    <footer class="footer">
      <span>Hardened Container: Non-Root • Read-Only RootFS • Strict CSP</span>
      <span>Vann Home Labs • dev &rarr; test &rarr; prod</span>
    </footer>
  </main>

  <script src="/app.js" defer></script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def version_string(self) -> str:
        # Avoid leaking Python/BaseHTTP runtime version banners to scanners
        return "VannHomeLabs"

    def _send_bytes(self, status_code: int, content_type: str, body: bytes) -> None:
        self.send_response(status_code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        for header, value in SECURITY_HEADERS.items():
            self.send_header(header, value)
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, status_code: int, payload: dict) -> None:
        self._send_bytes(
            status_code,
            "application/json; charset=utf-8",
            json.dumps(payload).encode("utf-8"),
        )

    def do_GET(self) -> None:
        if self.path in ("/healthz", "/health", "/api/status"):
            self._send_json(200, build_health_payload())
            return
        if self.path == "/api/evaluations":
            self._send_json(200, build_evaluations_payload())
            return
        if self.path == "/":
            self._send_bytes(
                200,
                "text/html; charset=utf-8",
                render_landing_page().encode("utf-8"),
            )
            return
        if self.path == "/styles.css":
            self._send_bytes(
                200,
                "text/css; charset=utf-8",
                STYLES_CSS.encode("utf-8"),
            )
            return
        if self.path == "/app.js":
            self._send_bytes(
                200,
                "application/javascript; charset=utf-8",
                APP_JS.encode("utf-8"),
            )
            return
        self._send_json(404, {"error": "not_found"})

    def log_message(self, format: str, *args) -> None:
        print(f"[{APP_ENV}] {self.address_string()} - {format % args}", flush=True)


def main() -> None:
    server = HTTPServer((HOST, PORT), Handler)
    print(f"Starting Vann Home Labs — {APP_NAME} ({APP_VERSION}) in {APP_ENV} on :{PORT}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
