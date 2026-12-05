"""Model access (Groq). The ONLY place models are used: transcription,
handwriting OCR and language extraction. All decisions stay in code.

Key: GROQ_API_KEY env var, else a .env file at the repo root.
If no key is available, GroqUnavailable is raised with a clear message;
the engine itself never invents extraction results.
"""
import base64
import json
import os
import urllib.error
import urllib.request
import uuid

API = "https://api.groq.com/openai/v1"
EXTRACT_MODEL = "openai/gpt-oss-20b"
# STT / vision models can be swapped via env for a live A/B test
# without touching code. Default vision = qwen/qwen3.8-27b: verified
# live on Groq (the previous default, llama-4-scout, returns
# 404 model_not_found).
STT_MODEL = os.environ.get("GROQ_STT_MODEL", "whisper-large-v3")
VISION_MODEL = os.environ.get("GROQ_VISION_MODEL", "qwen/qwen3.8-27b")


class GroqUnavailable(Exception):
    pass


def load_key():
    key = os.environ.get("GROQ_API_KEY")
    if key:
        return key.strip()
    here = os.path.dirname(os.path.abspath(__file__))
    for path in (os.path.join(here, "..", ".env"), os.path.join(here, ".env")):
        if os.path.exists(path):
            with open(path) as f:
                for line in f:
                    line = line.strip()
                    if line.startswith("GROQ_API_KEY="):
                        return line.split("=", 1)[1].strip().strip('"').strip("'")
    return None


def _post(path, body_bytes, content_type, key):
    req = urllib.request.Request(API + path, data=body_bytes, method="POST")
    req.add_header("Authorization", "Bearer " + key)
    req.add_header("Content-Type", content_type)
    # Groq's edge rejects the default Python-urllib user agent from
    # datacenter IPs with a bare 403; identify the client explicitly.
    req.add_header("User-Agent", "ApnaKiryana/1.0 (+https://hacksphere-r2.vercel.app)")
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, OSError, ValueError) as e:
        # Network error, timeout, HTTP error or an unreadable response:
        # surface ONE failure type so callers can hold the message for
        # the owner instead of crashing.
        raise GroqUnavailable("model service call failed: %s" % e)


