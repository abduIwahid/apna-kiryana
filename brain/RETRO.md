# Retro — Round 01 (4 Dec 2026)

Result: 7th of 20+ teams, 88.5/100, qualified for Round 02 (Top 12).

Worked:
- Model-reads-only architecture: full integrity marks, honest trace.
- Adversarial testing before the event (wrong fund/hours/road claims).
- One command, no flags — the test run was calm.

Cost marks:
- Presentation 7.5/10: no rehearsed script. Fixed in JUDGE_QA.md.
- Plan/AI 22/25 each: extraction edge cases; keep the repair call.
- Post-freeze theme work changed the submission hash repeatedly —
  in Round 2, finish the frontend BEFORE the freeze, not after.
- The website live run waited on a Vercel env key set by hand; for
  Round 2, set GROQ_API_KEY on the new project at scaffold time.
