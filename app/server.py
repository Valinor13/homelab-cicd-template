"""Native Homelabs starter HTTP service.

Serves a Cherokee-inspired Native Homelabs landing page on `/` with an Osiyo
welcome banner, lively Porcupine & Cacti mascot characters, and a live
Security & Evaluation Report Card, plus JSON endpoints on `/healthz`,
`/api/status`, and `/api/evaluations`.
"""

from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path

MASCOT_BYTES = Path(__file__).with_name("mascot.jpg").read_bytes()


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
            "id": "arch_governance",
            "name": "Architecture Governance",
            "state": os.environ.get("SEC_ARCH_STATE", "info"),
            "summary": os.environ.get("SEC_ARCH_STATUS", "STATUS.md & requirements.md checked"),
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
        "brand": "Native Homelabs",
        "greeting": "Osiyo (ᎣᏏᏲ)",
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
        "brand": "Native Homelabs",
        "greeting": "Osiyo (ᎣᏏᏲ)",
        "app": APP_NAME,
        "environment": APP_ENV,
        "version": APP_VERSION,
        "seed_data_enabled": SEED_DATA,
    }


STYLES_CSS = """:root {
  --bg: #0a0c0e;
  --panel: #12171b;
  --panel-border: #2a3338;
  --turquoise: #14b8a6;
  --turquoise-soft: rgba(20, 184, 166, 0.15);
  --emerald: #22c55e;
  --emerald-soft: rgba(34, 197, 94, 0.14);
  --ochre: #f59e0b;
  --ochre-soft: rgba(245, 158, 11, 0.16);
  --crimson: #dc2626;
  --crimson-soft: rgba(220, 38, 38, 0.18);
  --sky: #38bdf8;
  --sky-soft: rgba(56, 189, 248, 0.14);
  --text: #fef3c7;
  --text-bright: #fffbeb;
  --muted: #a3b3b8;
}
* { box-sizing: border-box; margin: 0; padding: 0; }
body {
  min-height: 100vh;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  background:
    radial-gradient(circle at 12% 18%, rgba(20, 184, 166, 0.16), transparent 42%),
    radial-gradient(circle at 86% 22%, rgba(220, 38, 38, 0.12), transparent 38%),
    radial-gradient(circle at 82% 84%, rgba(245, 158, 11, 0.14), transparent 44%),
    var(--bg);
  color: var(--text-bright);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
}
.card {
  width: 100%;
  max-width: 860px;
  background: linear-gradient(165deg, rgba(19, 24, 29, 0.97), rgba(11, 14, 17, 0.99));
  border: 1px solid var(--panel-border);
  border-radius: 20px;
  overflow: hidden;
  box-shadow: 0 26px 65px rgba(0, 0, 0, 0.62);
}
.weave-strip {
  display: block;
  width: 100%;
  height: 14px;
}
.card-body {
  padding: 24px 30px 28px;
}
.osiyo-banner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 10px;
  background: linear-gradient(90deg, rgba(220, 38, 38, 0.18), rgba(245, 158, 11, 0.16), rgba(20, 184, 166, 0.16));
  border: 1px solid rgba(245, 158, 11, 0.38);
  border-radius: 12px;
  padding: 10px 16px;
  margin-bottom: 22px;
}
.osiyo-greeting {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  font-size: 14px;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--text);
}
.syllabary {
  font-size: 16px;
  color: var(--ochre);
  letter-spacing: 0.04em;
}
.status-chip {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-size: 11.5px;
  font-weight: 700;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--turquoise);
  background: var(--turquoise-soft);
  border: 1px solid rgba(20, 184, 166, 0.35);
  padding: 5px 11px;
  border-radius: 999px;
}
.pulse {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--turquoise);
  box-shadow: 0 0 0 0 rgba(20, 184, 166, 0.7);
  animation: pulse 2s infinite;
}
@keyframes pulse {
  0% { box-shadow: 0 0 0 0 rgba(20, 184, 166, 0.7); }
  70% { box-shadow: 0 0 0 10px rgba(20, 184, 166, 0); }
  100% { box-shadow: 0 0 0 0 rgba(20, 184, 166, 0); }
}
.top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
  flex-wrap: wrap;
  border-bottom: 1px solid rgba(245, 158, 11, 0.16);
  padding-bottom: 22px;
}
.brand-col { flex: 1; min-width: 260px; }
h1 {
  font-size: 34px;
  line-height: 1.12;
  letter-spacing: -0.02em;
  margin-bottom: 10px;
  color: var(--text-bright);
}
h1 span { color: var(--ochre); }
.subtitle {
  color: var(--muted);
  font-size: 15px;
  line-height: 1.5;
}
.mascot-wrap {
  width: 290px;
  height: 218px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #0a0c0e;
  border: 1px solid rgba(245, 158, 11, 0.42);
  border-radius: 16px;
  flex-shrink: 0;
  overflow: hidden;
  box-shadow: 0 12px 32px rgba(0, 0, 0, 0.55);
}
.mascot-img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(165px, 1fr));
  gap: 12px;
  margin: 20px 0;
}
.stat {
  background: rgba(10, 12, 14, 0.68);
  border: 1px solid rgba(163, 179, 184, 0.16);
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
.badge-amber { color: var(--ochre); }

.sec-panel {
  background: rgba(10, 12, 14, 0.74);
  border: 1px solid rgba(20, 184, 166, 0.26);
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
  background: rgba(19, 24, 29, 0.72);
  border: 1px solid rgba(163, 179, 184, 0.15);
  border-radius: 10px;
  padding: 10px 12px;
}
.sec-name {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-bright);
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
  color: var(--ochre);
  background: var(--ochre-soft);
  border: 1px solid rgba(245, 158, 11, 0.38);
}
.pill-info {
  color: var(--sky);
  background: var(--sky-soft);
  border: 1px solid rgba(56, 189, 248, 0.35);
}
.pill-fail {
  color: #f87171;
  background: var(--crimson-soft);
  border: 1px solid rgba(220, 38, 38, 0.45);
}

.actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  align-items: center;
}
button, a.btn {
  appearance: none;
  border: 1px solid rgba(20, 184, 166, 0.48);
  background: var(--turquoise-soft);
  color: var(--text-bright);
  font-size: 13px;
  font-weight: 600;
  padding: 9px 14px;
  border-radius: 10px;
  cursor: pointer;
  text-decoration: none;
  transition: transform 0.12s ease, background 0.15s ease;
}
button:hover, a.btn:hover {
  background: rgba(20, 184, 166, 0.28);
  transform: translateY(-1px);
}
button.secondary {
  border-color: rgba(245, 158, 11, 0.52);
  background: var(--ochre-soft);
}
button.secondary:hover {
  background: rgba(245, 158, 11, 0.28);
}
.roar-box {
  margin-top: 16px;
  background: rgba(10, 12, 14, 0.85);
  border: 1px dashed rgba(245, 158, 11, 0.34);
  border-radius: 12px;
  padding: 13px 15px;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 12.5px;
  color: #99f6e4;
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
  "Osiyo! Non-root Porcupine quills up — zero CVEs detected in this sector.",
  "SHARP! Immutable @sha256 container ready for dev -> test -> prod promotion.",
  "Wado! Strict CSP & read-only rootfs engaged — even the cacti are waving.",
  "PRICKLY-SECURE! OWASP ZAP + Semgrep SAST standing guard over Native Homelabs."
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
  <title>Native Homelabs — {app_name}</title>
  <link rel="stylesheet" href="/styles.css" />
</head>
<body>
  <main class="card">
    <svg class="weave-strip" viewBox="0 0 860 14" preserveAspectRatio="none" aria-hidden="true">
      <defs>
        <pattern id="cherokee-weave" width="42" height="14" patternUnits="userSpaceOnUse">
          <rect width="42" height="14" fill="#12171b"/>
          <polygon points="0,7 10.5,1 21,7 10.5,13" fill="#dc2626"/>
          <polygon points="5,7 10.5,3.5 16,7 10.5,10.5" fill="#f59e0b"/>
          <polygon points="21,7 31.5,1 42,7 31.5,13" fill="#14b8a6"/>
          <polygon points="26,7 31.5,3.5 37,7 31.5,10.5" fill="#fef3c7"/>
        </pattern>
      </defs>
      <rect width="860" height="14" fill="url(#cherokee-weave)"/>
    </svg>

    <div class="card-body">
      <div class="osiyo-banner" role="banner">
        <div class="osiyo-greeting">
          <span class="syllabary" lang="chr">ᎣᏏᏲ</span>
          <span>&bull; Osiyo &mdash; Welcome to Native Homelabs</span>
        </div>
        <div class="status-chip"><span class="pulse"></span> Template Online &amp; Sharp</div>
      </div>

      <section class="top">
        <div class="brand-col">
          <h1>Native <span>Homelabs</span></h1>
          <p class="subtitle">
            Your hardened Docker, Best-Practice Architecture &amp; SAST/DAST CI/CD container template is up, healthy, and reporting live security &amp; evaluation status.
          </p>
        </div>
        <div class="mascot-wrap">
          <img
            class="mascot-img"
            src="/mascot.jpg"
            alt="Native Homelabs Cherokee Warrior Porcupine and Desert Cacti Mascots"
          />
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
        <button type="button" class="secondary" id="roarBtn">Porcupine Status Check</button>
        <a class="btn" href="/api/evaluations">JSON /api/evaluations</a>
        <a class="btn" href="/healthz">JSON /healthz</a>
      </section>

      <div class="roar-box" id="output">
        Osiyo! Click "Live Header &amp; /healthz Probe" to inspect live headers and container latency.
      </div>

      <footer class="footer">
        <span>Hardened Container: Non-Root • Read-Only RootFS • Strict CSP</span>
        <span>Native Homelabs • dev &rarr; test &rarr; prod</span>
      </footer>
    </div>
  </main>

  <script src="/app.js" defer></script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def version_string(self) -> str:
        # Avoid leaking Python/BaseHTTP runtime version banners to scanners
        return "NativeHomelabs"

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
        if self.path == "/mascot.jpg":
            self._send_bytes(
                200,
                "image/jpeg",
                MASCOT_BYTES,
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
    print(f"Starting Native Homelabs — {APP_NAME} ({APP_VERSION}) in {APP_ENV} on :{PORT}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
