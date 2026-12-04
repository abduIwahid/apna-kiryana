# Round 01 — Complete Record (reference archive)

## The brief (HackShpere_Student_Brief.pdf, received 4 Dec ~10:54 PKT)
Task: read a pack of ~12 messy messages (email / WhatsApp / notices,
English + Roman Urdu) from a flood-hit district and plan a 5-day
relief operation across shelter, food, transport, medical, budget and
volunteer shifts. The judging pack is UNSEEN: different numbers,
wording, senders, and constraint kinds not in the sample.

Hard requirements:
1. Read every message from a text file, exactly as given. No facts
   about any pack typed into the code.
2. Every message through the same one command. No flags or hints.
3. Printed trace: every model call numbered, with model name, one
   area tag (reading/shelter/food/transport/medical/budget/shifts),
   input, output, and token counts as the model reports them; a
   total at the end, and a separate total per update.
4. New messages after the first run update the existing plan.
5. On conflict, keep the plan valid and print the reason in the trace.

Limits: full run cut off at 2 minutes. Update: max 5 model calls and
1 minute. Fewer tokens rank higher (only among plans passing all
checks). Bonus +10 if every model call uses a model on the
organisers' small-model list (or a local model). Disqualifiers:
misreported trace, facts typed in code, code changed after freeze.

Day schedule: build from 10:00, code freeze 13:25 (repo link + commit
hash on a Google Form), test run 13:30 (a volunteer checks git status
clean and git log -1 equal to the submitted hash, releases the unseen
pack, then 3 follow-up messages one at a time; before one message the
team writes a slip naming which areas make model calls — correct
answer: "reading" only; final plan + full trace saved and uploaded),
judge visits 14:30–16:30 (3-minute demo, no slides at the table, one
member drawn by lot answers 2 questions, all members stay).

## The sample pack (12 messages, from the brief)
Camps: School 250 / Hall 200 / BHU 150 (total 600); 70% women and
children. Counts: 96 families (district office, 14 Nov) vs 112
(village contact, 17 Nov); NGO rule: plan on the higher one. Operation
5 days, 20–24 Nov. Ration 3 kg/family/day. Funds: food Rs 900,000
(releases 500k on 20 Nov, 400k on 24 Nov), medical Rs 300,000,
shelter+transport Rs 450,000 — pools never mix. Bedding Rs 2,500 per
family. Medicine pack Rs 350 per person. Ration price Rs 220 (10 Nov)
superseded by Rs 260 (16 Nov). Fleet: 2 trucks 1,000 kg at Rs 18,000
per trip, 1 pickup 600 kg at Rs 8,000, 1 van 300 kg at Rs 10,000 with
generator + cold box. Dhok Bridge closed: BHU reachable only by
pickup. Dr Sana available until 18:00 daily. Vaccines and insulin need
a powered cold box. 24 volunteers, max 8 h/day, camps open 8:00–20:00
in two 6 h shifts, at least 4 volunteers per camp per shift. Message
12 is a TV news crew request — irrelevant. Practice update: ration
rate rises to Rs 280. Practice wrong message: "send the whole month
of rations in one truck" (about 10,000 kg against a 1,000 kg truck).

## As built (relief-system/, Python standard library only)
One command: `python relief-system/run.py <file>`. A file with 4+
messages starts a fresh operation (state auto-resets); 1–3 messages
with an existing state.json are treated as an update.
- run.py — parse_messages, store, ingest, status refresh, plan and
  trace rendering, outputs (relief-system/output/plan.json + trace.txt)
- extract.py — the reading prompt; one model call per message, plus at
  most one repair call when a call errors or returns nothing useful
- plan.py — the deterministic solver: resolution, per-area planning,
  claim validation, 8 self-checks
- model.py — Groq client (openai/gpt-oss-20b, temperature 0, JSON
  mode, reasoning low); key from GROQ_API_KEY env or relief-system/.env
- Extraction returns facts / rules / claims as JSON. Claim kinds:
  transport_load, fund_transfer, work_hours, vehicle_route — each
  checked in code against accepted facts; a rejection names the rule,
  its source message and the numbers.
