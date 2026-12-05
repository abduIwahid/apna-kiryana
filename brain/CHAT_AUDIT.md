# Chat Audit — ChatGPT implementation guide vs our engine (Auditor, Round 2)

Auditor pass, 5 Dec 2026 ~12:05 PKT. Every item in the team member's
ChatGPT guide checked against `engine/`, `run.py`, `tests/`, `data/`,
`supabase/` and `brain/`. Statuses: COVERED / PARTIAL / MISSING / N-A.
Evidence = file + function. No engine code was changed by this audit.

Note on timing: teammates shipped fixes DURING this audit (Urdu-script
support in `engine/units.py`, Urdu aliases in `data/catalog.json`,
env-swappable model names in `engine/extract.py`, tests 14 → 19).
This table reflects the final state; the suite passes 19/19
(`python3 -m unittest discover -s tests`).

## 1. Architecture layers

| Guide item | Status | Evidence |
|---|---|---|
| Input layer: text / voice / image entry points | COVERED | `engine/engine.py`: `process_message`, `process_audio`, `process_image`; `run.py` `--audio` / `--image` modes |
| AI understanding layer (STT, OCR, extraction) | COVERED | `engine/extract.py` is the ONLY model caller: `transcribe_audio` (whisper-large-v3), `read_handwritten_list` (vision), `extract_message` (gpt-oss-20b, JSON mode, temp 0) |
| Business logic layer (matching, stock, pricing, credit, risk) | COVERED | `engine/catalog.py`, `pricing.py`, `risk.py`, `memory.py` — all deterministic |
| Order management layer | COVERED | `engine/orders.py` + `engine.py` `_handle_edit`, `owner_resolve` |
| Outputs / dashboard layer | PARTIAL | Outputs exist as text (`orders.render_invoice`, `confirmation_text`, `engine.daily_summary`); the dashboard UI is a static preview only (`preview/mock.html`) — build held by Wadi |
| AI never calculates money / stock / credit | COVERED | Model returns items/quantities/intent only (`extract.EXTRACTION_SYSTEM`); every total comes from `pricing.price_line` / `order_total`; credit from `risk.credit_decision` |

## 2. The 10 phases

### Phase 1 — Data layer from files, no hardcoding

| Guide item | Status | Evidence |
|---|---|---|
| Catalog / stock / customers / messages read from input files | COVERED | `engine.load_store` reads `data/catalog.json`, `data/customers.json`, `data/rules.json`; `run.py` reads the message file; nothing catalog-specific in code |
| DB structure: products, inventory, customers, order history, orders, order items, order events, price rules, credit transactions, owner approvals, message logs, extraction logs | PARTIAL | Store has catalog (products+inventory+bulk price rules in one record), customers (+last_order/usual = history), orders (lines embedded), ledger (≈ credit transactions), owner_queue (≈ approvals), corrections. Missing as structures: order_events (only latest `diffs` kept per order), message_logs / extraction_logs (traces are returned per call, never persisted — see §2 Phase 9). Supabase schema (`supabase/schema.sql`: shops, items, customers, orders, decisions, corrections) exists for the web phase; the engine does not read/write it |

### Phase 2 — Multi-input engine

| Guide item | Status | Evidence |
|---|---|---|
| Text path → extraction model | COVERED | `extract.extract_message` |
| Voice: STT → language detection → extraction, Urdu/English/Roman Urdu | COVERED (code) / untested | `engine.process_audio` → `transcribe_audio` → `process_message`; language is a field of the extraction output. No test exercises the audio path (transcriber is injectable but unused in tests) |
| Handwriting: image → OCR/vision → extraction; preserve uncertainty, don't invent | COVERED (code) / untested | `extract.read_handwritten_list` transcribes "exactly... keeping the original language", then normal extraction runs. No image test exists |
| Common input-processing interface | COVERED | All three paths converge on `process_message(store, phone, text, ...)` |
| Extraction validated against a schema before entering the engine | PARTIAL | JSON parsing + ONE repair call on `json.JSONDecodeError` (`extract_message`). No schema/key/type validation of a well-formed-but-wrong response; if the repair call also returns invalid JSON, the `JSONDecodeError` propagates uncaught (see §4) |
| Unit normalization dictionary: dedh 1.5, paao 250 g, darjan 12, aadha 0.5, paona 0.75 | COVERED | `engine/units.py`: `NUMBER_WORDS` (dedh/derh 1.5, aadha/adha 0.5, paona/pona 0.75, sawa 1.25), `UNIT_MAP` (paao/pao/pav 0.25 kg, darjan/darzan = dozen ×12). Tested in `UnitsTest` |
| Normalization in code, not by the LLM | COVERED | `units.normalize_quantity` is deterministic; string quantities (incl. number words) resolved by `units.parse_number`. Caveat: the extraction prompt ALSO tells the model to output dedh as 1.5 — belt and braces, conversions agree |

