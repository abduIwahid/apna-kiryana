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

## ADR-R2-008 — Engine first; frontend gated on Wadi's preview approval (Wadi, 5 Dec 2026)
On the day, Wadi's order: build everything except the frontend
first ("frontend bnana nahi, baki sab kam kro"); the frontend comes
after a preview he finals ("frontend ke lia pehly preview, then mai
final krun ga"). The day's theme follows the problem's type, with
live imagery and the whole theme matched to the problem (his words,
5 Dec). So the build order is: brain, engine, tests against
DEMO_DATA.md, exports — then a theme preview for his approval, then
the frontend. The engine never waits on the UI: the CLI path runs
the full pipeline on its own.

## ADR-R2-009 — Groq model choices, one per input type
- Extraction (text → JSON): openai/gpt-oss-20b on Groq, temperature
  0, JSON mode — the Round 1-proven reader; it handles Roman Urdu
  well and reports exact token usage.
- Speech-to-text (voice notes): whisper-large-v3 on Groq — the
  brief's voice notes are Urdu / English / Roman Urdu mixed, and
  Whisper is the strongest fast option for that mix.
- Vision (handwritten list photos): llama-4-scout on Groq — reads
  the list photo into text lines that feed the same extraction step.
All three are swappable via env; the design depends on the pipeline
shape, not on any single model (carried ADR-007: correctness
outranks token savings).

## ADR-R2-010 — Browser-held store pattern, carried from Round 1
The website holds the store (catalog, customers, orders, state)
client-side and calls the engine per message, with identical
semantics to the CLI. One engine, two front doors: the judged CLI
path and the demo website can never disagree about a number.

## ADR-R2-011 — Seed data as swappable files, never code
The brief's sample catalog and the Tariq Mahmood record live in
`catalog.json` and `customers.json` (see DEMO_DATA.md). They are
practice data. At judging, new prices, stock, and messages are
supplied, and the changeover is: swap the two files, clear state.
Any solution value found typed into engine code is a defect and a
disqualification risk, and is removed on sight.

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

## ADR-R2-012 — Supabase for the website's database and owner auth
On Wadi's order (5 Dec, mid-round): the web app's database is
Supabase, chosen because Supabase Auth comes with it (owner
login/signup). The project was created from the Vercel dashboard
(Storage), which injects the Supabase env vars into the Vercel
project automatically. Schema and seed live in `supabase/`
(schema.sql, seed.sql); seed items upsert on re-run, customers
are insert-only. The engine's JSON data files remain the judged
source of truth (ADR-R2-011 stands); Supabase serves the web app.

## ADR-R2-013 — Vision model: qwen/qwen3.8-27b (verified live)
The engine originally defaulted handwriting OCR to
meta-llama/llama-4-scout. On 5 Dec the Coordinator verified
against a real Groq key: llama-4-scout returns 404
model_not_found on the free-tier key, while qwen/qwen3.8-27b
(the model a team member's research had suggested) responds
correctly, as do whisper-large-v3 and gpt-oss-20b. Default
vision model is now qwen/qwen3.8-27b; GROQ_VISION_MODEL and
GROQ_STT_MODEL env vars keep every model swappable. Lesson:
a model id from documentation is a claim until a live call
proves it.

## ADR-R2-014 — Urdu script is first-class input
Whisper often returns Urdu script rather than Roman Urdu, so
the deterministic layer was extended to match: Urdu number
words (ڈیڑھ 1.5, آدھا 0.5), Urdu-Indic digits (۲ = 2, ۲٫۵ = 2.5),
Urdu unit words (درجن, پاؤ, کلو, عدد) and Urdu catalog aliases
(چاول, چینی, انڈے, دودھ). Covered by tests, including a full
Urdu-script order end to end.

## ADR-R2-016 — Counter Billing inside the same engine and store (Wadi, 6 Dec 2026)
On Wadi's order ("kro"), the barcode-billing idea from saved
reference #308 (@aiexposd's "mall wali machine") is added as a
Counter Billing mode in the owner dashboard, not as a standalone
app. One catalog (now with an optional `barcode` per item), one
stock, one customer memory and one ledger serve both channels;
counter completions are recorded with `channel: "counter"`. The
engine quotes and completes every counter sale with the existing
pricing rules (bulk included); loose goods are added by quantity
or by rupee amount. Payment is cash with computed change, or a QR
encoding the owner's own Raast/JazzCash/Easypaisa payment ID and
the exact total from settings — honestly labelled, never a fake
bank integration. Full design: `brain/COUNTER_BILLING.md`.

## ADR-R2-015 — Frontend: 3D landing, clean 2D app pages
Approved in principle by Wadi (5 Dec, after the shop-entrance
GIF previews): the site splits into two tiers in this repo.
(1) A 3D landing: a Three.js scene of the Apna Kiryana shop
whose camera flies through the door as the visitor scrolls,
with Anime.js providing scroll sync, staggered shelf reveals
and spring landings (including its Three.js adapter) — the
showcase surface, built for first impression and UI marks.
(2) Clean 2D app pages in Next.js: login/signup (Supabase
Auth, ADR-R2-012), customer chat, owner dashboard and trace
view. Python `api/` functions wrap the engine; Supabase holds
web data; the app's engine calls follow the browser-held store
pattern (ADR-R2-010), so web and CLI can never disagree on a
number. Performance guardrails for the 3D tier: the scene
lazy-loads (never blocks first paint or the app pages), quality
scales down on mobile (fewer particles, lower pixel ratio), and
a reduced-motion fallback serves a static storefront to anyone
who prefers it. The app pages stay 2D because they are work
surfaces: forms, chat and tables must stay fast, readable and
usable at every width and zoom, and 3D there would tax the
very flows the judges score for correctness. Immersion at the
door; efficiency inside.
