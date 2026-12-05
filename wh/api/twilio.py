"""Twilio WhatsApp Sandbox fallback webhook for Apna Kiryana.

POST /api/twilio -> form-encoded Body/From from the Twilio sandbox.
Inserts the same whatsapp_events row shape as the Meta webhook (the
channel is marked in flags, the table has no channel column) and
answers with an empty TwiML response. Always 200, never 500.
"""

import json
import os
import urllib.request
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs


def _insert_event(row):
    url = os.environ.get("SUPABASE_URL", "").rstrip("/")
    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "")
    if not url or not key:
        print("whatsapp_events: SUPABASE env not set; payload logged only:",
              json.dumps({k: row.get(k) for k in
                          ("wa_message_id", "phone", "media_type")}))
        return False
    try:
        req = urllib.request.Request(
            url + "/rest/v1/whatsapp_events",
            data=json.dumps(row).encode("utf-8"),
            method="POST",
            headers={
                "apikey": key,
                "Authorization": "Bearer " + key,
                "Content-Type": "application/json",
                "Prefer": "return=minimal",
            },
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            return 200 <= resp.status < 300
    except Exception as exc:
        print("whatsapp_events insert failed:", type(exc).__name__)
        return False


class handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        data = b"apna-kiryana webhook up"
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        raw = self.rfile.read(length) if length > 0 else b""
        form = parse_qs(raw.decode("utf-8", "replace"))
        sender = (form.get("From") or [""])[0]
        if sender.startswith("whatsapp:"):
            sender = sender[len("whatsapp:"):]
        body = (form.get("Body") or [""])[0]
        sid = (form.get("MessageSid") or [None])[0]
        try:
            num_media = int((form.get("NumMedia") or ["0"])[0])
        except ValueError:
            num_media = 0
        media_type = "image" if num_media > 0 else "text"
        if num_media > 0 and not body:
            body = "<photo of a handwritten list>"
        _insert_event({
            "wa_message_id": sid,
            "phone": sender.lstrip("+"),
            "direction": "in",
            "body": body,
            "media_type": media_type,
            "engine_kind": None,
            "display_status": "Owner decision",
            "flags": [{"flag": "channel", "detail": "twilio"}],
            "reply": None,
            "reply_sent": False,
        })
        twiml = '<?xml version="1.0" encoding="UTF-8"?><Response></Response>'
        data = twiml.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/xml; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)
