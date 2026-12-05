# Deployment & Mechanics

## GitHub
- Round 2 repo: github.com/abduIwahid/apna-kiryana (public, MIT;
  renamed from hacksphere-r2 on 5 Dec 2026 — same repo, old name
  redirects).
- Work lands on `main` only (Wadi's standing rule: no branches/PRs).
- Pushes from the sandbox go through the Git Data API helper and are
  verified by blob SHA read-back; Wadi pulls on his laptop.
- Round 1 repo stays untouched as the Round 1 record (tag round-01).

## Vercel (when the Round 2 site is built)
- The Vercel project is named `apna-kiryana` (created as
  `hacksphere-r2`, renamed 5 Dec 2026), imported from the repo,
  framework Next.js, root ./ — pushes to main auto-redeploy.
  Production domain: apna-kiryana.vercel.app; the old
  hacksphere-r2.vercel.app remains an alias on the same project.
- Set GROQ_API_KEY (Production) at project creation if the site runs
  the engine live. The key value comes from Wadi's laptop .env; it is
  never in chat and never in the repo (only .env.example).
- Always share the main *.vercel.app alias; per-deployment URLs sit
  behind Vercel SSO and will not open for judges.

## Laptop (Wadi's, at the venue)
- Clone of hacksphere-r2; `git pull` before the run; `git status`
  clean; `git log -1` equals the submitted hash.
- The engine reads its key from a local .env (GROQ_API_KEY) that
  Wadi placed himself; Muse never sees the value.
- Outputs to upload live in the engine's output folder (Round 1:
  relief-system/output/plan.json + trace.txt).

## Fallbacks
- If a service is down, the demo must not depend on it: the CLI run
  is the primary path; the website renders the last verified plan
  data even with no live key.
- Groq free-tier rate limits bite on rapid back-to-back calls; space
  calls (the engine already paces and backs off on 429).
