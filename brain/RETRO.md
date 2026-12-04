# Retro — Round 01 (4 Dec 2026)

Result: 7th of 20+ teams, 88.5/100, qualified for Round 02 (Top 12).

## Worked
- Model-reads-only architecture: full integrity marks (15/15) and an
  honest trace the judges could audit line by line.
- Adversarial testing before the event (wrong fund / hours / road
  claims) — the wrong-message criterion scored 14/15.
- One command, no flags: the supervised test run was calm.
- Hand-computed expectations before runs (DEMO_DATA method).

## Cost marks — and the Round 2 fix for each
- Presentation 7.5/10: no rehearsed script on the day.
  Fix: the structure in JUDGE_QA.md, rehearsed with real numbers.
- Plan / AI 22/25 each: extraction edge cases.
  Fix: keep the repair call; add validators for new claim kinds the
  same hour they appear.
- Hash churn: post-freeze theme work changed the submission hash
  five times in one afternoon.
  Fix: frontend finished BEFORE the freeze; after the freeze, no
  pushes, whatever the temptation.
- Website live run waited on a hand-set Vercel key.
  Fix: GROQ_API_KEY goes into the hacksphere-r2 Vercel project at
  creation time (DEPLOYMENT.md).
- A teammate's frontend folder (105 MB) never arrived — attachment
  limits. Fix: share via Drive or a repo from the start.
