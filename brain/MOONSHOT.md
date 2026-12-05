# MOONSHOT — The One Differentiator (suggestion only, not built)

**Proposed by:** Moonshot agent, 5 Dec 2026.
**Status:** A suggestion for Wadi's call. Nothing here is implemented.

## The idea: the shop that orders its own stock

**Smart Restock Parchi.** Every other team will demo customers
ordering IN. Apna Kiryana also closes the loop on the way OUT:
the system watches what actually sold, predicts which items will
run out in the next 3 days, and WhatsApps the owner a ready-made,
costed supplier purchase list — a "khareed parchi" — that he
forwards to his wholesaler in one tap. No counting shelves, no
notebook, no customer ever hearing "khatam ho gaya" (it's finished).

The brief already requires low-stock *alerts*. An alert tells the
owner something is low. The parchi tells him **what to buy, how
much, and what it will cost** — the alert is where the brief ends;
the parchi is where we begin.

## Why a real kiryana owner would love it

- Stock-outs are his biggest daily loss: a customer turned away
  for one missing item often takes the whole basket elsewhere.
- Restocking today is memory + a paper parchi written at night.
  He over-buys slow items (cash stuck on a shelf) and under-buys
  fast ones (sugar, eggs, milk before the weekend).
- The parchi arrives on WhatsApp, the one app he already lives
  in, in the format he already uses with his supplier. He does
  not learn a new tool; he forwards a message.
- It is honest math, not AI magic: quantities come from his own
  sales, so he trusts it the way he trusts his own khata.

## Why no other team will have it

Every team's demo arc ends at the customer: order in, invoice
out. The supplier side is outside the brief's demo script, so
nobody builds it. It is also only possible because our engine
already keeps a real ledger and live stock — the parchi is a
consequence of the architecture, not a bolted-on trick, and that
is exactly what a judge's technical question will surface.

## How it works on our stack (no new infrastructure)

1. **Velocity (deterministic code):** for each SKU, sum quantities
   sold from `store["ledger"]` / confirmed orders over a rolling
   window (configurable in `data/rules.json`, e.g. 7 days) to get
   average daily demand.
2. **Days of cover:** `stock / daily demand` per SKU. Any SKU at
   or below the cover threshold (default 3 days) enters the list.
   SKUs with zero recent sales are never suggested (no dead-stock
   buying); a brand-new SKU with no history is listed only when
   stock hits the existing low-stock rule.
3. **Quantity to buy:** enough to restore a target cover
   (default 7 days), rounded to the item's natural pack unit
   (dozen for eggs, kg steps for rice/sugar) — reusing the same
   unit normalisation the order engine already has.
4. **Costing:** quantities priced at current catalog prices, so
   the owner sees the estimated total before he forwards it.
5. **Delivery:** rendered as a clean bilingual (English/Urdu)
   WhatsApp text, same renderer family as `orders.render_invoice`,
   plus a card in the owner dashboard's decision queue: "Restock
   parchi ready — 4 items, est. Rs X — tap to forward."
6. **Trigger:** on demand (owner taps, or messages "parchi bhej
   do") and whenever a low-stock queue item is created. No cron,
   no scheduler, no new service.

Models are not involved in the numbers at all — Groq is only the
optional path if the owner *asks* for it in free language. That
keeps it inside the house law: models read language, code does
math.

## Honest build cost

- Core module (`engine/restock.py`: velocity, cover, quantities,
  costing): **~30 minutes** for one engineer — the ledger, stock
  and unit code it needs already exist and are tested.
- Renderer + owner-queue card data: **~15 minutes** (invoice
  renderer pattern, queue item type `restock_parchi`).
- Tests (fixture store with known sales velocity; zero-history
  SKU excluded; rounding to pack units): **~15 minutes**.
- Dashboard card wiring in the frontend: **~10 minutes** if the
  dashboard is already reading the owner queue.
- **Total: roughly 60–75 minutes**, one engineer, no new keys,
  no new tables (the queue item rides the existing Supabase
  decisions/queue shape), zero added model cost.

Honest risks: with only seed data, velocity is thin — the demo
must run the practice sequence first so the ledger has real sales
to reason from (the demo already does this). If the judges swap
in a fresh catalog with no sales history, the parchi correctly
falls back to the low-stock rule and says so, rather than
inventing demand. It must never fabricate a sales history.

## The 20-second judge pitch

> "Every team here takes orders. Apna Kiryana also protects the
> shelf. It watches what sold, predicts what will finish in the
> next three days, and WhatsApps the owner a ready-to-forward
> supplier parchi, costed in rupees, so his shop never has to
> tell a customer 'khatam ho gaya' again."

## Where it lands in the demo (30 seconds, no script change)

After the daily summary beat: open the decision queue, show the
restock parchi card (items, quantities, estimated total), tap to
show the WhatsApp text. One line: "The owner forwards this to
his wholesaler. The shelf refills itself."
