# DB_SYNC — engine store <-> Supabase mapping

Field-by-field mapping between the engine store dict (`engine/ENGINE.md`,
`data/state.json`) and the Supabase tables (`supabase/schema.sql`, mirrored
in `supabase/migrations/20261205120000_init.sql`). Written 5 Dec 2026 by
the Database Engineer. Verdict: **not fully mapped** — the gaps and seed
mismatches are listed in section 9, each with a recommendation.

Conventions used below:

- "Sync layer" = the code (API route) that would move state between the
  store dict and Postgres. Today the engine runs on the store dict alone;
  Supabase holds the seed copy plus whatever the web app writes.
- Engine timestamps are epoch floats (`ts`, seconds). Postgres wants
  `timestamptz`: convert with `to_timestamp(ts)` on write, `extract(epoch
  from created_at)` on read.

## 0. Identity and phone formats (read first)

- Engine order ids are strings from `store.counters`: `ORD-0001`.
  Engine queue ids are strings: `Q-001`. The tables use `bigint`
  identity primary keys, so **engine ids have no column home** (see 4, 5).
- The store keys customers by `normalize_phone(phone)`, which strips
  spaces and dashes only: `+92-300-5550192` becomes `+923005550192`.
  The `customers.phone` primary key as seeded keeps the dashed form
  (`+92-300-5550192`), and `orders.customer_phone` is a foreign key to
  it. A sync layer must pick one canonical form per side and convert on
  every crossing, or joins silently miss.

## 1. items <-> store.catalog[sku]

Store item (from `data/catalog.json` via `catalog.load_catalog`):
`{sku, name, category, aliases, unit, price, bulk, stock}`, where
`bulk` is `{min_qty, price}` or `null`.

| Store field | Column | Notes |
|---|---|---|
| sku | items.sku (PK) | exact |
| name | items.name | exact |
| category | items.category | exact; engine matches last-order lines by category |
| aliases (array of str) | items.aliases (text[]) | exact, incl. Urdu-script aliases |
| unit | items.unit | `kg` / `pack` / `dozen` |
| price (int) | items.price (int) | exact |
| bulk.min_qty | items.bulk_threshold (int) | split of the bulk object |
| bulk.price | items.bulk_price (int) | split of the bulk object |
| bulk = null | both columns null | EGG-01 only |
| stock (int) | items.stock (numeric) | numeric also covers fractional kg if stock ever goes fractional |

Fields with no home:

- `piece_price` (EGG-01: 30 in catalog.json). No column. The engine
  never reads it either (per-piece price is implied: 360 / 12 = 30).
  Recommendation: leave it out of the DB; if the UI ever shows a
  per-piece price, compute price / 12 for dozen items. No change needed.
- Top-level `currency: "Rs"` in catalog.json. No column, no store key.
  Recommendation: none; it is display text. If multi-currency ever
  matters it belongs on `shops`.

## 2. customers <-> store.customers[normalized_phone]

Store record is the customers.json record verbatim:
`{phone, name, type, credit_limit, credit_balance, last_order, usual}`.

| Store field | Column | Notes |
|---|---|---|
| phone | customers.phone (PK) | format differs: see section 0 |
| name | customers.name | exact |
| type | customers.type | household / dhaba / hotel / bakery / wholesale |
| credit_limit | customers.credit_limit | exact |
| credit_balance | customers.credit_balance | exact; mutated by confirmed credit orders |
| usual (array of SKU) | customers.usual (jsonb) | exact |
| last_order `{days_ago, lines:[{sku, qty, unit}]}` | **no column** | see below |

- `last_order` has no home. The only candidate, `customers.history`
  (jsonb), is a field the engine never reads or writes: the engine's
  memory (`ref_last`, history ranking) works off `last_order` and
  `usual` only. Recommendation: store `last_order` inside
  `customers.history` as `{"last_order": {...}}` so one jsonb column
  carries it, and have the sync layer lift it back out on read. Rename
  is not worth a migration mid-hackathon.
- `customers.history` is therefore a column the engine never writes
  (except via the recommendation above) and the seed fills with `[]`,
  which is exactly how `last_order` gets lost (see section 8).

## 3. orders <-> store.orders[]

