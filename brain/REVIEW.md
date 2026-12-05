# REVIEW — Independent hostile code review (Reviewer / Error Hunter)

Date: 2026-12-05 (after the fix round: natural-sentence resume, credit
gate, stock integrity). Scope: `engine/engine.py`, `engine/orders.py`,
`engine/risk.py`, `engine/pricing.py`, with `units.py`, `catalog.py`,
`memory.py` read for evidence. Method: full read + live probes against
the real engine and real seed data (fixture extractors, the same style
as the test suite). Every finding below was REPRODUCED, not guessed.
The 30/30 suite passes and does not cover any of these.

Severity: CRITICAL = a wrong number or a crash at the judges' table.
HIGH = a broken flow or a human gate bypassed. MEDIUM = a stuck or
lying state. LOW = polish / dead code.

---

## CRITICAL

### C1. Edits bypass stock availability AND quantity sanity entirely
- Evidence: `engine/orders.py` `apply_edits` (set_qty/add adjust stock
  by delta with no availability check); `engine/engine.py`
  `_handle_edit` never calls `risk.quantity_sanity` and never checks
  stock before applying.
- Probe: confirmed order of 2 kg rice → edit "make it 5000 kg" →
  `edit_applied`, order total **Rs 1,500,000**, RICE-01 stock
  **−4,955 kg**. The same message on the order path would have been
  stopped by the sanity question.
- Fix: in `apply_edits` (or `_handle_edit`), run the same gates as the
  order path for set_qty/add: sanity question on implausible qty, and
  refuse/park when the delta exceeds available stock.

### C2. Zero and negative quantities confirm as real orders
- Evidence: no `qty > 0` guard anywhere — `engine.py` `_resolve_lines`
  accepts `normalize_quantity` output unchecked; `pricing.price_line`
  multiplies whatever it gets; `risk.quantity_sanity` only flags
  qty ABOVE a limit.
- Probe: order of **−5 kg sugar** → `confirmed`, total **Rs −775**,
  sugar stock ROSE 120 → 125 (the shop "buys back" stock and pays the
  customer). A 0-qty line also confirms silently alongside real lines.
- Fix: reject/clamp in `_resolve_lines`: `qty is None or qty <= 0` →
  one clarifying question, never a priced line.

### C3. An edit with a missing quantity crashes the engine
- Evidence: `engine.py` `_handle_edit` copies `norm["qty"]` into the
  edit entry unchecked; `orders.py` `apply_edits` then computes
  `delta = new_qty - line["qty"]`.
- Probe: extractor returns `set_qty` with `quantity: None` (a model
  saying "make the rice more" with no number is entirely plausible) →
  `TypeError: unsupported operand type(s) for -: 'NoneType' and
  'float'` escapes `process_message`. No safe reply, no owner queue —
  the message just dies.
- Fix: in `_handle_edit`, skip or clarify any set_qty/add whose
  normalized qty is None (ask "how much?"), the same guard the order
  path already has.

---

## HIGH

### H1. Owner approval of an OVER-LIMIT credit order is a no-op
- Evidence: `engine.py` `_credit_gate` queues type
  `credit_over_limit` for the over-limit branch, but `owner_resolve`
  only acts on `item["type"] == "credit_approval"`.
- Probe: Tariq (limit 5000, balance 1200) orders Rs 4,650 of sugar on
  credit → `over_limit`, order parked `pending_owner`. Owner approves
  the queue item → item shows **approved**, order stays
  **pending_owner forever**, balance unchanged. The customer was told
  "the owner can approve it" — the button does nothing.
- Fix: `owner_resolve` must handle `credit_over_limit` exactly like
  `credit_approval` (approve → stock re-check → confirm; reject →
  cancel).

### H2. A parked substitute offer hijacks the customer's next message, whatever it is
- Evidence: `engine.py` `_process_message` runs the pending-substitute
  branch BEFORE extraction, complaint routing and everything else, and
  `_yes_no` verdicts on ANY token in the reply. Priority is NO phrases
  → YES phrases → NO tokens → YES tokens, so a YES phrase even beats a
  NO token.
