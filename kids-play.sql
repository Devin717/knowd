-- Tapsolutely: kids' games, Tappy, daily bonus and family team goal
-- Paste this whole file into Supabase -> SQL Editor -> New query -> Run.
-- Safe to run more than once. It only ADDS new tables and functions;
-- it does not change any existing table or function.

-- 1) Family settings set by parents
create table if not exists public.family_play (
  household_id uuid primary key references public.households(id) on delete cascade,
  game_star_limit int not null default 2 check (game_star_limit between 0 and 10),
  daily_bonus int not null default 0 check (daily_bonus between 0 and 20),
  goal_name text check (goal_name is null or char_length(goal_name) between 1 and 40),
  goal_stars int check (goal_stars is null or goal_stars between 1 and 10000),
  goal_since timestamptz,
  updated_at timestamptz not null default now()
);

-- 2) Each kid's buddy (Tappy) outfit and XP from games
create table if not exists public.kid_play (
  kid_id uuid primary key references public.kids(id) on delete cascade,
  outfit text not null default 'none',
  game_xp int not null default 0,
  updated_at timestamptz not null default now()
);

-- 3) Every game played
create table if not exists public.kid_games (
  id uuid primary key default gen_random_uuid(),
  kid_id uuid not null references public.kids(id) on delete cascade,
  household_id uuid not null references public.households(id) on delete cascade,
  game text not null,
  won boolean not null default false,
  star boolean not null default false,
  day date not null,
  created_at timestamptz not null default now()
);
create index if not exists kid_games_kid_day on public.kid_games (kid_id, day);

-- 4) Daily bonus stars already paid out
create table if not exists public.kid_bonus (
  kid_id uuid not null references public.kids(id) on delete cascade,
  day date not null,
  stars int not null,
  created_at timestamptz not null default now(),
  primary key (kid_id, day)
);

-- Nobody reads these tables directly; everything goes through the functions below.
alter table public.family_play enable row level security;
alter table public.kid_play enable row level security;
alter table public.kid_games enable row level security;
alter table public.kid_bonus enable row level security;

-- Helpers ------------------------------------------------------------------

-- Who is this kid? Re-uses the app's existing kid sign-in check (kid_state).
create or replace function public._kid_ctx(p_token text)
returns jsonb language plpgsql security definer set search_path = public as $$
declare t text; v jsonb;
begin
  select format_type(p.proargtypes[0], null) into t
    from pg_proc p where p.proname = 'kid_state' and p.pronamespace = 'public'::regnamespace limit 1;
  if t is null then raise exception 'kid_state function not found'; end if;
  execute format('select to_jsonb(public.kid_state(%L::%s))', p_token, t) into v;
  if v is null or (v->'kid'->>'id') is null then raise exception 'KID_SIGNED_OUT'; end if;
  return v;
end $$;

create or replace function public._tz(p_tz text)
returns text language sql stable as $$
  select coalesce((select name from pg_timezone_names where name = p_tz limit 1), 'UTC');
$$;

create or replace function public._team(h uuid)
returns jsonb language plpgsql stable security definer set search_path = public as $$
declare fp public.family_play; kids jsonb;
begin
  select * into fp from public.family_play where household_id = h;
  if fp.goal_name is null or fp.goal_stars is null then return null; end if;
  select coalesce(jsonb_agg(jsonb_build_object('name', k.name, 'color', k.color, 'stars',
      coalesce((select sum(s.stars) from public.chore_subs s where s.kid_id = k.id and s.status = 'approved' and s.reviewed_at >= fp.goal_since), 0)
    + coalesce((select count(*) from public.kid_games g where g.kid_id = k.id and g.star and g.created_at >= fp.goal_since), 0)
    + coalesce((select sum(b.stars) from public.kid_bonus b where b.kid_id = k.id and b.created_at >= fp.goal_since), 0)
  ) order by k.created_at), '[]'::jsonb) into kids
  from public.kids k where k.household_id = h;
  return jsonb_build_object('name', fp.goal_name, 'need', fp.goal_stars, 'since', fp.goal_since, 'kids', kids);
