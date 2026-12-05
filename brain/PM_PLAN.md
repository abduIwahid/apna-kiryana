# PM Plan — Critical Path, 12:40 PM to the 2:15 PM Submission

Written 12:40 PM, Fri 5 Dec 2026, by the Project Manager.
Sources: SUBMISSION.md, EVENT.md, live state at 12:40.

## State at 12:40 (verified, not assumed)
- Engine: DONE. 30/30 tests, practice sequence 8/8
  (Rs 1,450 → Rs 1,870), audit fixes pushed.
- Database: Supabase schema + seed ready; GitHub integration
  connected (working directory `/`); migrations folder pushed.
- Vercel: project `hacksphere-r2` created and linked to the repo.
  GROQ_API_KEY set by Wadi on Vercel + laptop.
- Models: gpt-oss-20b (extraction), whisper-large-v3 (STT),
  qwen/qwen3.8-27b (vision) — all verified live on a real key.
- Frontend: NOT built. Two previews delivered (dashboard/auth
  mock, shop-scroll GIF); the 3D shop preview is in production.
  Wadi's final is the gate. His member's designs may still arrive.
- WhatsApp: friend is building the Meta integration (parallel).
- A–Z audit of everything except the frontend: running now.

## The two clocks (both binding)
1. **1:40 PM** — judges reach the table. The laptop clone must
   already sit at the submitted hash, `git status` clean, and be
   left untouched. This is the real code deadline.
2. **2:15 PM** — repo link + commit hash submitted. No changes
   after. Hash goes to Wadi alone in its own message.

## Critical path (95 minutes, 12:40 → 14:15)

| # | Step | Window | Budget | Owner | Gate / output |
|---|------|--------|--------|-------|----------------|
| 1 | Preview final | 12:40–12:50 | 10 min | Wadi | "Final" on the shop concept (GIF or 3D). Nothing builds before this. |
| 2 | Frontend build | 12:50–13:30 | 40 min | Frontend + Coordinator | Next.js app in-repo: landing (shop theme), login/signup (Supabase Auth), customer chat, owner dashboard, trace view; engine wired via the API route. |
| 3 | Freeze + final push | 13:30–13:35 | 5 min | Coordinator | Last commit pushed; file list verified via API. No cosmetic commits after this. |
| 4 | Deploy + live verify | 13:35–13:40 | 5 min | Coordinator | Vercel deployment live; click through chat + dashboard as a user; practice sequence run once against the live site. |
| 5 | Laptop sync | by 13:40 | — | Wadi (prompted) | `git pull` on the laptop; `git log -1` = submitted hash; `git status` clean; hands off afterwards. |
| 6 | Judging window | 13:40–14:15 | — | Team | 3-minute demo from the live site; CLI open as instant backup. |
| 7 | Hash submission | by 14:15 | — | Coordinator → Wadi | HEAD hash sent to Wadi alone, ready to paste. Target 13:50, hard limit 14:15. |

Buffer: the path carries ~25 min of slack between the 13:40
freeze and the 14:15 hard limit. That slack belongs to step 2
overruns and deploy retries only — never to new features.

## Parallel tracks (off the critical path)

| Track | Owner | Drop-dead | If it slips |
|-------|-------|-----------|-------------|
| WhatsApp integration (Meta webhook → engine → site status) | Wadi's friend | 13:30 | Demo uses the in-app chat, which runs the identical engine path. WhatsApp is a transport, not a scoring surface; zero demo impact. |
| Supabase seed re-run (Urdu aliases) | Wadi / Coordinator | 13:35 | Engine reads the repo JSON store; the judged flow is unaffected. Seed catches up after the round. |
| Member's frontend designs | Team member | 12:50 | Build proceeds on Wadi's approved shop preview. Late designs are reference for a later round, not a reason to restart. |
| A–Z audit report | Auditor | 13:00 | Findings triaged by the Coordinator; only a demo-breaking defect preempts step 2. |

## What can slip / what cannot

**Can slip (in this order, shed first):**
1. 3D landing polish — if the 3D scene eats build time, ship the
   approved 2.5D shop-scroll landing instead. Same theme, proven
   preview.
2. Dashboard extras beyond the brief: anything past the order
   board, decision queue, low-stock alerts, daily summary.
3. WhatsApp live round-trip (see parallel tracks).
4. Supabase seed refresh.

**Cannot slip:**
1. Wadi's preview final — the gate for all frontend work.
2. Engine wiring in the frontend — a pretty site that does not
   run the engine scores zero on the demo.
3. The 13:35 freeze and the 13:40 laptop sync — the volunteer
   verifies hash + clean status before feeding the test sequence.
4. Live verification before anything is called done.
5. Hash delivery before 14:15.

## Fallback — frontend not ready by 1:45 PM (exact)

Trigger: at **13:45**, if the deployed frontend has not passed
live verification (step 4), the Coordinator calls the fallback;
at **1:45 PM** it is irrevocable for this round.

1. **Demo goes CLI-first.** The engine is the product: run
   `python run.py --reset`, then feed the practice sequence live
   (Tariq order Rs 1,450 → edit Rs 1,870 → 500 kg clarification →
   duplicate → owner-queue credit → complaint). This path is
   30/30-tested and needs no network beyond the Groq key already
   in the laptop `.env`.
2. **Dashboard is shown, not driven:** the approved preview
   screens (dashboard/auth mock + shop GIF) present the owner
   surface honestly as the designed UI, while every number the
   judges ask for is produced live by the CLI — invoices (EN/Urdu
   text), stock state, decision queue, trace.
3. **Exports from the CLI:** invoice text, updated stock and the
   daily summary are printed/saved from the engine run at the
   table; no fabricated PDFs or logs, ever.
4. **The repo still submits on time:** whatever frontend exists
   at the 13:35 freeze is what is in the repo; the hash is
   delivered by 14:15 regardless. The fallback changes the demo,
   never the submission.
5. **Framing for the judges (one line, rehearsed):** "The engine
   is the system — the same code the dashboard calls; here it is
   running the full sequence directly."

## Risks on the path (PM watch list)
- Preview final drifting past 12:50 compresses step 2 minute
  for minute; at 13:10 with no final, the Coordinator escalates
  to Wadi with the 2.5D-vs-3D choice reduced to one question.
- Vercel env: GROQ_API_KEY confirmed by Wadi; if the live site
  errors on the key at step 4, the CLI demo (laptop key) covers
  judging while the env is fixed — the freeze still holds.
- Hash drift (R1 lesson): after step 3, any push — however
  small — restarts steps 3–5. Nobody pushes after the freeze.
