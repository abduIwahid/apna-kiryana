# Judge Q&A — Round 1 evidence, Round 2 prep

Round 1 scoring (88.5/100): plan 22/25, AI integration 22/25,
wrong-message 14/15, efficiency/integrity 15/15, UI/UX 8/10,
presentation 7.5/10.

What the design earned: the integrity line — "the model only reads;
every number can be traced to its source message" — took full marks.
Lead with it again.

3-minute demo structure (presentation was the biggest gap, 7.5/10):
problem 30s → design rule 30s → live run 60s → wrong message refused
30s → numbers 30s. Every member must be able to explain: why the model
never calculates, how conflicts resolve, how a wrong message is caught,
what the token total is and why.

Likely Round 2 questions to prepare once the problem lands:
- What happens when two inputs disagree? (the pack's own rule decides)
- What if the model misreads? (repair call; validation; self-checks)
- Why not let the model plan directly? (auditability; integrity marks)
