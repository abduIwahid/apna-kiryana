"""Minimal WhatsApp webhook stub.

The full webhook lives in the separate wh/ project. This stub exists so
the main deployment answers Meta's verification handshake and never
404s on inbound POSTs.

GET  = Meta verify: hub.mode / hub.verify_token / hub.challenge query
       params; token compared against env WHATSAPP_VERIFY_TOKEN.
POST = parse + 200 {"ok": true}.
"""

import json
import os
import sys
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse


def _find_root():
    here = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(here, ".."),
        os.getcwd(),
        "/var/task",
        here,
    ]
    for cand in candidates:
        root = os.path.abspath(cand)
        if os.path.isfile(os.path.join(root, "engine", "engine.py")) and \
                os.path.isfile(os.path.join(root, "data", "catalog.json")):
            return root
    return os.path.abspath(candidates[0])


ROOT = _find_root()
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


class handler(BaseHTTPRequestHandler):
    def _send(self, code, body, content_type="application/json"):
        if not isinstance(body, bytes):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        params = parse_qs(urlparse(self.path).query)
        mode = (params.get("hub.mode") or [None])[0]
        token = (params.get("hub.verify_token") or [None])[0]
        challenge = (params.get("hub.challenge") or [""])[0]
        expected = os.environ.get("WHATSAPP_VERIFY_TOKEN", "")
        if mode == "subscribe" and expected and token == expected:
            self._send(200, challenge, "text/plain")
        else:
            self._send(403, json.dumps({"ok": False}))

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length else b"{}"
            json.loads(raw.decode("utf-8") or "{}")
        except Exception:
            pass
        self._send(200, json.dumps({"ok": True}))

    def log_message(self, *args):
        pass