end $$;

-- Kid side -----------------------------------------------------------------

create or replace function public.kid_play_state(p_token text, p_tz text default 'UTC')
returns jsonb language plpgsql security definer set search_path = public as $$
declare v jsonb; k uuid; h uuid; d date; z text := public._tz(p_tz); fp public.family_play; kp public.kid_play;
begin
  v := public._kid_ctx(p_token); k := (v->'kid'->>'id')::uuid;
  select household_id into h from public.kids where id = k;
  d := (now() at time zone z)::date;
  select * into fp from public.family_play where household_id = h;
  select * into kp from public.kid_play where kid_id = k;
  return jsonb_build_object(
    'outfit', coalesce(kp.outfit, 'none'),
    'game_xp', coalesce(kp.game_xp, 0),
    'games_today', (select count(*) from public.kid_games where kid_id = k and day = d),
    'game_stars_today', (select count(*) from public.kid_games where kid_id = k and day = d and star),
    'limit', coalesce(fp.game_star_limit, 2),
    'bonus', coalesce(fp.daily_bonus, 0),
    'bonus_today', exists (select 1 from public.kid_bonus where kid_id = k and day = d),
    'team', public._team(h));
end $$;

create or replace function public.kid_game_finish(p_token text, p_game text, p_won boolean, p_tz text default 'UTC')
returns jsonb language plpgsql security definer set search_path = public as $$
declare v jsonb; k uuid; h uuid; d date; z text := public._tz(p_tz); sent int; played int; lim int; got int; give boolean; xp int;
begin
  v := public._kid_ctx(p_token);
  if coalesce((v->>'enabled')::boolean, false) = false then raise exception 'Games come with Tapsolutely Family'; end if;
  k := (v->'kid'->>'id')::uuid;
  select household_id into h from public.kids where id = k;
  d := (now() at time zone z)::date;
  select count(*) into sent from public.chore_subs where kid_id = k and (created_at at time zone z)::date = d;
  select count(*) into played from public.kid_games where kid_id = k and day = d;
  if played >= sent then raise exception 'NO_TICKETS'; end if;
  select game_star_limit into lim from public.family_play where household_id = h;
  lim := coalesce(lim, 2);
  select count(*) into got from public.kid_games where kid_id = k and day = d and star;
  give := coalesce(p_won, false) and got < lim;
  xp := case when p_won then 10 else 5 end;
  insert into public.kid_games (kid_id, household_id, game, won, star, day)
    values (k, h, left(coalesce(p_game, 'game'), 20), coalesce(p_won, false), give, d);
  insert into public.kid_play (kid_id, game_xp) values (k, xp)
    on conflict (kid_id) do update set game_xp = public.kid_play.game_xp + excluded.game_xp, updated_at = now();
  if give then update public.kids set stars = stars + 1 where id = k; end if;
  return jsonb_build_object('star', give, 'xp', xp, 'limit', lim, 'game_stars_today', got + give::int, 'games_today', played + 1);
end $$;

create or replace function public.kid_set_outfit(p_token text, p_outfit text)
returns void language plpgsql security definer set search_path = public as $$
declare k uuid;
begin
  k := (public._kid_ctx(p_token)->'kid'->>'id')::uuid;
  if p_outfit not in ('none','hat','shades','bow','cape','phones','crown','chef','cowboy','wizard','pirate','flowers','ninja','mask','unicorn','tophat','viking','beanie','bunny','astro','stars','halo','bee') then raise exception 'Unknown outfit'; end if;
  insert into public.kid_play (kid_id, outfit) values (k, p_outfit)
    on conflict (kid_id) do update set outfit = excluded.outfit, updated_at = now();
end $$;

