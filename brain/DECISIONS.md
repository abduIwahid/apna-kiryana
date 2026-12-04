# Decisions

## ADR-R2-001 — Fresh repo for Round 02 (Wadi, 4 Dec 2026)
Round 01 and Round 02 are separate rounds with separate problems, so
Round 02 gets its own repo from a clean start. Round 01 stays frozen
at its `round-01` tag; nothing is copied over except the design law
and lessons recorded in this brain.

## ADR-R2-002 — Brain before code
The brain scaffold is committed before the problem arrives. No
solution code is written until PRD.md is filled from the official
brief.

## ADR-R2-003 — Repo name: hacksphere-r2 (Wadi, 4 Dec 2026)
Renamed from combits-hackathon-2026-round-2. Everything for Round 2 —
repo, brain, submission, and the Vercel project when created — runs
under this name. The Round 1 repo keeps its own name as its record.

## Carried Round 1 decisions (context, from the Round 1 brain)
- ADR-004: claims validated generally (transport load, fund transfer,
  work hours, vehicle route), each rejection naming the rule, source
  and numbers; partial restatements merge field by field; a field
  breaking a stated hard limit is refused with a reason.
- ADR-005: an 8-point self-check prints after every solve; facts the
  solver cannot apply are listed as "extracted but not applied".
- ADR-006: exactly one repair call for a failed or empty extraction,
  with the failure named; both calls appear in the trace.
- ADR-007: token-reduction experiments tested and rejected (small
  7B model used more tokens and garbled shapes; a terser prompt once
  missed a road closure). Correctness outranks token rank.
- Stack (Round 1 site): Next.js 16 + React 19 + Tailwind v4 on
  Vercel. First design was Aurora (Wadi's standing reference); the
  final Round 1 theme was Harry Potter (Gryffindor) on Wadi's order.
