-- Username/password accounts and favorites for Sõidab.
-- Run the complete file in Supabase SQL Editor.

create extension if not exists pgcrypto with schema extensions;

create table if not exists public.soidab_users (
  id uuid primary key default gen_random_uuid(),
  username text not null,
  username_key text not null unique,
  password_hash text not null,
  failed_logins integer not null default 0,
  locked_until timestamptz,
  created_at timestamptz not null default now()
);

create table if not exists public.soidab_sessions (
  token_hash text primary key,
  user_id uuid not null references public.soidab_users(id) on delete cascade,
  expires_at timestamptz not null,
  created_at timestamptz not null default now()
);
create index if not exists soidab_sessions_expiry_idx on public.soidab_sessions(expires_at);

create table if not exists public.soidab_favorites (
  user_id uuid not null references public.soidab_users(id) on delete cascade,
  stop_id text not null,
  name text not null,
  lat double precision not null check (lat between -90 and 90),
  lon double precision not null check (lon between -180 and 180),
  code text,
  description text,
  created_at timestamptz not null default now(),
  primary key (user_id, stop_id)
);

alter table public.soidab_users enable row level security;
alter table public.soidab_sessions enable row level security;
alter table public.soidab_favorites enable row level security;
revoke all on table public.soidab_users, public.soidab_sessions, public.soidab_favorites from public, anon, authenticated;

create or replace function public.soidab_register(p_username text, p_password text)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_username text := btrim(coalesce(p_username, ''));
  v_user_id uuid;
  v_token text;
begin
  if v_username !~ '^[A-Za-z0-9_]{3,24}$' then
    return jsonb_build_object('error', 'Kasutajanimi peab olema 3–24 märki: tähed, numbrid või alakriips.');
  end if;
  if p_password is null or pg_catalog.octet_length(p_password) < 8 or pg_catalog.octet_length(p_password) > 72 then
    return jsonb_build_object('error', 'Parool peab olema 8–72 UTF-8 baiti pikk.');
  end if;

  insert into public.soidab_users(username, username_key, password_hash)
  values(v_username, pg_catalog.lower(v_username), extensions.crypt(p_password, extensions.gen_salt('bf', 12)))
  on conflict (username_key) do nothing
  returning id into v_user_id;

  if v_user_id is null then
    return jsonb_build_object('error', 'See kasutajanimi on juba kasutusel.');
  end if;

  v_token := pg_catalog.replace(pg_catalog.gen_random_uuid()::text || pg_catalog.gen_random_uuid()::text, '-', '');
  insert into public.soidab_sessions(token_hash, user_id, expires_at)
  values(pg_catalog.encode(extensions.digest(v_token, 'sha256'), 'hex'), v_user_id, now() + interval '30 days');
  return jsonb_build_object('token', v_token, 'user', jsonb_build_object('id', v_user_id, 'username', v_username));
end;
$$;

create or replace function public.soidab_login(p_username text, p_password text)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_user public.soidab_users%rowtype;
  v_username text := pg_catalog.lower(btrim(coalesce(p_username, '')));
  v_token text;
begin
  if p_password is null or pg_catalog.octet_length(p_password) > 72 then
    return jsonb_build_object('error', 'Kasutajanimi või parool on vale.');
  end if;

  select * into v_user
  from public.soidab_users
  where username_key = v_username
  for update;

  if not found then
    return jsonb_build_object('error', 'Kasutajanimi või parool on vale.');
  end if;
  if v_user.locked_until is not null and v_user.locked_until > now() then
    return jsonb_build_object('error', 'Liiga palju valesid katseid. Proovi mõne minuti pärast uuesti.');
  end if;
  if extensions.crypt(p_password, v_user.password_hash) <> v_user.password_hash then
    if v_user.failed_logins >= 4 then
      update public.soidab_users set failed_logins = 0, locked_until = now() + interval '10 minutes' where id = v_user.id;
    else
      update public.soidab_users set failed_logins = failed_logins + 1 where id = v_user.id;
    end if;
    return jsonb_build_object('error', 'Kasutajanimi või parool on vale.');
  end if;

  update public.soidab_users set failed_logins = 0, locked_until = null where id = v_user.id;
  delete from public.soidab_sessions where user_id = v_user.id and expires_at <= now();
  v_token := pg_catalog.replace(pg_catalog.gen_random_uuid()::text || pg_catalog.gen_random_uuid()::text, '-', '');
  insert into public.soidab_sessions(token_hash, user_id, expires_at)
  values(pg_catalog.encode(extensions.digest(v_token, 'sha256'), 'hex'), v_user.id, now() + interval '30 days');
  return jsonb_build_object('token', v_token, 'user', jsonb_build_object('id', v_user.id, 'username', v_user.username));
end;
$$;

create or replace function public.soidab_me(p_token text)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_user record;
begin
  if p_token is null or pg_catalog.length(p_token) <> 64 then
    return jsonb_build_object('error', 'Logi sisse.');
  end if;
  select u.id, u.username into v_user
  from public.soidab_sessions s
  join public.soidab_users u on u.id = s.user_id
  where s.token_hash = pg_catalog.encode(extensions.digest(p_token, 'sha256'), 'hex')
    and s.expires_at > now();
  if not found then return jsonb_build_object('error', 'Logi sisse.'); end if;
  return jsonb_build_object('user', jsonb_build_object('id', v_user.id, 'username', v_user.username));
