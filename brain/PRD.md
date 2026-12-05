# PRD — Round 02 (filled from the official brief, 5 Dec 2026)

Source: HackShpere Student Brief, Round 2 (Student Brief Edition
2026), GDG On Campus, COMSATS University Islamabad, Attock Campus.
Title: **Multi-Input Conversational Ordering, Live Stock & Owner
Control.**

## Task (one paragraph, the brief's own terms)
Build an agentic order-taking and shop operations system for a
kiryana and wholesale store. Process messy WhatsApp orders (text,
voice notes, and handwritten list photos), manage live stock and
customer credit, and give the owner one-tap control over risky
decisions.

## The seven functional areas

### 1. Multi-input understanding
- Inputs: text messages, voice notes (Urdu, English, Roman Urdu
  mixed), and photos of handwritten shopping lists.
- Pipeline: speech-to-text / OCR, then language detection, then
  structured JSON per item: item, quantity, unit, brand, confidence.
- Normalize local units: dedh = 1.5, paao = 250 g, darjan = 12.

### 2. Customer memory
- Store past orders, usual brands, and credit balance per customer.
- Resolve "same as last time" / "the usual" from history and confirm
  before applying: "Last time: 2 kg Super Kernel rice, 1 Olper's
  milk. Same?"

### 3. Smart item matching
- Fuzzy + semantic matching (e.g. "chawal" matches Basmati, Sella,
  Broken rice).
- Rank candidates by the customer's purchase history; ask a question
  only when the choice changes the price.

### 4. Live stock & price engine
- Check live stock before confirming any order.
- Offer substitutes with the exact price difference: "Olper's out of
  stock. Tarang is Rs 20 cheaper. OK?"
- Handle bulk discounts, daily prices, and credit limits (all in
  code, never in the model).

### 5. Post-confirmation edits
- Handle "Remove the eggs", "make the rice 5 kg", "deliver tomorrow
  instead."
- Update only the affected lines, recalculate the invoice, adjust
  stock, and send a highlighted v2 invoice.
- If the order is already packed: warn the owner instead of editing
  silently.

### 6. Catching wrong or risky messages
- Quantity sanity: "500 kg sugar" from a household customer prompts
  "That is 500 kg, did you mean 5 kg?"
- Unit conflicts: "2 anday" vs "2 dozen anday" are different orders;
  ambiguity is clarified, never guessed.
- Duplicate orders: the same order sent twice within 2 minutes is
  flagged.
- Price disputes & fraud: a large credit order from a new number
  goes to owner approval, not to confirmation.
- Out-of-scope: complaints and general questions are routed to the
  owner.
- Core rule (the brief's words): ask one clear question at a time
  and never guess on money-affecting details.
- The bot learns from owner corrections (corrections persist into
  future matching).

### 7. Owner dashboard
- Live orders board with statuses: new, needs clarification, packed,
  delivered.
- Low-stock alerts, daily sales summary, and a "needs your decision"
  queue.
- One-tap approve / correct on queued decisions.

## Outputs
- Downloadable PDF invoice (English / Urdu).
- WhatsApp confirmation message.
- Live stock update (updated stock sheet).
- Daily sales & credit ledger export.

## Engineering rules (from the brief, verbatim in substance)
- No hardcoded test answers: read catalog, stock, customer records,
  and messages from input files / streams.
- Bring your own model access: cloud APIs or local models; keep
  response latency fast for live judging.
- Code for math, models for language: LLMs do transcription,
  extraction and phrasing; deterministic code does stock, discounts,
  and billing.
- Traceability: log pipeline steps, extracted JSON, risk flags, and
  token counts in an inspectable trace view.

## Disqualifiers
- Hardcoding test messages or invoices in source code.
- Modifying code after the freeze (the brief's DQ line says the
  1:25 PM freeze; the day table closes submission at 1:15 PM — see
  EVENT.md; the team treats 1:00 PM as the last safe push).
- Fabricating extraction / token logs.

## Scoring table (mark by mark, from the brief)
| # | Criterion | Marks |
|---|-----------|-------|
| 1 | Multi-Input & Structured Extraction | 20 |
| 2 | Customer Memory & Smart Matching | 15 |
| 3 | Live Stock, Pricing & Order Edits | 20 |
| 4 | Risk & Anomaly Guardrails | 20 |
| 5 | Owner Dashboard & Outputs | 15 |
| 6 | Presentation & Understanding | 10 |
|   | **Total** | **100** |

Tie-breaks, in order: Risk & Anomaly Guardrails, Live Stock & Order
Edits, Multi-Input Extraction. Detail in SCORING.md.

## Day schedule (from the brief)
- 10:00 AM to 1:00 PM: complete implementation (repo setup, catalog
  seed, model keys, build). The brief prints "10:00 PM" — a typo for
  AM, read against the rest of the table.
- 1:00 PM to 1:15 PM: final submission. Push final code, submit repo
  link + commit hash. No changes after this.
- 1:40 PM to 3:00 PM: judges visit the table (live demos, dashboard
  walkthroughs, individual Q&A).
- 3:10 PM: final result display. 3:30 PM: prize distribution.
