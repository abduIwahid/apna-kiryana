"""Green API webhook for Apna Kiryana (QR-scan WhatsApp gateway).

POST /api/green -> Green API JSON notifications. Only
`incomingMessageReceived` is handled; every other notification type
(state changes, outgoing echoes, calls) is acknowledged with 200 and
ignored. One whatsapp_events row per incoming message, same mapping
as the Meta/Twilio routes (channel marked in flags, the table has no
channel column). Always 200, never 500.

TEXT messages also run the order engine (bundled at api/_lib, the
same copy the main app deploys): the engine's reply is sent back to
the customer through Green API and the event row is updated with the
engine kind and its mapped display status (brain/WHATSAPP_CONTRACT.md
section 6). The engine only runs when GROQ_API_KEY is set on this
project; without it the handler records exactly as before (the model
would only return extraction_failed for every message). Voice/photo
messages are recorded with markers only, never processed here. Any
failure anywhere leaves the recorded row untouched.

The engine store is ONE dict, held in module memory for the life of
the warm function instance and seeded from the bundled data/ on cold
start (demo-grade persistence, per the Round 2 plan).

Green API notification shape:
  { typeWebhook: "incomingMessageReceived",
    instanceData: { idInstance },
    idMessage, timestamp,
    senderData: { chatId: "92300...@c.us", sender, chatName,
                  senderName },
    messageData: { typeMessage: "textMessage" | "imageMessage" |
                   "audioMessage" | "extendedTextMessage" | ...,
                   textMessageData / fileMessageData /
                   extendedTextMessageData variants } }
"""

import json
import os
import sys
import threading
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler

DEFAULT_API_URL = "https://api.green-api.com"

# engine_kind -> display_status (WHATSAPP_CONTRACT.md section 6).
STATUS_BY_KIND = {
    "confirmed": "Accepted",
    "edit_applied": "Accepted",
    "clarification": "Needs reply",
    "substitute_offer": "Needs reply",
    "owner_approval_pending": "Owner decision",
    "over_limit": "Owner decision",
    "routed": "Owner decision",
    "edit_blocked": "Owner decision",
    "extraction_failed": "Owner decision",
    "duplicate": "Rejected",
    "error": "Rejected",
}


def _supabase_base():
    url = os.environ.get("SUPABASE_URL", "").rstrip("/")
    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "")
    return (url, key) if url and key else (None, None)


