# Security Pass — Apna Kiryana (HackSphere Round 2)

Security Engineer, 5 Dec 2026. Scope: the whole repo tree
(engine, data, supabase, preview, brain incl. references),
env handling, Supabase RLS posture, and forward guidance for
the WhatsApp webhook (teammate's build) and the engine API
the frontend will call. No code was changed in this pass.

## Verdict

No leaked secrets anywhere in the repo. One accepted-for-today
risk (open Supabase policies) and two pre-emptive rules that
become real holes if the next two builds ignore them.

## Findings, ranked by severity

### S1 — HIGH after the event, ACCEPTED RISK today: Supabase demo_open policies
`supabase/schema.sql` (and its mirror
`supabase/migrations/20261205120000_init.sql`) enables RLS on
all six tables, then grants a `demo_open` policy on every one:
`for all using (true) with check (true)`.
Plain meaning: anyone holding the anon key can read, insert,
update and delete EVERY row — customers, credit balances,
orders, decisions — because the anon key is public by design
(it ships to the browser as `NEXT_PUBLIC_SUPABASE_ANON_KEY`).
For today's demo this is tolerable: the data is invented seed
data and the schema file itself labels the posture
"demo-grade". It must not survive past the event.
**Hardening path (one concept):** drop `demo_open`, scope
policies to the owner (`using (owner_id = auth.uid())` on
shops and shop-linked rows), and let all writes flow through
the server-side service role only.

### S2 — MEDIUM (HIGH if ignored): WhatsApp webhook must verify signatures
No webhook code is in this repo yet; a teammate is building
it. Rules for that build:
- GET verification: compare `hub.verify_token` against a
  server-side env secret (constant-time compare); return
  `hub.challenge` only on a match.
- POST: validate `X-Hub-Signature-256` — HMAC-SHA256 of the
  RAW request body keyed with the Meta app secret — and
  reject before parsing if it mismatches. Without this,
  anyone who finds the URL can POST forged "orders" and
  complaints straight into the engine and the owner queue.
- Never log the access token, the app secret, or full
  Authorization headers. Logs get pasted into chats during
  debugging; log message IDs and statuses only.
- Token and app secret live in Vercel env vars only — never
  in the repo, never in anything the browser downloads.
  Replies are sent server-side.

### S3 — MEDIUM (pre-emptive): key boundary for the engine API + frontend
No `api/` exists yet; when it is built (Round 1 pattern):
- Server-only, never client-side, never in a response body:
  `GROQ_API_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, the WhatsApp
  token and app secret. None of them may ever be a
  `NEXT_PUBLIC_*` variable.
- The only Supabase values allowed in the browser are the
  project URL and the anon key — and per S1 that key is
  effectively public, so the browser is never trusted with
  writes that matter: order, stock and credit mutations go
  through the server function holding the service role.
- The engine already behaves: `engine/extract.py` reads the
  key from the environment (or the gitignored repo `.env`)
  and places it only in the Authorization header; traces
  record steps, flags, token counts and model names — no
  headers, no key. Error messages name the variable, never
  its value. Keep it that way in the API layer.

### S4 — LOW: demo login printed in the auth mock must not become a backdoor
`preview/mock-auth.html` shows a demo owner account
(0300 1234567 / kiryana123) as a design hint. Fine in a
mock. The real build must not implement it as a hardcoded
or fallback account — Supabase Auth accounts only.

### S5 — LOW (correctness, not security): stale model name in .env.example
The `.env.example` comment still credits "llama-4-scout
vision"; the engine default flipped to `qwen/qwen3.8-27b`
(ADR-R2-013) after llama-4-scout returned 404 on the live
key. Fix the comment at the next docs touch so nobody
troubleshoots the wrong model.

## Checked and clean

- **Secrets scan (item 1):** full-tree pattern scan for Groq
  (`gsk_`), JWTs, Meta tokens, GitHub PATs, private keys and
  key=value assignments — zero real credentials in engine/,
  data/, supabase/, preview/ or brain/. The local `.env`
  exists but every value is empty (skeleton), and `.env` /
  `*.env` are gitignored; pushes use explicit file lists and
  `.env` was never among them. One `eyJ…` fragment sits
  inside the captured ThemeWagon Aurora template HTML under
  brain/references — third-party template material included
  on Wadi's order, not a decodable token and not a project
  credential.
- **.env.example (item 2):** variable NAMES only —
  `GROQ_API_KEY`, `NEXT_PUBLIC_SUPABASE_URL`,
  `NEXT_PUBLIC_SUPABASE_ANON_KEY`,
  `SUPABASE_SERVICE_ROLE_KEY` — every value verified empty.
- **Personal data:** no personal email, university ID or
  personal phone number of Wadi's anywhere in the tree.
  Every phone number present is the brief's own sample
  customer or an invented seed customer, in data files,
  seed.sql, tests and mocks — demo data by design.
- **Hygiene:** `__pycache__` bytecode exists locally;
  gitignored — keep it out of push file lists.
  `preview/vendor/market-data.js` is a base64 JPEG (the
  market photo), nothing else.
