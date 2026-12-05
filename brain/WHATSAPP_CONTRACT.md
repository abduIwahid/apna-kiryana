# WhatsApp Contract — what the integration is built against

Owner: Integrations Engineer (contract) / the teammate building the
integration (implementation). Status: contract frozen for Round 2.
The engine side of this contract is already built and tested; this
document is the whole agreement between the webhook code and the
engine. If the webhook honours the inputs and outputs below, the
website feed, the owner queue and the demo all work unchanged.

Companion docs: `engine/ENGINE.md` (engine contracts),
`brain/SECURITY.md` section S2 (webhook security rules),
`supabase/schema.sql` (the `whatsapp_events` table).

---

## 1. The flow

```
Customer WhatsApp message
  -> Meta Cloud API webhook
  -> POST /api/whatsapp            (our Vercel function)
       1. verify X-Hub-Signature-256 BEFORE parsing (section 4)
       2. read phone + body / media id from the payload
       3. media? download the binary from the Graph API (section 3)
       4. call the engine (section 2)
       5. send result["reply"] back via the Graph API
       6. insert one row into whatsapp_events (section 5)
  -> the website reads whatsapp_events and shows the status feed
```

Rules that keep the flow safe:

- Answer the webhook with HTTP 200 as soon as the payload is
  accepted. Meta retries deliveries it thinks failed; a retry of
  the same `wa_message_id` must not process twice. Check
  `whatsapp_events.wa_message_id` before processing and skip
  duplicates (the engine also has a 2-minute duplicate guard, but
  the event row is the record of truth).
- One customer message in, one engine call, one reply out, one
  event row. Never invent a reply: if the engine raises or the
  model is unavailable, the engine itself returns a safe reply and
  an owner item; send that reply as-is.
- The engine store is ONE JSON-serialisable dict. The endpoint
  loads it before the call and persists it after the call (the
  engine mutates it in place: orders, stock, balances, queue,
  traces). Two calls with different store copies will lose orders.

---

## 2. Calling the engine

All three entry points take the same store and phone and return
the same result shape. `phone` is the sender's WhatsApp id: digits
with country code, no `+`, no dashes or spaces (the engine
normalises, but pass it clean).

| Input | Call | Notes |
|---|---|---|
| Text message | `process_message(store, phone, text)` | `text` = the message body, exactly as typed |
| Voice note | `process_audio(store, phone, audio_bytes, filename)` | Whisper runs inside; see section 3 |
| Photo of a list | `process_image(store, phone, image_bytes)` | Vision model runs inside; see section 3 |

Result shape (full contract in `engine/ENGINE.md`):

```json
{"kind": "confirmed|clarification|substitute_offer|duplicate|routed|
          edit_applied|edit_blocked|owner_approval_pending|over_limit|
          extraction_failed|error",
 "reply": "the exact text to send back to the customer",
 "order": {order} | null,
 "flags": [...],
 "owner_items": [queue items created by this message],
 "trace": {"steps": [...], "tokens": {...},
           "flags": [{"flag": name, "detail": ...}]}}
```

- Send `reply` verbatim. It is already the customer-facing text
  (confirmation, one clarifying question, substitute offer, or the
  safe "passed to the owner" line).
- `owner_items` non-empty means the website's decision queue also
  gained an item from this same message; the event row's
  `display_status` covers it (section 5).

---

## 3. Media handling

The webhook payload carries a media **id**, never the bytes.

1. `GET https://graph.facebook.com/v21.0/<media_id>` with header
   `Authorization: Bearer <WHATSAPP_TOKEN>` returns a JSON with a
   temporary download `url`.
2. `GET <url>` with the same Authorization header returns the
   binary. Download it server-side only; never pass the token or
   the signed URL to the browser, and never log either.
3. Voice note (payload type `audio`, usually `.ogg` / Opus):
   pass the bytes to `process_audio(store, phone, bytes,
   filename)`. Keep the real extension in `filename`
   (for example `note.ogg`); Whisper (`whisper-large-v3`) uses it.
   The transcript then flows through the normal text pipeline, so
   Urdu, Roman Urdu and English voice orders all work.