Store order (`orders.create_order` + engine mutations):
`{id, phone, lines, total, status, version, payment, delivery, diffs,
pending, ts}`.

| Store field | Column | Notes |
|---|---|---|
| phone | orders.customer_phone (FK) | format conversion per section 0 |
| status | orders.status | free text both sides; engine values: new, confirmed, packed, delivered, needs_clarification, pending_owner, cancelled. Table default `new` matches the engine's initial status |
| lines | orders.lines (jsonb) | full fidelity, shape in 3.1 |
| total (int) | orders.total (int) | exact |
| version | orders.version | starts 1, +1 per applied edit |
| ts (epoch) | orders.created_at | convert per header note |
| id (`ORD-0001`) | **no column** | bigint identity cannot hold it |
| payment (`cash` / `credit`) | **no column** | needed by ledger + invoice rendering |
| delivery (`today` / `tomorrow` / ...) | **no column** | shown on the invoice |
| diffs (array, section 3.2) | **no column** | drives the `*` change markers on invoice v2 |
| pending (object or null) | **no column** | parked substitute offer, section 6 |
| (nothing) | orders.updated_at | engine never maintains it; schema has no trigger, so after any update it keeps the insert time |

Recommendations:

- Add `ref text unique` to orders and keep the engine id there; the
  bigint id stays an internal row id. Same pattern as decisions (5).
- Add `payment text`, `delivery text`, `diffs jsonb not null default
  '[]'`, `pending jsonb` to orders. All four are small, and payment +
  delivery already appear on the customer invoice, so the DB copy is
  currently unable to reproduce an invoice.
- Add an `updated_at` trigger (standard `moddatetime` or a small
  plpgsql function) if updated_at will be shown anywhere; otherwise
  drop reliance on it.

### 3.1 orders.lines jsonb shape

Each line (built by `pricing.build_line` / edits):

```json
{"sku": "RICE-01", "name": "Super Kernel Basmati Rice", "qty": 2,
 "unit": "kg", "unit_price": 320, "base_price": 320,
 "bulk_applied": false, "line_total": 640}
```

- `unit_price` is the effective price after the bulk rule;
  `base_price` is the catalog price; `bulk_applied` flags which one
  was used. All eight keys survive in jsonb unchanged. No per-line
  columns are needed.

### 3.2 orders.diffs shape (for the recommended column)

Entries from `orders.apply_edits`:
`{"type": "qty_changed"|"removed"|"added", "sku", "name", ...}` and
`{"type": "delivery_changed", "old", "new"}`. The set of diffs belongs
to the current version only (overwritten on each edit).

## 4. decisions <-> store.owner_queue[]

Store queue item (`engine._queue`):
`{id: "Q-001", type, phone, detail, order_id, status, ts}`.
Types: credit_approval, credit_over_limit, complaint,
customer_message, packed_edit_attempt, low_stock, out_of_stock,
extraction_failed. Status starts `open`, ends `approved` or
`rejected` (`owner_resolve`).

| Store field | Column | Notes |
|---|---|---|
| type | decisions.kind | exact |
| status | decisions.status | vocabulary differs: table default is `pending`, engine writes open / approved / rejected. No CHECK constraint, so engine values can be stored as-is; the default only matters for rows the web app creates |
| ts (epoch) | decisions.created_at | convert per header note |
| id (`Q-001`) | **payload only** | no ref column |
| phone | **payload only** | no column |
| detail (human-readable string) | **payload only** | no column |
| order_id (`ORD-0001`) | **payload only** | no column, and it references the engine order id, not the bigint PK |

Recommendation: one jsonb payload per row shaped
`{"engine_id": "Q-001", "phone": "+92...", "detail": "...",
"order_ref": "ORD-0001", "resolved_at": <epoch|null>}` and add
`ref text unique` for the engine id, mirroring orders. Note there is
no resolved-at column: without `resolved_at` in the payload, decision
latency is unrecoverable from the DB.

## 5. corrections <-> store.corrections

Store: a flat dict `{raw_term_lower: sku}`, global across customers,
written by `apply_correction`, consulted before alias matching.

