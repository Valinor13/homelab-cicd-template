"""Vann Home Labs starter HTTP service.

Serves a branded Vann Home Labs landing page on `/` confirming the container
template is working, plus JSON status endpoints on `/healthz` and `/api/status`.
Replace app/ with your real application during Phase G.
"""

from html import escape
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
        "brand": "Vann Home Labs",
        "app": APP_NAME,
        "environment": APP_ENV,
        "version": APP_VERSION,
        "seed_data_enabled": SEED_DATA,
    }


def render_landing_page() -> str:
    app_name = escape(APP_NAME)
    app_env = escape(APP_ENV)
    app_version = escape(APP_VERSION)
    seed_label = "Enabled (Local Fixtures)" if SEED_DATA else "Disabled (Production Safe)"
    seed_class = "badge-amber" if SEED_DATA else "badge-green"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Vann Home Labs — {app_name}</title>
  <style>
    :root {{
      --bg: #071013;
      --panel: #0f1d22;
      --panel-border: #1e3a3a;
      --emerald: #22c55e;
      --emerald-soft: rgba(34, 197, 94, 0.14);
      --amber: #f59e0b;
      --amber-soft: rgba(245, 158, 11, 0.16);
      --text: #ecfdf5;
      --muted: #94b4ad;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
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
    }}
    .card {{
      width: 100%;
      max-width: 760px;
      background: linear-gradient(160deg, rgba(15, 29, 34, 0.96), rgba(9, 20, 24, 0.98));
      border: 1px solid var(--panel-border);
      border-radius: 20px;
      padding: 32px;
      box-shadow: 0 24px 60px rgba(0, 0, 0, 0.55);
    }}
    .top {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 24px;
      flex-wrap: wrap;
      border-bottom: 1px solid rgba(148, 180, 173, 0.15);
      padding-bottom: 24px;
    }}
    .brand-col {{ flex: 1; min-width: 260px; }}
    .eyebrow {{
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
      margin-bottom: 14px;
    }}
    .pulse {{
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: var(--emerald);
      box-shadow: 0 0 0 0 rgba(34, 197, 94, 0.7);
      animation: pulse 2s infinite;
    }}
    @keyframes pulse {{
      0% {{ box-shadow: 0 0 0 0 rgba(34, 197, 94, 0.7); }}
      70% {{ box-shadow: 0 0 0 10px rgba(34, 197, 94, 0); }}
      100% {{ box-shadow: 0 0 0 0 rgba(34, 197, 94, 0); }}
    }}
    h1 {{
      font-size: 32px;
      line-height: 1.15;
      letter-spacing: -0.02em;
      margin-bottom: 8px;
    }}
    h1 span {{ color: var(--amber); }}
    .subtitle {{
      color: var(--muted);
      font-size: 15px;
      line-height: 1.5;
    }}
    .dino-wrap {{
      width: 150px;
      height: 150px;
      display: flex;
      align-items: center;
      justify-content: center;
      background: radial-gradient(circle, rgba(34, 197, 94, 0.18), rgba(15, 29, 34, 0.2) 70%);
      border: 1px solid rgba(34, 197, 94, 0.25);
      border-radius: 20px;
      flex-shrink: 0;
    }}
    .dino-svg {{
      width: 126px;
      height: 126px;
      animation: float 3.2s ease-in-out infinite;
    }}
    @keyframes float {{
      0%, 100% {{ transform: translateY(0px); }}
      50% {{ transform: translateY(-6px); }}
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
      gap: 12px;
      margin: 24px 0;
    }}
    .stat {{
      background: rgba(7, 16, 19, 0.65);
      border: 1px solid rgba(148, 180, 173, 0.16);
      border-radius: 12px;
      padding: 14px;
    }}
    .stat-label {{
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: var(--muted);
      margin-bottom: 6px;
    }}
    .stat-value {{
      font-size: 14px;
      font-weight: 600;
      word-break: break-word;
    }}
    .badge-green {{ color: var(--emerald); }}
    .badge-amber {{ color: var(--amber); }}
    .actions {{
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: center;
    }}
    button, a.btn {{
      appearance: none;
      border: 1px solid rgba(34, 197, 94, 0.45);
      background: var(--emerald-soft);
      color: var(--text);
      font-size: 14px;
      font-weight: 600;
      padding: 10px 16px;
      border-radius: 10px;
      cursor: pointer;
      text-decoration: none;
      transition: transform 0.12s ease, background 0.15s ease;
    }}
    button:hover, a.btn:hover {{
      background: rgba(34, 197, 94, 0.25);
      transform: translateY(-1px);
    }}
    button.secondary {{
      border-color: rgba(245, 158, 11, 0.5);
      background: var(--amber-soft);
    }}
    button.secondary:hover {{
      background: rgba(245, 158, 11, 0.28);
    }}
    .roar-box {{
      margin-top: 18px;
      background: rgba(7, 16, 19, 0.8);
      border: 1px dashed rgba(148, 180, 173, 0.28);
      border-radius: 12px;
      padding: 14px 16px;
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 13px;
      color: #a7f3d0;
      min-height: 48px;
      display: flex;
      align-items: center;
    }}
    .footer {{
      margin-top: 20px;
      display: flex;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 8px;
      font-size: 12px;
      color: var(--muted);
    }}
  </style>
