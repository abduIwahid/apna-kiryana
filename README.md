# HackSphere 2026 — Round 02

**Team AXIONS** — Abdul Wahid (team lead) and Abdul Moiz
GDG On Campus · COMSATS University Islamabad, Attock Campus

## The problem

**Multi-Input Conversational Ordering, Live Stock & Owner Control.**
An agentic order-taking and shop operations system for a kiryana and
wholesale store. Customers order over WhatsApp in whatever form is
easiest — a text message, a voice note in Urdu, English or Roman
Urdu, or a photo of a handwritten list. The system understands the
order, remembers the customer, checks live stock and credit, catches
risky messages, and gives the shop owner one-tap control over every
decision that involves money.

## What it does

- **Multi-input extraction** — voice notes are transcribed, list
  photos are read, and every message becomes structured JSON: item,
  quantity, unit, brand, confidence. Local units are normalized
  (dedh = 1.5, paao = 250 g, darjan = 12).
- **Customer memory** — past orders, usual brands and credit balance
  per customer. "Same as last time" resolves from history and is
  confirmed before it is ordered.
- **Smart matching** — fuzzy and semantic item matching ("chawal"
  finds the rices), ranked by the customer's own history; a question
  is asked only when the choice changes the price.
- **Live stock and pricing** — stock is checked before confirmation;
  an out-of-stock item gets a substitute offer with the exact price
  difference. Bulk discounts, daily prices and credit limits are
  applied in code.
- **Post-confirmation edits** — affected lines only, stock adjusted
  by the delta, and a highlighted v2 invoice. Once an order is
  packed, edits stop and the owner is alerted instead.
- **Risk guardrails** — quantity sanity (a household ordering 500 kg
  of sugar is asked "did you mean 5 kg?"), unit conflicts, duplicate
  orders within 2 minutes, large credit requests from new numbers,
  and complaints routed to the owner. One clear question at a time;
  never a guess on a money-affecting detail.
- **Owner dashboard and outputs** — live orders board (new, needs
  clarification, packed, delivered), low-stock alerts, daily sales
  summary, a one-tap decision queue, and exports: PDF invoice
  (English / Urdu), WhatsApp confirmation, updated stock sheet, and
  the daily sales and credit ledger.

## The design law

Models do language; code does math. LLMs transcribe, read and
extract — deterministic code matches items, checks stock, prices,
enforces credit limits and runs every risk check. The catalog,
customer records and messages are data files, never code, so the
judging pack (new prices, new stock, new messages) runs through the
same system unchanged. Every pipeline step, extraction, risk flag
and model token count is logged in an inspectable trace.

Models (via Groq, swappable by env): openai/gpt-oss-20b for
extraction, whisper-large-v3 for speech-to-text, llama-4-scout for
reading list photos.

## Running the engine

The engine is a Python CLI (standard library only). It reads the
catalog and customer files, processes a message file, and writes the
reply, order state and trace.

```bash
# seed / judging data lives in data files, not in code
#   data/catalog.json    SKUs, prices, bulk rules, stock
#   data/customers.json  customer records, history, credit

python run.py data/messages.txt
```

State persists between runs in a state file next to the data, so
follow-up messages (edits, duplicates, confirmations) are handled
against the same live shop. The web dashboard holds the same store
and calls the same engine.

## Repo map

- `brain/` — the team's working brain: start at
  `brain/00-START-HERE.md`. PRD, event facts, architecture, scoring
  map, demo data with hand-computed expectations, judge Q&A,
  decisions, submission discipline.
- `engine/` — the engine package (extraction, matching, stock,
  pricing, credit, risk, edits, exports); `run.py` at the root is
  its CLI, and `tests/` holds the deterministic test suite.
- `data/` — seed catalog, customer records and rules (the brief's
  sample data; swapped for the judging pack on the day).
- The web frontend (customer chat + owner dashboard) is added after
  the engine, on the approved theme preview.

## The event

HackSphere '26 Round 02, Friday 5 Dec 2026, COMSATS Attock: build
until early afternoon, submission by 2:15 PM, judges at the table
1:40–3:00 PM, results 3:10 PM. Scored out of 100 across extraction,
memory and matching, stock and edits, risk guardrails, dashboard and
outputs, and presentation.

Round 01 (4 Dec 2026): AXIONS placed 7th of 20+ teams with 88.5/100
and full marks for efficiency and integrity — code and release at
the `round-01` tag in
[combits-hackathon-2026](https://github.com/abduIwahid/combits-hackathon-2026).
