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
- Shipped 6 Dec 2026: commit `1e7ffe61150384d5d6e85b80c26e92843111c211`
  (29 files, file list verified via the GitHub API), Vercel
  deployment `dpl_TsYTAuB1f4wEwshn63q5gvnfgFjK` READY on production.
- Live verification (6 Dec 2026): the full counter flow was run
  against the production API — seeded barcode 100004 (Tarang) plus
  Rs 310 of sugar by amount completed as ORD-0001 for Rs 580 with
  Rs 420 change; MILK-02 stock 24 → 23 and SUG-01 120 → 118 in the
  returned store; the ledger row carries `channel: "counter"`;
  Tariq's customer memory updated; a repeated sale_id did not
  deduct twice; a customer-role sale was refused. 12/12 live checks
  passed, on top of the 27/27 local browser checks of the same
  build (scan, loose goods, registration, QR, receipt).
- WhatsApp bill: the send path is wired through the documented
  Green API endpoint, which is live and answering validation
  exactly as documented. No real WhatsApp bill was sent during
  verification (no test message to a real number); the first real
  send happens when the owner completes a counter sale with the
  option ticked and a customer phone entered.
