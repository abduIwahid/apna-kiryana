"""Green API webhook for Apna Kiryana (QR-scan WhatsApp gateway).

POST /api/green -> Green API JSON notifications. Only
`incomingMessageReceived` is handled; every other notification type
(state changes, outgoing echoes, calls) is acknowledged with 200 and
ignored. One whatsapp_events row per incoming message, same mapping
as the Meta/Twilio routes (channel marked in flags, the table has no
channel column). Always 200, never 500.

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
import urllib.request
from http.server import BaseHTTPRequestHandler


def _insert_event(row):
    """Insert one whatsapp_events row via the Supabase REST API.

    When the Supabase env vars are not set yet, the payload is logged
    instead (message ids and status only). Never raises.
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
            flags = [{"flag": "channel", "detail": "green-api"}]
            if sender_name:
                flags.append({"flag": "sender_name", "detail": sender_name})
            _insert_event({
                "wa_message_id": payload.get("idMessage"),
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
        except Exception as exc:  # a webhook must never 500
            print("green webhook error:", type(exc).__name__)
        self._send_ok()