- Probes (substitute parked both times):
  - Complaint "kal walay anday theek nahi thay" → read as **NO**,
    item removed, order confirmed, complaint NEVER reached the owner
    queue (queue stayed empty).
  - New order "acha, 2 kg cheeni bhi bhej dein" → read as **YES**,
    substitute confirmed, the sugar was never ordered; only one order
    exists (Rs 1,450).
- The docstring claims "an ambiguous reply is never read as consent" —
  a new order starting with "acha"/"ok"/"ji" IS read as consent.
- Fix: only treat a reply as a verdict when it is SHORT or contains no
  order/complaint content (e.g. run extraction first when the reply
  carries items or a complaint intent), and let any NO token veto a
  YES phrase.

### H3. Orders parked for owner approval can be edited before the owner decides
- Evidence: `engine.py` `_handle_edit` only blocks
  `orders.BLOCKED` (packed/delivered); `latest_order_for` returns the
  parked order; `orders.apply_edits` happily edits `pending_owner`.
- Probe: new number parks a Rs 1,550 credit order → customer edits it
  to **Rs 3,100** → owner approves the request they saw (Rs 1,550) →
  order confirms at **Rs 3,100**. The human gate approved a different
  number than the one that was confirmed.
- Fix: treat `pending_owner` (and `cancelled`) as non-editable in
  `_handle_edit`: edits on a parked order go to the owner queue, the
  same pattern as packed edits. Any approved-then-edited order must
  re-run `_credit_gate` before confirming.

### H4. Editing a confirmed order desyncs credit balance and the ledger
- Evidence: `engine.py` `_confirm_order` adds the total to
  `credit_balance` and appends one ledger row, once. `orders.py`
  `apply_edits` adjusts STOCK by delta on confirmed orders but never
  touches `credit_balance` or the ledger.
- Probe: confirmed credit order Rs 1,550 (balance 1200 → 2750) →
  edit to Rs 3,100 → order total 3,100, balance still **2750**
  (should be 4300), ledger still **[1550]**, `daily_summary` revenue
  **1550** while the only order totals 3100.
- Fix: on edit of a confirmed order, post the delta: adjust
  `credit_balance` by (new_total − old_total) for credit orders and
  append an adjustment row to the ledger, so summary, balance and
  invoice always agree.

### H5. An empty extraction confirms an empty order and wipes the customer's memory
- Evidence: `engine.py` `_process_message` has no guard for
  `ext.get("items") == []` on the order path; `_confirm_order` sets
  `customer["last_order"]` unconditionally.
- Probe: order intent with zero items → `confirmed`, total Rs 0, and
  Tariq's `last_order` replaced by `{"lines": []}` — "same as last
  time" is broken for that customer from then on.
- Chain risk: the quantity-sanity question parks NO state (probe P14),
  so a judge answering "han, 5 kg hi chahiye" relies on the model
  re-extracting the full item; if it returns no items, the result is
  this empty confirmation + memory wipe instead of the sugar.
