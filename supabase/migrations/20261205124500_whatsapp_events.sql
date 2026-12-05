-- WhatsApp events feed (website Accepted/Rejected display)

create table if not exists public.whatsapp_events (
  id bigint generated always as identity primary key,
  wa_message_id text,
  phone text,
  direction text not null default 'in',
  body text,
  media_type text,
  engine_kind text,
  display_status text,
  flags jsonb not null default '[]',
  reply text,
  reply_sent boolean not null default false,
  created_at timestamptz not null default now()
);

alter table public.whatsapp_events enable row level security;
drop policy if exists demo_open on public.whatsapp_events;
create policy demo_open on public.whatsapp_events for all using (true) with check (true);
