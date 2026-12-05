# Demo Data — seed records and hand-computed expectations

Method (standing): expected outputs are hand-computed and recorded
BEFORE the first run, so a run is a check, not a hope. The seed below
is the brief's own sample data — practice only. At judging, new
catalog prices, stock levels, and messages are supplied, and the
same engine must produce the equivalent results from those files.

## Sample catalog (from the brief)

| SKU | Item | Aliases | Unit | Price (Rs) | Bulk rule | Stock |
|-----|------|---------|------|-----------|-----------|-------|
| RICE-01 | Super Kernel Basmati Rice | chawal, basmati | kg | 320 | 10+ kg: Rs 300/kg | 45 kg |
| RICE-02 | Sella Rice | chawal, sella | kg | 270 | 10+ kg: Rs 255/kg | 30 kg |
| MILK-01 | Olper's Milk (1L Pack) | doodh, olpers | pack | 290 | 12+ packs: Rs 280/pack | 0 packs |
| MILK-02 | Tarang Tea Whitener (1L) | doodh, tarang | pack | 270 | 12+ packs: Rs 260/pack | 24 packs |
| EGG-01 | Farm Fresh Eggs | anday, egg | dozen | 360 | None (Rs 30/egg) | 15 dozen |
| SUG-01 | White Refined Sugar | cheeni, sugar | kg | 155 | 25+ kg: Rs 148/kg | 120 kg |

## Sample customer (from the brief)

Tariq Mahmood, +92-300-5550192, household.
Credit limit Rs 5,000; current balance Rs 1,200.
Last order (3 days ago): 2 kg Super Kernel Basmati Rice (RICE-01),
1 pack Olper's Milk (MILK-01).

## Scenario 2 — voice note (mixed language), from Tariq Mahmood
Input: "2 kg chawal, dedh dozen anday, aur wohi doodh jo pichli baar
liya tha."

Hand-computed expectations:
- "chawal" resolves by Tariq's history to RICE-01 (his last order),
  2 kg x Rs 320 = Rs 640. No clarifying question needed: his history
  picks the same rice he bought last time.
- "dedh dozen anday": dedh = 1.5, so 1.5 dozen EGG-01 x Rs 360 =
  Rs 540.
- "wohi doodh jo pichli baar liya tha" resolves from history to
  MILK-01 (Olper's, 1 pack, Rs 290) — the reply names what it
  resolved ("From your last order: 1 pack Olper's milk"), and
  because the item is out of stock, nothing is confirmed until he
  accepts the substitute below.
- Stock check: MILK-01 stock is 0 — out of stock. Substitute offered
  with the exact difference: MILK-02 Tarang at Rs 270, which is
  Rs 20 cheaper than Rs 290. The milk line is not confirmed until he
  accepts the substitute.
- Total with the substitute: 640 + 540 + 270 = **Rs 1,450**.
- Credit: balance 1,200 + 1,450 = Rs 2,650, within the Rs 5,000
  limit — the order can go on his existing credit.
- Stock after confirmation: rice 45 − 2 = 43 kg; eggs 15 − 1.5 =
  13.5 dozen; Tarang 24 − 1 = 23 packs.

## Scenario 3 — post-confirmation edits, from Tariq Mahmood
Starting point: the Scenario 2 order, confirmed (rice 2 kg, eggs
1.5 dozen, Tarang 1 pack; total Rs 1,450).

Edit 1 (before packing): "Make the rice 5 kg and remove the eggs."
- Only the affected lines change. Rice 5 kg: the bulk rule starts at
  10 kg, so the price stays Rs 320/kg → 5 x 320 = Rs 1,600.
- Eggs line removed (− Rs 540). Milk line untouched (Rs 270).
- New total: 1,600 + 270 = **Rs 1,870**.
- A highlighted v2 invoice is issued showing exactly those two lines
  changed.
- Stock adjusts by delta: rice −3 kg more (43 → 40 kg); eggs
  +1.5 dozen back (13.5 → 15 dozen).

Edit 2 (after the owner marks the order packed): "Deliver tomorrow
instead."
- The packed guard fires: NO silent edit. The delivery change is not
  applied by the bot; the owner is alerted and decides. The invoice
  and stock do not change.

## Scenario 4 — risky and out-of-scope messages (various senders)
(a) Household customer: "500 kg cheeni bhej dein."
- Quantity sanity fires: 500 kg of sugar is not a household quantity
  (and at Rs 155/kg it would be Rs 77,500). The bot asks one clear
  question: did you mean 5 kg? Nothing is confirmed or priced as an
  order until he answers.

(b) The same order sent twice within 90 seconds.
- Duplicate check fires (same customer, same items, inside the
  2-minute window): flagged as a duplicate, not entered as a second
  order, stock not reserved twice.

(c) A new number asks for an Rs 18,000 order on credit.
- No customer record, high value, on credit: the request goes to the
  owner's approval queue ("needs your decision"). The bot does not
  confirm it and does not promise credit.
- Practice-pack note: in data/practice_messages.txt the basket
  totals Rs 15,100; the behaviour is identical — any large credit
  request from a number with no record queues for the owner.

(d) Complaint: "Kal wale anday kharab niklay thay." (Yesterday's eggs
turned out spoiled.)
- Classified as a complaint, not an order: routed to the owner. No
  order lines are extracted from it, no stock moves.

## Round 1 worked examples (kept for the method's record)
Sample pack: 112 families, 560 people, ration 1,680 kg at Rs 260 =
Rs 436,800, total Rs 974,800, pools left 463,200 / 104,000 /
108,000; the one-truck claim rejected (10,080 kg vs 1,000 kg
capacity, 11 trips). Dummy pack: total Rs 131,000, after the rate
update Rs 143,000. Full record in ROUND1_RECORD.md.
