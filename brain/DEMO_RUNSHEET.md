# Demo Run-Sheet — the 3-minute live demo, minute by minute

No slides. One phone or laptop on the chat screen, the owner
dashboard open in a second tab. Every "Say" line is one breath;
do not improvise numbers — they are all on this sheet.

## Before the clock (setup, 2 minutes early)

- Reset the demo state so Tariq's order starts clean
  (`python run.py --reset` for the CLI path).
- Tab 1: customer chat. Tab 2: owner dashboard, orders board.
- The practice messages are in `data/practice_messages.txt`;
  keep it open in a text editor for copy-paste, in this order:
  Tariq's order, the substitute accept, the rice edit, the
  500 kg sugar message, the duplicate, the new number's credit
  request.
- Phone brightness up, notifications off. Water. Breathe.

## The run

### 0:00–0:25 — The problem

- **Screen:** chat, empty conversation with the shop.
- **Say:** "A kiryana store takes orders on WhatsApp — text,
  voice notes, photos of handwritten lists — and loses money on
  stock, credit and mistakes. This system takes the order,
  checks stock and credit, and leaves every money decision
  with the owner."

### 0:25–0:50 — Extraction (criterion 1)

- **Action:** send Tariq's message: "2 kg chawal, dedh dozen
  anday, aur wohi doodh jo pichli baar liya tha." Open the
  extracted JSON / trace panel.
- **Say:** "One message, three languages mixed. The model only
  reads: here is the structured extraction — item, quantity,
  unit, confidence. Dedh became 1.5 in code, from a unit table,
  not by the model."

### 0:50–1:10 — Memory (criterion 2)

- **Action:** point at the resolved lines: chawal picked as
  Super Kernel Basmati; the milk line resolved to "last time:
  1 pack Olper's."
- **Say:** "Chawal matches more than one rice, so history
  ranks it — Tariq buys Super Kernel. 'The same milk as last
  time' resolved from his record, and the system confirms it
  with him before ordering. It never silently re-orders."

### 1:10–1:30 — Stock and the substitute (criterion 3)

- **Action:** show the substitute offer on screen; then send
  the accept: "Han, Tarang hi laga dein." Show the confirmed
  order, total Rs 1,450.
- **Say:** "Olper's stock is zero, checked before confirming,
  so the order is never confirmed and then apologised for.
  Tarang is offered at Rs 270 — exactly Rs 20 cheaper, priced
  in code from the catalog. He accepts; total Rs 1,450, inside
  his credit limit."

### 1:30–1:55 — The edit and invoice v2 (criterion 3)

- **Action:** send the edit: "Make the rice 5 kg and remove
  the eggs." Open invoice v2 with the changed lines
  highlighted.
- **Say:** "He edits after confirming. Only the two affected
  lines change — rice to 5 kg, eggs removed, milk untouched —
  stock adjusts by the delta, and invoice v2 highlights
  exactly what moved. New total Rs 1,870."

### 1:55–2:20 — Risk: 500 kg, then the duplicate (criterion 4)

- **Action:** send "500 kg cheeni bhej dein." Show the single
  clarifying question. Then re-send Tariq's original order
  and show the duplicate flag.
- **Say:** "A household ordering 500 kg of sugar fails a
  sanity check in code, so the bot asks one question — did
  you mean 5 kg — and confirms nothing. And the same order
  sent twice inside two minutes is flagged a duplicate: no
  second order, no stock reserved twice."

### 2:20–2:45 — Owner queue (criteria 4 and 5)

- **Action:** switch to the dashboard tab. Show the decision
  queue: the new number's Rs 18,000 credit request. Tap
  approve or reject. Point at the low-stock alert.
- **Say:** "A new number asked for Rs 18,000 on credit. No
  record means no credit limit, so the bot promised nothing —
  it is sitting here, in the owner's queue, for one tap. The
  same queue catches complaints and any edit attempted after
  an order is packed; a packed order cannot be edited
  silently."

### 2:45–3:00 — Trace close (criterion 6)

- **Action:** open the trace view for Tariq's first message.
- **Say:** "Every step is logged — the extraction, the match,
  the stock check, the risk flags, and the model's own token
  counts. Models do language; code does money. Every number
  you saw can be re-derived by hand from the data files, and
  we invite you to try."

## If a judge interrupts with a question

- Stop the clock in your head; answer from JUDGE_QA.md, then
  resume at the next beat, not where you left off.
- If the drawn member is not the lead: the lead stays silent.
  The drawn member answers; the sheet and the Q&A bank are
  written so any member can run this demo.

## Fallback — live site down (30 seconds, CLI path)

Stay calm; the CLI is the same engine, not a lesser demo.

1. (0:00) Terminal open in the repo. Say: "The site is having
   a network moment — the engine is identical, so I will run
   it directly."
2. (0:05) Run: `python run.py --reset` then
   `python run.py data/practice_messages.txt`.
3. (0:10) Scroll to Tariq's order in the output. Say: "Same
   extraction, same substitute at Rs 20 cheaper, confirmed at
   Rs 1,450 — then the edit, invoice v2, Rs 1,870."
4. (0:20) Point at the 500 kg clarification and the
   duplicate flag in the output. Say: "Risk checks fire the
   same way here — one question, nothing guessed."
5. (0:27) Close: "Models do language; code does money. The
   dashboard is a window on this same engine."

## Numbers card (memorise, do not read)

- Tariq's order: rice Rs 640 + eggs Rs 540 + Tarang Rs 270 =
  **Rs 1,450**. After the edit: **Rs 1,870**.
- Substitute difference: **Rs 20** (Olper's 290, Tarang 270).
- Tariq: limit Rs 5,000, balance was Rs 1,200, now Rs 2,650.
- Dedh = 1.5, paao = 250 g, darjan = 12. Duplicate window:
  2 minutes. Credit request in the queue: Rs 18,000.
