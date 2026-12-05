# COMPONENTS — build-ready inventory for the Next.js frontend

Status: PREVIEW STAGE. The build is held on Wadi's order; this file is
the contract the build starts from, so no design or data decision is
re-litigated at build time. Sources of truth: `preview/shop-concept.html`
(2.5D landing), `preview/shop3d-concept.html` (3D landing),
`preview/mock-auth.html`, `preview/pages/*.html` (dashboard, chat,
customers, products, profile, admin, trace), `brain/DEPLOY_CHECK.md`
(deploy shape), `engine/ENGINE.md` (engine contract).

Stack (DEPLOY_CHECK items 1–5): Next.js App Router at repo root,
`api/run.py` + `api/whatsapp.py` Python functions (engine imported via
`vercel.json` `includeFiles` for `engine/**` + `data/**`, or the
self-contained Round 1 copy — pick ONE at build start; includeFiles
preferred so the website and CLI can never drift), `maxDuration: 60`
on both functions, no `requirements.txt` (engine is stdlib-only).

---

## 1. Design tokens (shared, from the previews — do not re-derive)

### Palette
| Token | Value | Use |
|---|---|---|
| `--green-deep` | `#0E4527` | Primary brand surface, nav, headings on cream |
| `--green` | `#166534` | Primary actions, confirmed states |
| `--green-dark` | `#14532D` | Hover/pressed on green |
| `--green-tint` | `#EAF4EC` | Soft green fills, ok chips |
| `--amber` | `#E8930C` | Accent: prices, highlights, the one different element |
| `--amber-deep` | `#B45309` | Amber text on light |
| `--amber-tint` | `#FCF0D8` | Amber fills, v2/changed chips |
| `--cream` | `#FAF5E9` | Page background |
| `--paper` | `#FFFDF6` | Card surface |
| `--ink` | `#22301F` | Body text (auth mock uses `#26231C`; standardise on `#22301F`) |
| `--muted` | `#7C7462` | Secondary text |
| `--line` | `#EAE1CB` | Borders, hairlines |
| `--red` | `#B3261E` | Risk, out-of-stock, reject |
| `--red-tint` | `#FBEAE8` | Risk fills |

Real-photo backgrounds only (market photo pattern: `bgphoto` +
`bgshade`/`bgveil` overlay), never framed pictures; no faces in
general imagery (standing imagery rule).

### Type
Plus Jakarta Sans (self-hosted woff2, weights 500/600/700/800 —
`preview/pjs-*.woff2`), fallback `system-ui, sans-serif`. Fluid
`clamp()` sizes for every heading and large element; nothing fixed
that can crowd at 320px or at high zoom.

### Radii / shadows
Cards 14–18px, inputs/buttons 10–13px, chips/pills 999px.
`--shadow: 0 2px 10px rgba(34,48,31,.06)`;
`--shadow-lift: 0 14px 30px rgba(14,69,39,.16)` (hover lift, modals).

### Motion (one system everywhere — consistency sweep rule)
- **Rise-in:** `.rise` — opacity 0 → 1, translateY(22px) → 0,
  `0.65–0.7s cubic-bezier(.22,.8,.32,1)`, stagger via
  `animation-delay: calc(var(--d) * 90ms)`. Every card, page head
  and board column uses it; nothing invents its own entrance.
- **Chat messages:** `msgin .5s cubic-bezier(.2,.9,.3,1.2)` (slight
  overshoot is for message pops only).
- **Hovers/controls:** `transform/box-shadow/background .2–.35s`;
  primary targets ≥44px tall (Fitts floor, never shrinks).
- **Idle life:** `bob 7s ease-in-out infinite` (stickers, lantern),
  `pulse 1.8s` (live dot), typing dots `tp 1.1s`, awning sway `3.2s`.
