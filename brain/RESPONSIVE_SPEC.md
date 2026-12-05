# RESPONSIVE_SPEC — Accessibility & Responsiveness checklist for the frontend build

Owner: Accessibility & Responsiveness Engineer. Status: binding for the
build. Wadi's hard rule: **fluid by default** — `clamp()` sizing and
breakpoints make every surface shrink gracefully as space tightens.
Zoom is just a narrower CSS viewport; correct fluid rules handle it
with no per-zoom patches. A surface ships only when every box below
passes. When a surface cannot be machine-checked, ship the
conservative version and label it unverified.

Palette under test (approved preview palette): deep green `#0E4527`,
green `#166534`, light green `#1E7A46`, cream `#FAF5E9`, card
`#FFFDF6` / `#FFF9EA`, amber `#E8930C`, dark amber `#B45309`, gold
`#F5B83D`, muted `#7C7462`, reds `#C8432B` / `#B3261E`.
Font: Plus Jakarta Sans.

---

## 1. Width / zoom matrix (pass = no horizontal scroll, no clipped
## text, no overlap, nothing unreachable at ANY step)

Widths (CSS px): **320 · 360 · 390 · 414 · 768 · 1024 · 1280 · 1440 ·
1920**. Zoom steps at a 1440px desktop viewport: **100% · 125% ·
150% · 175% · 200%** (= effective widths 1440 · 1152 · 960 · 823 ·
720) and at 390px phone width: **150% · 200%** (= 260 · 195
effective — content must still stack, never crush).

- [ ] Every page checked at every width above, in the real build
      (not only the preview), before it is called done.
- [ ] `document.documentElement.scrollWidth <= clientWidth` at every
      step; decorative oversize layers (blurred photo backgrounds)
      live inside an `overflow:hidden` fixed wrapper and never widen
      the document.
- [ ] No fixed pixel widths on content containers; grids use
      `minmax(0, 1fr)` so tracks can shrink below their content's
      natural size; flex children that hold text get `min-width: 0`.
- [ ] Headings and hero type use `clamp()` (e.g.
      `clamp(1.6rem, 6vw, 3.2rem)`); body text never below 12px,
      primary reading text never below 14px at 320px.
- [ ] Long unbreakable strings (JSON, phone numbers, SKUs, URLs)
      wrap (`overflow-wrap:anywhere`) or scroll inside their own
      container — never push the page wider.
- [ ] Landscape phones (height < 480px): hero/landing content still
      reachable; sticky bars never cover more than ~25% of height.

## 2. Tap targets & input

- [ ] Every tappable element **≥ 44 × 44px** at every width,
      including when everything else shrinks (this floor does NOT
      scale down). Adjacent targets ≥ 8px apart.
- [ ] Nav links, board-card actions, approve/reject buttons, icon
      buttons, chips and table row actions all measured, not assumed.
- [ ] Form inputs ≥ 44px tall, font-size ≥ 16px on mobile (prevents
      iOS focus zoom), visible focus ring (see §7).
- [ ] No hover-only functionality: every hover reveal/action has a
      tap equivalent on touch.

## 3. 3D landing — mobile & motion fallbacks

- [ ] **Reduced motion:** `prefers-reduced-motion: reduce` (and a
      manual "Calm mode" toggle) replaces the scroll fly-through
      with a static composed scene (poster frame), fades instead of
      camera moves, and no auto-playing animation anywhere on the
      site. Content and order flow fully usable in this mode.
- [ ] **Quality scaling:** renderer pixel ratio capped
      (`min(devicePixelRatio, 2)` desktop, `1.5` on small screens);
      on screens ≤ 480px or low-power devices: fewer particles /
      dust motes, no real-time shadows, lower-poly shelf props.
      Frame budget: the scene must hold ~30fps on a mid-range phone;
      if the device reports `hardwareConcurrency <= 4` or
      `deviceMemory <= 4`, start in the reduced scene.
- [ ] **Shorter camera path on portrait:** at aspect < 1 the camera
      path shortens (street → door → counter, no full aisle sweep),
      FOV widens so the shop sign and door stay framed, and the
      scroll length needed is ~40% less than desktop.
- [ ] Scroll progress is reversible and never traps the user:
      content below the scene is reachable by keyboard and by
      skipping ("Skip the tour" link, ≥ 44px, visible on focus).
- [ ] Mouse parallax is additive only — the scene is complete and
      readable with no pointer (touch, keyboard, reduced motion).
- [ ] Canvas is `aria-hidden` decoration; the same information
      (shop name, what the shop does, order CTA) exists as real HTML
      text over/after the scene.
- [ ] Resize/orientation change re-frames the scene without a
      reload and without losing scroll position.

## 4. Dashboard — table & card collapse rules

- [ ] ≥ 1024px: full tables and multi-column board allowed.
- [ ] 768–1023px: board columns 4 → 2; stat strip 4 → 2; tables
      keep all columns only if every cell still fits at 13px+.