| Store | Column | Notes |
|---|---|---|
| dict key (lowercased term/phrase) | corrections.phrase | exact |
| dict value | corrections.sku | exact |
| (nothing) | corrections.phone | engine never writes it; corrections are global, not per-customer. Column is nullable, so rows simply carry null |
| (nothing) | corrections.created_at | DB-side only; the store keeps no timestamp |

Recommendation: keep the column (a future per-customer correction
feature would need it) but treat null phone as "global" in any reader.
Uniqueness: the store dict guarantees one sku per phrase; the table
has no unique constraint on phrase, so a sync layer must upsert on
phrase (where phone is null) rather than blind-insert, or duplicates
will fork the mapping.

## 6. Store keys with no table at all

| Store key | Shape | Recommendation |
|---|---|---|
| pending | `{phone: {"type": "substitute", "order_id", "from_sku", "to_sku", "qty"}}` (mirrored on `order.pending`) | Add `pending jsonb` to orders (section 3); the per-phone dict is then just an index over orders in pending state. Without it, a server restart between offer and answer loses the offer |
| ledger | `[{ts, phone, order_id, total, payment, credit_added}]` | Add a `ledger` table (id, created_at, phone, order_ref, total, payment, credit_added). `daily_summary` computes revenue and order count from the ledger, not from orders, so without this table the DB copy cannot reproduce the daily summary; recomputing from orders loses `payment` and `credit_added` |
| recent | `[{phone, signature, ts}]`, 120 s duplicate window | No table recommended for the demo: it is a 2-minute guard and the store is held by the API process/browser session. Flagged risk: if the WhatsApp webhook runs stateless per invocation, the duplicate guard needs this in the DB (or in whatsapp_events, section 7) |
| traces | see section 7 of this doc (traces) | table recommended, below |
| counters | `{"order": n, "queue": n}` | No table: DB identity sequences replace them for rows, but the counters also mint the human ids (ORD-0001). If `ref` columns are added, keep counters in the store as today |
| rules | contents of data/rules.json (duplicate window, sanity limits per customer type, new-customer credit cap, low-stock threshold, complaint keywords) | No table recommended: it is shop config, versioned with the repo. If the owner UI ever edits thresholds, add a `settings` jsonb row on shops |

## 7. traces (store.traces)

Not in ENGINE.md's store sketch but real: `new_store` creates
`traces: []`, and every `process_message` / `process_audio` /
`process_image` appends one trace dict, capped at 200 (oldest dropped).
Trace shape (`trace.Trace.to_dict`):

```json
{"steps": [{"t": 1733395200.123, "step": "extract", "detail": ...}],
 "tokens": {"prompt": 0, "completion": 0, "total": 0},
 "flags": [{"flag": "duplicate", "detail": ...}],
 "models": {"extraction": "openai/gpt-oss-20b",
            "stt": "whisper-large-v3", "vision": "qwen/qwen3.8-27b"}}
```

Mapping status: **no table, and the trace dict itself carries no
phone, no order id and no result kind**; that linkage exists only in
the call's return value. Recommendation: add a `traces` table
`(id identity, created_at, phone text, order_ref text, kind text,
trace jsonb)` and have the caller supply phone / order_ref / kind at
insert time. This is also the natural audit log the judges' trace view
reads from once the store is no longer the only home.

## 8. whatsapp_events (needed by the WhatsApp integration)

Status: **the table does not exist** — not in schema.sql, not in the
init migration (both define only shops, items, customers, orders,
decisions, corrections). The friend's WhatsApp webhook and the
dashboard's Accepted / Rejected display need one row per WhatsApp
message. Proposed mapping (one inbound message = one
`process_message` call = one row; outbound replies update the row):

| Proposed column | Source |
|---|---|
| id (bigint identity) | DB |
| wa_message_id text unique | Meta payload message id; the unique key is the idempotency guard against Meta retries |
| phone text | sender wa_id, normalised to the customers format (section 0) |
| direction text | `in` (a reply row or an update sets the outbound side) |
| body text | message text; for audio/image, the transcript / OCR text once processed |
| media_type text | text / audio / image / null |
| engine_kind text | result.kind (confirmed, clarification, substitute_offer, duplicate, routed, edit_applied, edit_blocked, owner_approval_pending, over_limit, error) |
| display_status text | derived for the website: accepted / rejected / needs_reply / owner_review (mapping owned by the API layer, per the step-by-step Wadi approved) |
| flags jsonb | result.trace.flags |
| reply text | result.reply (the customer-facing text) |
| reply_sent boolean | whether the Cloud API send succeeded (test-number recipient limits make false a normal case) |
| order_ref text | result.order.id (`ORD-0001`) when an order is involved |
| created_at timestamptz | DB default |

