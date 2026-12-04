# Architecture — the law, and the contracts that implement it

## Pipeline (Round 1 shape; adapt areas to the new problem)
input file → parse into messages → ONE model call per message
(extraction only) → deterministic planner → plan + trace → outputs
(plan file, trace file, website data).

## Extraction contract
- Model: a small model on the organisers' list when a bonus applies
  (Round 1: Groq openai/gpt-oss-20b, temperature 0, JSON mode,
  reasoning effort low; swappable via env, design does not depend on it).
- Output JSON per message: category (fact-bearing / rule / claim /
  irrelevant), facts[], rules[], claims[].
- Fact kinds are generic (population, capacity, fund, ration, price,
  unit cost, vehicle, operation, staff, availability, other) — the
  schema describes shapes, never the pack's values.
- Exactly one repair call if a call errors or returns nothing for a
  substantive message; both calls appear in the trace.

## Planning contract (all deterministic code)
- Resolution order: (1) a rule stated in the input wins; (2) dated
  series supersede older values; (3) counts resolve by the input's
  own rule, else the latest; (4) partial restatements merge field by
  field; (5) a restated field breaking a stated hard limit is refused
  with a printed reason, workable value kept.
- Every figure cites the message it came from.
- Money: separate pools by allowed area; a cost charges only a pool
  that allows its area; shortfalls reported with the stated priority
  order, never silently covered from another pool.
- Validation: every claim kind gets a code validator BEFORE the demo.
  A rejection states the rule, its source message, and the numbers.
- Self-checks run after every solve and print PASS/FAIL in the plan,
  the saved files and the UI. Unapplied facts are listed, not dropped.

## Updates
- Same command. 1–3 new messages against the saved store = update;
  4+ messages = fresh run (auto-reset).
- One reading call per new message; only the areas its facts touch
  are re-planned; totals reported separately per update in the trace.
- Round 1 actuals: 1 call and a few seconds per update, far inside
  the 5-call / 1-minute limit.

## Trace contract
Every model call numbered, with model name, one area tag, input,
output, and the model's own reported token counts; run total at the
end; per-update totals separate. Statuses per message: used / stale /
rejected (with rule) / irrelevant / error. The trace is the integrity
evidence — it is never edited, rounded or summarised.

## State
A single store file (facts, rules, claims, message records, history)
persists between the first run and its updates. The website keeps the
same store client-side and calls a stateless endpoint per message,
then a solve call — identical semantics to the CLI.

## Website (if Round 2 scores UI)
Next.js + React + Tailwind, deployed on Vercel, project named
hacksphere-r2. Every number rendered comes from the engine's plan
output — the site never computes. Set GROQ_API_KEY in the Vercel
project at scaffold time (Round 1 lesson: do not leave it to the day).
