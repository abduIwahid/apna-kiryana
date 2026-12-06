# Engine contracts (for the API / frontend to bind)

Design law: models only read language; ALL math, stock, pricing, credit
and risk decisions are deterministic code. Nothing about the catalog or
customers is hardcoded: the store is built from `data/catalog.json`,
`data/customers.json`, `data/rules.json`, which judges can swap.

## Entry points (`engine/engine.py`)

- `load_store(data_dir) -> store` / `new_store(catalog_data, customers_data, rules)`
- `process_message(store, phone, text, now_ts=None, extractor=None, trace=None) -> result`
- `process_audio(store, phone, audio_bytes, filename, transcriber=None)` (Whisper)
- `process_image(store, phone, image_bytes, reader=None)` (vision OCR, then extraction)
- `owner_resolve(store, queue_id, approve=True)` — one-tap owner decisions;
  approving a `credit_approval` confirms the parked order.
- Counter Billing (ADR-R2-016, `engine/counter.py`):
  `counter.find_by_barcode(store, barcode)`,
  `counter.register_barcode_product(store, barcode, name, price, unit, stock=0)`,
  `counter.quote_counter_sale(store, raw_lines) -> {lines, total, stock_warnings}`,
  and `complete_counter_sale(store, raw_lines, phone=None, payment="cash"|"qr",
  cash_tendered=None, sale_id=None)` — validates the whole bill and its
  stock before mutating, then confirms through the shared path (stock
  deducted, ledger row with `channel: "counter"`, known customer's
  memory updated). Raw lines are `{sku|barcode, qty, unit}` or
  `{sku|barcode, amount}` for loose goods sold by rupee amount;
  duplicate SKUs merge before pricing so bulk rules see full quantity.
  Catalog items may carry an optional `barcode` string.
- `apply_correction(store, raw_term, sku) -> bool` — owner correction that
  persists into all future matching.
- `daily_summary(store) -> {orders, revenue, credit_outstanding, open_owner_items}`

The `extractor` is injectable: `extractor(text, context_hint) ->
(extraction_dict, usage_dict)`. Default is Groq `openai/gpt-oss-20b`
(JSON mode, temp 0); transcription `whisper-large-v3`; vision
`meta-llama/llama-4-scout-17b-16e-instruct`. Key: `GROQ_API_KEY` env or
repo-root `.env`. No key -> `GroqUnavailable`, never an invented result.

## Extraction shape (model output, the ONLY model artefact)

```json
{"intent": "order|edit|complaint|question|other",
 "language": "ur|en|roman_ur|mixed",
 "items": [{"raw": "chawal", "quantity": 2, "unit": "kg", "brand": null,
            "confidence": 0.95, "ref_last": false}],
 "edits": [{"action": "set_qty|remove|add|set_delivery", "raw": "anday",
            "quantity": 5, "unit": "kg", "value": "tomorrow"}],
 "payment": "cash|credit|null", "note": null}
```

## Result shape

```json
{"kind": "confirmed|clarification|substitute_offer|duplicate|routed|"
         "edit_applied|edit_blocked|owner_approval_pending|over_limit|error",
 "reply": "customer-facing text (WhatsApp confirmation on confirm)",
 "order": {order} | null,
 "flags": [...], "owner_items": [queue items created],
 "trace": {"steps": [...], "tokens": {"prompt": n, "completion": n, "total": n},
           "flags": [{"flag": name, "detail": ...}]}}
```

## Store shape (JSON-serialisable; persisted as `data/state.json` by run.py)

```json
{"catalog": {sku: {sku, name, category, aliases, unit, price, bulk, stock}},
 "customers": {phone_no_separators: {phone, name, type, credit_limit,
               credit_balance, last_order {lines:[{sku, qty, unit}]}, usual}},
 "rules": {...contents of data/rules.json},
 "orders": [{id, phone, lines: [{sku, name, qty, unit, unit_price,
               base_price, bulk_applied, line_total}], total,
             status: new|confirmed|packed|delivered|needs_clarification|
                     pending_owner|cancelled,
             version, payment, delivery, diffs, pending}],
 "owner_queue": [{id, type: credit_approval|credit_over_limit|complaint|
                  customer_message|packed_edit_attempt|low_stock|
                  out_of_stock, phone, detail, order_id, status, ts}],
 "corrections": {raw_term_lower: sku},
 "recent": [{phone, signature, ts}],   // duplicate guard, 120 s window
 "ledger": [{ts, phone, order_id, total, payment, credit_added}],
 "counters": {"order": n, "queue": n},
 "pending": {phone: {type: "substitute", order_id, from_sku, to_sku, qty}}}
```

## Behaviour rules implemented in code

- Local units: dedh 1.5, paao 0.25 kg, darjan 12, aadha 0.5 (+ number words).
- Matching: corrections -> exact alias -> fuzzy; ranked by THIS customer's
  history; a question is asked only when the choice changes the price.
- One clarification question at a time; never guess money-affecting details.
- Out-of-stock -> substitute offered with the exact price difference;
  customer "yes" resumes and confirms the parked order.
- Bulk discounts, credit limits, quantity sanity per customer type,
  piece-vs-dozen unit conflicts, 120-second duplicate window: all code.
- Edits touch only affected lines, bump the invoice version and record
  diffs (marked `*` in `orders.render_invoice`, EN + Urdu). Edits on
  packed/delivered orders are blocked and alert the owner.
- Complaints / out-of-scope messages are routed to the owner queue.

## CLI

`python run.py messages.txt` (`phone | text` per line), `--audio/--image`
single-message modes, `--reset`. State persists in `data/state.json`.
