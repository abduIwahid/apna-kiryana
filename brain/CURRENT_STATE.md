# Current state

Updated 6 Dec 2026.

- WhatsApp ordering (text, voice, list photo), owner dashboard,
  decision queue, trace view and the Green API webhook service are
  built and were live-verified during Round 2.
- Counter Billing (ADR-R2-016, `brain/COUNTER_BILLING.md`) is
  built: engine counter module, API actions, `/counter` dashboard
  mode, payment settings, receipt reuse and the optional WhatsApp
  bill through the Green API send endpoint.
- Tests: 63/63 passing (47 pre-existing + 16 counter: barcode
  lookup, first-scan registration, loose goods by weight and by
  amount, bulk merging, totals, stock deduction, idempotent sale
  ids, API roles and settings). Local end-to-end browser run of the
  full counter flow passed 27/27 checks before the push.
- Remaining step: push, Vercel deploy, and the same end-to-end sale
  verified live on apna-kiryana.vercel.app.