- **Scroll/parallax smoothing (lerp, NO spring, NO overshoot —
  Wadi's standing preference):** 2.5D concept parallax factor
  `0.06` per frame toward target; 3D concept camera damp `0.05`
  (per-axis 0.02–0.09), scroll-progress damp `0.08`. Port these
  constants, do not retune by feel at build time.
- **3D landing (ADR-R2-015):** Three.js scene lazy-loaded, scroll
  scrubs the camera street → door → interior; Anime.js onScroll
  (playback-progress + smooth sync), stagger for shelf reveals,
  scramble for the sign. Reduced-motion and low-power fallbacks:
  static poster (`preview/shop-poster.png` / `shop3d-poster.png`)
  plus the 2.5D concept. Mobile gets the reduced scene (Scope
  portrait variant), never a blocked page.

### Responsive law (standing, non-negotiable)
Fluid by construction; every surface passes the width/zoom matrix
320/360/390/414/768/1024/1280/1440/1920 + zoom steps before it is
called done. No horizontal overflow, no clipped text, no overlap.

---

## 2. The api/run.py contract (chat + dashboard bind to this)

Round 1 pattern, browser-held store (ADR-R2-010): the browser owns
the store JSON, sends it with every call, and persists the returned
store (localStorage + Supabase mirror). The server is stateless;
the serverless filesystem is never used for state.

```
POST /api/run.py
Content-Type: application/json

{ "action": "message" | "audio" | "image" | "owner_resolve"
          | "correction" | "summary" | "reset",
  "store":  { ...engine store, ENGINE.md shape... } | null,
  "phone":  "+92-300-5550192",            // message/audio/image
  "message": "2 kg chawal, ...",          // action=message
  "media":  "<base64>", "filename": "note.ogg",   // audio/image
  "queue_id": "Q-001", "approve": true,   // owner_resolve
  "raw_term": "chawal", "sku": "RICE-02"  // correction
}

200 ->
{ "result": { "kind": "confirmed|clarification|substitute_offer|
                     duplicate|routed|edit_applied|edit_blocked|
                     owner_approval_pending|over_limit|error",
              "reply": "customer-facing text",
              "order": { ... } | null,
              "flags": [...], "owner_items": [...],
              "trace": { "steps": [...], "tokens": {...},
                         "flags": [...] } },
  "store":  { ...updated store... },
  "summary": { ... }   // only for action=summary (daily_summary)
}
```

Rules:
- `store: null` + `action: "reset"` (or first call) → server builds
  the seed store from `data/*.json` and returns it.
- No key configured → engine raises `GroqUnavailable`; the function
  returns `kind: "error"` with the safe reply, never an invented
  result, never a 500 the UI cannot render.
- `api/whatsapp.py` is the friend's webhook (GET verify, POST
  receive, signature-validated per brain/SECURITY.md S2); it calls
  the same engine entry points and writes one row per event to
  Supabase `whatsapp_events`, which is what `WhatsAppFeed` reads.
- Keys (`GROQ_API_KEY`, service role, WhatsApp tokens) are
  server-only env vars — never `NEXT_PUBLIC_*`, never in a response.

---

## 3. Component tree

```
app/
  layout.tsx            AppShell
  page.tsx              Landing3D            (/)
  login/page.tsx        AuthForms (login)    ┐ preview/mock-auth.html
  signup/page.tsx       AuthForms (signup)   ┘
  chat/page.tsx         ChatThread           (/chat)
  dashboard/page.tsx    Dashboard            (/dashboard)
  customers/page.tsx    CustomersGrid        (/customers)
  customers/[phone]/    CustomerProfile      (slide-over on desktop)
  products/page.tsx     ProductsGrid         (/products)
  profile/page.tsx      OwnerProfile         (/profile)
  admin/page.tsx        AdminPanels          (/admin)
  trace/page.tsx        TraceTimeline        (/trace)
```

### AppShell / Nav
- **From:** every `preview/pages/*.html` header (`brand`, `logo`,
  `navinner`/`nav-in`, `links`, `livepill`/`livechip`).
- **Contents:** logo mark + "Apna Kiryana", links (Dashboard, Chat,
  Customers, Products, Trace, Admin), owner avatar → `/profile`,
  LIVE pill (pulsing dot) when the WhatsApp feed has events today.
