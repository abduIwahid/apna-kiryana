# QA check — engine vs the team member's ChatGPT chat + the brief

QA Tester pass, 5 Dec 2026. Method: existing unittest suite, plus the
practice sequence from `data/practice_messages.txt` run end-to-end
through the real `engine.process_message` with a deterministic fixture
extractor (same pattern as `tests/test_engine.py`; no live Groq key),
plus two extra probes. No engine code was modified.

## 1. Existing test suite

`python3 -m unittest discover -s tests -v` → **14/14 PASS** (0.015 s).

## 2. Practice sequence (`data/practice_messages.txt`), step by step

Timestamps spaced 30 s apart so the repeated order lands inside the
120 s duplicate window.

| # | Step | Expected | Actual | Verdict |
|---|------|----------|--------|---------|
| 1 | Tariq order (2 kg chawal, dedh dozen anday, last-time doodh) | Substitute offer, Tarang Rs 20 cheaper | `substitute_offer`; reply names Tarang, "Rs 20 cheaper (Rs 270 vs Rs 290)", last-order Olper's resolved; parked total Rs 1,180 (rice 640 + eggs 540) | PASS |
| 2 | "Han, Tarang hi laga dein" (accept substitute) | Order confirmed, total Rs 1,450 | `routed` — message sent to owner queue as `customer_message`; order never confirmed | **FAIL** |
| 3 | Edit: rice 5 kg, remove eggs | Invoice v2, total Rs 1,870 | `edit_applied`, version 2, correct diffs — but applied to the still-unconfirmed order with no milk line: total **Rs 1,600**, status still `needs_clarification` | **FAIL (cascade of #2)** |
| 4 | Imran: 500 kg cheeni | Clarification, "did you mean 5 kg?", no order | `clarification`, reply asks "Did you mean 5 kg?", 0 orders created | PASS |
| 5 | Bilal: 2 dozen anday + 1 kg cheeni | Confirmed, Rs 875 | `confirmed`, total Rs 875 (720 + 155) | PASS |
| 6 | Bilal repeats the same order | Duplicate flagged, no second order | `duplicate`, only 1 order for Bilal | PASS |
| 7 | New number, Rs ~16,900 order on credit | `owner_approval_pending`, credit_approval in owner queue | `substitute_offer` (Sella Rice out of stock for 40 kg); credit gate never reached; owner queue has no credit item | **FAIL** |
| 8 | Tariq complaint (kharab anday) | Routed to owner, no order | `routed`, `complaint` in owner queue, no order | PASS |

### FAIL evidence

**Step 2 — natural "yes" phrasing does not resume a pending substitute.**
`engine/engine.py`, `process_message`: the resume branch tests
`if low in YES_WORDS`, where `low` is the *entire* normalised message.
`YES_WORDS` holds single words/short phrases ("han", "ok", "theek hai"),
so "Han, Tarang hi laga dein" is not a member and falls through to
extraction; with intent `other` it is routed to the owner. The unit
suite only ever replies with the bare word "ok", which is why this
passed testing. Any realistic acceptance sentence breaks the flow —
and with it the brief's headline scenario (steps 2–3 of the demo).

**Step 7 — new-number credit guardrail not reached, two causes.**
(a) Matching: "chawal" is an *exact* alias of both RICE-01 and RICE-02,
so `catalog.match_item` returns `how="exact"`. The ambiguity guard in
`engine._resolve_lines` only asks a question when
`how in ("alias", "fuzzy")`, so no question is asked even though the
choice changes the price; the tie is broken by lower price → Sella.
(b) Gate order: 40 kg > Sella stock 30, so `_stock_check` parks the
order as a substitute offer before `risk.credit_decision` is consulted.
Related, from code reading: the substitute-accept resume branch calls
`_confirm_order` directly and never re-runs `credit_decision`, so a
new number's credit order that passes through a substitute offer can
be confirmed with no owner approval at all.

**Stock integrity on edits of unconfirmed orders.**
`engine/orders.py` `apply_edits` adjusts stock unconditionally
(remove → stock += qty; set_qty → stock -= delta). Stock is only
deducted at confirmation (`_confirm_order`), so editing a
`needs_clarification` order (step 3) restored 1.5 dozen eggs that were
never deducted and deducted 3 kg rice that was never reserved.
Observed end state: EGG-01 = 14.5 (correct value 13 after Bilal's
confirmed 2 dozen), RICE-01 = 42.

## 3. Chat test suites A–F vs reality

| Suite | Coverage | How verified |
|-------|----------|--------------|
| A Multi-input | dedh = 1.5, paao = 0.25 kg, darjan = 12, aadha = 0.5, 500 g = 0.5 kg | Verified by test (`UnitsTest.test_local_units`) |
| A | Voice notes (Whisper) and handwritten photos (vision) via `process_audio` / `process_image` | Verified by reading only — needs a live Groq key, not run |
| B Memory | "Same as last time" (ref_last → Olper's from Tariq's last order) | Verified by test + practice step 1 |
| B | History ranking: Fatima (usual Sella) gets RICE-02 Rs 540, Tariq (usual Basmati) gets RICE-01 Rs 640 for the same "2 kg chawal" | Verified by QA probe run |
| B | Owner correction persists into future matching | Verified by test (`apply_correction` → match `how="correction"`) |
| C Pricing | Bulk: 10 kg rice @ Rs 300 = Rs 3,000; sugar 25 kg @ 148 vs 24 kg @ 155 | Verified by test (`PricingTest.test_bulk_rules`) |
| C | Substitute diff exact (Olper's → Tarang Rs 20) | Verified by test + practice step 1 |
| C | Insufficient stock blocks confirmation (20 dozen eggs vs 15 stock, no substitute → clarification, `out_of_stock` queued, stock untouched) | Verified by QA probe run |
| D Risk | Unit conflict "2 anday" → asks pieces or dozen | Verified by test |
| D | Duplicate at 90 s flagged, at 300 s allowed (window 120 s) | Verified by test; practice step 6 also PASS at 30 s |
| D | Quantity sanity (500 kg household) | Verified by test + practice step 4 |
| D | New-number credit → owner approval | Verified by test for the simple case; **FAIL in the realistic practice case (step 7 above)** |
| E Edits | Only affected lines change, invoice v2, diffs recorded, changed lines marked `*` | Verified by test |
| E | Edit on packed order blocked + owner alerted | Verified by test |
| E | Caveat: edits also apply to unconfirmed orders, with wrong stock effects | FAIL — see stock-integrity note above |
| F Outputs | Invoice in English + Urdu (`render_invoice`, "both" contains INVOICE and رسید, correct TOTAL) | Verified by test |
| F | WhatsApp confirmation text (`orders.confirmation_text`, used in confirm replies; seen in practice step 5) | Verified by reading + observed output |
| F | Daily sales summary + credit ledger (`engine.daily_summary`; ledger appended in `_confirm_order`) | Verified by reading |
| F | PDF invoice file / CSV ledger export | **Not covered** — engine produces text invoices only; no PDF/CSV generator exists in `engine/` |

## Bottom line

Suite 14/14, but the practice sequence — the closest thing to the
judges' script — fails at steps 2, 3 and 7. The headline demo flow
(order → substitute → accept → edit → invoice v2, Rs 1,450 → Rs 1,870)
does not complete with natural customer phrasing, and the new-number
credit guardrail can be bypassed around a substitute offer. Both are
engine fixes, not data fixes; QA recommends they land before the
frontend is wired to these paths.
