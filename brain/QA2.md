# QA2 — Independent verification vs DEMO_DATA.md (second bench)

Run: 5 Dec 2026, QA Tester (second bench). Method: the real engine
(`engine.process_message`) driven by the tests' deterministic fixture
extractor, a FRESH store per case, expectations hand-computed from
brain/DEMO_DATA.md BEFORE the run. No engine code was modified.
Bulk full-flow orders (10 kg chawal / 25 kg cheeni) used the same
injectable-extractor seam with fixtures in the identical shape.

## Case 1 — Voice order Rs 1,450, edit Rs 1,870, invoice v2 markers — PASS

Tariq Mahmood (+92-300-5550192), fresh store.

| Check | Expected (DEMO_DATA) | Actual | Verdict |
|---|---|---|---|
| Step 1 kind | substitute offered, milk unconfirmed | `substitute_offer` | PASS |
| Step 1 reply | last-time milk resolved from history; Tarang Rs 270, Rs 20 cheaper than Rs 290 | "From your last order: 1 pack Olper's Milk (1L Pack). Olper's Milk (1L Pack) is out of stock. Tarang Tea Whitener (1L) is Rs 20 cheaper (Rs 270 vs Rs 290 per pack). OK?" | PASS (wording differs from DEMO_DATA's scripted line; behaviour identical) |
| Step 2 kind / total | confirmed, Rs 1,450 | `confirmed`, total 1450 | PASS |
| Step 2 lines | RICE-01 2 kg @320 = 640; EGG-01 1.5 dozen @360 = 540; MILK-02 1 @270 = 270 | exactly those three lines and values | PASS |
| Stock after confirm | rice 43, eggs 13.5, Tarang 23 | RICE-01 43, EGG-01 13.5, MILK-02 23 | PASS |
| Step 3 kind / version / total | edit applied, invoice v2, Rs 1,870 | `edit_applied`, version 2, total 1870 | PASS |
| Diffs | exactly rice qty_changed + eggs removed | `qty_changed` RICE-01 (2→5, Rs 640→1600), `removed` EGG-01 (was Rs 540); milk untouched | PASS |
| Stock after edit | rice 40, eggs back to 15 | RICE-01 40, EGG-01 15, MILK-02 23 | PASS |
| Invoice v2 `*` markers | `*` on changed lines only | Listing: rice line ends `*`; Tarang line has NO `*`; removed eggs appear only in "Changes in v2:" (`* Farm Fresh Eggs removed (was Rs 540)`); header `(v2)`; `TOTAL: Rs 1870` | PASS |

## Case 2 — Bulk pricing — PASS

| Check | Expected | Actual | Verdict |
|---|---|---|---|
| RICE-01 x10 (price_line) | Rs 300/kg, bulk | unit_price 300, line_total 3000, bulk_applied True | PASS |
| RICE-01 x9 (boundary) | Rs 320/kg, no bulk | unit_price 320, line_total 2880, bulk False | PASS |
| SUG-01 x25 (price_line) | Rs 148/kg, bulk | unit_price 148, line_total 3700, bulk_applied True | PASS |
| SUG-01 x24 (boundary) | Rs 155/kg, no bulk | unit_price 155, line_total 3720, bulk False | PASS |
| Full flow: Tariq orders 10 kg chawal | confirmed at bulk price | `confirmed`, total 3000, line @300 bulk_applied True, RICE-01 stock 45 → 35 | PASS |
| Full flow: Tariq orders 25 kg cheeni | confirmed at bulk price | `confirmed`, total 3700, line @148 bulk_applied True | PASS |

## Case 3 — daily_summary after the practice sequence — FAIL

The 8 practice steps (data/practice_messages.txt, 30 s spacing) all
behaved as the suite expects: substitute_offer → confirmed 1450 →
edit_applied 1870 → clarification → confirmed 875 → duplicate →
owner_approval_pending 15100 → routed. The failures are in what
`daily_summary` reports afterwards.

Hand-computed expectations: 2 confirmed sales; gross = final billed
totals 1,870 (Tariq v2) + 875 (Bilal) = **Rs 2,745**; Tariq's credit
balance per DEMO_DATA Scenario 2 = 1,200 + 1,450 = **Rs 2,650**, so
total outstanding = seed sum 124,900 + 1,450 = **Rs 126,350**.

Actual `daily_summary`: `{'orders': 2, 'revenue': 2325,
'credit_outstanding': 124900, 'open_owner_items': 2}`

| Check | Expected | Actual | Verdict |
|---|---|---|---|
| Orders count | 2 confirmed sales (NEW2's Rs 15,100 order is `pending_owner`, correctly not a sale) | 2 | PASS |
| Gross (revenue) | Rs 2,745 (final totals) | Rs 2,325 | **FAIL** |
| Tariq's credit balance | Rs 2,650 | Rs 1,200 (unchanged from seed) | **FAIL** |
| Outstanding credit (all customers) | Rs 126,350 | Rs 124,900 (exactly the seed sum; nothing moved) | **FAIL** |
| Open owner items | 2 (credit_approval + complaint) | 2 | PASS |

Root causes (both in how confirmation/edits write money state):
1. **Revenue understates edits.** The ledger entry for Tariq's order
   was written at confirmation with the v1 total (Rs 1,450).
   `orders.apply_edits` updates the order total to Rs 1,870 but never
   writes a ledger adjustment, so `daily_summary` revenue stays
   Rs 420 short (2,325 vs 2,745).
2. **Tariq's balance never moves.** The practice fixture marks his
   order `payment: "cash"`, so `_confirm_order` adds nothing to his
   balance; DEMO_DATA's Rs 2,650 hand-computation assumes the order
   goes on his existing credit. With the fixture as-is the balance
   stays at the seed Rs 1,200 and total outstanding stays at the seed
   Rs 124,900. Knock-on of the same gap as (1): even on a credit
   order, an edit would not adjust `credit_balance` — `apply_edits`
   touches neither the ledger nor credit balances.

## Case 4 — Bilingual invoice: credit balance + bulk labels — PASS

Tariq's confirmed 10 kg rice order, `render_invoice(order, customer,
"both")` with the real customer record:

| Check | Actual | Verdict |
|---|---|---|
| English + Urdu sections | `INVOICE ORD-0001 (v1)` and `رسید ORD-0001 (v1)` both present | PASS |
| Bulk label | line reads `10 x kg Super Kernel Basmati Rice @ Rs 300 (bulk price) = Rs 3000` in BOTH halves | PASS |
| Credit balance (EN) | `Credit balance: Rs 1200 of Rs 5000 limit` | PASS |
| Credit balance (UR) | `ادھار بیلنس: Rs 1200 of Rs 5000 limit` | PASS |
| Total | `TOTAL: Rs 3000` / `کل رقم: Rs 3000` | PASS |

Note: the balance shown (Rs 1,200) faithfully renders the customer
record — it is Tariq's seed balance because his orders in these
fixtures are cash. The 1,200-vs-2,650 discrepancy is Case 3's
finding, not a rendering defect.

## Summary

- Case 1 (voice order + edit + invoice markers): PASS
- Case 2 (bulk pricing): PASS
- Case 3 (daily_summary after practice sequence): **FAIL** — revenue
  Rs 2,325 vs expected Rs 2,745 (edits never adjust the ledger);
  Tariq's balance Rs 1,200 vs expected Rs 2,650 and outstanding
  Rs 124,900 vs Rs 126,350 (fixture order is cash, and edits never
  adjust credit balances either).
- Case 4 (bilingual invoice contents): PASS
