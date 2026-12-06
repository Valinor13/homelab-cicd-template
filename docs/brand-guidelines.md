# Native Homelabs — Brand & Visual Identity Guidelines

Every application built or configured in **Native Homelabs** follows a consistent, dignified Cherokee-inspired visual identity—while keeping third-party/cloned homelab apps clean and upgrade-safe.

## Core Brand Elements
- **Brand Name:** `Native Homelabs`
- **Welcome Greeting:** `ᎣᏏᏲ • Osiyo` (`\u13a3\u13cf\u13f2`)
- **Mascot Emblem:** Cherokee Warrior Porcupine & Desert Cacti beneath the golden seven-pointed Cherokee star (`app/mascot.jpg`)
- **Geometric Trim:** Cherokee rivercane basketry diamond weave strip (crimson, ochre, turquoise, cream)
- **Design Tokens (Dark-Mode First):**
  - Obsidian Background: `#0a0c0e`
  - Panel Surface: `#12171b` (border `#2a3338`)
  - Ochre Gold Accent: `#f59e0b`
  - Turquoise Accent: `#14b8a6`
  - Terracotta Crimson Accent: `#dc2626`
  - Warm Cream Text: `#fef3c7` / `#fffbeb`
- **Security Compatibility:** Always serve CSS, JS, and mascot assets from `'self'` (no external CDNs, no `unsafe-inline` CSP) so offline LAN access and OWASP ZAP pass cleanly.

---

## Branding Strategy by App Type (Decided in the Architecture Design Brief)

### 1. Custom Apps We Build
Apply the full **Native Homelabs** theme natively:
- Palette tokens, Cherokee basketry top accent, `ᎣᏏᏲ • Osiyo` greeting on landing/login/status views, `mascot.jpg` emblem, and `Native Homelabs` footer/API brand metadata.

### 2. Cloned / Third-Party Open-Source Homelab Apps
Avoid maintaining brittle source forks solely for styling. During the **Architecture Design Brief (`docs/architecture/01-design-brief.md`)**, choose the lightest upgrade-safe tier:
- **Tier 1 — Native Theme / Logo / Custom CSS Mount (Preferred):** For apps supporting custom logos or CSS (e.g., Homepage, Jellyfin, Grafana, Authelia/Authentik, Gitea, Paperless, Portainer), mount `mascot.jpg` and a small `native-homelabs.css` read-only via `compose.yml` so upstream image upgrades remain 1-click.
- **Tier 2 — Portal, SSO & Reverse-Proxy Branding:** For upstream apps with no theming hooks, keep the upstream container untouched and brand the shared **Native Homelabs** SSO/login portal, homelab dashboard card/icon, and custom reverse-proxy error pages.
- **Tier 3 — Branded Wrapper UI / Minimal Fork (ADR Required):** Only when a custom Native Homelabs frontend wraps an upstream API or when an explicit ADR in `docs/architecture/adr/` approves maintaining a skin patch.