def _rest(method, path, row=None):
    """One Supabase REST call. Returns parsed JSON or None. Never raises."""
    url, key = _supabase_base()
    if not url:
        return None
    try:
        req = urllib.request.Request(
            url + path,
            data=json.dumps(row).encode("utf-8") if row is not None else None,
            method=method,
            headers={
                "apikey": key,
                "Authorization": "Bearer " + key,
                "Content-Type": "application/json",
                "Prefer": "return=minimal",
            },
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            raw = resp.read().decode("utf-8") or ""
            return json.loads(raw) if raw.strip() else True
    except Exception as exc:  # webhook must never 500 on a DB hiccup
        print("whatsapp_events %s failed:" % method, type(exc).__name__)
        return None


def _insert_event(row):
    """Insert one whatsapp_events row via the Supabase REST API.

    When the Supabase env vars are not set yet, the payload is logged
    instead (message ids and status only). Never raises.
    """
    url, _key = _supabase_base()
    if not url:
        print("whatsapp_events: SUPABASE env not set; payload logged only:",
              json.dumps({k: row.get(k) for k in
                          ("wa_message_id", "phone", "media_type")}))
        return False
    return _rest("POST", "/rest/v1/whatsapp_events", row) is not None


def _event_exists(wa_message_id):
    """Dedupe check (contract section 1): True only on a positive hit."""
    if not wa_message_id:
        return False
    rows = _rest("GET", "/rest/v1/whatsapp_events?select=wa_message_id"
               "&wa_message_id=eq.%s&limit=1"
               % urllib.parse.quote(str(wa_message_id), safe=""))
    return isinstance(rows, list) and len(rows) > 0


def _update_event(wa_message_id, fields):
    """Patch the row for one message with the engine outcome."""
    if not wa_message_id:
        return False
    return _rest("PATCH", "/rest/v1/whatsapp_events?wa_message_id=eq.%s"
                 % urllib.parse.quote(str(wa_message_id), safe=""),
                 fields) is not None


def _green_send(chat_id, message):
    """Send one WhatsApp message via Green API. True only on success.

    Same call shape as api/green_send.py. The token lives in the URL
    path: never log the URL. Never raises.
    """
    api_url = os.environ.get("GREEN_API_URL", DEFAULT_API_URL).rstrip("/")
    instance_id = os.environ.get("GREEN_API_ID", "")
    token = os.environ.get("GREEN_API_TOKEN", "")
    if not instance_id or not token or not chat_id or not message:
        return False
    if "@" not in chat_id:
        chat_id = chat_id + "@c.us"
    try:
        req = urllib.request.Request(
            "%s/waInstance%s/sendMessage/%s" % (api_url, instance_id, token),
            data=json.dumps({"chatId": chat_id,
                             "message": message}).encode("utf-8"),
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            return 200 <= resp.status < 300
    except Exception as exc:
        print("green send (webhook reply) failed:", type(exc).__name__)
        return False


# --- the bundled engine (lazy: a bundling problem must never break
# --- the receive path, so imports happen inside the text branch) ---

_ENGINE = {"module": None, "store": None, "lock": threading.Lock()}


def _engine_module():
    if _ENGINE["module"] is not None:
        return _ENGINE["module"]
    here = os.path.dirname(os.path.abspath(__file__))
    lib = os.path.join(here, "_lib")
    if not (os.path.isfile(os.path.join(lib, "engine", "engine.py")) and
            os.path.isfile(os.path.join(lib, "data", "catalog.json"))):
        return None
    if lib not in sys.path:
        sys.path.insert(0, lib)
    from engine import engine as engine_mod
    _ENGINE["module"] = engine_mod
    _ENGINE["data_dir"] = os.path.join(lib, "data")
    return engine_mod


def _run_engine_text(phone, text, chat_id):
    """Run one text message through the engine, reply, update the row.

    Returns the engine result dict, or None when the engine is not
    available (no GROQ_API_KEY, bundle missing, or any failure). The
    caller has already inserted the event row; on None the row stays
    exactly as recorded.
    """
    if not os.environ.get("GROQ_API_KEY"):
        return None
    engine_mod = _engine_module()
    if engine_mod is None:
        print("green webhook: engine bundle not found; recording only")
        return None
    with _ENGINE["lock"]:
        if _ENGINE["store"] is None:
            _ENGINE["store"] = engine_mod.load_store(_ENGINE["data_dir"])
        result = engine_mod.process_message(_ENGINE["store"], phone, text)
    return result


def _body_marker(message_data):
    """Return (body, media_type) for a Green API messageData block."""
    mtype = message_data.get("typeMessage", "unknown")
    if mtype == "textMessage":
        data = message_data.get("textMessageData") or {}
        return data.get("textMessage", ""), "text"
    if mtype == "extendedTextMessage":
        data = message_data.get("extendedTextMessageData") or {}
        return data.get("text", ""), "text"
    if mtype == "quotedMessage":
        data = message_data.get("extendedTextMessageData") or {}
        return data.get("text", ""), "text"
    if mtype == "imageMessage":
        data = message_data.get("fileMessageData") or {}
        caption = data.get("captionText") or ""
        return caption or "<photo of a handwritten list>", "image"
    if mtype == "audioMessage":
        return "<voice note>", "audio"
    if mtype == "videoMessage":
        data = message_data.get("fileMessageData") or {}
        caption = data.get("captionText") or ""
        return caption or "<video>", "video"
    if mtype == "documentMessage":
        data = message_data.get("fileMessageData") or {}
        name = data.get("fileName") or ""
        return ("<document: %s>" % name) if name else "<document>", "document"
    if mtype == "locationMessage":
        return "<location>", "location"
    if mtype == "contactMessage":
        return "<contact card>", "contact"
    return "<%s>" % mtype, mtype


class handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # keep function logs clean
        pass

    def _send_ok(self):
        data = b'{"ok": true}'
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        data = b"apna-kiryana webhook up"
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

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

            if payload.get("typeWebhook") != "incomingMessageReceived":
                self._send_ok()
                return

            sender_data = payload.get("senderData") or {}
            chat_id = sender_data.get("chatId") or sender_data.get("sender") or ""
            phone = chat_id.split("@")[0]  # strip "@c.us" / "@g.us"
            # Guide field is chatName; senderName is the fallback.
            sender_name = (sender_data.get("chatName")
                           or sender_data.get("senderName") or "")
            body, media_type = _body_marker(payload.get("messageData") or {})
            wa_message_id = payload.get("idMessage")

            # Green retries a delivery it thinks failed; the event row
            # is the record of truth (contract section 1), so a known
            # idMessage is acknowledged without processing twice.
            if _event_exists(wa_message_id):
                print("green webhook: duplicate delivery skipped")
                self._send_ok()
                return

            flags = [{"flag": "channel", "detail": "green-api"}]
            if sender_name:
                flags.append({"flag": "sender_name", "detail": sender_name})
            _insert_event({
                "wa_message_id": wa_message_id,
                "phone": phone,
                "direction": "in",
                "body": body,
                "media_type": media_type,
                "engine_kind": None,
                "display_status": "Owner decision",
                "flags": flags,
                "reply": None,
                "reply_sent": False,
            })
            print("green webhook: recorded 1 message(s)")

            # Text messages run the auto-order loop. Everything else
            # (voice, photo, media) stays recorded-only in this pass.
            if media_type == "text" and body:
                try:
                    result = _run_engine_text(phone, body, chat_id)
                except Exception as exc:  # engine must never break 200
                    print("green webhook engine error:", type(exc).__name__)
                    result = None
                if result is not None:
                    kind = result.get("kind")
                    reply = result.get("reply") or ""
                    sent = _green_send(chat_id, reply) if reply else False
                    trace_flags = []
                    trace = result.get("trace") or {}
                    if isinstance(trace, dict):
                        trace_flags = trace.get("flags") or []
                    _update_event(wa_message_id, {
                        "engine_kind": kind,
                        "display_status": STATUS_BY_KIND.get(
                            kind, "Owner decision"),
                        "flags": flags + list(trace_flags),
                        "reply": reply or None,
                        "reply_sent": bool(sent),
                    })
                    print("green webhook: engine kind=%s reply_sent=%s"
                          % (kind, bool(sent)))
        except Exception as exc:  # a webhook must never 500
            print("green webhook error:", type(exc).__name__)
        self._send_ok()