4. Photo (payload type `image`): pass the bytes to
   `process_image(store, phone, bytes)`. The vision model
   (`qwen/qwen3.8-27b`) reads the handwritten list into text, and
   the same pipeline continues. Keep demo photos small and legible;
   the bytes are sent to the model uncompressed.
5. Any other type (`sticker`, `location`, `contacts`, document):
   do not call the engine. Record the event row with
   `engine_kind = null`, `display_status = Owner decision`, and
   the type in `media_type`, so the owner sees it on the feed.

Transcription or vision failure is handled inside the engine: the
result comes back `extraction_failed` with a safe customer reply
and an owner item. The webhook never needs its own error text.

---

## 4. Security requirements (from SECURITY.md S2 — all mandatory)

- **GET verification:** compare `hub.verify_token` against the
  server-side env secret `WHATSAPP_VERIFY_TOKEN` using a
  constant-time comparison. Return `hub.challenge` only on a
  match; anything else gets a 403.
- **POST signature:** validate `X-Hub-Signature-256` before
  parsing the body. It is the HMAC-SHA256 of the **raw** request
  body keyed with the Meta app secret (`WHATSAPP_APP_SECRET`),
  sent as `sha256=<hex>`. Compare in constant time. On mismatch,
  reject with 403 and do not parse, do not call the engine, do
  not write an event row. Without this, anyone who finds the URL
  can POST forged orders and complaints straight into the owner
  queue.
- **Secrets live in Vercel env vars only:** `WHATSAPP_TOKEN`,
  `WHATSAPP_APP_SECRET`, `WHATSAPP_VERIFY_TOKEN`,
  `WHATSAPP_PHONE_ID`, plus the engine's `GROQ_API_KEY`. Never in
  the repo, never in client-side code, never in a `NEXT_PUBLIC_*`
  variable.
- **Never log secrets:** no access token, no app secret, no full
  Authorization header in any log, trace or event row. Log message
  ids and statuses only; logs get pasted into chats while
  debugging.
- **Replies are sent server-side** from the same function, using
  the token from env. The browser never holds a WhatsApp
  credential.
- Writes to `whatsapp_events` use the server-side Supabase
  service role, like every other mutation that matters (S3).

---

## 5. The whatsapp_events table — field by field

Table: `public.whatsapp_events` (in `supabase/schema.sql`,
migration `20261205124500_whatsapp_events.sql`). Insert **one row
per inbound customer message**, after the engine call and the
reply attempt.

| Column | Fill it with |
|---|---|
| `wa_message_id` | The payload's `messages[0].id` (the `wamid...` value). This is the dedupe key for Meta retries. |
| `phone` | Sender's WhatsApp id (digits, country code, no `+`). |
| `direction` | `'in'` for the customer message. (The reply is recorded on the same row, not as a second row.) |
| `body` | What the customer actually said: the text body for text; the Whisper transcript for a voice note; the vision model's read text for a photo. If media processing failed before any text existed, a short marker such as `<voice note>` or `<photo of a handwritten list>`. |
| `media_type` | The payload message type: `text`, `audio`, `image`, or the raw type for anything else. |
| `engine_kind` | `result["kind"]` verbatim. `null` only for non-engine types (section 3, rule 5). |
| `display_status` | Mapped from `engine_kind` using the table in section 6. The website shows exactly these four values: `Accepted`, `Rejected`, `Needs reply`, `Owner decision`. |
| `flags` | JSON array of the trace flags: `result["trace"]["flags"]` (objects `{"flag": name, "detail": ...}`). For a `Rejected` row this is where the reason lives (for example `duplicate_order`). Never put tokens, headers or secrets in here. |
| `reply` | `result["reply"]` verbatim, the text sent (or attempted) back to the customer. |
| `reply_sent` | `true` only after the Graph API send returns success; `false` if the send failed (the row still records what should have been sent). |
| `created_at` | Leave to the database default. |

