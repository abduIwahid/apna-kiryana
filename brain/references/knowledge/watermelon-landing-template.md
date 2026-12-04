# Watermelon UI landing template — saved reference (2026-11-22)

Wadi supplied a complete dark landing-page template ("Watermelon UI")
piece by piece and ordered it kept for future projects. Verbatim code:
`~/workspace/whyrisk-landing-template/` (16 files + MANIFEST.md with the
full inventory, missing sub-dependencies, and theme tokens).

Design language worth reusing: #101010 canvas, white/10 hairline cards
with 8px corner accents, `// LABEL` mono eyebrows in a lime primary,
dot-grids + technical crosshairs, motion stagger reveals, counting
numbers, testimonial marquee, browser-mockup carousel.

Rule: reference only — never paste it into a live project unchanged;
adapt to the project's own tokens and copy (house no-exact-clones rule).
Build with it only when Wadi says so.

## WhyRisk application — 22 Nov 2026 (design + animation only)

Wadi first said save for future projects only, then corrected: the 16
files were ALSO meant for WhyRisk wherever they fit ("jidr jidr use ho
sken"). Adapted pieces shipped the same evening (commit 90227f78):
bento grid for "What it does", corner accents, `// CAPABILITIES` mono
eyebrow — all re-skinned violet/light. Deliberately NOT used:
testimonial marquee (no real testimonials — honesty rule), counting
numbers (WhyRisk's own CountUp is better), hero/nav/footer wholesale,
demo widgets whose source files never arrived.

After a full-template preview (standalone page, template's own dark +
lime), Wadi's verdict (~20:47): **design YES, template colors NO** —
"colors ye nahi, colors wo jo mai ne pehly select kia, ye just design
ke lia" — colors stay Palette A (PrimeDental violet, already live).
Added spec: "follow animation, smoothness bhi wesi hi" — the
template's motion feel (easing, staggers, reveals, marquee) must be
followed too, not just static layout.

Scope order: "just landing page nahi, full website isi ke according"
— the template system (design + animation/smoothness, Palette A
colours) applies to EVERY page and section. ROUND 1 SHIPPED LIVE
22 Nov evening: /welcome rebuilt wholesale in
frontend/src/components/landing/ (template order + motion numbers:
stagger 0.1-0.12, y 16-20, ease [0.16,1,0.3,1], rotating word 2.8s
blur-swap, marquee 42s CSS, count-ups), rails/crosshairs/dot-grids/
corner accents, `// LABEL` mono eyebrows, facts marquee (model-card
FACTS, not testimonials), self-hosted page captures in
public/landing/; site-wide square edges (ui button/input/select/card
-> rounded-none); auth pages swept + accents; GuestRiskCheck squared;
BentoCapabilities deleted. Commits eb7fb3af (captures), d1415132
(22-file push), 1a6c1b99 (deletion), f833a004 (refreshed captures).
ROUND 2 PENDING: dashboard views/sidebars + public pages
(model-card/contact/legal) detailing. Wadi's phone feel-check of
Round 1 is the pending final verdict.
