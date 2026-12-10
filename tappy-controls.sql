-- Tapsolutely: Tappy time limit, "chores first", the weekly Tappy report and the family board
-- Paste this whole file into Supabase -> SQL Editor -> New query -> Run.
-- Run kids-play.sql first. Safe to run more than once. It only ADDS tables and functions;
-- it does not change any existing table or function.

-- 1) Family settings for Tappy, set by grown-ups
create table if not exists public.family_tappy (
  household_id uuid primary key references public.households(id) on delete cascade,
  minutes int not null default 0 check (minutes between 0 and 240),   -- 0 = no daily limit
  chores_first boolean not null default false,                          -- Tappy unlocks after the first chore of the day
  updated_at timestamptz not null default now()
);

-- 2) What each kid did with Tappy each day (minutes played and care counts)
create table if not exists public.kid_tappy_days (
  kid_id uuid not null references public.kids(id) on delete cascade,
  household_id uuid not null references public.households(id) on delete cascade,
  day date not null,
  minutes int not null default 0,
  feeds int not null default 0,
  baths int not null default 0,
  games int not null default 0,
  naps int not null default 0,
  updated_at timestamptz not null default now(),
  primary key (kid_id, day)
);
create index if not exists kid_tappy_days_house_day on public.kid_tappy_days (household_id, day);

alter table public.family_tappy enable row level security;
alter table public.kid_tappy_days enable row level security;

-- Kid side -----------------------------------------------------------------

create or replace function public.kid_tappy_state(p_token text, p_tz text default 'UTC')
returns jsonb language plpgsql security definer set search_path = public as $$
declare v jsonb; k uuid; h uuid; d date; z text := public._tz(p_tz); ft public.family_tappy; used int; fam jsonb;
begin
  v := public._kid_ctx(p_token); k := (v->'kid'->>'id')::uuid;
  select household_id into h from public.kids where id = k;
  d := (now() at time zone z)::date;
  select * into ft from public.family_tappy where household_id = h;
  select minutes into used from public.kid_tappy_days where kid_id = k and day = d;
  select coalesce(jsonb_agg(jsonb_build_object(
      'name', kk.name, 'color', kk.color, 'me', kk.id = k,
      'stars_week', coalesce((select sum(s.stars) from public.chore_subs s
                               where s.kid_id = kk.id and s.status = 'approved' and s.reviewed_at >= now() - interval '7 days'), 0),
      'chores_week', (select count(*) from public.chore_subs s where s.kid_id = kk.id and s.created_at >= now() - interval '7 days'),
      'xp', coalesce((select kp.game_xp from public.kid_play kp where kp.kid_id = kk.id), 0)
    ) order by kk.created_at), '[]'::jsonb) into fam
  from public.kids kk where kk.household_id = h;
  return jsonb_build_object(
    'minutes', coalesce(ft.minutes, 0),
    'chores_first', coalesce(ft.chores_first, false),
    'used', coalesce(used, 0),
    'sent_today', (select count(*) from public.chore_subs where kid_id = k and (created_at at time zone z)::date = d),
    'family', fam);
end $$;

-- Adds to today's totals. Each call can add at most 30 minutes, and a day tops out at 24 hours.
create or replace function public.kid_tappy_log(p_token text, p_tz text, p_minutes int, p_feeds int, p_baths int, p_games int, p_naps int)
returns jsonb language plpgsql security definer set search_path = public as $$
declare v jsonb; k uuid; h uuid; d date; z text := public._tz(p_tz); m int;
begin
  v := public._kid_ctx(p_token); k := (v->'kid'->>'id')::uuid;
  select household_id into h from public.kids where id = k;
  d := (now() at time zone z)::date;
  insert into public.kid_tappy_days (kid_id, household_id, day, minutes, feeds, baths, games, naps)
  values (k, h, d, greatest(0, least(30, coalesce(p_minutes, 0))), greatest(0, least(50, coalesce(p_feeds, 0))),
          greatest(0, least(50, coalesce(p_baths, 0))), greatest(0, least(50, coalesce(p_games, 0))), greatest(0, least(50, coalesce(p_naps, 0))))
  on conflict (kid_id, day) do update set
    minutes = least(1440, public.kid_tappy_days.minutes + excluded.minutes),
    feeds = least(500, public.kid_tappy_days.feeds + excluded.feeds),
    baths = least(500, public.kid_tappy_days.baths + excluded.baths),
    games = least(500, public.kid_tappy_days.games + excluded.games),
    naps = least(500, public.kid_tappy_days.naps + excluded.naps),
    updated_at = now()
  returning minutes into m;
  return jsonb_build_object('used', m);
end $$;

-- Parent side --------------------------------------------------------------

create or replace function public.family_tappy_get(p_household uuid, p_tz text default 'UTC')
returns jsonb language plpgsql security definer set search_path = public as $$
declare ft public.family_tappy; z text := public._tz(p_tz); d date; kids jsonb;
begin
  if not public.is_member(p_household) then raise exception 'Not allowed'; end if;
  select * into ft from public.family_tappy where household_id = p_household;
  d := (now() at time zone z)::date;
  select coalesce(jsonb_agg(jsonb_build_object(
      'id', kk.id, 'name', kk.name, 'color', kk.color,
      'days', (select jsonb_agg(jsonb_build_object(
                 'day', dd::date,
                 'minutes', coalesce(t.minutes, 0), 'feeds', coalesce(t.feeds, 0), 'baths', coalesce(t.baths, 0),
                 'games', coalesce(t.games, 0), 'naps', coalesce(t.naps, 0),
                 'chores', (select count(*) from public.chore_subs s where s.kid_id = kk.id and (s.created_at at time zone z)::date = dd::date),
                 'approved', (select count(*) from public.chore_subs s where s.kid_id = kk.id and s.status = 'approved' and (s.created_at at time zone z)::date = dd::date)
               ) order by dd)
               from generate_series((d - 6)::timestamp, d::timestamp, interval '1 day') dd
               left join public.kid_tappy_days t on t.kid_id = kk.id and t.day = dd::date)
    ) order by kk.created_at), '[]'::jsonb) into kids
  from public.kids kk where kk.household_id = p_household;
  return jsonb_build_object('minutes', coalesce(ft.minutes, 0), 'chores_first', coalesce(ft.chores_first, false), 'kids', kids);
end $$;

create or replace function public.family_tappy_save(p_household uuid, p_minutes int, p_chores_first boolean, p_tz text default 'UTC')
returns jsonb language plpgsql security definer set search_path = public as $$
begin
  if not exists (select 1 from public.members where household_id = p_household and user_id = auth.uid() and role in ('owner','adult')) then
    raise exception 'Only grown-ups can change this'; end if;
  insert into public.family_tappy (household_id, minutes, chores_first, updated_at)
  values (p_household, greatest(0, least(240, coalesce(p_minutes, 0))), coalesce(p_chores_first, false), now())
  on conflict (household_id) do update set
    minutes = excluded.minutes, chores_first = excluded.chores_first, updated_at = now();
  return public.family_tappy_get(p_household, p_tz);
end $$;

-- Who may call what
grant execute on function public.kid_tappy_state(text, text) to anon, authenticated;
grant execute on function public.kid_tappy_log(text, text, int, int, int, int, int) to anon, authenticated;
grant execute on function public.family_tappy_get(uuid, text) to authenticated;
grant execute on function public.family_tappy_save(uuid, int, boolean, text) to authenticated;
