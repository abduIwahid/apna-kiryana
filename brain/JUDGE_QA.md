# Judge Q&A — Round 2 bank

The answering member is drawn by lot and two judges ask separately,
so every member drills this bank, not only the lead.

## The 3-minute demo structure (no slides)
chat flow first, then the dashboard — the same order the judges
test in:
- 0:00–0:30 — the problem: a kiryana store takes messy WhatsApp
  orders (text, voice, photos of handwritten lists) and loses money
  on stock, credit, and mistakes. Our system takes the order, checks
  stock and credit, and gives the owner one-tap control.
- 0:30–1:30 — customer chat flow, live: send the mixed-language
  order ("2 kg chawal, dedh dozen anday, aur wohi doodh jo pichli
  baar liya tha"). Show the structured extraction, the "same as last
  time" resolution, and the out-of-stock substitute offer with the
  exact Rs 20 difference.
- 1:30–2:15 — an edit and a risk: edit the confirmed order (rice to
  5 kg, eggs removed) and show the highlighted v2 invoice; then send
  the 500 kg sugar message and show the one-question clarification.
- 2:15–3:00 — owner dashboard: the orders board, the decision queue
  (the new number's large credit request waiting for one-tap
  approval), low-stock alert, and the outputs the engine produces —
  the bilingual invoice and the daily sales and credit summary.
  Close on the trace view: every step and token logged.

## Core answers

**What does the model do, and what does code do?**
Models do language only: Whisper transcribes voice notes, a vision
model reads list photos, and an extraction model turns text into
JSON (item, quantity, unit, brand, confidence). Everything with
money or stock — matching, pricing, bulk discounts, credit limits,
risk checks — is deterministic code over data files. A model can
misread a word; it cannot misprice an invoice.

**How do dedh, paao and darjan work?**
They are extracted as written and normalized in code from a unit
table: dedh = 1.5, paao = 250 g, darjan = 12. The model never does
this arithmetic, so the conversion is identical every time and the
trace shows both the word and the normalized value.

**How does "same as last time" resolve?**
From the customer's record: his last order and usual brands are
data. The system resolves the reference and names what it found in
the reply ("From your last order: 2 kg Super Kernel Basmati Rice"),
so the resolution is always visible, never silent. If the resolved
item is out of stock, nothing is confirmed until he accepts the
substitute — that is the confirmation step in the demo flow.

**"Chawal" matches two rices. How do you pick?**
Candidates are ranked by the customer's own purchase history first.
If the top candidates cost the same, we proceed and log the pick. If
the choice changes the price, we ask — one clear question. That rule
comes straight from the brief: ask only when the choice changes
price, and never guess on money-affecting details.

**How is the substitute price difference calculated?**
In code, from the catalog file: Olper's is Rs 290, Tarang is
Rs 270, the difference is Rs 20, and the offer says exactly that.
Stock is checked before confirmation, so an out-of-stock item is
never confirmed and then apologised for.

**A customer edits an order after it is packed. What happens?**
Nothing silent. The packed status is a hard gate in code: the edit
request becomes an alert in the owner's queue, and the owner
decides. Before packing, edits are applied to the affected lines
only, stock adjusts by the delta, and a highlighted v2 invoice
shows exactly what changed.

**How do you catch the 500 kg sugar order?**
Quantity sanity is a code check against the customer's profile: a
household ordering 500 kg of sugar fails it. The bot asks one
question — "That is 500 kg, did you mean 5 kg?" — and confirms
nothing until he answers. A wholesale customer with that history
would pass the same check; the rule reads the profile, not the
number alone.

**How do duplicates work?**
Same customer, same items, within 2 minutes: the second message is
flagged as a duplicate and does not create a second order or reserve
stock twice. The window and the comparison are in the trace.

**A new number asks for Rs 18,000 on credit. Why doesn't the bot
just take the order?**
Because credit is a money decision. A number with no customer record
has no credit limit, so a high-value credit request goes to the
owner's approval queue. The owner taps approve or reject; the bot
never promises credit on its own.

**What happens with a complaint?**
It is classified as a complaint, not an order, and routed to the
owner. No items are extracted from it and no stock moves. The same
routing covers general questions and anything out of scope.

**What if the model mis-extracts an item or a quantity?**
Three defences. The extraction carries a confidence per line, and
low confidence triggers a clarifying question instead of a guess.
Anything money-affecting is confirmed with the customer before it is
final. And the owner can correct any line in one tap — the
correction is written back into the customer record and alias data,
so the same mistake is not repeated for that customer.

**What if the model or API fails mid-message?**
The failed call is recorded in the trace and exactly one repair call
is made with the failure named. If that also fails, the message is
held for the owner rather than guessed at, and the rest of the
system keeps working.

**Where are the test answers in your code?**
Nowhere. The catalog, customers, and messages are data files; the
code holds the extraction schema, the unit table, and generic rules
(sanity ranges, the duplicate window, the packed gate). The judging
pack — new prices, new stock, new messages — runs through the same
system by swapping files.

**Latency and tokens?**
One extraction call per message (plus transcription or OCR for
voice and photo inputs), temperature low, small fast models on Groq.
Every call's token count is in the trace, reported by the model
itself — nothing is estimated or rounded.

**Why this architecture and not one big agent?**
Because the failure modes differ. Language is fuzzy, so a model
handles it; money is exact, so code handles it. Splitting them means
every number on the invoice can be re-derived by hand from the
catalog file — which is what we invite the judges to do.