- **Data:** static + Supabase `shops` (shop name); live pill count
  from Supabase `whatsapp_events` (today). No engine call.
- **Notes:** sticky, cream/paper surface, active link = green pill.
  Mobile: links collapse behind one menu button; ≥44px targets.

### Landing3D  (`/`)
- **From:** `shop3d-concept.html` (primary) + `shop-concept.html`
  (2.5D fallback) + COPY_PACK §1–2 (copy is PROPOSED — build uses
  only the headline option Wadi approves).
- **Sections in flow:** hero storefront (sign scramble-in, scroll
  hint) → door push-in ("Welcome in.") → interior: shelves strip
  (live prices), how-it-works 3 steps, memory, safety, owner
  control, closing line + footer.
- **Data:** shelf prices/stock = Supabase `items` (read at load;
  static seed JSON as offline fallback). Everything else static.
- **Notes:** the ONLY 3D surface (ADR-R2-015). Poster fallback for
  reduced motion. Copy components: `Eyebrow`, `SectionHead`,
  `StepCard`, `ShelfCard` shared with ProductsGrid visuals.

### AuthForms  (`/login`, `/signup`)
- **From:** `mock-auth.html` (`authcard`, `field`, `input`, `eye`,
  `remember`, `hintchip`, split photo pane).
- **Data:** Supabase Auth (email/phone + password); profile row in
  Supabase `shops` on signup (shop name, city, owner name).
- **Notes:** demo hint chip (0300 1234567 / kiryana123) is a
  PREVIEW-ONLY design hint — SECURITY.md S4: never implement it as
  a hardcoded account; the real demo login is a seeded Supabase
  Auth user. Errors are plain one-liners (COPY_PACK §5).

### ChatThread + message cards  (`/chat`)
- **From:** `pages/chat.html` (`chat card`, `chat-head`, `bubble in/
  out`, `chip ok/oos/v2/ai`, `ecard`, `orow changed`, `creditline`,
  `flowstep`, typing `dots`, `chat-input` with mic/photo/send
  `ibtn`s, example chips).
- **Components:** `ChatThread`, `MsgBubble` (in = customer, out =
  shop), `OrderCard` (invoice lines, changed lines starred, total,
  version chip v1/v2, credit-balance line), `StatusChip`
  (confirmed / out of stock / needs answer / owner decision),
  `FlowSteps` (Read → Matched → Stock checked → Confirmed),
  `Composer` (text + voice hold + photo attach), `ExampleChips`
  (COPY_PACK §3, proposal until approved).
- **Data:** `POST /api/run.py` — text → `action:"message"`, voice
  note → `action:"audio"` (base64), list photo → `action:"image"`.
  Render `result.reply` as the shop bubble, `result.order` as an
  OrderCard, `result.flags` as chips; keep `result.trace` for the
  "View trace" link into TraceTimeline for that message. Store is
  round-tripped per §2.
- **Notes:** one question at a time is the engine's law; the UI
  never stacks questions. Urdu/Roman Urdu render as-is (RTL not
  required for chat bubbles; Urdu script messages align right).

### OrdersBoard  (dashboard centre)
- **From:** `pages/dashboard.html` (`board card`, `cols`, `col`,
  `ocard`, `riskchip`, stat strip with `countup`, `meter`).
- **Components:** `StatStrip` (orders today, revenue, credit
  outstanding, open owner items — from `action:"summary"`),
  `OrdersBoard` with 4 columns (New, Needs clarification, Packed,
  Delivered), `OrderMiniCard` (customer, total, version, risk
  chip), `LowStockList` (badge `low`/`oos`, restock button).
- **Data:** orders + summary from the browser-held store
  (`store.orders`, `store.ledger` via daily_summary), mirrored to
  Supabase `orders` for the multi-device view. Status moves
  (confirmed → packed → delivered) are owner taps in the UI; they
  update the store + mirror. The ENGINE does not own lifecycle
  transitions (known gap, brain/AZ_CHECK) — the board does.
