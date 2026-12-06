# Changelog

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