### Phase 3 — Customer memory & smart matching

| Guide item | Status | Evidence |
|---|---|---|
| Identify sender by phone number | COVERED | `memory.get_customer` over `risk.normalize_phone` keys |
| Resolve "same as last time" from last order / usuals | COVERED | `engine._resolve_lines` ref_last branch + `memory.last_order_line_for`, `memory.history_skus` |
| Confirm the resolved item with the customer before ordering | PARTIAL | The engine INFORMS ("From your last order: 1 pack Olper's Milk...") inside the reply but does not ask "Same?" — it proceeds (in the demo flow straight into the substitute offer). JUDGE_QA.md says "then confirms with him... before anything is ordered. It never silently re-orders." Wording overstates behaviour — align one or the other |
| Matching signals: exact / fuzzy / semantic / history | PARTIAL | `catalog.match_item`: corrections → exact → alias token overlap → difflib fuzzy. NO semantic/embedding signal (guide lists it as one of four). History is a tie-breaker within equal match score (`rank_key = (-score, -hist, price)`), not the primary rank the guide describes |
| Ask only when the choice changes price | PARTIAL | Ambiguity question fires only for `how in ("alias","fuzzy")` + `ambiguous_price_conflict` + history can't break the tie (`engine._resolve_lines`). Hole: an EXACT-alias tie (e.g. "chawal" is an exact alias of both rices) returns `how="exact"`, so the question never fires — a customer with no history silently gets the cheaper rice although the choice changes price |

### Phase 4 — Stock & pricing in code

| Guide item | Status | Evidence |
|---|---|---|
| Substitute offered with exact price difference, never auto-replaced | COVERED | `engine._stock_check` + `pricing.substitute_diff`; offer parks the order (`pending` substitute), only a customer yes/no resumes it (`process_message` pending branch) |
| Bulk rules read from catalog data | COVERED | `pricing.unit_price_for` reads `item["bulk"]` from `data/catalog.json`; tested (`test_bulk_rules`) |
| Credit formula: available = limit − balance; over-limit never silently approved | COVERED | `risk.credit_decision`: `balance + total > limit` → `over_limit`, order parked `pending_owner`, owner queued (`engine.process_message` credit gate) |
| Stock checked before confirmation | COVERED with a hole | `_stock_check` runs before `_confirm_order` on the new-order path. BUT `_confirm_order` itself never re-checks stock (see §4 reservation) |

### Phase 5 — Order lifecycle & edits

| Guide item | Status | Evidence |
|---|---|---|
| Lifecycle NEW → NEEDS CLARIFICATION → CONFIRMED → PACKED → DELIVERED | PARTIAL | Statuses exist (`orders.py` docstring; `needs_clarification`, `pending_owner` set in `engine.py`; `cancelled` set on owner credit-reject). No engine function performs confirmed→packed or packed→delivered transitions — tests set `order["status"]="packed"` by hand. Transitions are owner actions left to the (unbuilt) UI/API |
| Cancelled state supported | PARTIAL | Only via owner rejecting a credit approval (`engine.owner_resolve`). No customer-initiated cancel flow |
| Edits: identify order, extract changes, touch affected lines only, invoice v2, highlight changes | COVERED | `engine._handle_edit` + `orders.apply_edits` (diffs recorded, `version += 1`, changed lines marked `*` in `render_invoice`); tested end-to-end (Rs 1,450 → Rs 1,870) |
| Edits revalidate stock and credit (guide step 7) | MISSING | `orders.apply_edits` adjusts stock by delta with NO availability check (set_qty/add can drive stock negative) and NO credit re-check; a credit order's `credit_balance` and ledger entry are never amended after an edit. Also `_handle_edit` only blocks packed/delivered — an edit can land on a `needs_clarification`/`pending_owner` order whose stock was never deducted, corrupting stock |
| Packed-order edit → owner decision, never silent; previous invoice never overwritten | COVERED | `engine._handle_edit` BLOCKED branch queues `packed_edit_attempt`, order untouched; versioning keeps v1 (`order["version"]`, diffs appended per version) |

