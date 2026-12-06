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
import re
import sys
import urllib.error
import urllib.request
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


def _forbidden(what):
    return {
        "kind": "error",
        "error": "forbidden",
        "required_role": "owner",
        "reply": "Access restricted: %s are for the shop owner only." % what,
        "order": None,
        "flags": [],
        "owner_items": [],
        "trace": {"steps": [], "tokens": {}, "flags": []},
    }


# Counter Billing and shop settings are shop-team actions (ADR-R2-016):
# owner and staff run the counter; customers never do.
SHOP_TEAM_ACTIONS = ("counter_lookup", "counter_register", "counter_quote",
                     "counter_sale", "settings_update")
PAYMENT_PROVIDERS = ("Raast", "JazzCash", "Easypaisa")
GREEN_SEND_URL = os.environ.get(
    "WA_SEND_URL", "https://apna-kiryana-wa.vercel.app/api/green/send")


def _ensure_store_shape(store):
    """Older browser-held stores predate Counter Billing: give them
    the settings block so counter actions never KeyError."""
    if isinstance(store, dict):
        settings = store.setdefault("settings", {})
        if isinstance(settings, dict):
            settings.setdefault("payment_provider", "Raast")
            settings.setdefault("payment_handle", "")
    return store


def _send_whatsapp_bill(phone, message):
    """Send a completed counter bill through the documented Green API
    send endpoint (brain/WHATSAPP_ENDPOINT.md). Returns a status dict;
    never raises, and a failed send never affects the sale itself."""
    digits = re.sub(r"\D", "", str(phone or ""))
    if not digits or not message:
        return {"attempted": False, "sent": False,
                "error": "a customer phone and the bill text are required"}
    try:
        req = urllib.request.Request(
            GREEN_SEND_URL,
            data=json.dumps({"chatId": digits,
                             "message": message}).encode("utf-8"),
            method="POST",
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8") or "{}")
        if isinstance(data, dict) and data.get("ok"):
            return {"attempted": True, "sent": True}
        return {"attempted": True, "sent": False,
                "error": (data.get("error") if isinstance(data, dict)
                          else None) or "green api send failed"}
    except urllib.error.HTTPError as exc:
        detail = None
        try:
            detail = json.loads(exc.read().decode("utf-8") or "{}").get("error")
        except Exception:
            detail = None
        return {"attempted": True, "sent": False,
                "error": detail or "green api send failed"}
    except Exception:
        return {"attempted": True, "sent": False,
                "error": "green api send failed"}


def handle_request(payload):
    """Pure request logic (import-testable without HTTP).

    Returns {"result": ..., "store": ..., "summary": ...}.
    """
    payload = payload or {}
    action = payload.get("action")
    store = payload.get("store")
    # Role-based access: the client sends its session role with every
    # call. A missing role means a trusted caller (CLI, tests) and is
    # treated as the owner; the browser always sends its real role.
    role = payload.get("role") or "owner"
    summary_blocked = False
    try:
        if store is None:
            store = engine.load_store(DATA_DIR)
        _ensure_store_shape(store)
        if action == "reset" and role == "owner":
            # Only the owner may wipe the shop back to seed data. For
            # staff and customers a "reset" call (the client store
            # bootstrap) simply returns the current store untouched.
            store = engine.load_store(DATA_DIR)

        blocked = None
        if action in SHOP_TEAM_ACTIONS and role not in ("owner", "staff"):
            blocked = _forbidden("counter billing and shop settings")
        elif action in ("owner_resolve", "correction") and role != "owner":
            blocked = _forbidden("owner decisions and corrections")
        elif action == "summary" and role == "customer":
            blocked = _forbidden("shop summaries")
            summary_blocked = True

        if blocked is not None:
            result = blocked
        elif action in (None, "reset"):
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
            raw = base64.b64decode(payload.get("media") or payload.get("audio") or "")
            result = engine.process_audio(
                store, payload.get("phone"), raw,
                payload.get("filename") or "note.ogg")
        elif action == "image":
            raw = base64.b64decode(payload.get("media") or payload.get("image") or "")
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
        elif action == "counter_lookup":
            item = engine.counter.find_by_barcode(
                store, payload.get("barcode") or "")
            result = {"kind": "counter_lookup", "found": item is not None,
                      "item": item,
                      "reply": ("Item found." if item is not None else
                                "This barcode is not in the catalog yet."),
                      "order": None, "flags": [], "owner_items": [],
                      "trace": {"steps": [], "tokens": {}, "flags": []}}
        elif action == "counter_register":
            try:
                item = engine.counter.register_barcode_product(
                    store, payload.get("barcode") or "",
                    payload.get("name") or "", payload.get("price"),
                    payload.get("unit") or "pack",
                    stock=payload.get("stock") or 0,
                    category=payload.get("category") or "counter")
                result = {"kind": "counter_registered", "item": item,
                          "reply": "Product saved to the catalog.",
                          "order": None, "flags": [], "owner_items": [],
                          "trace": {"steps": [], "tokens": {}, "flags": []}}
            except ValueError as e:
                result = {"kind": "error", "reply": str(e), "order": None,
                          "flags": [], "owner_items": [],
                          "trace": {"steps": [], "tokens": {}, "flags": []}}
        elif action == "counter_quote":
            try:
                quote = engine.counter.quote_counter_sale(
                    store, payload.get("lines") or [])
                result = {"kind": "counter_quote", **quote,
                          "reply": "Bill priced.", "order": None,
                          "flags": [], "owner_items": [],
                          "trace": {"steps": [], "tokens": {}, "flags": []}}
            except ValueError as e:
                result = {"kind": "error", "reply": str(e), "order": None,
                          "flags": [], "owner_items": [],
                          "trace": {"steps": [], "tokens": {}, "flags": []}}
        elif action == "counter_sale":
            result = engine.complete_counter_sale(
                store, payload.get("lines") or [],
                phone=payload.get("phone"),
                payment=payload.get("payment") or "cash",
                cash_tendered=payload.get("cash_tendered"),
                sale_id=payload.get("sale_id"))
            if result.get("kind") == "counter_sale_completed":
                if payload.get("send_whatsapp_bill"):
                    result["whatsapp_bill"] = _send_whatsapp_bill(
                        payload.get("phone"), result.get("reply"))
                else:
                    result["whatsapp_bill"] = {"attempted": False,
                                               "sent": False}
        elif action == "settings_update":
            settings = store.setdefault("settings", {})
            provider = payload.get("payment_provider")
            if provider is not None:
                if provider not in PAYMENT_PROVIDERS:
                    result = {"kind": "error",
                              "reply": "Payment provider must be Raast, "
                                       "JazzCash or Easypaisa.",
                              "order": None, "flags": [], "owner_items": [],
                              "trace": {"steps": [], "tokens": {},
                                        "flags": []}}
                    settings = None
                else:
                    settings["payment_provider"] = provider
            if settings is not None:
                if payload.get("payment_handle") is not None:
                    settings["payment_handle"] = str(
                        payload["payment_handle"]).strip()
                result = {"kind": "settings_saved", "settings": settings,
                          "reply": "Settings saved.", "order": None,
                          "flags": [], "owner_items": [],
                          "trace": {"steps": [], "tokens": {}, "flags": []}}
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
    if summary_blocked:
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
