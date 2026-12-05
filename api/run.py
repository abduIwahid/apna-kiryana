"""Vercel Python serverless function wrapping the kiryana order engine.

POST JSON: {action, store, phone, message, media (base64), filename,
            queue_id, approve, raw_term, sku}
Response:  {"result": result, "store": store, "summary": {...}}

Never returns a 500: any engine/model failure becomes a 200 with a
kind="error" result and the (possibly seed) store, so the frontend can
always render something sensible.
"""

import base64
import json
import os
import sys
from http.server import BaseHTTPRequestHandler


def _find_root():
    here = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(here, "_lib"),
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
    # Fall back to the first candidate so imports fail loudly in logs,
    # not silently; handle_request still catches and returns a 200.
    return os.path.abspath(candidates[0])


ROOT = _find_root()
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
DATA_DIR = os.path.join(ROOT, "data")

from engine import engine  # noqa: E402
from engine import extract as extract_mod  # noqa: E402

ERROR_RESULT = {
    "kind": "error",
    "reply": "The assistant is unavailable right now. "
             "Your message has been noted for the owner.",
    "order": None,
    "flags": [],
    "owner_items": [],
    "trace": {"steps": [], "tokens": {}, "flags": []},
}

CORRECTION_RESULT = {
    "kind": "correction",
    "reply": "Correction saved.",
    "order": None,
    "flags": [],
    "owner_items": [],
    "trace": {"steps": [], "tokens": {}, "flags": []},
}


def handle_request(payload):
    """Pure request logic (import-testable without HTTP).

    Returns {"result": ..., "store": ..., "summary": ...}.
    """
    payload = payload or {}
    action = payload.get("action")
    store = payload.get("store")
    try:
        if store is None or action == "reset":
            store = engine.load_store(DATA_DIR)

        if action in (None, "reset"):
            result = {
                "kind": "reset",
                "reply": "Store loaded.",
                "order": None,
                "flags": [],
                "owner_items": [],
                "trace": {"steps": [], "tokens": {}, "flags": []},
            }
        elif action == "message":
            result = engine.process_message(
                store, payload.get("phone"), payload.get("message") or "")
        elif action == "audio":
            raw = base64.b64decode(payload.get("media") or "")
            result = engine.process_audio(
                store, payload.get("phone"), raw,
                payload.get("filename") or "note.ogg")
        elif action == "image":
            raw = base64.b64decode(payload.get("media") or "")
            result = engine.process_image(
                store, payload.get("phone"), raw)
        elif action == "owner_resolve":
            item = engine.owner_resolve(
                store, payload.get("queue_id"),
                bool(payload.get("approve", True)))
            if item is None:
                result = {"kind": "owner_resolve", "resolved": False,
                          "queue_id": payload.get("queue_id")}
            else:
                result = item
        elif action == "correction":
            engine.apply_correction(
                store, payload.get("raw_term") or "", payload.get("sku"))
            result = dict(CORRECTION_RESULT)
        elif action == "summary":
            result = {
                "kind": "summary",
                "reply": "Daily summary.",
                "order": None,
                "flags": [],
                "owner_items": [],
                "trace": {"steps": [], "tokens": {}, "flags": []},
            }
        else:
            result = {
                "kind": "error",
                "reply": "Unknown action: %s" % action,
                "order": None,
                "flags": [],
                "owner_items": [],
                "trace": {"steps": [], "tokens": {}, "flags": []},
            }
    except extract_mod.GroqUnavailable:
        result = dict(ERROR_RESULT)
        if store is None:
            try:
                store = engine.load_store(DATA_DIR)
            except Exception:
                store = {}
    except Exception:
        result = dict(ERROR_RESULT)
        if store is None:
            try:
                store = engine.load_store(DATA_DIR)
            except Exception:
                store = {}

    try:
        summary = engine.daily_summary(store)
    except Exception:
        summary = {"orders": 0, "revenue": 0,
                   "credit_outstanding": 0, "open_owner_items": 0}
    return {"result": result, "store": store, "summary": summary}


class handler(BaseHTTPRequestHandler):
    def _send_json(self, code, obj):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self._send_json(200, {"ok": True})

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length else b"{}"
            payload = json.loads(raw.decode("utf-8") or "{}")
        except Exception:
            payload = {}
        try:
            out = handle_request(payload)
        except Exception:
            out = {"result": dict(ERROR_RESULT), "store": {},
                   "summary": {"orders": 0, "revenue": 0,
                               "credit_outstanding": 0,
                               "open_owner_items": 0}}
        self._send_json(200, out)

    def log_message(self, *args):
        pass
