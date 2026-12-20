"""Vercel serverless endpoint for email open/click tracking -> Google Sheets."""

import base64
import json
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse
from urllib.request import urlopen

PIXEL_GIF = base64.b64decode("R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7")
EVENTS_FILE = Path("/tmp/events.json")
GSHEET_WEBHOOK = "https://script.google.com/macros/s/AKfycbwdAs-9xArbrzXvBMT60w7QbLhtnKMZTMuOyFogQtJ-8MUdbfA0CEC6kxAYnEe1FagH/exec"


def load_events() -> list[dict]:
    if not EVENTS_FILE.exists():
        return []
    try:
        return json.loads(EVENTS_FILE.read_text(encoding="utf-8"))
    except Exception:
        return []


def save_event(event_type: str, email: str) -> None:
    events = load_events()
    ist = timezone(timedelta(hours=5, minutes=30))
    events.insert(0, {
        "time": datetime.now(ist).strftime("%Y-%m-%d %H:%M:%S IST"),
        "type": event_type.upper(),
        "email": email,
    })
    EVENTS_FILE.write_text(json.dumps(events[:500]), encoding="utf-8")

    try:
        with urlopen(f"{GSHEET_WEBHOOK}?type={quote(event_type)}&email={quote(email)}", timeout=4):
            pass
    except Exception as exc:
        print(f"GSHEET_ERR: {exc}")


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)

        if parsed.path in ("/", "/api/dashboard") or params.get("view") == ["dashboard"]:
            events = load_events()
            rows = "".join(
                f"<tr><td>{e['time']}</td><td><strong>{e['type']}</strong></td><td>{e['email']}</td></tr>"
                for e in events
            ) or '<tr><td colspan="3" style="text-align:center;color:#6b7280;">No events recorded yet.</td></tr>'

            html = f"""<!DOCTYPE html>
<html>
<head>
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>EMBS Mail Tracker Dashboard</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 24px; background: #f4f6f9; color: #1f2937; }}
    .card {{ max-width: 760px; margin: 0 auto; background: #fff; padding: 20px; border-radius: 10px; border: 1px solid #e5e7eb; }}
    h2 {{ margin-top: 0; color: #0b3c78; }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 12px; }}
    th, td {{ text-align: left; padding: 10px; border-bottom: 1px solid #e5e7eb; font-size: 14px; }}
    th {{ background: #f9fafb; }}
  </style>
</head>
<body>
  <div class="card">
    <h2>EMBS Mail Tracker Dashboard</h2>
    <p>Events are permanently logged to your Google Sheet.</p>
    <table>
      <thead><tr><th>Time</th><th>Event</th><th>Email</th></tr></thead>
      <tbody>{rows}</tbody>
    </table>
  </div>
</body>
</html>"""
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(html.encode("utf-8"))
            return

        event_type = params.get("type", ["open"])[0]
        email = params.get("email", ["unknown"])[0]
        target_url = params.get("url", [""])[0]

        print(f"[{datetime.utcnow().isoformat()}] {event_type.upper()} | {email}")
        save_event(event_type, email)

        if event_type == "click" and target_url:
            self.send_response(302)
            self.send_header("Location", target_url)
            self.end_headers()
            return

        self.send_response(200)
        self.send_header("Content-Type", "image/gif")
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.end_headers()
        self.wfile.write(PIXEL_GIF)