end;
$$;

create or replace function public.soidab_logout(p_token text)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
begin
  if p_token is not null and pg_catalog.length(p_token) = 64 then
    delete from public.soidab_sessions
    where token_hash = pg_catalog.encode(extensions.digest(p_token, 'sha256'), 'hex');
  end if;
  return jsonb_build_object('ok', true);
end;
$$;

create or replace function public.soidab_favorites(p_token text)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_user_id uuid;
  v_favorites jsonb;
begin
  select user_id into v_user_id from public.soidab_sessions
  where token_hash = pg_catalog.encode(extensions.digest(coalesce(p_token, ''), 'sha256'), 'hex')
    and expires_at > now();
  if v_user_id is null then return jsonb_build_object('error', 'Logi sisse.'); end if;
  select coalesce(pg_catalog.jsonb_agg(
    jsonb_build_object('id', stop_id, 'name', name, 'lat', lat, 'lon', lon, 'code', code, 'desc', description)
    order by created_at, name
  ), '[]'::jsonb) into v_favorites
  from public.soidab_favorites where user_id = v_user_id;
  return jsonb_build_object('favorites', v_favorites);
end;
$$;

create or replace function public.soidab_favorite_upsert(p_token text, p_favorite jsonb)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_user_id uuid;
  v_stop_id text;
  v_name text;
  v_lat double precision;
  v_lon double precision;
begin
  select user_id into v_user_id from public.soidab_sessions
  where token_hash = pg_catalog.encode(extensions.digest(coalesce(p_token, ''), 'sha256'), 'hex')
    and expires_at > now();
  if v_user_id is null then return jsonb_build_object('error', 'Logi sisse.'); end if;
  if pg_catalog.jsonb_typeof(p_favorite) is distinct from 'object' then
    return jsonb_build_object('error', 'Peatuse andmed on vigased.');
  end if;

  v_stop_id := pg_catalog.left(coalesce(p_favorite->>'id', ''), 200);
  v_name := pg_catalog.left(coalesce(p_favorite->>'name', ''), 200);
  begin
    v_lat := (p_favorite->>'lat')::double precision;
    v_lon := (p_favorite->>'lon')::double precision;
  exception when others then
    return jsonb_build_object('error', 'Peatuse koordinaadid on vigased.');
  end;
  if v_stop_id = '' or v_name = '' or v_lat is null or v_lon is null
    or v_lat not between -90 and 90 or v_lon not between -180 and 180 then
    return jsonb_build_object('error', 'Peatuse andmed on vigased.');
  end if;

  insert into public.soidab_favorites(user_id, stop_id, name, lat, lon, code, description)
  values(v_user_id, v_stop_id, v_name, v_lat, v_lon,
    nullif(pg_catalog.left(coalesce(p_favorite->>'code', ''), 80), ''),
    nullif(pg_catalog.left(coalesce(p_favorite->>'desc', ''), 300), ''))
  on conflict (user_id, stop_id) do update set
    name = excluded.name, lat = excluded.lat, lon = excluded.lon,
    code = excluded.code, description = excluded.description;
  return jsonb_build_object('ok', true);
end;
$$;

create or replace function public.soidab_favorite_delete(p_token text, p_stop_id text)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_user_id uuid;
begin
  select user_id into v_user_id from public.soidab_sessions
  where token_hash = pg_catalog.encode(extensions.digest(coalesce(p_token, ''), 'sha256'), 'hex')
    and expires_at > now();
  if v_user_id is null then return jsonb_build_object('error', 'Logi sisse.'); end if;
  if p_stop_id is null or p_stop_id = '' then
    return jsonb_build_object('error', 'Peatuse ID puudub.');
  end if;
  delete from public.soidab_favorites where user_id = v_user_id and stop_id = pg_catalog.left(p_stop_id, 200);
  return jsonb_build_object('ok', true);
end;
$$;

revoke execute on function public.soidab_register(text, text) from public, anon, authenticated;
revoke execute on function public.soidab_login(text, text) from public, anon, authenticated;
revoke execute on function public.soidab_me(text) from public, anon, authenticated;
revoke execute on function public.soidab_logout(text) from public, anon, authenticated;
revoke execute on function public.soidab_favorites(text) from public, anon, authenticated;
revoke execute on function public.soidab_favorite_upsert(text, jsonb) from public, anon, authenticated;
revoke execute on function public.soidab_favorite_delete(text, text) from public, anon, authenticated;

grant execute on function public.soidab_register(text, text) to anon, authenticated;
grant execute on function public.soidab_login(text, text) to anon, authenticated;
grant execute on function public.soidab_me(text) to anon, authenticated;
grant execute on function public.soidab_logout(text) to anon, authenticated;
grant execute on function public.soidab_favorites(text) to anon, authenticated;
grant execute on function public.soidab_favorite_upsert(text, jsonb) to anon, authenticated;
grant execute on function public.soidab_favorite_delete(text, text) to anon, authenticated;