### Phase 6 — Risk engine

| Guide item | Status | Evidence |
|---|---|---|
| Quantity sanity vs CONFIGURED per-type limits (not a hardcoded message) | COVERED | `risk.quantity_sanity` reads `data/rules.json` `sanity` per customer type; suggestion heuristic 500→5 tested |
| Unit conflicts ("2 anday" vs "2 dozen anday") | COVERED | `units.normalize_quantity` raises `unit_conflict` for piece-vs-dozen; engine asks one question; tested |
| Duplicate ≤ 120 s: same sender + normalized content; flag, don't create | COVERED | `risk.order_signature` (sorted sku:qtyunit) + `risk.is_duplicate` over `store["recent"]`, window from rules (120 s); tested at 90 s (flagged) and 300 s (allowed) |
| Idempotency key / redelivery protection | PARTIAL | The duplicate guard is the only mechanism; there is no external message-id. A redelivery after the 120 s window creates a second order (by design it reads as a genuine repeat) |
| High-value credit from new number → owner approval | COVERED | `risk.credit_decision` returns `owner_approval` for ANY credit from an unknown number; `owner_resolve` approve confirms / reject cancels; tested |
| Complaints / out-of-scope → owner queue | COVERED | `risk.looks_like_complaint` (model intent OR keyword list in rules.json) + intents complaint/question/other routed via `_queue`; tested |
| Risk checks run before confirmation, deterministically | COVERED | Order of gates in `process_message`: resolve (sanity/conflict) → duplicate → stock → credit → confirm |

### Phase 7 — Owner dashboard

| Guide item | Status | Evidence |
|---|---|---|
| Live board: New / Needs clarification / Confirmed / Packed / Delivered | PARTIAL | Data exists (order statuses in the store); UI is only the static design preview `preview/mock.html` (board columns incl. Clarification/Packed/Delivered). No working dashboard — frontend build held by Wadi |
| "Needs your decision" queue | PARTIAL | `store["owner_queue"]` + `engine._queue` (types: credit_approval, credit_over_limit, complaint, customer_message, packed_edit_attempt, low_stock, out_of_stock). Item shape is {id, type, phone, detail (free text), order_id, status, ts} — the guide's structured fields (extracted info, risk reason, SUGGESTED ACTION) exist only as prose inside `detail` for some types |
| Approve / correct / reject controls | PARTIAL | `engine.owner_resolve` (approve/reject; acts only on credit_approval — other types just change status), `engine.apply_correction` (correct). No UI |
| Low-stock alerts | COVERED (engine) | `_confirm_order` queues `low_stock` when stock ≤ `rules.low_stock_threshold`; also a trace flag |
| Daily summary: orders, gross, CASH vs CREDIT split, outstanding credit, products sold | PARTIAL | `engine.daily_summary` returns orders count, revenue, credit_outstanding, open owner items. NO cash/credit split (ledger entries carry `payment` + `credit_added`, so it is derivable but not computed) and no products-sold breakdown |
| Owner correction learning persisted into future matching | COVERED | `engine.apply_correction` → `store["corrections"]`, consulted FIRST in `catalog.match_item` (how="correction"); persisted in `data/state.json` by `run.py`; tested |

### Phase 8 — Outputs

| Guide item | Status | Evidence |
|---|---|---|
| PDF invoice | MISSING | No PDF code anywhere (no reportlab/fpdf dependency, no generator). `orders.render_invoice` is plain text. Brain already flags this: `brain/SCORING.md` — invoice PDF / ledger / stock sheet "are downloads, not screenshots", Urdu PDF rendering named a gap risk. Scheduled for the frontend phase, which is held |
| Invoice fields: shop name+details, invoice ID, customer, date, items, qty/unit, prices, discounts, grand total, payment status, credit balance, version | PARTIAL | Text invoice has: ID + version, customer name+phone, status/payment/delivery, lines with unit prices, total, changes section. MISSING: order DATE (no date rendered), shop details beyond the placeholder "Kiryana Store", per-line DISCOUNT labelling (`bulk_applied` is computed but never shown), customer's CREDIT BALANCE |
| Urdu invoice with proper RTL font | PARTIAL | `render_invoice(lang="ur"/"both")` emits Urdu labels (رسید، گاہک، کل رقم) but line items stay in the Latin format and there is no PDF/font at all — the guide's RTL-font requirement is unmet until the PDF exists |
| WhatsApp confirmation, only after all validations | COVERED (content) | `orders.confirmation_text` is emitted only from `_confirm_order` paths (post stock + credit gates). Actual WhatsApp transport is out of scope by design (simulated channel; n8n/Cloud API rejected — §7) |
| Updated stock sheet (export) | MISSING | Stock lives in the store/catalog; no export function exists |
| Daily sales + credit ledger export (CSV/XLSX) | MISSING | `store["ledger"]` records every confirmation, but no CSV/XLSX export function exists anywhere |