-- Pays the daily bonus once, when every daily chore for today is approved.
create or replace function public.kid_claim_bonus(p_token text, p_tz text default 'UTC')
returns jsonb language plpgsql security definer set search_path = public as $$
declare v jsonb; k uuid; h uuid; d date; z text := public._tz(p_tz); b int; need int; done int;
begin
  v := public._kid_ctx(p_token); k := (v->'kid'->>'id')::uuid;
  select household_id into h from public.kids where id = k;
  select daily_bonus into b from public.family_play where household_id = h;
  if coalesce(b, 0) = 0 then return jsonb_build_object('ok', false); end if;
  d := (now() at time zone z)::date;
  if exists (select 1 from public.kid_bonus where kid_id = k and day = d) then return jsonb_build_object('ok', false, 'already', true); end if;
  select count(*) into need from public.chores c
    where c.kid_id = k and (c.repeat = 'daily' or (c.repeat = 'weekdays' and extract(isodow from d) < 6));
  if need = 0 then return jsonb_build_object('ok', false); end if;
  select count(distinct s.chore_id) into done from public.chore_subs s join public.chores c on c.id = s.chore_id
    where s.kid_id = k and s.status = 'approved' and (s.created_at at time zone z)::date = d
      and (c.repeat = 'daily' or (c.repeat = 'weekdays' and extract(isodow from d) < 6));
  if done < need then return jsonb_build_object('ok', false, 'need', need, 'done', done); end if;
  insert into public.kid_bonus (kid_id, day, stars) values (k, d, b) on conflict do nothing;
  if not found then return jsonb_build_object('ok', false, 'already', true); end if;
  update public.kids set stars = stars + b where id = k;
  return jsonb_build_object('ok', true, 'stars', b);
end $$;

-- Parent side --------------------------------------------------------------

create or replace function public.family_play_get(p_household uuid)
returns jsonb language plpgsql security definer set search_path = public as $$
declare fp public.family_play;
begin
  if not public.is_member(p_household) then raise exception 'Not allowed'; end if;
  select * into fp from public.family_play where household_id = p_household;
  return jsonb_build_object('limit', coalesce(fp.game_star_limit, 2), 'bonus', coalesce(fp.daily_bonus, 0), 'team', public._team(p_household));
end $$;

create or replace function public.family_play_save(p_household uuid, p_limit int, p_bonus int, p_goal_name text, p_goal_stars int, p_new_goal boolean default false)
returns jsonb language plpgsql security definer set search_path = public as $$
declare prev public.family_play; nm text := nullif(trim(coalesce(p_goal_name, '')), '');
begin
  if not exists (select 1 from public.members where household_id = p_household and user_id = auth.uid() and role in ('owner','adult')) then
    raise exception 'Only grown-ups can change this'; end if;
  select * into prev from public.family_play where household_id = p_household;
  insert into public.family_play (household_id, game_star_limit, daily_bonus, goal_name, goal_stars, goal_since, updated_at)
  values (p_household, greatest(0, least(10, coalesce(p_limit, 2))), greatest(0, least(20, coalesce(p_bonus, 0))),
          nm, case when nm is null then null else greatest(1, least(10000, coalesce(p_goal_stars, 50))) end,
          case when nm is null then null else now() end, now())
  on conflict (household_id) do update set
    game_star_limit = excluded.game_star_limit,
    daily_bonus = excluded.daily_bonus,
    goal_name = excluded.goal_name,
    goal_stars = excluded.goal_stars,
    goal_since = case when excluded.goal_name is null then null
                      when p_new_goal or prev.goal_since is null then now()
                      else prev.goal_since end,
    updated_at = now();
  return public.family_play_get(p_household);
end $$;

-- Who may call what
revoke all on function public._kid_ctx(text) from public, anon, authenticated;
revoke all on function public._team(uuid) from public, anon, authenticated;
grant execute on function public.kid_play_state(text, text) to anon, authenticated;
grant execute on function public.kid_game_finish(text, text, boolean, text) to anon, authenticated;
grant execute on function public.kid_set_outfit(text, text) to anon, authenticated;
grant execute on function public.kid_claim_bonus(text, text) to anon, authenticated;
grant execute on function public.family_play_get(uuid) to authenticated;
grant execute on function public.family_play_save(uuid, int, int, text, int, boolean) to authenticated;
