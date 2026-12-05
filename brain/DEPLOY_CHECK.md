# Deploy-Readiness Check — hacksphere-r2 (DevOps, 5 Dec 2026)

Vercel project: **hacksphere-r2**, id `prj_hnXAxkqWxHVokrUwEYgwUaTKRIrc`,
team `team_MMXLOo6ugZsrpD4JCZPDXN8U`, linked to GitHub repo
`abduIwahid/hacksphere-r2`. Public face once deployed:
`https://hacksphere-r2.vercel.app` (the per-deployment
*-abdu1wahid URLs are SSO-protected — never share those).

## What a deploy of the CURRENT repo produces

Nothing usable. Verified by inspection (5 Dec, ~12:45 PKT):

- No `package.json`, no `next.config.*`, no `app/` or `pages/`,
  no `api/`, no `vercel.json` anywhere in the repo.
- Vercel therefore detects **no framework**. A push today deploys
  (at best) a static file dump of the repo tree: `/` returns 404
  (there is no root `index.html`), and only raw paths such as
  `/preview/mock.html` would resolve. No build runs, no engine is
  reachable, no app exists.
- The engine itself is deployable as-is: `engine/` + `run.py` are
  **pure Python standard library** (json, os, re, sys, time,
  urllib, uuid, base64, difflib — verified from imports), so the
  API functions need **no `requirements.txt`**.

## Must-add list for a successful deploy (the frontend build)

1. **`package.json` at repo root** — name, `dev`/`build`/`start`
   scripts, dependencies `next`, `react`, `react-dom` (plus
   whatever the approved design needs, e.g. Tailwind, GSAP /
   animejs, three). Root directory of the Vercel project stays
   `./` (repo root); framework preset becomes Next.js
   automatically once `package.json` lands.
2. **`next.config.js`** (or `.mjs`) at root — defaults are fine;
   add config only if the 3D landing needs it (e.g. transpile
   packages for a 3D/animation library).
3. **App source** — `app/` (App Router) with the routes: landing
   (3D shop entrance), login, signup, customer chat, owner
   dashboard, trace view. This is the held frontend build.
4. **`api/*.py` Python serverless functions** — at minimum
   `api/run.py` (engine calls from the site, Round 1 pattern) and
   `api/whatsapp.py` (the friend's WhatsApp webhook: GET verify +
   POST receive). Two bundling rules:
   - The functions must be able to import the engine and read
     `data/*.json` at runtime. Either make each function
     self-contained (Round 1 pattern: engine copy inside the
     function file) **or** ship a `vercel.json` `functions` entry
     with `includeFiles` covering `engine/**` and `data/**`.
   - `data/state.json` is gitignored and serverless filesystems
     are ephemeral — persistence is the browser-held store
     (ADR-R2-010) and Supabase (ADR-R2-012), never the FS.
5. **`vercel.json` (only the functions block is needed)** —
   raise `maxDuration` for the API functions (model calls —
   extraction, Whisper, vision — can exceed the default function
   timeout; set 60s) and the `includeFiles` from item 4 if the
   shared-engine route is chosen. No rewrites/headers needed.
6. **Environment variables on the Vercel project** (names only;
   values are set in the dashboard, never in the repo):
   - `GROQ_API_KEY` — engine models (Wadi reports this is set).
   - `NEXT_PUBLIC_SUPABASE_URL`
   - `NEXT_PUBLIC_SUPABASE_ANON_KEY`
   - `SUPABASE_SERVICE_ROLE_KEY`
     (the three Supabase vars are auto-injected when the database
     is created from the Vercel Storage tab.)
   - `WHATSAPP_VERIFY_TOKEN`, `WHATSAPP_TOKEN`,
     `WHATSAPP_PHONE_ID` — for the friend's WhatsApp integration.
7. **Post-deploy live check** (standing pre-ship gate): open
   `https://hacksphere-r2.vercel.app`, run the practice sequence
   through the site, confirm the numbers match the CLI
   (Rs 1,450 → Rs 1,870) before calling anything done.

## Non-blocking nit

`.env.example`'s comment still names llama-4-scout as the vision
model; the engine default is now `qwen/qwen3.8-27b`
(ADR-R2-013). Doc fix only — no deploy impact.

## Bottom line

Deploy infrastructure is ready (project, repo link, Supabase,
env-var plan). The deploy is blocked on exactly one thing: the
held frontend build adding items 1–5 above. Until then, every
push deploys a file dump with a 404 at `/`.