def _chat(messages, key, model=EXTRACT_MODEL, json_mode=False):
    payload = {"model": model, "messages": messages, "temperature": 0}
    if json_mode:
        payload["response_format"] = {"type": "json_object"}
    try:
        out = _post("/chat/completions", json.dumps(payload).encode(),
                    "application/json", key)
    except GroqUnavailable:
        # Groq intermittently returns HTTP 400 ("failed to generate
        # JSON") for the reasoning model in JSON mode; one retry of the
        # identical call succeeds in the great majority of cases.
        out = _post("/chat/completions", json.dumps(payload).encode(),
                    "application/json", key)
    try:
        text = out["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        raise GroqUnavailable("model returned an unexpected response shape")
    return text, out.get("usage", {})


EXTRACTION_SYSTEM = """You extract structured data from kiryana (grocery) store
order messages written in Urdu, English or Roman Urdu. Output ONLY JSON:
{"intent": "order|edit|complaint|question|other",
 "language": "ur|en|roman_ur|mixed",
 "items": [{"raw": "<item words as written>", "quantity": <number or null>,
            "unit": "<unit word as written or null>",
            "brand": "<brand or null>", "confidence": <0..1>,
            "ref_last": <true if the customer means the same item as last time>}],
 "edits": [{"action": "set_qty|remove|add|set_delivery", "raw": "<item words>",
            "quantity": <number or null>, "unit": "<unit or null>",
            "value": "<for set_delivery, e.g. tomorrow>"}],
 "payment": "cash|credit|null", "note": null}
Rules: keep quantities as spoken numbers (dedh stays 1.5 only if written as a
number; if written as the word dedh, output quantity 1.5). darjan/dozen as
unit "dozen". "wohi ... jo pichli baar" means ref_last true. A complaint
about a past order is intent "complaint" with no items. A message that
changes an existing order is intent "edit": quantity changes or removals
targeting the existing order go in edits (set_qty / remove) with the new
quantity, never in items, even when the sentence also names the item
with its new quantity. Never invent items. Include EVERY item the
customer mentions, even one that is not in the catalog: the shop
needs the full list so it can tell the customer what it does not
sell — never silently drop an item. If the message is written in
Devanagari script, read it as spoken Urdu/Hindi and write each item's
"raw" name transliterated into Roman Urdu (for example chawal, anday,
cheeni, doodh), keeping the spoken quantity and unit."""


def extract_message(text, context_hint="", key=None):
    """Text -> structured extraction dict. Returns (data, usage)."""
    key = key or load_key()
    if not key:
        raise GroqUnavailable("GROQ_API_KEY is not set (env or repo .env); "
                              "extraction unavailable, no result invented.")
    user = text if not context_hint else context_hint + "\nMESSAGE: " + text
    raw, usage = _chat([{"role": "system", "content": EXTRACTION_SYSTEM},
                        {"role": "user", "content": user}], key, json_mode=True)
    try:
        return json.loads(raw), usage
    except json.JSONDecodeError:
        # one repair attempt: ask the model to re-emit valid JSON
        raw2, usage2 = _chat([{"role": "user",
                               "content": "Re-emit ONLY the JSON object for: " + raw}],
                             key, json_mode=True)
        try:
            data = json.loads(raw2)
        except json.JSONDecodeError:
            raise GroqUnavailable(
                "model returned unreadable output twice; no result invented.")
        for k in usage:
            usage[k] = (usage.get(k) or 0) + (usage2.get(k) or 0)
        return data, usage


def transcribe_audio(audio_bytes, filename="note.ogg", key=None):
    """Voice note -> text via Whisper. Returns (text, usage-ish dict)."""
    key = key or load_key()
    if not key:
        raise GroqUnavailable("GROQ_API_KEY is not set; transcription unavailable.")
    boundary = "----kiryana" + uuid.uuid4().hex
    parts = []
    def field(name, value):
        parts.append(("--" + boundary + "\r\nContent-Disposition: form-data; "
                      'name="%s"\r\n\r\n%s\r\n' % (name, value)).encode())
    field("model", STT_MODEL)
    field("response_format", "json")
    parts.append(("--" + boundary + "\r\nContent-Disposition: form-data; "
                  'name="file"; filename="%s"\r\n'
                  "Content-Type: application/octet-stream\r\n\r\n" % filename).encode())
    parts.append(audio_bytes)
    parts.append(("\r\n--" + boundary + "--\r\n").encode())
    out = _post("/audio/transcriptions", b"".join(parts),
                "multipart/form-data; boundary=" + boundary, key)
    return out.get("text", ""), {}


def read_handwritten_list(image_bytes, mime="image/jpeg", key=None):
    """Photo of a handwritten list -> plain text of the items."""
    key = key or load_key()
    if not key:
        raise GroqUnavailable("GROQ_API_KEY is not set; OCR unavailable.")
    b64 = base64.b64encode(image_bytes).decode()
    messages = [{"role": "user", "content": [
        {"type": "text", "text": "Look at this photo for a grocery shop. "
                                 "If it is a handwritten shopping list, "
                                 "transcribe it exactly, one item per line, "
                                 "keeping the original language and "
                                 "quantities. If it instead shows products "
                                 "or their packaging (not a handwritten "
                                 "list), list EVERY distinct product you "
                                 "can see, one product per line, with the "
                                 "brand and product name as visible (for "
                                 "example: Super Kernel Basmati rice). If "
                                 "a quantity is written or printed next "
                                 "to a product, include it on that same "
                                 "line. Do not leave out any visible "
                                 "product. If it shows neither a list nor "
                                 "any shop product, reply with exactly: "
                                 "NO PRODUCT FOUND"},
        {"type": "image_url",
         "image_url": {"url": "data:%s;base64,%s" % (mime, b64)}}]}]
    text, usage = _chat(messages, key, model=VISION_MODEL)
    return text, usage