### Phase 9 — Traceability (13 fields per message)

| # | Guide field | Status | Evidence |
|---|---|---|---|
| 1 | Original message | COVERED | `Trace` step `received` carries phone + full text (`engine.process_message`) |
| 2 | Input type | PARTIAL | Text path records only `channel_text`; type is inferable from `transcribed`/`ocr_text` steps on the audio/image paths, never stored as a field |
| 3 | Transcription / OCR output | COVERED | `process_audio` step `transcribed`; `process_image` step `ocr_text` |
| 4 | Language detection result | PARTIAL | Present only inside the `extracted` step's JSON (`language` field); not a trace step of its own |
| 5 | Extracted JSON | COVERED | Step `extracted` stores the full extraction dict |
| 6 | Customer memory lookup | PARTIAL | Only `ref_last_resolved` is stepped; a normal memory/history lookup leaves no trace step |
| 7 | Product matching results | MISSING | `catalog.match_item` results (candidates, how, scores) are never written to the trace |
| 8 | Stock validation | PARTIAL | `out_of_stock` flag only when it fails; a passed stock check leaves no step |
| 9 | Pricing calculations | MISSING | Priced lines exist on the order, not in the trace; no pricing step |
| 10 | Risk flags | COVERED | `Trace.flags` (unit_conflict, quantity_sanity, duplicate_order, credit_*, low_stock, packed_edit_blocked...) |
| 11 | Owner decisions | MISSING | `engine.owner_resolve` builds a throwaway `Trace()` for `_confirm_order` and discards it; decisions live only as queue-item status changes |
| 12 | Model name + token usage | PARTIAL | Tokens: real provider usage accumulated via `Trace.add_tokens` (never estimated — STT/OCR usage is discarded by `process_audio`/`process_image`, so their tokens read 0). Model NAME is recorded nowhere in the trace |
| 13 | Processing time + errors | PARTIAL | Steps carry wall-clock timestamps; no elapsed/duration is computed. Errors are NOT recorded in the trace: the `GroqUnavailable` path returns a trace containing only `received`, and non-Groq failures (network, repair-failure JSON) raise out of `process_message` entirely |
| — | Never fabricate logs/tokens | COVERED | No key → `GroqUnavailable`, "no result invented" (`extract.py`); tokens come only from API `usage` |
| — | Traces inspectable later | PARTIAL | Trace is returned per call (API/CLI prints it) but never persisted — `run.py` saves only the store; yesterday's traces cannot be re-inspected |

## 3. Core rules table (guide §6) — all 10

