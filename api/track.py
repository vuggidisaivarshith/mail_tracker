"""Minimal Vercel serverless endpoint for email open & click tracking."""

from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse
import base64
from datetime import datetime

# 1x1 transparent GIF
PIXEL_GIF = base64.b64decode("R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7")


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)
        event_type = params.get("type", ["open"])[0]
        email = params.get("email", ["unknown"])[0]
        target_url = params.get("url", [""])[0]

        print(f"[{datetime.utcnow().isoformat()}] {event_type.upper()} | {email}")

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
