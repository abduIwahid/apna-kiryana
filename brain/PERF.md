# Performance Profile — Engine (Performance Engineer, 5 Dec 2026)

Measured in the sandbox (shared 1.5-CPU cell) with the deterministic
fixture extractor — the same method as the test suite. Medians are
the story; the p95/max spikes (up to ~55 ms on single steps) are
sandbox scheduler noise, not engine behaviour.

## 1. Pure-code latency — process_message, practice sequence

50 fresh-store runs of the full 8-message practice sequence
(data/practice_messages.txt, 30 s spacing):

| Step | Outcome | Median | Mean | p95 |
|---|---|---|---|---|
| 1 | substitute_offer | 1.26 ms | 2.76 ms | 4.18 ms |
| 2 | confirmed (yes-resume) | 0.07 ms | 0.07 ms | 0.10 ms |
| 3 | edit_applied | 0.93 ms | 1.10 ms | 1.64 ms |
| 4 | clarification (500 kg) | 0.57 ms | 2.67 ms | 3.66 ms |
| 5 | confirmed | 1.06 ms | 6.31 ms | 54.57 ms |
| 6 | duplicate | 0.94 ms | 2.50 ms | 3.14 ms |
| 7 | owner_approval_pending | 1.43 ms | 3.46 ms | 7.85 ms |
| 8 | routed (complaint) | 0.04 ms | 0.05 ms | 0.09 ms |
| **Total** | **all 8 messages** | **8.69 ms** | **18.92 ms** | **67.42 ms** |

Cold first run: 74.71 ms total (imports + first store load).
Trace cost is trivial: 2–3 recorded steps per message.

**Verdict: the code is never the bottleneck.** Every step is far
under the ~400 ms Doherty threshold. 100% of live latency is model
network calls (below). The yes/no resume and complaint paths make
zero model calls — they answer in under 0.2 ms of code time.

## 2. Model calls per message type (from engine/extract.py)

| Input | Calls (typical) | Calls (worst case) | Models |
|---|---|---|---|
| Text order / edit / complaint | 1 extraction | 2 (one JSON repair) | gpt-oss-20b |
| Yes/no reply to a substitute offer | **0** | 0 | none — pure code |
| Voice note | 1 STT + 1 extraction = 2 | 3 (repair) | whisper-large-v3 → gpt-oss-20b |
| Handwritten list photo | 1 vision + 1 extraction = 2 | 3 (repair) | qwen/qwen3.8-27b → gpt-oss-20b |

The repair call fires only when the first response is not valid
JSON; it re-sends the raw output without the system prompt, so it
is cheaper than the first call. No path makes more than 3 model
calls per message. There is no retry on network errors today —
a failed call raises GroqUnavailable and the message is held for
the owner (safe, never invented).

## 3. Live judging run — token + duration estimate

Per text extraction call (measured prompt parts):
- System prompt: 1,047 chars ≈ 262 tokens
- Context hint (catalog + last order): ≈ 86–105 tokens
- Customer message: ≈ 15–25 tokens
- Completion (extraction JSON): 16–102 tokens, typical ~40–80
- **≈ 450 tokens per text message, all-in**

Practice sequence live (8 messages): step 2 costs 0 calls, so
7 extraction calls ≈ **~3,200 tokens typical, ~4,600 worst case**
(every call needing its repair).

Full judging run (~10–12 messages incl. 1 voice note + 1 photo):
- ~10 text extractions ≈ 4,500 tokens
- Voice note: 1 Whisper call (usage is not returned, so it never
  enters the trace totals) + 1 extraction ≈ 450 tokens
- Photo: vision call ≈ 1,600–3,000 tokens (image-dominated)
  + 1 extraction ≈ 450 tokens
- **Total ≈ 7,000–9,000 tokens** — at the Round 1 verified ~9k
  floor, comfortably inside free-tier budgets.

Duration: Groq calls of this size typically return in ~0.5–2 s
(extraction), ~1–3 s (Whisper, short note), ~2–6 s (vision).
- Text practice sequence live: **~5–15 s end to end**
- Full judging run: **~10–25 s typical**, ~20–45 s if several
  extractions need their repair call. (Round 1 reference: ~35 s.)

## 4. Top 3 risks + mitigations

**R1 — Groq free-tier rate limits (429) during judging.**
~450 tokens per call is small, but a rapid burst of demo messages
(or repeated full demo re-runs) can hit the free tier's per-minute
caps. Today a 429 surfaces as GroqUnavailable: the message is held
for the owner with a polite reply — no crash, no invented result,
but that demo step visibly fails.
Mitigations: demo on a dedicated Groq key/account; one warm-up
call before judges arrive; presenter paces messages a few seconds
apart (natural demo pacing already does this); re-sending a failed
message is safe (no order was created). Future fix: one
retry-with-backoff on 429 in extract._post.

**R2 — The 60 s HTTP timeout chains.**
_post allows 60 s per call; a text message can chain 2 calls
(extraction + repair) = a 120 s ceiling, and a voice/photo
message up to 180 s, before failing safe. Typical calls are
1–2 s, so this needs a genuinely hung connection — but on venue
Wi-Fi it is the worst visible stall possible.
Mitigations: the failure mode is safe (owner queue + reply, state
never corrupted); run the demo from a pre-warmed state so a single
stall does not block the sequence; mobile data as venue backup.

**R3 — Media costs are invisible and photos are uncompressed.**
Whisper usage is discarded (transcribe returns {}), so trace
token totals understate the real spend; and read_handwritten_list
base64-sends the photo exactly as given — a multi-MB phone photo
inflates the request and slows the vision call.
Mitigations: keep demo photos small (shoot at moderate
resolution); future fix: downscale images before the vision call
and log audio duration in the trace.

## 5. Frontend note (for when the build is unheld)

Model-backed replies are network-bound (~1–2 s typical), so the
chat UI needs a visible processing state inside the Doherty
budget; the pure-code paths (resume, duplicate) will feel instant.