Worked example (Tariq's order, substitute offered):

```json
{"wa_message_id": "wamid.HBg...", "phone": "923005550192",
 "direction": "in", "media_type": "text",
 "body": "2 kg chawal, dedh dozen anday, aur wohi doodh jo pichli baar liya tha",
 "engine_kind": "substitute_offer", "display_status": "Needs reply",
 "flags": [{"flag": "out_of_stock", "detail": "MILK-01"}],
 "reply": "Olper's Milk is out of stock. Tarang Milk is available at Rs 270 (Rs 20 less). Should I add Tarang instead?",
 "reply_sent": true}
```

(The reply text above is illustrative; always store the engine's
actual `reply`.)

---

## 6. engine_kind to display_status mapping

| engine_kind | display_status | Why |
|---|---|---|
| `confirmed` | Accepted | Order passed every check and is confirmed |
| `edit_applied` | Accepted | A change to a confirmed order was applied (invoice v2) |
| `clarification` | Needs reply | The customer was asked one clear question (price-changing choice, unit conflict, quantity sanity, low confidence) |
| `substitute_offer` | Needs reply | An out-of-stock item's substitute is waiting for the customer's yes or no |
| `owner_approval_pending` | Owner decision | Credit request from a number with no record; queued for the owner |
| `over_limit` | Owner decision | Order would cross the customer's credit limit; queued for the owner |
| `routed` | Owner decision | Complaint or out-of-scope message; owner queue item created |
| `edit_blocked` | Owner decision | Edit attempted on a packed or owner-parked order; owner warned, nothing changed silently |
| `extraction_failed` | Owner decision | Model or media failure; message held for the owner, safe reply already sent |
| `duplicate` | Rejected | Same order re-sent inside the 2-minute window; not entered twice. Reason in `flags` (`duplicate_order`) |
| `error` | Rejected | The message could not become an order. Reason in `flags` / `body` |

The four display labels and their one-line meanings (from the
approved copy pack):

- **Accepted** — the order passed every check and is confirmed.
- **Rejected** — the message could not become an order, and the
  reason is recorded.
- **Needs reply** — the customer was asked one clear question and
  we are waiting for the answer.
- **Owner decision** — needs the owner: approve, correct or
  reject from the queue.

---

## 7. Test sequence (run in this order, one store)

Sender for steps 1–3: Tariq Mahmood's number (the sample customer,
credit limit Rs 5,000, balance Rs 1,200, last order 2 kg RICE-01 +
1 pack MILK-01). Fresh store (seed data) before step 1.

| # | Send | Expected engine result | Expected display_status |
|---|---|---|---|
| 1 | Text or voice: "2 kg chawal, dedh dozen anday, aur wohi doodh jo pichli baar liya tha" | Milk resolves to MILK-01 from his last order; MILK-01 is out of stock, so `substitute_offer` for MILK-02 Tarang at Rs 270 (Rs 20 less) | Needs reply |
| 2 | "Han, Tarang hi laga dein" | Substitute accepted in natural words; order confirmed, total **Rs 1,450** (rice 640 + eggs 540 + Tarang 270), kind `confirmed` | Accepted |
| 3 | "500 kg cheeni chahiye" | Quantity sanity check fires (500 kg for a household); one clarifying question, kind `clarification`, flag `quantity_sanity` | Needs reply |
| 4 | "Kal wale anday kharab niklay thay" | Complaint routed to the owner queue (item type `complaint`), kind `routed`; customer gets the "passed to the owner" reply | Owner decision |

After the run, the feed shows four rows in order: Needs reply,
Accepted, Needs reply, Owner decision — and the owner queue holds
exactly one item (the complaint). A fifth message repeating step
1's order inside 2 minutes should show `duplicate` / Rejected.

---

## 8. Free test-number limits (Meta Cloud API test setup)

- The test number is **free**. No per-message charge applies to
  this setup.
- It can **send replies only to up to 5 registered recipient
  numbers** (added in the Meta app dashboard). Register every
  number used in testing and the demo, including Tariq's test
  sender, before the run.
- **Receiving works from any number**: an unregistered sender's
  message still arrives at the webhook, still runs through the
  engine, and still appears on the website feed with its display
  status. Only the WhatsApp reply back cannot be delivered to an
  unregistered number.
- Free-form replies are allowed inside the 24-hour customer
  service window opened by the customer's last message, which
  covers every demo exchange. Outside that window, Meta requires
  pre-approved template messages; the test setup does not need
  them.
- Going beyond the test number (a real business number, messaging
  arbitrary customers) is a post-event step, not part of this
  contract.
