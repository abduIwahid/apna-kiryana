# Build Plan — Round 02 day (Fri 5 Dec 2026)

## Sequence
1. Fill PRD.md from the brief the moment it lands. Read the scoring
   table twice; note the freeze time, the test-run procedure and
   every disqualifier.
2. Scaffold the engine in the ARCHITECTURE.md shape; adapt areas and
   validators to the new problem only.
3. First end-to-end run on the brief's sample data (if any) before
   any polish. Hand-compute the expected output first (DEMO_DATA.md).
4. Adversarial pass: craft wrong / stale / irrelevant inputs of every
   kind the brief hints at; each must be caught with a reason in the
   trace. New claim kind = new validator, same hour.
5. Website on the verified plan data; finish the frontend BEFORE the
   freeze, not after (Round 1 lesson).
6. Presentation: rehearse the JUDGE_QA.md structure with real
   numbers; every member answers every core question once aloud.
7. Freeze: last push before the freeze time; the submitted hash must
   equal the laptop's `git log -1`; `git status` clean at the test
   run; output files located and ready to upload.

## Morning checklist (before leaving / at the venue)
- Laptop: `git pull` in the hacksphere-r2 clone; `git log -1` noted.
- relief key in place: .env on the laptop holds the Groq key
  (never in chat, never committed).
- Vercel: project hacksphere-r2 created and GROQ_API_KEY set
  (Production) if the site runs the engine.
- One practice run on sample data; expected tokens/time known.
- Slip answer ready (Round 1: "reading" — confirm against the new
  brief's area list).
- Water, charger, and the brief PDF offline on the laptop.
