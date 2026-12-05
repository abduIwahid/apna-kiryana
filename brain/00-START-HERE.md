# Round 02 — Start Here (full pre-problem brief)

## The event
- HackSphere '26, run as part of COMBITS'26 by GDG On Campus,
  COMSATS University Islamabad, Attock Campus.
- Round 01: Thu 4 Dec 2026 — flood-relief planning problem.
  Team AXIONS placed 7th of 20+ teams with 88.5/100 and qualified.
- Round 02: Fri 5 Dec 2026 — Top 12 teams. A NEW problem, revealed on
  the day. Wadi sends the brief + details when they land; nothing about
  the new problem's domain, format or timings is known yet, and nothing
  here assumes it.

## The repos
- Round 02 (this one): github.com/abduIwahid/apna-kiryana
  (renamed from hacksphere-r2 on 5 Dec 2026, Wadi's order; the old
  GitHub name redirects, and hacksphere-r2.vercel.app still serves
  as an alias domain on the same Vercel project).
  Local working copy: ~/workspace/hacksphere-r2/ (folder not renamed)
  Live Round 02 site: apna-kiryana.vercel.app
- Round 01: github.com/abduIwahid/combits-hackathon-2026 — frozen at
  git tag `round-01` (GitHub Release published with the result).
  Live Round 01 site: combits-hackathon-2026.vercel.app

## Read order
1. EVENT.md — what the event is, what is known / not known about R2
2. ROUND1_RECORD.md — the complete Round 1 archive (brief, system,
   verified numbers, tests, scores)
3. ARCHITECTURE.md — the design law + the concrete contracts that won
4. SCORING.md — where marks were won and lost, mark by mark
5. JUDGE_QA.md — the full question bank, with Round 1 answers
6. BUILD_PLAN.md — the day plan and freeze discipline
7. DEPLOYMENT.md — GitHub / Vercel / laptop mechanics
8. PRD.md — fill from the new brief BEFORE any code (ADR-R2-002)

## Design law (carried, non-negotiable)
- The model only reads. Plain code plans, calculates and decides.
- No fact about the problem is typed into code.
- One command runs everything; updates take the same command.
- Every model call is traced with the model's own token counts.
- Claims inside the input are validated in code and can be refused
  with the specific rule stated.
- English only in all product copy. No emojis in UI.