</head>
<body>
  <main class="card">
    <section class="top">
      <div class="brand-col">
        <div class="eyebrow"><span class="pulse"></span> Template Online &amp; Stomping</div>
        <h1>Vann <span>Home Labs</span></h1>
        <p class="subtitle">
          Your hardened Docker &amp; TOGAF CI/CD container template is up, healthy, and ready to evolve into your next app.
        </p>
      </div>
      <div class="dino-wrap" aria-label="Vann Home Labs Dinosaur Mascot">
        <svg class="dino-svg" viewBox="0 0 128 128" fill="none" xmlns="http://www.w3.org/2000/svg">
          <!-- Back plates / spikes -->
          <polygon points="44,34 52,24 56,36" fill="#f59e0b"/>
          <polygon points="35,48 41,38 47,48" fill="#f59e0b"/>
          <polygon points="28,64 32,54 40,62" fill="#f59e0b"/>
          <polygon points="22,78 25,69 34,75" fill="#f59e0b"/>
          <!-- Tail & Body -->
          <path d="M16 92 C24 88, 30 78, 36 68 C40 54, 46 38, 60 32 L88 32 C98 32, 106 39, 106 48 C106 56, 99 61, 90 61 L78 61 L78 67 L88 67 C91 67, 93 69, 93 72 C93 75, 91 77, 88 77 L74 77 L74 96 C74 102, 70 106, 64 106 L58 106 L58 92 L46 92 L46 106 L38 106 L38 92 C28 96, 19 97, 16 92 Z" fill="#22c55e" stroke="#0b3b24" stroke-width="3" stroke-linejoin="round"/>
          <!-- Belly highlight -->
          <path d="M56 62 C52 72, 52 84, 56 90 L68 90 L68 62 Z" fill="#86efac" opacity="0.65"/>
          <!-- Eye -->
          <circle cx="84" cy="43" r="4.5" fill="#071013"/>
          <circle cx="85.5" cy="41.5" r="1.5" fill="#ffffff"/>
          <!-- Smile & teeth -->
          <path d="M88 53 L103 53" stroke="#071013" stroke-width="2.5" stroke-linecap="round"/>
          <polygon points="92,53 95,58 98,53" fill="#ffffff"/>
          <!-- Mini Docker container badge held in claw -->
          <rect x="86" y="70" width="24" height="16" rx="3" fill="#0ea5e9" stroke="#e0f2fe" stroke-width="2"/>
          <line x1="92" y1="73" x2="92" y2="83" stroke="#e0f2fe" stroke-width="1.5"/>
          <line x1="98" y1="73" x2="98" y2="83" stroke="#e0f2fe" stroke-width="1.5"/>
          <line x1="104" y1="73" x2="104" y2="83" stroke="#e0f2fe" stroke-width="1.5"/>
          <!-- Ground shadow -->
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

    <section class="actions">
      <button type="button" id="pingBtn">Ping /healthz</button>
      <button type="button" class="secondary" id="roarBtn">Dino Status Check</button>
      <a class="btn" href="/healthz">Raw /healthz JSON</a>
      <a class="btn" href="/api/status">Raw /api/status</a>
    </section>

    <div class="roar-box" id="output">
      Ready — click "Ping /healthz" to verify live container responsiveness.
    </div>

    <footer class="footer">
      <span>Hardened Container: Non-Root • Read-Only RootFS • Drop ALL Caps</span>
      <span>Vann Home Labs • dev &rarr; test &rarr; prod</span>
    </footer>
  </main>

  <script>
    const out = document.getElementById("output");
    const quips = [
      "ROAR! Non-root T-Rex verified — zero CVEs detected in this sector.",
      "STOMP! Immutable @sha256 fossil ready for dev -> test -> prod promotion.",
      "RAWR! Read-only root filesystem engaged. Raptors cannot mutate /srv/app.",
      "CHOMP! Docker Compose healthcheck green — Vann Home Labs is operational."
    ];
    let qIdx = 0;

    document.getElementById("pingBtn").addEventListener("click", async () => {{
      const t0 = performance.now();
      try {{
        const res = await fetch("/healthz");
        const data = await res.json();
        const ms = Math.max(1, Math.round(performance.now() - t0));
        out.textContent = `[HTTP ${{res.status}} in ${{ms}}ms] ` + JSON.stringify(data);
      }} catch (err) {{
        out.textContent = "Healthcheck failed: " + err;
      }}
    }});

    document.getElementById("roarBtn").addEventListener("click", () => {{
      out.textContent = quips[qIdx % quips.length];
      qIdx += 1;
    }});
  </script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def _send_json(self, status_code: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_html(self, status_code: int, html_body: str) -> None:
        body = html_body.encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path in ("/healthz", "/health", "/api/status"):
            self._send_json(200, build_health_payload())
            return
        if self.path == "/":
            self._send_html(200, render_landing_page())
            return
        self._send_json(404, {"error": "not_found"})

    def log_message(self, format: str, *args) -> None:
        # Structured single-line stdout logging for container logs
        print(f"[{APP_ENV}] {self.address_string()} - {format % args}", flush=True)


def main() -> None:
    server = HTTPServer(("0.0.0.0", PORT), Handler)
    print(f"Starting Vann Home Labs — {APP_NAME} ({APP_VERSION}) in {APP_ENV} on :{PORT}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
