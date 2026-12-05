# A–Z Check — everything except the frontend (Auditor, 5 Dec 2026, ~12:40 PKT)

Method: live runs and file evidence, not build gates. Read-only on
code; this file is the only write.

## 1. ENGINE — PASS
- Full suite: `python3 -m unittest discover -s tests` → **30/30 OK**.
- Fresh practice-sequence run (standalone script, fixture extractor,
  30 s spacing, real `process_message`): **8/8** — step 1
  substitute_offer → step 2 confirmed **Rs 1,450** → step 3
  edit_applied v2 **Rs 1,870** → step 4 clarification → step 5
  confirmed Rs 875 → step 6 duplicate → step 7
  owner_approval_pending (Rs 15,100, credit_approval queued) →
  step 8 routed (complaint queued). Final stocks exactly
  **RICE-01 40 / EGG-01 13 / MILK-02 23 / SUG-01 119**.
- Real CLI, no-key mode (`run.py --reset` + one text order, empty
  GROQ_API_KEY): safe reply ("passed it to the shop owner"),
  kind=extraction_failed, owner queue item Q-001 created,
  exit 0, no crash. State file cleaned up after the run.

## 2. DATA — PASS
- catalog.json, customers.json, rules.json all parse as valid JSON.
- 10 customers; every usual / last_order / history SKU exists in
  the catalog (no dangling refs); every credit_balance ≤ limit.
- Tariq Mahmood matches the brief exactly: +92-300-5550192,
  household, limit 5,000, balance 1,200, last order 2 kg RICE-01 +
  1 pack MILK-01.
- data/practice_messages.txt present (8 lines, the brief's flow).

## 3. REPO HYGIENE — PASS (one minor doc note)
- No key material anywhere in the tree: `gsk_` count 0; no
  GROQ_API_KEY= with a value; no stray service-role strings.
  The local `.env` is a copy of `.env.example` with **all values
  empty**, and `.gitignore` covers `.env`, `*.env`, `state.json`,
  `__pycache__/`.
- Minor: the README repo map does not list `preview/` or
  `.env.example`, both of which exist. Everything it does list
  (brain/, engine/, data/, supabase/, tests/, run.py) is present.

## 4. SUPABASE FILES — FAIL (seed bulk data) / PASS (schema, migrations)
- schema.sql: all six tables (shops, items, customers, orders,
  decisions, corrections) + RLS enabled on all six + demo_open
  policies. PASS.
- migrations/ exists: `20261205120000_init.sql` mirrors schema.sql
  (identical apart from one blank line), schema-only as the GitHub
  integration expects. PASS.
- **seed.sql — FAIL:** all 6 item rows carry
  `bulk_threshold = null, bulk_price = null`. The catalog stores
  bulk as a nested object (`bulk: {min_qty, price}`); the seed was
  generated from flat keys that do not exist, so every bulk rule
  was dropped. Everything else in the seed is in sync (6 items
  incl. Urdu aliases چاول/چینی/انڈے/دودھ, 10 customers, items
  upsert / customers insert-only, prices and stocks correct).
  Impact: the judged CLI path reads catalog.json and is
  unaffected; anything pricing from Supabase (the web app) would
  silently lose bulk discounts (e.g. 10 kg rice @ Rs 300). The
  seed file must be regenerated before any re-run is worthwhile.
- **whatsapp_events table — MISSING:** no such table in schema,
  seed, migrations, or code. The WhatsApp plan (website shows
  Accepted / Rejected per message) has no storage table yet; the
  friend's integration will need one added.

## 5. DOCS TRUTH — FAIL (one live overclaim, one open promise)
- (a) Low confidence → clarifying question: **now TRUE.**
  JUDGE_QA's claim matches engine reality
  (CONFIDENCE_THRESHOLD = 0.6 in engine.py, regression-tested).
- (b) Model failure → message held for owner: **now TRUE.**
  _extraction_failed queues an owner item + safe reply; verified
  live through the real CLI in section 1.
- (c) "Same as last time" — **STILL FALSE.** JUDGE_QA says the
  system "confirms with him ('Last time: … Same?') before anything
  is ordered. It never silently re-orders." DEMO_DATA repeats the
  claim. Verified by live probe: Tariq asking for his last-time
  rice (in stock) gets **"From your last order: 2 kg Super Kernel
  Basmati Rice. Order ORD-0001 confirmed… Total Rs 640"** — the
  engine informs and confirms immediately; it asks only when a
  substitute or ambiguity intervenes. A judge testing "wohi
  chawal" live would see the drilled answer contradicted.
- JUDGE_QA demo close (2:15–3:00) promises "exports — PDF invoice,
  ledger, updated stock sheet." **No PDF/CSV generator exists**
  anywhere in the engine (text invoices only). Still open from
  the chat audit (item #1); depends on the frontend round adding
  them, or the script must be trimmed.
- Minor doc errors: JUDGE_QA heading "'Chawal' matches three
  rices" — the catalog has **two** rices. JUDGE_QA/DEMO_DATA frame
  the new-number credit case as "Rs 18,000" (the brief's wording)
  while our practice pack's message totals **Rs 15,100** — if the
  presenter says 18,000 while the screen shows 15,100, it jars.
  `.env.example` comment still says "(llama-4-scout vision)";
  the vision model is qwen/qwen3.8-27b (README and extract.py
  are correct).
- PASS parts: DEMO_DATA hand-computed totals (1,450 / 1,870 /
  substitute Rs 20 diff / credit 2,650 ≤ 5,000) all match the
  fresh run; README's "30 tests" and model names match reality.

## 6. SUBMISSION READINESS — PASS on paper, items open
- Deadline consistent everywhere: **2:15 PM** in SUBMISSION.md,
  EVENT.md and README. Hash discipline (HEAD == laptop git log -1,
  clean status, hash to Wadi alone) documented in SUBMISSION.md.
- Demo assets present: JUDGE_QA.md, data/practice_messages.txt,
  CLI commands in README (file run, --reset, --audio, --image).
- Still open (known, in order): frontend build (held by Wadi —
  member designs + preview final pending); friend's WhatsApp
  integration (his side; storage table missing, section 4);
  Supabase seed re-run **UNVERIFIED** (and pointless until the
  seed bulk defect is fixed); final commit hash not yet cut
  (lands at submission by design).

## 7. BRAIN COMPLETENESS — PASS
- CHAT_AUDIT.md and QA_CHAT_CHECK.md present.
- DECISIONS.md includes ADR-R2-012 (Supabase), ADR-R2-013 (Qwen
  vision, verified live), ADR-R2-014 (Urdu script).
- TEAM.md and TEAM_ROSTER.md present.
