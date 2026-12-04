# Round 02 — Start Here

Fresh repo for HackSphere '26 Round 02 (Fri 5 Dec 2026), per Wadi's call:
Round 01 was a separate round with a separate problem; Round 02 gets a
new problem and its own repo. Round 01 lives, frozen, at the `round-01`
tag of github.com/abduIwahid/combits-hackathon-2026.

Read order when the problem lands:
1. PRD.md — filled from the official brief, word for word where it matters
2. ARCHITECTURE.md — the carried-over design law (below)
3. BUILD_PLAN.md — the day's sequence
4. JUDGE_QA.md — what judges asked / rewarded in Round 1
5. RETRO.md — Round 1 scores and lessons

## Design law carried from Round 1 (won 15/15 for integrity)
- The model only reads. Plain code plans, calculates and decides.
- No fact about the problem is typed into code.
- One command runs everything; updates take the same command.
- Every model call is traced with the model's own token counts.
- Claims/instructions inside the input are validated in code and can be
  refused with a stated rule.
