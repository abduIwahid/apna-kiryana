"""Green API diagnostic endpoint for Apna Kiryana.

GET /api/green/status  (rewritten to this function in vercel.json)

Server-side only: uses the env credentials to ask Green API for the
instance state (getStateInstance) and its settings (getSettings),
then returns ONLY a safe summary:

  { "ok": true, "stateInstance": "...", "webhookUrl": "...",
    "incomingWebhook": "...", "outgoingWebhook": "..." }

The token is never returned, never logged, and the full settings
dump is never echoed — only the four fields above are picked out.

Env (names in wh/.env.example):
  GREEN_API_URL    default "https://api.green-api.com"
  GREEN_API_ID     instance id from the Green API console
  GREEN_API_TOKEN  instance API token

If ID or TOKEN is unset the route answers a clean 503, matching the
send route; an upstream failure is a 502 with a short error.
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


def _green_get(api_url, instance_id, token, method):
    # The token lives in this URL path: never log the URL.
    url = "%s/waInstance%s/%s/%s" % (api_url, instance_id, method, token)
    req = urllib.request.Request(url, method="GET")
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8") or "{}")


class handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # keep function logs clean
        pass

    def do_GET(self):
        try:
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

            try:
                state = _green_get(api_url, instance_id, token,
                                   "getStateInstance")
                settings = _green_get(api_url, instance_id, token,
                                      "getSettings")
            except urllib.error.HTTPError as exc:
                print("green status upstream HTTP error:", exc.code)
                _json_response(self, 502, {
                    "ok": False,
                    "error": "green api status failed",
                })
                return
            except Exception as exc:
                print("green status upstream error:", type(exc).__name__)
                _json_response(self, 502, {
                    "ok": False,
                    "error": "green api status failed",
                })
                return

            if not isinstance(state, dict):
                state = {}
            if not isinstance(settings, dict):
                settings = {}
            _json_response(self, 200, {
                "ok": True,
                "stateInstance": state.get("stateInstance"),
                "webhookUrl": settings.get("webhookUrl"),
                "incomingWebhook": settings.get("incomingWebhook"),
                "outgoingWebhook": settings.get("outgoingWebhook"),
            })
            print("green status: state + settings summary returned")
        except Exception as exc:  # never crash the route
            print("green status error:", type(exc).__name__)
            _json_response(self, 502, {
                "ok": False,
                "error": "green api status failed",
            })