- **Notes:** column changes animate with the shared rise/hover
  system; no drag library needed for the demo, tap-to-move is
  acceptable and safer.

### DecisionQueue  (dashboard right rail)
- **From:** `dashboard.html` (`decision card`, `dec-item`, `dec-av`,
  `dec-btns`, `btn-approve`/`btn-reject`).
- **Components:** `DecisionQueue`, `DecisionItem` (avatar initial,
  type label, detail, linked order total, Approve / Reject /
  Correct buttons), `CorrectionPicker` (SKU select shown on
  Correct).
- **Data:** `store.owner_queue` (types: credit_approval,
  credit_over_limit, complaint, customer_message,
  packed_edit_attempt, low_stock, out_of_stock) mirrored to
  Supabase `decisions`. Approve/Reject → `action:"owner_resolve"`;
  Correct → `action:"correction"` (persists into future matching).
- **Notes:** this queue is a scored surface (Risk 20) — every item
  must show WHY it is there (flag detail from the trace), not just
  that it exists.

### WhatsAppFeed  (dashboard left rail)
- **From:** `dashboard.html` (`feed card`, `feed-item`, status
  dots).
- **Components:** `WhatsAppFeed`, `FeedItem` (time, phone, message
  preview, status label, reason line).
- **Data:** Supabase `whatsapp_events` ONLY (written by the
  friend's webhook; the in-app chat does not write here). Status
  labels are exactly COPY_PACK §4: Accepted / Rejected (reason
  recorded) / Needs reply / Owner decision — mapped from
  `display_status`; engine `kind` maps: confirmed→Accepted,
  error/routed-with-reason→Rejected, clarification→Needs reply,
  owner_approval_pending/over_limit→Owner decision.
- **Notes:** realtime via Supabase subscription if free-tier
  allows, else 15s poll — decide at build, invisible to the demo
  either way. Empty state: "No WhatsApp messages yet today."

### CustomersGrid + CustomerProfile  (`/customers`)
- **From:** `pages/customers.html` (`grid`, `card profile`,
  `search`, filter `chips`, `balrow`, `meter` credit bar, `usual`,
  `lastlines`, `tag`) and the profile panel inside it (`pf-head`,
  `pf-block`, `tl` order timeline with `lr changed/removed`).
- **Components:** `CustomersGrid`, `CustomerCard` (avatar, name,
  type tag household/dhaba/hotel/bakery/wholesale, balance vs
  limit meter, usual SKUs, last order lines), `CustomerProfile`
  (header, credit block, usual brands, order history timeline with
  v1→v2 diffs), `CustomerSearch` + type filter chips.
- **Data:** Supabase `customers` (seeded from `data/customers.json`;
  `history` column carries `last_order`). Live balances during a
  demo session come from the browser-held store and win over the
  DB copy. Phone keys: store uses digits-only, DB keeps the
  dashed form — convert at the boundary (DB_SYNC §7).
- **Notes:** over-limit customers get the red meter + `hot` tag;
  search is forgiving (Postel) — name, phone suffix, or SKU of a
  usual item all match.

### ProductsGrid + filters  (`/products`)
- **From:** `pages/products.html` (`grid`, `card detail`, `chips`
  category filters, `sku`, `aliases`, `pricerow`, `bulk`, `stock`,
  `meter`, `spark`, detail panel `dgrid`/`dfact`).
- **Components:** `ProductsGrid`, `ProductCard` (name, SKU,
  aliases incl. Urdu, price + bulk price rule, stock meter,
  low/oos badge), `CategoryFilters` (All, Rice, Dairy, Eggs,
  Sugar — from catalog categories, never hardcoded),
  `ProductDetail` (facts grid: unit, bulk threshold, stock,
  correction aliases learned).
- **Data:** Supabase `items` (seed = `data/catalog.json`, upsert
  keeps bulk rules — seed fixed 5 Dec) with the browser-held
  store's `catalog` as the live stock source during a session.
- **Notes:** stock edits happen in AdminPanels, not here; this
  page is read + filter. Filter re-flow uses the shared motion
  system (items rise, no layout library).

### OwnerProfile  (`/profile`)
- **From:** `pages/profile.html` (`card owner`, `bigavatar`,
  `ownerstats`, `ostat`, `field`/`inp`, `switchrow`/`sw`, `seg`,
  `btn-save`/`btn-out`, connection rows `conn`).
- **Components:** `OwnerProfile`, `ShopSettingsForm` (shop name,
  city, owner name, phone), `ConnectionRow` (Supabase, Groq,
  WhatsApp — status dot only, never a key value), `PrefsToggles`.
- **Data:** Supabase Auth user + `shops` row. Connection status =
  server-side presence checks via `api/run.py` health action or
  env presence endpoint — names/status only (SECURITY.md S3).

### AdminPanels  (`/admin`)
- **From:** `pages/admin.html` (`catalog card` editable table with
  `cellinput stock`, `rules card` with `rule` rows, `member` +
  `role` staff list, `shopbanner`, `danger card`, `kvgrid`).
- **Components:** `CatalogEditor` (inline stock/price cells,
  add-item), `RulesEditor` (duplicate window, sanity limits,
  low-stock threshold — writes the `rules` shape from
  `data/rules.json`), `TeamPanel` (owner/staff roles, invite),
  `CorrectionsList` (learned term → SKU pairs, delete),
  `DangerZone` (reset demo data = `action:"reset"` + reseed).
- **Data:** Supabase `items` / `customers` / `corrections` for
  persistence; rules + catalog edits also refresh the
  browser-held store so the engine sees them in the same session.
- **Notes:** admin is owner-only (Supabase Auth role check);
  every destructive action confirms inline first.

### TraceTimeline  (`/trace`)
- **From:** `pages/trace.html` (`timeline`, `tstep`/`tstep amber/
  open`, `tdot`, `thead`/`tbody`, `flags` with `flag ok/info`,
  `jsonwrap`/`json`, `tok` token chips, `ring`, summary cards
  `sumcard`).
- **Components:** `TraceTimeline`, `TraceStep` (step name, detail,
  duration), `FlagChip`, `JsonViewer` (extraction JSON, read-only,
  collapsible), `TokenMeter` (prompt/completion/total per
  message), `TraceSummary` (per-message totals, model names).
- **Data:** `result.trace` returned by every `api/run.py` call,
  accumulated in the browser-held store (`store` traces, cap 200,
  engine-side). NO Supabase table exists for traces (DB_SYNC gap)
  — session-local is correct for the demo; do not invent a table
  at build time.
- **Notes:** this page answers the brief's traceability rule —
  pipeline steps, extracted JSON, risk flags, token counts, model
  names, all inspectable. Default view: latest message, steps
  open; JSON collapsed.

---

## 4. Shared primitives (build once, used everywhere)

`Card` (paper, radius 16, `--shadow`, rise-in) · `Chip` (ok / oos /
v2 / ai / risk variants) · `Meter` (stock + credit, green → amber →
red) · `Avatar` (initial letter, green/amber/slate) · `Sticker`
(absolute decorative SVG, bob animation, mouse-parallax at the
0.06 lerp — landing + auth + empty states only, never on data
tables) · `BgPhoto` (photo + shade/veil overlay pair) ·
`EmptyState` · `SkeletonRow` (Doherty: feedback < 400ms while the
API call runs — chat shows typing dots, board shows skeletons).

## 5. Build order (when Wadi gives the final)

1. Tokens + primitives + AppShell (one push, verified on the
   width/zoom matrix).
2. `api/run.py` + store round-trip + ChatThread (the scored core).
3. Dashboard (StatStrip, OrdersBoard, DecisionQueue, WhatsAppFeed).
4. Customers, Products, Profile, Admin, Trace.
5. Landing3D last (highest risk, sheddable per PM_PLAN: the 2.5D
   concept ships if 3D threatens the freeze).
6. Live-verify the practice sequence on the deployed site
   (Rs 1,450 → Rs 1,870) before anything is called done.
