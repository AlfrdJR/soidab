-- Sõidab lemmikpeatused. Käivita Supabase'i SQL Editoris.
create table if not exists public.favorites (
  user_id uuid not null references auth.users(id) on delete cascade,
  stop_id text not null,
  name text not null,
  lat double precision not null check (lat between -90 and 90),
  lon double precision not null check (lon between -180 and 180),
  code text,
  description text,
  created_at timestamptz not null default now(),
  primary key (user_id, stop_id)
);

alter table public.favorites enable row level security;
revoke all on table public.favorites from anon;
grant select, insert, update, delete on table public.favorites to authenticated;

drop policy if exists "Read own favorites" on public.favorites;
create policy "Read own favorites" on public.favorites
  for select to authenticated using ((select auth.uid()) = user_id);

drop policy if exists "Add own favorites" on public.favorites;
create policy "Add own favorites" on public.favorites
  for insert to authenticated with check ((select auth.uid()) = user_id);

drop policy if exists "Update own favorites" on public.favorites;
create policy "Update own favorites" on public.favorites
  for update to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);

drop policy if exists "Delete own favorites" on public.favorites;
create policy "Delete own favorites" on public.favorites
  for delete to authenticated using ((select auth.uid()) = user_id);

