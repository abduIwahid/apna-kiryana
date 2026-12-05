# Innovation — features beyond the brief (Innovator, 5 Dec 2026)

Suggestions only. Nothing here is built; each item waits for Wadi's
pick. Checked against engine/ENGINE.md contracts and today's clock
(judges at the table 1:40 PM, submission 2:15 PM, frontend still to
land — so "demo-today" means a small engine-side change only, no new
screens beyond what the dashboard already shows).

Note: brain/FEATURES.md does not exist; the brief's feature list was
taken from PRD.md, so every item below is beyond those seven areas.

## 1. The shop learns your substitute — demo-today
When a customer accepts a substitute (Olper's out, Tarang accepted),
the engine already parks and resumes that order. Small change: on
acceptance, write the accepted SKU into that customer's `usual` for
the category, the same way `apply_correction` already persists
owner corrections into future matching.
- Why: turns a one-time fix into memory. Next time Tariq orders
  "doodh", Tarang ranks first for him — the Memory & Matching
  criterion (15 marks) gets a live, visible learning moment in the
  demo, not just static history.
- Cost: one write in the substitute-resume path plus a test. No new
  model call, no new data shape (store already carries `usual`).
- Risk: low. Guard it so only an explicit customer "yes" teaches,
  never a silent swap.

## 2. "Three days left" stock forecast — demo-today
The owner queue already has a `low_stock` type, and the store
already holds stock plus the full orders list. Small change: compute
a simple burn rate per SKU from confirmed orders (units sold over
the run) and raise the alert as "MILK-02: about 3 days of stock
left" instead of a bare threshold flag.
- Why: moves the dashboard from reporting to predicting — the kind
  of line a judge remembers under Dashboard & Outputs (15 marks).
- Cost: pure arithmetic over data the store already has; no model,
  no new store field beyond the alert detail text.
- Risk: low on demo data (short history makes the estimate rough —
  label it "at today's pace" so the claim stays honest).

## 3. Confidence shown per line, teachable in one tap — demo-today
Extraction already returns a per-item `confidence`, and the trace
already logs steps and flags — but the number is invisible in the
demo. Surface it: each invoice/trace line carries its confidence,
and a low-confidence line offers the owner a one-tap correction,
which feeds the existing `apply_correction` so the term is learned.
- Why: Extraction is 20 marks and the brief rewards traceability.
  Judges feed messy handwriting and speech; showing "anday — 0.62"
  and fixing it live proves the system knows when it is unsure
  instead of guessing on a money detail.
- Cost: display-only on data already produced, plus wiring the
  existing correction call. No engine behaviour change.
- Risk: low. Keep the badge quiet above 0.85 so the invoice stays
  clean.

## 4. Owner updates prices from a mandi photo — post-event
The vision pipeline (`process_image`) reads a handwritten list
today. Point it the other way: the owner photographs the morning
wholesale rate list, the system proposes catalog price changes as a
decision-queue item, and nothing changes until the owner taps
approve.
- Why: daily prices are in the brief, but updating them is manual.
  This closes the loop and reuses the exact pipeline judges already
  saw, in the owner's direction.
- Cost: a new owner-mode flow (photo → proposed diffs → approval →
  catalog write). Real work — a day, not an hour; the approval gate
  and price-diff display do not exist yet.
- Verdict: strong post-event feature; building it today would eat
  the frontend window.

## 5. Voice-note replies to the customer — drop
Send the WhatsApp confirmation back as a spoken voice note (Urdu)
for customers who do not read — warm idea, wrong day.
- Why drop: there is no TTS in the stack. Groq covers extraction,
  Whisper and vision only; adding a TTS provider means a new key, a
  new failure mode and media upload through the WhatsApp API, all
  untested, for zero scoring lines (confirmations are already
  produced as text).
- Revisit only post-event, and only if a real shopkeeper asks for
  it.

## Ranking for Wadi
1 and 3 first — both are small, both make existing marks visible
(memory that learns, extraction that shows its working). 2 is a
cheap third if the dashboard pass has room. 4 is the post-event
roadmap item. 5 is dropped.
