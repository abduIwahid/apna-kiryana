# WhatsApp Endpoint — LIVE (standalone webhook service)

Built 5 Dec 2026 by the Integrations Engineer after the in-frontend
webhook route blocked Meta verification (no live endpoint existed).
This service is independent of the frontend build: its own Vercel
project, its own deploys, from the `wh/` folder of this repo.

- Vercel project: **apna-kiryana-wa** (`prj_0PwbdKBeT1DadZNu3FM3aULFVZGY`),
  team `team_MMXLOo6ugZsrpD4JCZPDXN8U`, git-linked to
  `abduIwahid/apna-kiryana` (renamed from hacksphere-r2 on
  5 Dec 2026) with root directory `wh/`. Any push that
  touches `wh/` redeploys it.
- First production deployment: `dpl_CTW5m4DYGEpBeq4KZNyEXZgZuB7Q`
  (commit `3246327822d1b6fe60f4ec125b9928e3ae022b6f`), state READY.

## Live URLs

- Base: https://apna-kiryana-wa.vercel.app
- Health: `GET https://apna-kiryana-wa.vercel.app/` returns the plain
  text line `apna-kiryana webhook up` (verified live, 200).
- **Meta webhook URL (paste this into the Meta app's WhatsApp >
  Configuration > Webhook):**
  `https://apna-kiryana-wa.vercel.app/api/whatsapp`
  - GET = verification handshake: returns `hub.challenge` as plain
    text when `hub.verify_token` matches the project's
    `WHATSAPP_VERIFY_TOKEN` env var, 403 otherwise. Verified live
    with a dummy token: 403 "verification failed", which proves the
    route is up; it will answer the challenge as soon as the real
    verify token is set (next section) and Meta sends it.
  - POST = inbound messages. `X-Hub-Signature-256` HMAC is validated
    when `WHATSAPP_APP_SECRET` is set (403 on mismatch); when the
    secret is not set yet it logs a warning and accepts. One
    `whatsapp_events` row per message; the endpoint always answers
    200, never 500.
- **Twilio Sandbox callback (fallback if Meta setup stalls):** in the
  Twilio console's WhatsApp Sandbox settings, set "When a message
  comes in" to `https://apna-kiryana-wa.vercel.app/api/twilio`
  (POST). It stores the same `whatsapp_events` row (channel marked in
  `flags`, the table has no channel column) and replies with an empty
  TwiML 200. Verified live.

- **Green API webhook (CHOSEN PATH, 5 Dec 13:26):**
  `https://apna-kiryana-wa.vercel.app/api/green` (POST). Green API
  (green-api.com) is a QR-scan gateway, so no Meta app, no business
  verification, no template approval. It stores the same
  `whatsapp_events` row (channel marked in `flags`), returns
  `{"ok": true}` on every notification, and only records
  `typeWebhook == "incomingMessageReceived"` — state changes and
  outgoing echoes are acknowledged and ignored. Text messages store
  the text; image/audio store the same `<photo of a handwritten
  list>` / `<voice note>` markers as the other routes.
  Console steps:
  1. green-api.com > sign up > create an instance (Developer/free
     tier is enough for the demo).
  2. Open the instance, scan the QR code with the demo phone's
     WhatsApp (Linked devices) so the instance is authorized.
  3. Instance settings > Webhooks: enable webhooks, set the webhook
     URL to `https://apna-kiryana-wa.vercel.app/api/green`, and
     enable the **incoming messages webhook**
     (`incomingMessageReceived` notifications) + webhook for receiving
     file messages if offered separately.
  4. Send a WhatsApp message to the demo phone from any number; the
     row lands in `whatsapp_events` (once the Supabase env vars from
     the table below are set on this project — the same two vars the
     other routes use; until then the payload is logged, not lost).
  `GREEN_API_ID` + `GREEN_API_TOKEN` (instance id + its API token,
  from the Green API console) are listed in `wh/.env.example` for the
  later reply-sending step; receiving needs neither.
  Sender name is taken from `senderData.chatName` (the guide's
  field), falling back to `senderName`, and stored in `flags`.

- **Green API send endpoint (added 5 Dec):**
  `https://apna-kiryana-wa.vercel.app/api/green/send` (POST, JSON
  `{"chatId": "92300...", "message": "..."}`). The dashboard never
  calls Green API directly; this route forwards to Green API's
  `sendMessage` (`{GREEN_API_URL}/waInstance{GREEN_API_ID}/sendMessage/{GREEN_API_TOKEN}`,
  `@c.us` appended to chatId when missing) and relays Green API's
  JSON back with `ok: true`. Needs `GREEN_API_ID` + `GREEN_API_TOKEN`
  set on this project (`GREEN_API_URL` optional, defaults to
  `https://api.green-api.com`); until they are set it answers a clean
  `503 {"ok": false, "error": "green api not configured"}`, and an
  upstream failure is a `502`. The token is never logged or echoed.

## Env vars to set (Vercel dashboard > apna-kiryana-wa > Settings > Environment Variables, Production)

| Name | Value comes from |
|---|---|
| `WHATSAPP_VERIFY_TOKEN` | Any string Wadi/the friend chooses; the SAME string is typed into the Meta webhook setup screen |
| `WHATSAPP_APP_SECRET` | Meta app > Settings > Basic > App Secret |
| `WHATSAPP_TOKEN` | Meta app > WhatsApp > API Setup (temporary or permanent access token) |
| `WHATSAPP_PHONE_ID` | Meta app > WhatsApp > API Setup > Phone number ID |
| `SUPABASE_URL` | The apna-kiryana Supabase project URL (dashboard > Project Settings > API) |
| `SUPABASE_SERVICE_ROLE_KEY` | The same project's service_role key (server-side only, never in the repo) |
| `TWILIO_AUTH_TOKEN` | Twilio console (only needed if the Twilio fallback is used for signature checks later) |
| `GREEN_API_URL` | Green API console > instance API URL (optional; defaults to `https://api.green-api.com`, only needed by the send endpoint) |
| `GREEN_API_ID` | Green API console > instance ID (only needed when the reply-sending step is wired; receiving works without it) |
| `GREEN_API_TOKEN` | Green API console > instance API token (same note as above) |

Until `SUPABASE_URL` + `SUPABASE_SERVICE_ROLE_KEY` are set, the
webhook still answers Meta/Twilio correctly and logs each payload to
the function log instead of inserting rows, so verification and
testing are not blocked on the keys. After setting any env var,
redeploy (Deployments > ... > Redeploy) so the functions pick it up.

## Scope note

This service receives and records only: rows land with
`engine_kind = null` and `display_status = 'Owner decision'`. Wiring
the order engine + Graph API reply into the POST handler follows
`brain/WHATSAPP_CONTRACT.md` and is the next step once the tokens
above are in place.