| Rule | Status | Evidence |
|---|---|---|
| Uncertain product → ask one question | COVERED* | Unmatched item → single question (`_resolve_lines`). *Except the exact-alias price tie in §2 Phase 3 |
| Uncertain quantity → ask one question | COVERED | Missing qty → "How much %s would you like?" |
| Price-changing substitute → customer approval | COVERED | Substitute parks; yes/no resume only |
| Insufficient stock → offer alternatives | COVERED | Substitute offer; if none, owner queued + customer told. Note: partial stock (wants 50, have 45) is reported as "out of stock" — no partial-quantity offer |
| Credit exceeds limit → block automatic approval | COVERED | `over_limit` parks the order `pending_owner` |
| New customer, high-value credit → owner approval | COVERED | Any new-number credit → owner (rules `new_customer_credit_max_auto: 0`) |
| Duplicate → flag + prevent | COVERED | §2 Phase 6 |
| Packed edit → owner decision | COVERED | §2 Phase 5 |
| Complaint → owner | COVERED | §2 Phase 6 |
| Uncertain extraction → no confirmed order | PARTIAL | Unmatched/ambiguous items block confirmation, BUT the per-item `confidence` the extractor returns is never read anywhere in the engine (grep: `confidence` appears only in `extract.py`'s prompt and ENGINE.md). JUDGE_QA.md claims "low confidence triggers a clarifying question instead of a guess" — NOT implemented. Either implement a threshold or correct the Q&A before judging |

## 4. Transaction safety

| Guide item | Status | Evidence |
|---|---|---|
| No oversell when two orders race for the last stock | PARTIAL | Safe in the sequential CLI (check + deduct inside one `process_message` call). No locking/transaction in the shared store pattern the web API will use (browser-held store, DECISIONS ADR-R2-010) |
| Stock reservation on order, release on cancel/expire | MISSING | No reservation concept: stock moves only at `_confirm_order`. Lines KEPT from a parked substitute offer are not reserved — a second order can take that stock, and when the customer answers "yes", `_confirm_order` deducts blindly and can drive stock negative (it never re-checks) |
| No double deduction on retries | PARTIAL | Duplicate guard (120 s) + single-shot pending resume (pending popped on yes/no) prevent the realistic double-deduction paths. No idempotency key beyond the window |

## 5. Whisper caution — Urdu script end-to-end

Fixed by the team during this audit; verified in the final state.

| Path | Status | Evidence |
|---|---|---|
| STT may return Urdu script | COVERED (assumption handled) | `transcribe_audio` sets no language, returns script as-is; downstream now handles both scripts |
| Deterministic normalizers accept Urdu script | COVERED | `units.py`: Urdu number words (ڈیڑھ 1.5, آدھا 0.5, پونا 0.75, سوا 1.25), Urdu units (کلو، گرام، پاؤ 0.25, درجن 12, عدد، پیکٹ، ڈبہ، لیٹر), Urdu-Indic digits ۰-۹ via `_latin_digits`, string quantities via `parse_number`. Tested: `test_urdu_number_words`, `test_urdu_digits`, `test_urdu_units`, `test_urdu_string_quantity_and_piece_conflict` |
| Item matching accepts Urdu script | COVERED | Urdu aliases added to all 6 SKUs in `data/catalog.json` (چاول، دودھ، انڈے/انڈا، چینی); `test_full_order_in_urdu_script` passes end-to-end (ڈیڑھ درجن انڈے اور ۲ کلو چاول) |
| Extraction prompt handles Urdu script | COVERED | Prompt covers "Urdu, English or Roman Urdu"; LLM reads Urdu script natively |
| Residual gaps | PARTIAL | `YES_WORDS`/`NO_WORDS` in `engine.py` are Latin-only — a "ہاں" reply to a substitute offer won't resume it (falls through to extraction as a fresh message). Complaint keywords in `data/rules.json` are Latin-only (خراب not listed) — mitigated because model intent classification catches most complaints first |

## 6. Vision model — OPEN DECISION

| | |
|---|---|
| Guide suggests | `qwen/qwen3.8-27b` |
| We use | `meta-llama/llama-4-scout-17b-16e-instruct` (`extract.VISION_MODEL`) |
| Status | OPEN — flagging only, per audit scope |
| Switching cost | Now near-zero in code: today's change made the model env-swappable (`GROQ_VISION_MODEL`), so an A/B is one env var + one real handwritten list through `run.py --image`, no code edit. Caveats: (1) the guide's model id is ChatGPT-supplied and was NOT verified against Groq's live model list from this sandbox — verify the id exists on the free tier before the demo depends on it; (2) our OCR contract is "transcribe to text, then extract" — if Qwen is used, keep the same two-step contract so nothing else changes; (3) handwriting is worth 6 marks — decide on the A/B result, not on the guide's say-so |

## 7. n8n

| Guide item | Status | Evidence |
|---|---|---|
| Final recommendation: Python-only, no n8n | COVERED | Zero n8n references in code (`grep -rni n8n engine/ run.py` = no hits); all routing is Python functions in `engine.py`. Matches the Coordinator's call to Wadi |

## 8. Test suites A–F + beyond-brief (19 tests, all passing)

| Suite | Status | Mapping / gaps |
|---|---|---|
| A Multi-input | PARTIAL | Text order ✓, dedh/paao/darjan ✓ (`UnitsTest`), Urdu-script order ✓. Voice notes (Urdu + Roman Urdu) ✗ no test; handwritten list ✗ no test — both paths are injectable but never exercised |
| B Memory | PARTIAL | Identity by phone ✓ (implicit in all flows), same-as-last-time ✓ (`test_substitute_flow_and_totals`), owner correction ✓. History tie-break for "chawal" is exercised only inside the main flow; the price-conflict QUESTION has no test |
| C Inventory & pricing | PARTIAL | Normal total ✓, bulk ✓, OOS substitute ✓, Rs 20 diff ✓, quantity-change recalc ✓. Insufficient-stock-with-no-substitute ✗ untested; partial stock ✗ untested |
| D Risk | COVERED | 500 kg ✓, unit conflict ✓, duplicate at 90 s ✓ (+ allowed at 300 s), new-number credit ✓, complaint ✓ |
| E Editing | PARTIAL | v2 invoice ✓, remove-eggs-only ✓, rice 2→5 ✓, packed edit blocked ✓. Edit-with-insufficient-stock ✗ — and per §2 Phase 5 the revalidation itself is MISSING, so there is nothing to test yet |
| F Outputs | PARTIAL | EN invoice text ✓, Urdu invoice text ✓ (`test_invoice_bilingual`). WhatsApp confirmation text — no dedicated assertion (only `kind` checked). Stock export ✗, ledger/daily-summary accuracy ✗ (no test touches `daily_summary` or ledger contents), PDF ✗ (doesn't exist) |
| Beyond: simultaneous orders for last item | MISSING | No test; see §4 |
| Beyond: repeated API requests / idempotency | MISSING | No test beyond the 120 s duplicate case |
| Beyond: model/API timeout | MISSING | `_post` has `timeout=60` but `URLError`/timeout exceptions are uncaught — `process_message` catches only `GroqUnavailable`. Untested and unhandled |
| Beyond: malformed JSON from model | PARTIAL | One repair call exists (`extract_message`); untested; a second failure raises `JSONDecodeError` out of the engine. JUDGE_QA.md claims the message is then "held for the owner" — NOT implemented (no queue item is created on failure; the CLI caller just gets kind="error" or a crash) |
| Beyond: unreadable OCR | MISSING | Garbage OCR text flows into extraction; unmatched items produce a question (graceful) but there is no test and no explicit low-quality path |
| Beyond: owner rejection | PARTIAL | Code exists (`owner_resolve(approve=False)` → order cancelled); no test |
| Beyond: failed PDF generation | N-A | No PDF generation exists |
| Beyond: DB interruption during confirmation | MISSING | `run.py` persists with a plain `json.dump` — a crash mid-write corrupts `data/state.json`; no atomic write/rename, no test |

## 9. Demo flow (3-minute) vs JUDGE_QA.md

| Guide demo beat | JUDGE_QA alignment | Status |
|---|---|---|
| Mixed-language voice note → extracted JSON | JUDGE_QA demo sends the order in the chat flow; voice is not an explicit demo beat | PARTIAL — add the voice note as the opening beat (it is worth transcription marks) or be ready to run `run.py --audio` if judges ask |
| Customer memory resolution | 0:30–1:30 covers it | COVERED |
| Olper's OOS → Tarang Rs 20 cheaper | Covered | COVERED |
| Edit → invoice v2 highlighted | 1:30–2:15 covers it | COVERED |
| Risk: 500 kg, duplicate, credit approval | 500 kg in the script; credit approval shown in the dashboard beat; duplicate only in Q&A | PARTIAL — duplicate is a 20-mark risk behaviour; have the 90-second resend ready to show live |
| Dashboard + exports + trace close | 2:15–3:00 promises "exports — PDF invoice, ledger, updated stock sheet" | PARTIAL / RISK — those exports do not exist yet (§2 Phase 8). The demo script must not promise artifacts that aren't built on the day; either the frontend phase lands them or the close changes to the text invoice + ledger-in-store + trace view |

## Auditor's closing notes

- Two JUDGE_QA.md answers overstate the code and should be corrected
  or made true before judging: (1) low-confidence → clarification
  (§3), (2) failed model call → "held for the owner" (§8). A judge who
  probes either live will find the gap.
- Everything money-touching that IS implemented is genuinely in code
  and tested — the core (extraction contract, matching, pricing,
  stock gate, credit gate, risk gates, edits, corrections) is solid.
  The gaps cluster in outputs (PDF/exports), trace completeness,
  edit/stock revalidation, and failure handling — in that order.