- Fix: empty priced list → clarifying question ("what would you like
  to order?"), never `_confirm_order`; and never overwrite
  `last_order` with an empty lines list.

---

## MEDIUM

### M1. Substitute "yes" duplicates a line the order already has; offers can exceed the substitute's own stock
- Evidence: `engine.py` substitute-resume branch appends
  `price_line(sub, pending["qty"])` without merging an existing line
  for the same SKU; `catalog.find_substitutes` only requires
  `stock > 0`, not `stock >= qty`; the appended qty is in the FROM
  item's unit while `find_substitutes` never checks the substitute
  shares that unit.
- Probes: order "1 Olper's + 1 Tarang" → Olper's OOS → yes → order
  holds TWO MILK-02 lines (breaks `apply_edits`' `by_sku` map: a
  later "remove Tarang" reports one line's total but removes both).
  Order 30 packs Olper's → offer promises 30 packs of Tarang, whose
  stock is 24 → yes → "just went out of stock" dead end, order stuck
  in `needs_clarification` holding an unfillable 30-pack line.
- Fix: merge into an existing same-SKU line on resume; require
  `stock >= qty` in `find_substitutes` (or offer the available qty).

### M2. Out-of-stock with no substitute leaves a zombie partial order
- Evidence: `engine.py` stock-gate branch with `to_sku = None` keeps
  the remaining lines on a `needs_clarification` order and returns —
  the customer is never asked "shall I confirm the rest?".
- Probe: 20 dozen eggs (OOS, no second egg SKU) + 1 kg sugar → reply
  is only the eggs message; the sugar line sits on a parked order
  forever, unconfirmed, no ledger entry. A later edit (before any new
  order) would land on this zombie via `latest_order_for`.
- Fix: when part of the order is droppable, ask one question —
  confirm the rest without the missing item, or drop the order.

### M3. The duplicate guard lies after an owner rejection
- Evidence: `engine.py` appends the order signature to
  `store["recent"]` BEFORE the credit gate and never removes it;
  `risk.is_duplicate` knows nothing of the first order's fate.
- Probe: new number's credit order rejected by the owner (order
  `cancelled`) → customer re-sends the same order 60 s later →
  kind `duplicate`, reply claims "Your first order is being
  processed." It is not; it was rejected.
- Fix: drop/expire the signature when its order is cancelled or
  rejected, or check the referenced order's status before calling
  something a duplicate.

### M4. Local phone format never matches a known customer
- Evidence: `risk.normalize_phone` only strips spaces/dashes.
  Customers are stored as `+92-3XX-XXXXXXX`; `memory.get_customer`
  does an exact dict lookup.
- Probe: `get_customer(customers, "0300-5550192")` → **None** for
  Tariq, whose stored number is +92-300-5550192. A judge typing the
  number the local way (or WhatsApp sending a format variant) makes
  a known customer a "new number": memory lost, every credit order
  forced to owner approval.
- Fix: canonicalise in `normalize_phone`: leading `0` → `+92`,
  `0092` → `+92`, bare `92…` → `+92…`.

---

## LOW

### L1. Edit replies claim success when nothing changed
`_handle_edit` replies "Updated. Here is your revised invoice" and
kind `edit_applied` even when every edit failed to match a SKU or
`apply_edits` returned zero diffs. It also ignores
`normalize_quantity`'s `unit_conflict` flag, so "make it 2" for eggs
silently assumes a unit the order path would have asked about.
Fix: if `diffs` is empty, say so honestly; surface unit conflicts as
a question.

### L2. Dead / noisy fields
- `result["flags"]` is initialised `[]` and never populated in any
  path (probe: sanity clarification returns `flags: []` while the
  trace carries the flag). Any API/dashboard reading result flags
  sees nothing.
- `_confirm_order` queues a `low_stock` owner item on EVERY confirm
  that leaves an item at/below threshold — no de-duplication (the
  credit gate dedups via `_open_queue_item`; this path does not).
- `_stock_check` surfaces only the FIRST out-of-stock line per
  message; a second OOS line is discovered only later, as the
  `_finalize_order` dead end.
- `pricing.substitute_diff` returns an unrounded float `total`
  (display-only today).

---

## What the fix round got right (verified, for the record)
- Natural-sentence substitute resume works for clean yes/no replies
  (Rs 1,450 → Rs 1,870 practice flow intact).
- `_finalize_order` re-runs the credit gate + stock re-check on the
  resume path; `owner_resolve` re-checks stock before confirming an
  approved credit order, so approval alone cannot drive stock
  negative on that path.
- `apply_edits` no longer invents stock on unconfirmed orders
  (stock moves only for `confirmed`).
- Urdu-script quantities/units and the confidence gate behave as
  designed; Tariq's seed record is byte-identical.

## Probe files
/tmp/reviewer_probe_r2.py, /tmp/reviewer_probe_r2b.py (ephemeral;
every result above is quoted inline so the findings stand alone).
