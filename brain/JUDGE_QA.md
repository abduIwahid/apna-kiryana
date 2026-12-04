# Judge Q&A — Round 1 bank (adapt the facts, keep the spine)

## The 3-minute demo structure (presentation was R1's biggest gap)
problem 30s → design rule 30s → live run 60s → wrong message refused
30s → numbers 30s. Every member must be able to explain the system:
in Round 1 the answering member was drawn by lot.

## Core answers (Round 1 wording; re-aim at the new problem)
**What does the model do, and what does code do?**
The model only reads: one call per message turns messy text (English
or Roman Urdu) into JSON facts, rules and claims. All arithmetic,
conflict resolution and validation are plain code, so every number
can be checked and no model call is wasted on maths.

**Why a small model on Groq?**
It handles Roman Urdu well, reports exact token usage, and is fast:
a full run took ~35 seconds against a 2-minute limit. Any model can
be swapped in via an env var; the design does not depend on it.

**How are conflicting counts resolved?**
By the pack's own rule (the NGO message said plan on the higher
count, so 112 beat 96) — and the decision is printed with its source.
Without a stated rule, the most recent value wins.

**How did you catch the wrong message?**
It is extracted as a claim, not a fact. Code computes the load
(112 x 3 kg x 30 days = 10,080 kg) against the truck's 1,000 kg
capacity from the fleet message; it breaks the capacity rule, so it
is rejected, the plan stays valid, and the trace states the rule and
the 11 trips that would be needed.

**How do restricted funds stay separate?**
Each fund is a pool tagged with allowed areas; a cost charges only a
pool that allows it. Pools are never topped up from each other; a
shortfall is reported with the priority rule (food, then medical).

**How do updates stay inside the limits?**
One reading call for the new message; code re-plans only the areas
its facts touch. Round 1 updates used 1 call and a few seconds
against a 5-call / 1-minute budget.

**What if the model returns bad JSON or the API fails?**
The call is recorded in the trace as an error and exactly one repair
call is made with the failure named. If that fails too, the message
is skipped and the plan is still produced from the rest.

**Where are the facts in your code?**
Nowhere. The pack is a data file; the code holds only the extraction
schema and generic rules (capacity, pools, supersession). The unseen
pack runs through the same command unchanged.

**What if the wrong message is not about transport?**
Claims are checked generally: moving money between donor funds
breaks the fund rule, a 12-hour shift breaks the stated 8-hour
limit, a truck on a closed road breaks the road rule. Each rejection
prints the specific rule and its source message.

**How do you know the plan is right?**
The system checks itself: 8 checks (capacity, fund separation,
weight limits, closed roads, cold chain, staff hours, count
resolution, separate sections) print PASS/FAIL after every run.

**What about a constraint type you have never seen?**
It is extracted as a fact; anything the solver cannot apply is
listed in the plan as "extracted but not applied" for the
coordinator — never silently dropped.
