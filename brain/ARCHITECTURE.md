# Architecture — carried principles, Round 02 shape TBD

Pipeline shape that won Round 1 (adapt the areas, keep the law):
input file → parse into messages → one model call per message
(extraction only, JSON out) → deterministic planner (all arithmetic,
conflict resolution, validation) → plan + full trace → website.

- Extraction prompt: facts / rules / claims, nothing else. Temperature 0,
  JSON mode, small model on the organisers' list if a bonus applies.
- Resolution rules come from the pack itself (stated rule wins; dated
  series supersede; counts by the pack's own rule).
- Validation: every claim kind found in the new problem gets a code
  validator before the demo, not after.
- Self-checks: a printed checklist after every solve (Round 1 ran 8).
- State: updates are 1–3 new messages against the saved store; a fresh
  pack (4+ messages) resets.
- Repair call: exactly one retry-with-repair when a reading call fails.
- Website: same stack (Next.js) and the Harry Potter theme carry over
  if Round 2 keeps a UI score; data files drive every number shown.