- [ ] ≤ 767px: **tables become cards** — one record per card,
      label-above-value rows, primary action pinned at card bottom,
      nothing hidden behind horizontal scrolling for the orders,
      decision queue and low-stock lists. (A wide reference table may
      scroll inside its own `.tblwrap { overflow-x: auto }` ONLY if
      a card alternative exists for the same data on the same page.)
- [ ] Decision queue cards: customer, items, amount, risk reason and
      Approve / Reject buttons all visible without scrolling the
      card; buttons ≥ 44px and never side-by-side below 360px
      (stack them).
- [ ] Stat strip: 4 → 2 → 1 columns at 768 / 380; numbers use
      `clamp()` and never truncate the currency figure.
- [ ] Sticky summary bars must not cover board content; add
      scroll-padding so anchored cards clear the bar.

## 5. Chat on small screens

- [ ] Message column max-width 100% at ≤ 480px; bubbles ≤ 88% width,
      long words and Roman Urdu / Urdu script text wrap; Urdu script
      renders RTL inside its bubble without breaking the row layout.
- [ ] Composer is one row that never wraps off-screen: input flexes
      (`min-width: 0`), photo / voice / send buttons stay ≥ 44px,
      and the composer stays visible above the on-screen keyboard
      (visualViewport-aware sticky, no content hidden behind it).
- [ ] Invoice cards inside chat scroll internally if long; the
      "changed lines" highlight is colour **plus** a text marker
      (never colour alone).
- [ ] Timestamps and status labels never overlap the bubble text at
      320px; status is text ("Confirmed", "Needs your reply"), not
      colour-only.
- [ ] Voice-note and photo buttons have text labels for screen
      readers; recording state is announced, not only shown.

## 6. Text over images — scrim rule

- [ ] Any text over a photo/3D frame sits on a **uniform scrim**
      designed for the worst crop (mobile portrait), not a
      directional gradient alone: minimum dark overlay such that the
      lightest plausible background pixel still yields ≥ 4.5:1
      against the text colour (in practice: solid deep-green panel,
      or black/green overlay ≥ 55% under white/cream text, verified
      on the actual image, brightest region).
- [ ] Blurred photo backgrounds (the market photo treatment) may sit
      behind cards, never directly behind body text without the
      scrim above.
- [ ] Test at portrait crop: the same image section checked at
      390 × 844 and 320 × 640, not only landscape.

## 7. Contrast — verified pairs (WCAG AA: 4.5:1 normal text,
## 3:1 large text ≥ 24px / 19px bold, 3:1 for UI components & focus)

Measured with the WCAG relative-luminance formula, 5 Dec 2026:

| Pair | Ratio | Verdict |
|---|---|---|
| Deep green `#0E4527` on cream `#FAF5E9` | 10.16:1 | PASS all text |
| Deep green `#0E4527` on card `#FFFDF6` | 10.86:1 | PASS all text |
| Green `#166534` on cream | 6.55:1 | PASS all text |
| Green `#166534` on card `#FFFDF6` | 7.01:1 | PASS all text |
| Cream `#FAF5E9` on deep green `#0E4527` | 10.16:1 | PASS all text |
| Cream `#FAF5E9` on green `#166534` | 6.55:1 | PASS all text |
| White on green `#166534` (primary button) | 7.13:1 | PASS |
| White on deep green `#0E4527` | 11.06:1 | PASS |
| Deep green `#0E4527` on amber `#E8930C` (button label) | 4.53:1 | PASS (use this on amber) |
| Dark amber `#B45309` on cream | 4.62:1 | PASS normal text |
| Dark amber `#B45309` on card `#FFF9EA` | 4.78:1 | PASS normal text |
| Gold `#F5B83D` on deep green `#0E4527` | 6.22:1 | PASS (decorative gold only on green) |
| Light green `#1E7A46` on cream | 4.91:1 | PASS normal text |
| Red `#B3261E` on card `#FFFDF6` | 6.42:1 | PASS normal text |
| Muted `#7C7462` on card `#FFFDF6` | 4.55:1 | PASS, barely — normal text OK |
| Muted `#7C7462` on cream `#FAF5E9` | 4.26:1 | **FLAG — large text only** (≥ 24px / 19px bold); do not use for body/caption text on cream |
| Red `#C8432B` on cream `#FAF5E9` | 4.50:1 | **FLAG — borderline**: passes AA normal by 0.00 margin; treat as large-text-only, prefer `#B3261E` for error text |
| Amber `#E8930C` on cream | 2.24:1 | **FAIL — never text** on cream |
| Amber `#E8930C` on card `#FFFDF6` | 2.40:1 | **FAIL — never text** on light cards |
| White `#FFFFFF` on amber `#E8930C` | 2.44:1 | **FAIL — never white labels on amber buttons**; use deep-green labels (4.53:1) |
| Cream `#FAF5E9` on amber `#E8930C` | 2.24:1 | **FAIL** — same rule |
| Gold `#F5B83D` on cream `#FAF5E9` | 1.63:1 | **FAIL — never gold text/marks on cream**; gold only on deep green |

