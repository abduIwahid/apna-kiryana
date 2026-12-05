"""Green API send endpoint for Apna Kiryana.

POST /api/green/send  (rewritten to this function in vercel.json)
Body: JSON { "chatId": "92300...", "message": "..." }

The dashboard never calls Green API directly; it calls this route,
which forwards to Green API's official sending endpoint:

  POST {GREEN_API_URL}/waInstance{GREEN_API_ID}/sendMessage/{GREEN_API_TOKEN}

Env (names in wh/.env.example):
  GREEN_API_URL    default "https://api.green-api.com"
  GREEN_API_ID     instance id from the Green API console
  GREEN_API_TOKEN  instance API token (never logged, never echoed)

If ID or TOKEN is unset the route answers a clean 503 so callers can
tell "not configured yet" apart from a real send failure (502).
"""

import json
import os
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler

DEFAULT_API_URL = "https://api.green-api.com"


def _json_response(handler, status, obj):
    data = json.dumps(obj).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json")
    handler.send_header("Content-Length", str(len(data)))
    handler.end_headers()
    handler.wfile.write(data)


class handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # keep function logs clean
        pass

    def do_POST(self):
        try:
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                length = 0
            raw = self.rfile.read(length) if length > 0 else b""
            try:
                payload = json.loads(raw.decode("utf-8") or "{}")
            except Exception:
                payload = {}

            chat_id = (payload.get("chatId") or "").strip()
            message = payload.get("message") or ""
            if not chat_id or not message:
                _json_response(self, 400, {
                    "ok": False,
                    "error": "chatId and message are required",
                })
                return

            api_url = os.environ.get("GREEN_API_URL",
                                     DEFAULT_API_URL).rstrip("/")
            instance_id = os.environ.get("GREEN_API_ID", "")
            token = os.environ.get("GREEN_API_TOKEN", "")
            if not instance_id or not token:
                _json_response(self, 503, {
                    "ok": False,
                    "error": "green api not configured",
                })
                return

            if "@" not in chat_id:
                chat_id = chat_id + "@c.us"

            # The token lives in this URL path: never log the URL.
            url = "%s/waInstance%s/sendMessage/%s" % (
                api_url, instance_id, token)
            req = urllib.request.Request(
                url,
                data=json.dumps({"chatId": chat_id,
                                 "message": message}).encode("utf-8"),
                method="POST",
                headers={"Content-Type": "application/json"},
            )
            try:
                with urllib.request.urlopen(req, timeout=15) as resp:
                    upstream = json.loads(
                        resp.read().decode("utf-8") or "{}")
            except urllib.error.HTTPError as exc:
                print("green send upstream HTTP error:", exc.code)
                _json_response(self, 502, {
                    "ok": False,
                    "error": "green api send failed",
                })
                return
            except Exception as exc:
                print("green send upstream error:", type(exc).__name__)
                _json_response(self, 502, {
                    "ok": False,
                    "error": "green api send failed",
                })
                return

            if isinstance(upstream, dict):
                upstream["ok"] = True
                _json_response(self, 200, upstream)
            else:
                _json_response(self, 200, {"ok": True,
                                           "result": upstream})
            print("green send: message sent")
        except Exception as exc:  # never crash the route
            print("green send error:", type(exc).__name__)
            _json_response(self, 502, {
                "ok": False,
                "error": "green api send failed",
            })
