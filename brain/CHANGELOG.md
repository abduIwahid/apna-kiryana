# Changelog

## 2026-12-06 — Counter Billing LIVE

- Shipped in commit `1e7ffe61` (29 files); Vercel production
  deployment READY. Verified live end to end: a seeded-barcode
  counter sale (Rs 580, Rs 420 change) moved MILK-02 stock 24 → 23
  and SUG-01 120 → 118 and wrote the ledger row with
  `channel: "counter"`; sale_id idempotency and the customer-role
  refusal also verified on production (12/12 live checks, 27/27
  local browser checks, 63/63 engine tests).

## 2026-12-06 — Counter Billing mode (ADR-R2-016)

- Added the Counter Billing feature note and design decisions in
  `brain/COUNTER_BILLING.md` (source: saved reference #308).
- Catalog items gain an optional shared `barcode` field; seed items
  carry shop PLU codes, and the Supabase mirror gains the column.
- Engine gains a deterministic counter module: barcode lookup,
  first-scan registration, quote with the existing bulk pricing,
  loose-goods lines by quantity or rupee amount, and an idempotent
  completion path that deducts the shared stock and writes the
  shared ledger with `channel: "counter"`.
- Owner dashboard gains a `/counter` mode: camera barcode scanning
  (BarcodeDetector with a ZXing fallback) plus manual entry,
  first-scan registration, editable bill lines, cash change, an
  exact-total payment QR from the owner's settings, the existing
  receipt/PDF view, and an optional WhatsApp bill through the Green
  API send endpoint.
