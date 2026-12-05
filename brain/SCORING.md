# Scoring — Round 2 marks map, where the design earns each line

Total 100. Tie-breaks, in order: Risk & Anomaly Guardrails, Live
Stock & Order Edits, Multi-Input Extraction. Guardrails are the
first tie-break, so no guardrail is ever traded for polish.

## 1. Multi-Input & Structured Extraction — 20
- Transcribes mixed Urdu / English / Roman Urdu voice notes (6).
- Reads handwritten list photos (6).
- Outputs clean structured JSON: item, quantity, unit, brand,
  confidence (4).
- Normalizes local units (dedh, paao, darjan) accurately (4).

Where we earn it: dedicated model calls per input type (Whisper for
audio, a vision model for photos, an extraction model for text),
each producing the same JSON shape. Unit normalization happens in
code against a unit table, not in the model's head, so dedh is
always 1.5 and paao is always 250 g. Gap risk: handwriting quality
and code-mixed speech are the two least predictable inputs; the
trace shows the raw transcript next to the JSON so a judge can see
exactly what the model heard.

## 2. Customer Memory & Smart Matching — 15
- Resolves "same as last time" / "the usual" from history and asks
  for confirmation (6).
- Ranks ambiguous items (e.g. "chawal") by purchase history and asks
  only when the price differs (6).
- Persists owner corrections into future matching (3).

Where we earn it: customers are data files (history, usual brands,
credit), so resolution is a lookup, not a guess. Matching ranks by
the customer's own history first, then catalog popularity; a
clarifying question is asked only when the top candidates differ in
price. Owner corrections are written back to the customer record and
the alias table, so the same correction never has to be made twice.
Gap risk: asking too often (breaks the "ask only when price differs"
rule) or too rarely (a wrong silent pick on a money detail).

## 3. Live Stock, Pricing & Order Edits — 20
- Checks stock and calculates exact substitute price differences (6).
- Applies bulk discounts, daily prices, and credit limits in code (6).
- Updates only affected lines on post-confirmation edits, with
  highlighted invoice diffs (5).
- Blocks silent edits on packed orders and alerts the owner (3).

Where we earn it: the pricing engine is deterministic code over the
catalog file — unit price, bulk rule, and stock are read per line,
so a substitute quote is an exact subtraction, never a model's
estimate. Edits re-run pricing on the touched lines only and diff
old vs new for the v2 invoice. The packed state is a hard gate in
code: once packed, an edit request becomes an owner alert, full
stop. Gap risk: an edit that touches stock twice (reserve then
re-reserve) — the engine adjusts by delta, and DEMO_DATA.md carries
the worked numbers to test against.

## 4. Risk & Anomaly Guardrails — 20 (first tie-break)
Five checks, 4 marks each:
- Quantity sanity errors (e.g. 500 kg of sugar for a household).
- Unit conflicts (e.g. "2 anday" vs "2 dozen anday").
- Duplicate orders within 2 minutes.
- High-value credit requests from new numbers.
- Routing complaints / out-of-scope messages to the owner, while
  asking one question at a time.

Where we earn it: every check is a code rule over the extracted JSON
plus the customer record (household vs wholesale profile, order
history, credit limit, account age), evaluated before confirmation.
A flagged message is never silently confirmed and never silently
dropped: it is clarified with the customer (one question) or queued
for the owner, with the reason logged in the trace. Gap risk: a
risky message phrased politely enough to look normal — the defence
is that the checks run on numbers and records, not on tone.

## 5. Owner Dashboard & Outputs — 15
- Clear live board with statuses (new, needs clarification, packed,
  delivered), low-stock alerts, daily summary, and a one-tap decision
  queue (8).
- Generates a valid English/Urdu PDF invoice, WhatsApp confirmation,
  stock update, and sales/credit ledger export (7).

Where we earn it: the dashboard renders the same state file the
engine writes, so what the owner sees is what the engine decided —
no second source of truth. Exports are generated from that state:
invoice PDF, ledger, and the updated stock sheet are downloads, not
screenshots. Gap risk: Urdu rendering in the PDF (right-to-left
shaping) — test the actual PDF before the freeze, not after.

## 6. Presentation & Understanding — 10
- Clear 3-minute live demo without slides (4).
- The randomly drawn team member accurately explains the system
  architecture, edge-case handling, and failure modes to both
  judges (6).

Where we earn it: the demo follows the judging sequence itself
(chat flow, then dashboard, then exports), rehearsed against
JUDGE_QA.md. Every member can explain the design law (models read,
code decides) and each guardrail. This was Round 1's biggest gap
(7.5/10); the Q&A bank and the lot-draw rule make it a team drill,
not a lead-only drill.

## Round 1 context (kept for calibration)
Plan 22/25, AI integration 22/25, wrong-message 14/15, efficiency &
integrity 15/15, UI/UX 8/10, presentation 7.5/10 — 88.5 total, 7th of
20+. The integrity line was full marks and is not traded away: the
trace stays honest, nothing is hardcoded, and no number is typed
into code.
