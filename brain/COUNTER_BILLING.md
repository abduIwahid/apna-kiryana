# Counter Billing — feature note and ADR-R2-016

Status: accepted by Wadi, 6 Dec 2026 ("kro").
Source: saved reference #308, the @aiexposd "mall wali machine"
barcode-billing reel. The reel's standalone phone app becomes one
mode inside Apna Kiryana, not a second system: counter sales and
WhatsApp orders share the same catalog, stock, customers and ledger.

## Decision

Add a **Counter Billing** mode to the owner dashboard, backed by the
same deterministic engine and the same browser-held store as the
WhatsApp flow (ADR-R2-010). The site never prices a counter bill
itself: the engine quotes every draft line and completes every sale.

## Catalog and barcodes

- Every catalog item gains an optional `barcode` string. Barcode
  values are stored as strings (leading zeroes matter) and compared
  after trimming whitespace and removing internal spaces/hyphens.
- Seed items carry short shop PLU codes (`100001` to `100006`) in
  `data/catalog.json`; the Supabase mirror gains a unique nullable
  `items.barcode` column in `supabase/schema.sql` and the matching
  values in `supabase/seed.sql`.
- Scanning an unknown barcode opens first-scan registration exactly
  once: name, price, unit and the stock on the shelf. Registration
  creates SKU `BC-<barcode>` (sanitised) in the same store catalog,
  adds the item to the current bill, and every later scan resolves
  straight to it. A barcode can belong to only one SKU.

## Engine contract (`engine/counter.py`, exposed via `engine.engine`)

- `find_by_barcode(store, barcode)` — exact normalized lookup.
- `register_barcode_product(store, barcode, name, price, unit,
  stock=0, category="counter")` — validated registration.
- `quote_counter_sale(store, raw_lines)` — prices draft lines with
  `pricing.price_line`, so bulk rules apply exactly as they do to a
  WhatsApp order. Duplicate SKUs are merged before pricing, so a
  bulk threshold crossed across two scans is priced once, correctly.
- `complete_counter_sale(store, raw_lines, phone=None,
  payment="cash", cash_tendered=None, sale_id=None)` — validates
  every line and cumulative stock BEFORE mutating anything, then
  confirms through the existing `_confirm_order` path: stock is
  deducted, the ledger row is written with `channel: "counter"`,
  the order carries `channel: "counter"`, and a known customer's
  memory (`last_order`) updates exactly as for a WhatsApp order.
  A repeated `sale_id` returns the existing order without deducting
  twice. Cash records `cash_tendered` and `change_due` on the order.

## Loose goods

A loose line is added by quantity (converted through the existing
unit layer: kg, g, paao, dozen, piece, pack) or by rupee amount.
Amount lines are converted to a quantity in code from the item's
effective price (bulk price when the amount reaches the bulk
quantity), then priced by the same `price_line` rule as everything
else. The bill always shows the resulting quantity and rate, so the
amount the customer pays is the priced line total, never a guess.

## Payment

- Cash: the tendered amount is entered, change is computed in code,
  and a tender below the total cannot complete the sale.
- QR: the owner sets a payment provider (Raast, JazzCash or
  Easypaisa) and the shop's payment ID in Profile and Settings.
  The counter generates a QR for the exact bill total whose payload
  is plain text: provider, payment ID, amount and the sale
  reference. This is deliberately NOT a bank API integration and is
  labelled in settings as the shop's payment ID; any QR scanner
  shows the customer the exact ID and amount to pay.
- Payment settings live in the store (`settings.payment_provider`,
  `settings.payment_handle`) so the counter and the settings page
  read one source; the settings page also keeps its local copy in
  sync for display.

## Bill delivery

- The completed sale renders through the existing receipt view and
  print stylesheet (`app/chat/receipt.css`, `.print-target`), so
  Download PDF behaves exactly like the chat receipt.
- If the customer phone is provided and the owner ticks the
  WhatsApp option, `api/run.py` sends the invoice text through the
  documented Green API send endpoint
  (`https://apna-kiryana-wa.vercel.app/api/green/send`,
  brain/WHATSAPP_ENDPOINT.md) AFTER the sale completes. A failed or
  unconfigured send never rolls the sale back; the result reports
  `whatsapp_bill.sent` honestly and the UI says so.

## Access

Counter actions (`counter_lookup`, `counter_register`,
`counter_quote`, `counter_sale`, `settings_update`) are shop-team
actions: owner and staff may run them, customers are refused in
`api/run.py`, and `/counter` joins the owner/staff route list.

## Scanning

The counter page uses the device camera with the native
`BarcodeDetector` API where the browser provides it, and the
maintained `@zxing/browser` reader as the fallback. Manual barcode
entry is always available. A successful scan plays the beep
(WebAudio), flashes the bill, and de-duplicates the same code for
2.5 seconds so one pass in front of the camera is one line.