Rules the build must encode:

- [ ] Amber `#E8930C` is a **fill/accent colour only** (badges,
      borders, button backgrounds with deep-green labels, chart
      marks ≥ 3:1 against their background where they carry
      meaning). Amber text on any light surface is banned; warning
      text uses dark amber `#B45309`.
- [ ] Gold `#F5B83D` appears only on deep green (sign, dark bands).
- [ ] Muted `#7C7462` on cream is reserved for large/bold labels;
      captions and secondary text on cream use deep green at
      reduced size or `#5F5947`-class darker muted (verify ≥ 4.5:1
      before use).
- [ ] Focus indicator: 2px+ outline in green `#166534` on light
      surfaces / cream on green surfaces, ≥ 3:1 against adjacent
      colours, never removed (`outline: none` only with a visible
      replacement).
- [ ] Status colours always pair with a text label or icon
      (confirmed / needs reply / owner decision / rejected).

## 8. Motion, keyboard & semantics (site-wide)

- [ ] `prefers-reduced-motion` honoured on **every** page: page
      transitions, card entrances, trace timeline slide-ins and
      dashboard animations all become instant/fade-only.
- [ ] All interactive elements reachable and operable by keyboard;
      visible focus (§7); skip-to-content link on app pages.
- [ ] Animations never block input; nothing flashes more than 3×/s.
- [ ] Images that carry information have alt text; decorative
      backgrounds `alt=""` / `aria-hidden`.
- [ ] Page language declared; Urdu-script strings wrapped with
      `lang="ur"` and `dir="auto"`.

---

## 9. Spot-check of the current previews (preview/pages/) —
## measured 5 Dec 2026, headless Chromium, 360px and 320px

Method: rendered each page at 360 × 740 and 320 × 740; FAIL =
`documentElement.scrollWidth > clientWidth` or content elements
extending past the viewport edge (content clipped/unreachable even
where `overflow-x: hidden` on `body` masks the scrollbar).

| Page | 360px | 320px | Result |
|---|---|---|---|
| admin.html | 360 = 360 | 320 = 320 | PASS |
| chat.html | 360 = 360 | 320 = 320 | PASS |
| customers.html | 360 = 360 | 320 = 320 | PASS |
| products.html | 360 = 360 | 320 = 320 | PASS |
| dashboard.html | **390 > 360** | **390 > 320** | **FAIL** |
| profile.html | **390 > 360** | **390 > 320** | **FAIL** |
| trace.html | **374 > 360** | **334 > 320** | **FAIL** |

Findings to fix in the build (the previews are the design source):

- **F1 — dashboard.html decision & stock cards overflow by ~30px.**
  `.decision` / `.stock` render 376px wide at both 360 and 320
  (inner `.cardhead` / `.dec-item` rows 334px starting off-canvas):
  flex rows inside cannot shrink below their min-content. Fix per
  §1: `min-width: 0` on flex children, wrapping action rows, and
  stacked buttons ≤ 360px (§4).
- **F2 — profile.html & trace.html blurred background image widens
  the page.** `.bg img { width: calc(100% + 48px); inset: -24px }`
  renders 432px wide and is not clipped by an `overflow: hidden`
  wrapper, pushing document width to 390. Fix per §1: fixed,
  `overflow: hidden` background wrapper (dashboard's `.bgphoto`
  has the same oversize pattern — clip it the same way).
- **F3 — profile.html column stack is 378px wide.** `.colstack` /
  `.card` exceed the viewport even after the grid collapses at
  960px — a min-content floor (form rows) keeps the column ~18px
  too wide at 360 and ~58px at 320. Fix: `minmax(0, 1fr)` tracks
  and `min-width: 0` on form fields.
- **F4 — trace.html JSON `<pre>` pushes the timeline wide.** The
  open step's `.json pre { white-space: pre }` content reaches
  757px; `.json { overflow-x: auto }` does not contain it because
  the `.tstep` flex row itself stretches (`.tstep` 336px starting
  beyond the edge). Fix: `min-width: 0` on the step body so the
  pre scrolls inside its own box (§1).
- **F5 — tap targets below the 44px floor in previews.** Chat
  `.ibtn` (photo/voice) is 42 × 42px; top nav links shrink to
  ~31px tall at ≤ 640px (`padding: 7px 9px`, 12.5px text) on
  profile/trace. Fix per §2: 44px minimum, floor does not shrink.
- **F6 — reduced motion missing on most previews.** Only
  admin.html and dashboard.html carry a
  `prefers-reduced-motion` block; chat, customers, products,
  profile, trace, both shop concepts and both mocks have none —
  including the 3D concept, whose fallback is mandatory per §3.
  The build must add it everywhere (§8).
- **F7 — chat input text is 13.5px** (`.chat-input input`), below
  the 16px mobile floor in §2 — iOS will zoom on focus. Set 16px
  on small screens.

Everything not listed above passed the 360/320 spot-check; the full
matrix in §1 remains to be run against the real build.