- Resolution: a rule stated in the pack wins; dated series supersede
  older values; conflicting counts resolve by the pack's own rule
  (default: latest). Partial restatements merge field by field; a
  restated field that would break a stated hard limit is refused with
  a printed reason while the workable value is kept.
- Fund pools stay separate; shortfalls are reported, never covered
  from another pool; shortfall priority: food, then medical, then
  shelter/transport.
- Self-checks printed after every solve (8): count resolved,
  capacity, women-and-children sections, fund separation, weight
  limits, closed roads, generator vehicle for medicines, staff hours.
  Facts the solver cannot apply are listed as "extracted but not
  applied" — nothing is silently dropped.

## Verified results (sample pack, run repeatedly 4 Dec)
112 families, 560 people. Shelter 250 / 200 / 110 of 600 capacity;
women-and-children sections 175 / 140 / 77. Ration 1,680 kg at
Rs 260 = Rs 436,800. Bedding Rs 280,000. Medical Rs 196,000.
Transport Rs 62,000 (BHU by pickup only; medicines in the generator
van). Total cost Rs 974,800. Pools left: food 463,200 / medical
104,000 / shelter+transport 108,000. Shifts: 24 needed / 24 available,
FEASIBLE; Dr Sana until 18:00 respected. 8/8 self-checks PASS.
Full run about 32–48 seconds, about 9,000 tokens (8,955 typical, 12
calls). Wadi's own laptop practice run matched (about 8,900 tokens).
Updates: rate to Rs 280 re-plans food to Rs 470,400 with exactly 1
call; the one-truck claim is REJECTED (10,080 kg vs 1,000 kg,
11 trips needed, rule cited in the trace).
Adversarial set (relief-system/tests/): wrong fund transfer, wrong
12-hour shift, wrong closed-road dispatch — all rejected with rules;
a 6-message adversarial sequence rejected 4 and passed 8/8 checks.
Token experiments, tested and rejected: allam-2-7b (more tokens,
garbled extraction) and a terser prompt (saved 13% once, missed a
road-closure message once). About 9,000 tokens is the safe floor.

Dummy pack built for Wadi's own testing (dummy_pack.txt in the
Round 1 repo): 30 families, 120 people, 240 kg, food Rs 72,000,
bedding Rs 30,000, medical Rs 24,000, transport Rs 5,000, total
Rs 131,000; one-truck message rejected, TV crew irrelevant, 8/8;
after the rate update (Rs 350): food Rs 84,000, total Rs 143,000.

## Website (Round 1, combits-hackathon-2026.vercel.app)
Next.js 16 + React 19 + Tailwind v4. Final shape: landing `/` (plan
overview + animated dashboard: fund donuts, cost-by-area bars,
5-day ration build-up), assessment `/run` (paste or upload a pack,
run live, send updates, Talk to the Agent chat with the assessment's
history kept), about `/about`, themed 404. Harry Potter theme
(Gryffindor red/gold, parchment, IM Fell type, golden-snitch cursor
that hides on touch, magnetic buttons, marquee). All numbers on the
site come from the same plan.json the CLI writes. The live-run and
agent-chat flows call api/run.py (a self-contained copy of the
engine) and need GROQ_API_KEY in the Vercel project — left pending
Wadi's paste on Round 1 day; the CLI run never needed it.

## Presentation
Deck v3 (repo root of Round 1 repo): 9 slides in the site theme,
Morph transitions, real run numbers and charts. Structure: title,
problem, idea, workflow, wrong message, numbers, money, website,
team. (Judging itself used a 3-minute table demo, no slides.)

## Submission + result
Form: team AXIONS, lead Abdul Wahid, repo link, presentation link,
commit hash. Final Round 1 HEAD: 5697d8e (Talk to the Agent), frozen
as git tag `round-01` with a published GitHub Release.
Scores (of 20+ teams): plan 22/25, AI integration 22/25,
wrong-message 14/15, efficiency/integrity 15/15, UI/UX 8/10,
presentation 7.5/10 — total 88.5/100, 7th place, Round 2 qualified.
Top of the board: TekkNights 96.0, Syncup 95.5, Jujutsu Coders 90.0.
