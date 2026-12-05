# Apna Kiryana — WhatsApp webhook service

Standalone Vercel Python service (project: apna-kiryana-wa, root = this
folder). Receives Meta WhatsApp Cloud API webhooks and the Twilio
sandbox fallback, and records one row per inbound message in the
Supabase `whatsapp_events` table. See `brain/WHATSAPP_ENDPOINT.md` in
the repo root for the live URLs and the env vars to set.
