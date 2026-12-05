"""Meta WhatsApp Cloud API webhook for Apna Kiryana.

GET  /api/whatsapp  -> Meta verification handshake (hub.challenge).
POST /api/whatsapp  -> inbound messages: signature-checked, one row per
                       message into Supabase `whatsapp_events`, always 200.

Standalone on purpose: this service only receives and records. The order
engine runs elsewhere; rows land with engine_kind = null and
display_status = 'Owner decision' until the engine pass fills them in.
Secrets come from Vercel env vars only. Nothing secret is ever logged.
"""

import hashlib
import hmac
import json
import os
import urllib.request
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse


def _insert_event(row):
    """Insert one whatsapp_events row via the Supabase REST API.

    Returns True when the row was written. When the Supabase env vars are
    not set yet, the payload is logged instead (message ids and status
    only) so the webhook still proves itself live. Never raises.
    """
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
    except Exception as exc:  # webhook must never 500 on a DB hiccup
        print("whatsapp_events insert failed:", type(exc).__name__)
        return False


def _body_marker(msg):
    mtype = msg.get("type", "unknown")
    if mtype == "text":
        return (msg.get("text") or {}).get("body", ""), "text"
    if mtype == "audio":
        return "<voice note>", "audio"
    if mtype == "image":
        return "<photo of a handwritten list>", "image"
    return "<%s>" % mtype, mtype


class handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # keep function logs clean
        pass

    def _send(self, code, body, content_type="text/plain; charset=utf-8"):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        qs = parse_qs(urlparse(self.path).query)
        mode = (qs.get("hub.mode") or [None])[0]
        token = (qs.get("hub.verify_token") or [None])[0]
        challenge = (qs.get("hub.challenge") or [""])[0]
        expected = os.environ.get("WHATSAPP_VERIFY_TOKEN", "")
        if (mode == "subscribe" and expected and token
                and hmac.compare_digest(token, expected)):
            self._send(200, challenge)
        else:
            self._send(403, "verification failed")

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        raw = self.rfile.read(length) if length > 0 else b""

        secret = os.environ.get("WHATSAPP_APP_SECRET", "")
        if secret:
            sig = self.headers.get("X-Hub-Signature-256", "")
            digest = hmac.new(secret.encode("utf-8"), raw,
                              hashlib.sha256).hexdigest()
            if not hmac.compare_digest(sig, "sha256=" + digest):
                self._send(403, "bad signature")
                return
        else:
            print("WARNING: WHATSAPP_APP_SECRET not set; "
                  "signature check skipped")

        try:
            payload = json.loads(raw.decode("utf-8") or "{}")
        except Exception:
            payload = {}

        count = 0
        for entry in payload.get("entry") or []:
            for change in entry.get("changes") or []:
                value = change.get("value") or {}
                for msg in value.get("messages") or []:
                    body, media_type = _body_marker(msg)
                    _insert_event({
                        "wa_message_id": msg.get("id"),
                        "phone": msg.get("from"),
                        "direction": "in",
                        "body": body,
                        "media_type": media_type,
                        "engine_kind": None,
                        "display_status": "Owner decision",
                        "flags": [],
                        "reply": None,
                        "reply_sent": False,
                    })
                    count += 1
        print("whatsapp webhook: recorded %d message(s)" % count)
        self._send(200, '{"ok": true}', "application/json")
