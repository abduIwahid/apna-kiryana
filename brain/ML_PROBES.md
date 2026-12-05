# ML Probes — Live Extraction Quality (gpt-oss-20b)

Date: 5 Dec 2026 · ML/Data Engineer · HackSphere Round 2
Method: the engine's own `EXTRACTION_SYSTEM` prompt (engine/extract.py)
was sent with each test message to `openai/gpt-oss-20b` via the Groq
connector helper (max-tokens 1500 — smaller budgets return empty on
this reasoning model; calls spaced 5s). Probe note: the helper sends a
single user message, so the system prompt was prepended to the probe
prompt; the production engine uses a proper system role + JSON mode,
which can only be stricter. Each result below is the model's raw JSON,
then a check of what the deterministic layer (units / catalog / risk /
engine dispatch) would do with it.

## Probe 1 — Urdu script order
Message: مجھے دو کلو چاول اور آدھا درجن انڈے چاہییں
("I want 2 kg rice and half a dozen eggs")

Returned JSON (decoded):
- intent: "order", language: "ur"
- item 1: raw "دو کلو چاول", quantity 2, unit "کلو", confidence 1.0
- item 2: raw "آدھا درجن انڈے", quantity 0.5, unit "dozen", confidence 1.0

Check: quantities and units are exactly right — آدھا became 0.5 and
درجن was normalised to unit "dozen" per the system rule; the rice
unit stayed in Urdu script ("کلو"). No items invented, ref_last false.
Deterministic layer: units.py UNIT_MAP includes کلو (kg) and درجن
(dozen) since the Urdu-script round, quantities arrive numeric, and
the catalog carries Urdu aliases (چاول, انڈے), so matching resolves.
A full Urdu-script order was already verified end to end in tests.
VERDICT: PASS — JSON correct, deterministic layer handles it.

## Probe 2 — Unit conflict
Message: "2 anday bhej do" (send 2 eggs — pieces or dozen?)

Returned JSON:
- intent: "order", language: "roman_ur"
- item: raw "anday", quantity 2, unit null, confidence 1.0,
  ref_last null

Check: this is the brief's designed ambiguity ("2 anday" vs
"2 dozen anday"). The model did the right thing: it did NOT guess a
unit — quantity 2 with unit null preserves the ambiguity instead of
inventing a money-affecting detail. Minor schema nit: ref_last came
back null instead of false (falsy, harmless in the engine).
Deterministic layer: eggs are priced per dozen, so
units.normalize_quantity flags "unit_conflict" and engine.py asks
ONE clarifying question (pieces or dozen?) before any pricing.
VERDICT: PASS — ambiguity preserved by the model, conflict caught
and clarified by code, exactly as the brief requires.

## Probe 3 — Complaint with refund demand
Message: "kal wale anday kharab niklay thay, paisay wapas karo"
(yesterday's eggs were spoiled, refund my money)

Returned JSON:
- intent: "complaint", language: "ur", items: [], edits: []

Check: exactly per the system rule — a complaint about a past order
is intent "complaint" with no items. The refund demand was NOT
turned into an order, a payment action, or an invented item.
Language is mislabelled "ur" (the message is Roman Urdu); cosmetic
only, nothing routes on that field. Deterministic layer: engine.py
routes complaint intent to the owner queue (risk.looks_like_complaint
keyword check is a second backstop) and replies that the owner will
contact the customer. No stock, credit or money moves.
VERDICT: PASS — routed to the owner, nothing ordered, no money moved.

## Probe 4 — Mixed-language edit (DEFECT FOUND)
Message: "rice 5 kilo kar do aur anday hata do"
(make the rice 5 kg and remove the eggs)

Returned JSON:
- intent: "order"  ← WRONG, should be "edit"
- items: [{raw "rice", quantity 5, unit "kilo", confidence 0.99}]
- edits: [{action "remove", raw "anday"}]

Check: the content is half right — the removal was captured
correctly as a remove edit, but the quantity change was placed in
`items` as if it were a new order line, and the intent was labelled
"order" instead of "edit". The English version of this scenario
("Make the rice 5 kg and remove the eggs") extracts correctly and
the practice sequence passes 8/8; the Roman-Urdu "kar do" phrasing
is what tripped the intent label.
Deterministic layer: does NOT save this today. engine.py dispatches
to _handle_edit only when intent == "edit" (engine.py:459), and
_handle_edit consumes only the `edits` array. On the "order" path
this extraction would create a NEW 5 kg rice order and silently
drop the egg removal.
VERDICT: FAIL on intent (content partial). Recommended fixes,
either is sufficient, both together are safest:
1. Code guard: if the extraction's `edits` array is non-empty and
   the customer has an open order, route to the edit handler
   regardless of the intent label, folding any `items` entries
   into set_qty edits.
2. Prompt: add to EXTRACTION_SYSTEM — "a message that changes an
   existing order is intent edit; quantity changes go in edits as
   set_qty, never in items."

## Summary
| # | Case | Model JSON | Deterministic layer | Verdict |
|---|------|-----------|--------------------|---------|
| 1 | Urdu script order | Correct (2 kg چاول, 0.5 dozen انڈے) | Urdu units + aliases in place | PASS |
| 2 | "2 anday" unit conflict | Correct (unit left null) | unit_conflict flag → one question | PASS |
| 3 | Complaint + refund demand | Correct (complaint, no items) | Owner queue, no money moves | PASS |
| 4 | Mixed-language edit | Intent wrong ("order"), set_qty misplaced in items | Edit path never reached; removal would be dropped | FAIL — guard + prompt fix recommended |

Extraction quality is strong on language, units and risk cases.
The one live defect is intent labelling on Roman-Urdu edit phrasing,
and it is fixable in code without depending on the model behaving.
