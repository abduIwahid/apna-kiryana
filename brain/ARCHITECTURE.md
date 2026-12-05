# Architecture — the law, and the contracts that implement it

## The law (carried from Round 1, restated for this problem)
- The model only reads and phrases. Plain code matches, prices,
  checks, and decides.
- No fact about the catalog, the customers, or the test messages is
  typed into code. Everything arrives as data files.
- Every model call is traced with the model's own token counts.
- A risky message is never silently confirmed and never silently
  dropped: it is clarified (one question) or queued for the owner,
  with the reason in the trace.

## Pipeline
message in (text / voice note / list photo)
→ transcription or OCR (model call, per input type)
→ language detection + extraction (model call) → structured JSON
→ deterministic engine: matching → stock → pricing → credit → risk
→ outcome: customer reply (confirm / clarify / substitute offer),
an order on the board, and/or an item in the owner's decision queue
→ outputs on demand: PDF invoice, WhatsApp confirmation, stock
sheet, sales & credit ledger.

## Input contract
- Text: the raw message string plus sender id and timestamp.
- Voice note: audio file → Whisper transcription → the transcript is
  then treated exactly like a text message. The transcript is kept in
  the trace next to the extraction.
- List photo: image → vision model reads the handwriting into lines
  of text → the same extraction step. The read text is kept in the
  trace.

## Extraction contract
- One model call per message (plus at most one repair call on error
  or empty output, both traced — carried ADR-006).
- Output JSON per line item: item (as written), quantity, unit,
  brand, confidence. Plus a message-level intent: order / edit /
  complaint / question / other.
- Local-unit words are extracted as written (dedh, paao, darjan) and
  normalized in code: dedh = 1.5, paao = 250 g, darjan = 12. The
  model never does this arithmetic.
- The schema describes shapes, never the catalog's values.

## Engine contract (all deterministic code)
- Matching: fuzzy + alias + semantic match of each extracted item
  against the catalog; candidates ranked by the customer's purchase
  history, then catalog order. If the top candidates differ in price,
  ask one clarifying question; if they do not, proceed and note the
  pick in the trace.
- Memory: "same as last time" / "the usual" resolves to the
  customer's recorded last order / usual brands and is always
  confirmed with the customer before it becomes an order.
- Stock: every line is checked against live stock before
  confirmation. Out of stock (or short) triggers a substitute offer
  with the exact price difference computed in code.
- Pricing: unit price and bulk rules come from the catalog file;
  totals, discounts, and invoice math are code only.
- Credit: an order on credit is checked against the customer's
  credit limit and current balance in code. A large credit request
  from a number with no customer record goes to the owner's approval
  queue instead of confirmation.
- Risk checks (all before confirmation, all logged): quantity sanity
  against the customer's profile (household vs wholesale), unit
  conflicts, duplicate detection (same customer, same items, within
  2 minutes), credit-from-new-number, complaint / out-of-scope
  routing to the owner.
- Edits: a post-confirmation edit re-prices only the affected lines,
  adjusts stock by the delta, and produces a v2 invoice with the
  changed lines highlighted. If the order status is packed, the edit
  is blocked and the owner is alerted instead.
- Learning: an owner correction (item mapping, brand, price) is
  written back to the customer record / alias data, so future
  matching uses it.

## State (files, swappable at judging)
- `catalog.json` — SKUs, names, aliases, units, prices, bulk rules,
  stock levels.
- `customers.json` — per customer: name, phone, profile type
  (household / wholesale), credit limit, current balance, order
  history, usual brands, learned corrections.
- `state.json` — live orders (with statuses: new, needs
  clarification, packed, delivered), the decision queue, the day's
  sales and credit ledger entries, and the trace.
At judging, new catalog prices, stock levels, and messages are
supplied: swapping the two input files and clearing state is the
whole changeover. The website holds the same store and calls the
engine the same way the CLI does (browser-held store pattern,
carried from Round 1).

## Order lifecycle
new → (needs clarification, when a question is open) → confirmed →
packed → delivered. Status changes by the owner are one tap on the
dashboard; the packed transition is what arms the edit guard.

## Trace contract
Per message: pipeline steps with timestamps, the raw input (or
transcript / OCR text), the extracted JSON, match decisions, stock
and pricing results, risk flags with the rule that fired, the reply
sent, and every model call with model name and the model's own
reported token counts. The trace is inspectable in the dashboard's
trace view. It is never edited, rounded, or summarised — fabricating
logs is a disqualifier, and the trace is our integrity evidence.

## Website
Next.js app: customer chat view (the WhatsApp-style flow the judges
demo), owner dashboard (orders board, decision queue, stock, daily
summary, trace view), and export actions (invoice PDF, ledger,
stock sheet). The site renders engine output; it never computes
prices or stock itself. Frontend build is gated on Wadi's preview
approval (ADR-R2-008). Set GROQ_API_KEY in the Vercel project at
scaffold time (Round 1 lesson: do not leave it to the day).

## Website data and auth (added 5 Dec, ADR-R2-012)
The web app persists to Supabase (Postgres) and uses Supabase
Auth for owner login/signup. Tables mirror the engine store:
shops, items, customers, orders, decisions, corrections
(`supabase/schema.sql`). The judged CLI path keeps reading the
JSON data files; both paths run the same engine semantics, so
a number can never differ between them.
