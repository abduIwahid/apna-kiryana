-- Apna Kiryana (HackSphere Round 2) — Supabase schema
-- Auth: Supabase Auth (email/password) for shop owners; a row in `shops`
-- is created at signup and linked by the owner's auth user id.
-- Demo-grade security for the hackathon: RLS is enabled with open
-- policies; the server uses the service role key. Harden before any
-- real-world use.

create table if not exists public.shops (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid,
  name text not null,
  owner_name text,
  phone text,
  city text,
  created_at timestamptz not null default now()
);

create table if not exists public.items (
  sku text primary key,
  name text not null,
  aliases text[] not null default '{}',
  unit text not null,
  price int not null,
  bulk_threshold int,
  bulk_price int,
  stock numeric not null default 0,
  category text,
  barcode text unique
);

-- Counter Billing (ADR-R2-016): barcode column for databases created
-- before it existed. Safe to re-run.
alter table public.items add column if not exists barcode text;
create unique index if not exists items_barcode_key
  on public.items (barcode) where barcode is not null;

create table if not exists public.customers (
  phone text primary key,
  name text not null,
  type text not null default 'household',
  credit_limit int not null default 0,
  credit_balance int not null default 0,
  usual jsonb not null default '[]',
  history jsonb not null default '[]'
);

create table if not exists public.orders (
  id bigint generated always as identity primary key,
  customer_phone text references public.customers(phone),
  status text not null default 'new',
  lines jsonb not null default '[]',
  total int not null default 0,
  version int not null default 1,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.decisions (
  id bigint generated always as identity primary key,
  kind text not null,
  payload jsonb not null default '{}',
  status text not null default 'pending',
  created_at timestamptz not null default now()
);

create table if not exists public.corrections (
  id bigint generated always as identity primary key,
  phone text,
  phrase text not null,
  sku text not null,
  created_at timestamptz not null default now()
);

alter table public.shops enable row level security;
alter table public.items enable row level security;
alter table public.customers enable row level security;
alter table public.orders enable row level security;
alter table public.decisions enable row level security;
alter table public.corrections enable row level security;

do $$
declare t text;
begin
  foreach t in array array['shops','items','customers','orders','decisions','corrections'] loop
    execute format('drop policy if exists demo_open on public.%I', t);
    execute format('create policy demo_open on public.%I for all using (true) with check (true)', t);
  end loop;
end $$;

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