Recommendation: add this as a new migration
(`supabase/migrations/<ts>_whatsapp_events.sql`) plus the same DDL in
schema.sql, with RLS enabled and the demo_open policy pattern the
rest of the schema uses. Until it exists, the webhook has nowhere
durable to write and the website cannot show accept/reject history.

## 9. Seed verification: seed.sql vs data/*.json

Items (sku, name, aliases, unit, price, stock, category): **all 6
match exactly**, including Urdu-script aliases.

| Check | Result |
|---|---|
| RICE-01 320 / 45 kg, RICE-02 270 / 30, MILK-01 290 / 0, MILK-02 270 / 24, EGG-01 360 / 15 dozen, SUG-01 155 / 120 | match |
| **Bulk rules** | **MISMATCH: seed writes bulk_threshold = null, bulk_price = null for every item.** catalog.json has bulk on 5 items: RICE-01 (10, 300), RICE-02 (10, 255), MILK-01 (12, 280), MILK-02 (12, 260), SUG-01 (25, 148). Any DB-driven pricing loses every bulk discount |
| EGG-01 piece_price 30 | absent from seed (and no column exists; engine never reads it — informational only) |

Customers: **all 10 match exactly** on phone, name, type,
credit_limit, credit_balance and usual (Tariq Mahmood
+92-300-5550192, 5000 / 1200, usual [RICE-01, MILK-01] included).

| Check | Result |
|---|---|
| **last_order** | **MISMATCH: seed writes history = '[]' for all 10 and drops last_order entirely.** Every customer in customers.json has a last_order (Tariq's: 2 kg RICE-01 + 1 pack MILK-01, 3 days ago). A DB-loaded store would fail every "same as last time" / ref_last resolution and history-based ranking for seeded customers |
| Insert behaviour | customers are insert-only (`on conflict do nothing`), items upsert. Re-running seed.sql fixes item fields (incl. bulk, once corrected) but can never repair customer rows |

Fix for both mismatches: regenerate seed.sql from the JSON files
(bulk columns populated; last_order folded into history per section
2) instead of hand-editing — the file header already claims it is
generated from them.

## 10. Tables/columns the engine never writes (summary)

- `shops` (all columns): no store counterpart at all. Written only by
  the web signup flow (owner_id links the Supabase Auth user). By
  design, but note: no other table carries a shop_id, so the schema
  is single-shop; a second shop would mix data. Acceptable for the
  demo, flagged for later.
- `customers.history`: engine never reads/writes (section 2).
- `corrections.phone`: always null from the engine (section 5).
- `orders.updated_at`: never maintained, no trigger (section 3).
- `decisions.created_at`: DB default only (fine).
- `items`: every column is engine-relevant; none unused.

## 11. Mismatch list (the short version)

1. seed.sql drops all bulk pricing (5 items) — fix by regenerating.
2. seed.sql drops all customers' last_order (history = '[]') — fix by
   regenerating with last_order folded into history.
3. whatsapp_events table missing entirely — new migration needed
   before the WhatsApp work can persist anything.
4. orders: payment, delivery, diffs, pending and the engine id
   (ORD-0001) have no columns — add ref, payment, delivery, diffs,
   pending.
5. decisions: phone, detail, order_id and the engine id (Q-001) fit
   only inside payload; status vocabulary differs from the table
   default; no resolved-at anywhere.
6. ledger and traces have no table; daily_summary and the trace
   view cannot be reproduced from the DB today.
7. Phone format split: store keys dash-stripped, customers PK
   dashed — sync layer must convert consistently.
8. corrections has no unique constraint on phrase (upsert carefully);
   shops is engine-free and the schema is single-shop (both by
   design, noted for later).
