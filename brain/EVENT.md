# The Event — Round 2 facts (from the official brief, 5 Dec 2026)

- Name: HackSphere, Edition 2026, inside COMBITS'26.
- Organiser: Google Developer Groups On Campus (GDG On Campus),
  COMSATS University Islamabad, Attock Campus.
- Venue: COMSATS Attock campus. Team AXIONS attends in person.
- Round 01 (4 Dec 2026): 20+ teams; flood-relief planning problem;
  AXIONS placed 7th with 88.5/100 and qualified.
- Round 02 (5 Dec 2026): Top 12 teams (list expanded from 10 after a
  three-way tie at 86.0). Problem: Multi-Input Conversational
  Ordering, Live Stock & Owner Control — a kiryana and wholesale
  store ordering system. Full problem detail in PRD.md.

## The day (Round 2)
- 10:00 AM to 1:00 PM: build window. Set up the repository, catalog
  seed, and model keys; build the system. (The brief prints
  "10:00 PM to 1:00 PM" — a typo for AM.)
- Final submission by **2:15 PM** (corrected by Wadi from the venue,
  11:28 PKT — the brief's printed 1:00–1:15 PM window is superseded).
  Push final code; submit the repo link and commit hash. No changes
  after this.
- 1:40 PM to 3:00 PM: judges visit the table — live demos, dashboard
  walkthroughs, individual Q&A.
- 3:10 PM: final result display.
- 3:30 PM: prize distribution.

Freeze note: the brief's printed times conflict (a 1:25 PM freeze in
the DQ line, a 1:00–1:15 PM submission window in the day table);
Wadi confirmed from the venue that submission runs to **2:15 PM**.
That is the binding deadline; the team still aims to be
code-complete well before it.

## How judging works
The live evaluation run: a volunteer sits with the team, verifies
`git status` is clean and `git log -1` matches the submitted commit
hash, then feeds the system an unseen test sequence:

1. A mixed-language voice note and a handwritten shopping list photo
   from existing customers, including local units (dedh, paao,
   darjan) and a "same as last time" reference.
2. An order containing an out-of-stock item requiring a substitute
   calculation, followed by a post-confirmation line edit — one
   before packing, and one after the order is marked packed.
3. A batch of risky and edge-case messages: an unrealistic household
   quantity, a duplicate message within 2 minutes, a large credit
   request from a new number, and a customer complaint.
4. Exporting the final English/Urdu PDF invoice, the WhatsApp
   confirmation, the updated stock sheet, and the daily sales &
   credit ledger.

At judging, new catalog prices, stock levels, and messages will be
supplied — the seed data in DEMO_DATA.md is for practice only.

## The judge visits
- Each team delivers a 3-minute live demo of the customer chat flow
  and the owner dashboard. No slides.
- Two judges visit separately. They inspect the generated PDF
  invoice, the ledger export, and the logs.
- One team member is drawn by lot to answer two technical questions.
  Every team member must be able to explain the architecture and the
  edge-case rules — see JUDGE_QA.md.

## Standing notes from the brief
- Any AI coding tools are permitted during the build.
- Results remain provisional until submitted repositories and commit
  hashes are verified.
- Disqualifiers: hardcoding test messages or invoices in source
  code; modifying code after the freeze; fabricating extraction or
  token logs. Full list in PRD.md.
