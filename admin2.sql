-- Knowd: admin dashboard + customer messaging. Run once in Supabase → SQL Editor (after schema.sql).
-- Safe to run again.

create extension if not exists pgcrypto;

-- ============ Admins ============
create table if not exists public.admins (
  user_id uuid primary key references auth.users(id) on delete cascade,
  created_at timestamptz not null default now()
);
alter table public.admins enable row level security;
insert into public.admins (user_id) select id from auth.users order by created_at limit 1 on conflict do nothing;

create or replace function public.is_admin()
returns boolean language sql stable security definer set search_path = public as $$
  select exists (select 1 from public.admins where user_id = auth.uid());
$$;
create or replace function public._require_admin()
returns void language plpgsql stable security definer set search_path = public as $$
begin if not public.is_admin() then raise exception 'Admins only'; end if; end $$;

-- ============ Suspensions ============
create table if not exists public.suspensions (
  user_id uuid primary key references auth.users(id) on delete cascade,
  created_at timestamptz not null default now()
);
alter table public.suspensions enable row level security;

-- Suspended customers lose access to household data
create or replace function public.is_member(h uuid)
returns boolean language sql stable security definer set search_path = public as $$
  select exists (select 1 from public.members where household_id = h and user_id = auth.uid())
     and not exists (select 1 from public.suspensions where user_id = auth.uid());
$$;
create or replace function public.am_suspended()
returns boolean language sql stable security definer set search_path = public as $$
  select exists (select 1 from public.suspensions where user_id = auth.uid());
$$;

-- ============ Admin-only tables ============
create table if not exists public.admin_audit (
  id uuid primary key default gen_random_uuid(),
  admin_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  action text not null check (char_length(action) between 1 and 300),
  created_at timestamptz not null default now()
);
create table if not exists public.admin_notes (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  author_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  body text not null check (char_length(body) between 1 and 2000),
  created_at timestamptz not null default now()
);
create table if not exists public.customer_tags (
  user_id uuid not null references auth.users(id) on delete cascade,
  tag text not null check (char_length(tag) between 1 and 30),
  created_at timestamptz not null default now(),
  primary key (user_id, tag)
);
create table if not exists public.leads (
  id uuid primary key default gen_random_uuid(),
  company text not null check (char_length(company) between 1 and 80),
  type text not null default 'Other',
  contact text,
  email text,
  locations int not null default 1 check (locations between 0 and 100000),
  est_monthly numeric(10,2) not null default 0,
  stage text not null default 'Lead' check (stage in ('Lead','Demo','Trial','Won','Lost')),
  notes text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create table if not exists public.admin_settings (
  key text primary key,
  value jsonb not null,
  updated_at timestamptz not null default now()
);
insert into public.admin_settings (key, value) values ('modules', '{"revenue":false,"orders":false,"messaging":false}') on conflict do nothing;

alter table public.admin_audit enable row level security;
alter table public.admin_notes enable row level security;
alter table public.customer_tags enable row level security;
alter table public.leads enable row level security;
alter table public.admin_settings enable row level security;
do $$ declare t text; begin
  foreach t in array array['admin_audit','admin_notes','customer_tags','leads','admin_settings'] loop
    execute format('drop policy if exists "admins all" on public.%I', t);
    execute format('create policy "admins all" on public.%I for all using (public.is_admin()) with check (public.is_admin())', t);
    execute format('grant select, insert, update, delete on public.%I to authenticated', t);
  end loop;
end $$;

-- Admins can read all customer data (for the dashboard and live updates)
drop policy if exists "admins read households" on public.households;
create policy "admins read households" on public.households for select using (public.is_admin());
drop policy if exists "admins read members" on public.members;
create policy "admins read members" on public.members for select using (public.is_admin());
drop policy if exists "admins read tags" on public.tags;
create policy "admins read tags" on public.tags for select using (public.is_admin());
drop policy if exists "admins read taps" on public.taps;
create policy "admins read taps" on public.taps for select using (public.is_admin());

-- ============ Customer messaging ============
create table if not exists public.support_threads (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  household_id uuid references public.households(id) on delete set null,
  type text not null default 'Question' check (type in ('Question','Feedback','Problem','Idea')),
  subject text not null check (char_length(subject) between 1 and 120),
  status text not null default 'open' check (status in ('open','pending','resolved')),
  priority text not null default 'normal' check (priority in ('low','normal','high','urgent')),
  assignee uuid references auth.users(id) on delete set null,
  started_by_admin boolean not null default false,
  customer_unread boolean not null default false,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create table if not exists public.support_messages (
  id uuid primary key default gen_random_uuid(),
  thread_id uuid not null references public.support_threads(id) on delete cascade,
  owner_id uuid not null references auth.users(id) on delete cascade, -- the customer the thread belongs to
  from_admin boolean not null default false,
  sender_id uuid references auth.users(id) on delete set null,
  body text not null check (char_length(body) between 1 and 4000),
  created_at timestamptz not null default now()
);
create index if not exists support_threads_user on public.support_threads (user_id, updated_at desc);
create index if not exists support_threads_status on public.support_threads (status, updated_at desc);
create index if not exists support_messages_thread on public.support_messages (thread_id, created_at);
alter table public.support_threads enable row level security;
alter table public.support_messages enable row level security;
drop policy if exists "own threads" on public.support_threads;
create policy "own threads" on public.support_threads for select using (user_id = auth.uid() or public.is_admin());
drop policy if exists "own messages" on public.support_messages;
create policy "own messages" on public.support_messages for select using (owner_id = auth.uid() or public.is_admin());
grant select on public.support_threads, public.support_messages to authenticated;

-- Customer: start a conversation
create or replace function public.support_new(p_type text, p_body text)
returns uuid language plpgsql security definer set search_path = public as $$
declare t uuid; h uuid; b text := trim(coalesce(p_body,''));
begin
  if auth.uid() is null then raise exception 'Not signed in'; end if;
  if char_length(b) < 1 or char_length(b) > 4000 then raise exception 'Message must be 1 to 4000 characters'; end if;
  if (select count(*) from public.support_threads where user_id = auth.uid() and created_at > now() - interval '1 hour') >= 10 then
    raise exception 'Too many messages. Please try again later.'; end if;
  select household_id into h from public.members where user_id = auth.uid() order by created_at limit 1;
  insert into public.support_threads (user_id, household_id, type, subject, priority)
  values (auth.uid(), h, case when p_type in ('Question','Feedback','Problem','Idea') then p_type else 'Question' end,
          left(regexp_replace(b, '\s+', ' ', 'g'), 120), case when p_type = 'Problem' then 'high' else 'normal' end)
  returning id into t;
  insert into public.support_messages (thread_id, owner_id, from_admin, sender_id, body) values (t, auth.uid(), false, auth.uid(), b);
  return t;
end $$;

-- Customer: reply in their own conversation
create or replace function public.support_reply(p_thread uuid, p_body text)
returns void language plpgsql security definer set search_path = public as $$
declare b text := trim(coalesce(p_body,''));
begin
  if not exists (select 1 from public.support_threads where id = p_thread and user_id = auth.uid()) then raise exception 'Conversation not found'; end if;
  if char_length(b) < 1 or char_length(b) > 4000 then raise exception 'Message must be 1 to 4000 characters'; end if;
  insert into public.support_messages (thread_id, owner_id, from_admin, sender_id, body) values (p_thread, auth.uid(), false, auth.uid(), b);
  update public.support_threads set status = 'open', updated_at = now() where id = p_thread;
end $$;

create or replace function public.support_mark_read(p_thread uuid)
returns void language sql security definer set search_path = public as $$
  update public.support_threads set customer_unread = false where id = p_thread and user_id = auth.uid();
$$;

-- Admin: reply, update, start a conversation
create or replace function public.admin_reply(p_thread uuid, p_body text)
returns void language plpgsql security definer set search_path = public as $$
declare o uuid; b text := trim(coalesce(p_body,''));
begin
  perform public._require_admin();
  select user_id into o from public.support_threads where id = p_thread;
  if o is null then raise exception 'Conversation not found'; end if;
  if char_length(b) < 1 or char_length(b) > 4000 then raise exception 'Message must be 1 to 4000 characters'; end if;
  insert into public.support_messages (thread_id, owner_id, from_admin, sender_id, body) values (p_thread, o, true, auth.uid(), b);
  update public.support_threads set status = 'pending', customer_unread = true, updated_at = now(), assignee = coalesce(assignee, auth.uid()) where id = p_thread;
  insert into public.admin_audit (action) values ('Replied to a customer message');
end $$;

create or replace function public.admin_thread_update(p_thread uuid, p_status text default null, p_priority text default null, p_assign_me boolean default false)
returns void language plpgsql security definer set search_path = public as $$
begin
  perform public._require_admin();
  update public.support_threads set
    status = coalesce(p_status, status), priority = coalesce(p_priority, priority),
    assignee = case when p_assign_me then auth.uid() else assignee end
  where id = p_thread;
  if p_status is not null then insert into public.admin_audit (action) values ('Marked a conversation ' || p_status); end if;
end $$;

create or replace function public.admin_message_user(p_user uuid, p_subject text, p_body text)
returns uuid language plpgsql security definer set search_path = public as $$
declare t uuid; h uuid;
begin
  perform public._require_admin();
  if char_length(trim(coalesce(p_subject,''))) < 1 or char_length(trim(coalesce(p_body,''))) < 1 then raise exception 'Add a subject and message'; end if;
  select household_id into h from public.members where user_id = p_user order by created_at limit 1;
  insert into public.support_threads (user_id, household_id, type, subject, status, started_by_admin, customer_unread, assignee)
  values (p_user, h, 'Question', left(trim(p_subject), 120), 'pending', true, true, auth.uid()) returning id into t;
  insert into public.support_messages (thread_id, owner_id, from_admin, sender_id, body) values (t, p_user, true, auth.uid(), left(trim(p_body), 4000));
  insert into public.admin_audit (action) values ('Messaged ' || coalesce((select email from auth.users where id = p_user), 'a customer'));
  return t;
end $$;

create or replace function public.admin_threads()
returns table(id uuid, user_id uuid, name text, email text, color text, household text, type text, subject text, status text, priority text,
  assignee uuid, started_by_admin boolean, created_at timestamptz, updated_at timestamptz, messages bigint, last_from_admin boolean)
language plpgsql stable security definer set search_path = public, auth as $$
begin
  perform public._require_admin();
  return query
  select t.id, t.user_id, m.name, u.email::text, m.color, h.name, t.type, t.subject, t.status, t.priority, t.assignee, t.started_by_admin, t.created_at, t.updated_at,
    (select count(*) from public.support_messages x where x.thread_id = t.id),
    (select x.from_admin from public.support_messages x where x.thread_id = t.id order by x.created_at desc limit 1)
  from public.support_threads t
  join auth.users u on u.id = t.user_id
  left join lateral (select * from public.members mm where mm.user_id = t.user_id order by mm.created_at limit 1) m on true
  left join public.households h on h.id = t.household_id
  order by t.updated_at desc limit 500;
end $$;

-- ============ Dashboard data ============
create or replace function public.admin_overview()
returns json language plpgsql stable security definer set search_path = public, auth as $$
declare r json;
begin
  perform public._require_admin();
  select json_build_object(
    'users', (select count(*) from auth.users),
    'new_users_7d', (select count(*) from auth.users where created_at > now() - interval '7 days'),
    'households', (select count(*) from public.households),
    'active_households_7d', (select count(distinct household_id) from public.taps where created_at > now() - interval '7 days'),
    'stickers', (select count(*) from public.tags),
    'taps', (select count(*) from public.taps),
    'taps_today', (select count(*) from public.taps where created_at >= date_trunc('day', now())),
    'active_7d', (select count(distinct user_id) from public.taps where created_at > now() - interval '7 days'),
    'active_prev_7d', (select count(distinct user_id) from public.taps where created_at > now() - interval '14 days' and created_at <= now() - interval '7 days'),
    'threads', (select count(*) from public.support_threads),
    'threads_open', (select count(*) from public.support_threads where status = 'open'),
    'shared_households', (select count(*) from (select household_id from public.members group by household_id having count(*) > 1) x)
  ) into r;
  return r;
end $$;

drop function if exists public.admin_daily(int);
create or replace function public.admin_daily(p_days int default 30)
returns table(day date, taps bigint, nfc bigint, new_users bigint, active_users bigint)
language plpgsql stable security definer set search_path = public, auth as $$
begin
  perform public._require_admin();
  return query
  with d as (select generate_series(date_trunc('day', now()) - make_interval(days => greatest(1, least(p_days, 400)) - 1), date_trunc('day', now()), interval '1 day') as d)
  select d.d::date,
    (select count(*) from public.taps t where t.created_at >= d.d and t.created_at < d.d + interval '1 day'),
    (select count(*) from public.taps t where t.created_at >= d.d and t.created_at < d.d + interval '1 day' and t.source = 'nfc'),
    (select count(*) from auth.users u where u.created_at >= d.d and u.created_at < d.d + interval '1 day'),
    (select count(distinct t.user_id) from public.taps t where t.created_at >= d.d and t.created_at < d.d + interval '1 day')
  from d order by 1;
end $$;

drop function if exists public.admin_users();
create or replace function public.admin_users()
returns table(user_id uuid, email text, name text, color text, household_id uuid, household text, role text, created_at timestamptz, last_sign_in_at timestamptz,
  last_tap_at timestamptz, taps_7d bigint, taps_total bigint, stickers bigint, is_admin boolean, suspended boolean)
language plpgsql stable security definer set search_path = public, auth as $$
begin
  perform public._require_admin();
  return query
  select u.id, u.email::text, m.name, m.color, m.household_id, h.name, m.role, u.created_at, u.last_sign_in_at,
    (select max(t.created_at) from public.taps t where t.user_id = u.id),
    (select count(*) from public.taps t where t.user_id = u.id and t.created_at > now() - interval '7 days'),
    (select count(*) from public.taps t where t.user_id = u.id),
    (select count(*) from public.tags g where g.household_id = m.household_id),
    exists (select 1 from public.admins a where a.user_id = u.id),
    exists (select 1 from public.suspensions s where s.user_id = u.id)
  from auth.users u
  left join lateral (select * from public.members mm where mm.user_id = u.id order by mm.created_at limit 1) m on true
  left join public.households h on h.id = m.household_id
  order by u.created_at desc;
end $$;

-- One customer in detail
create or replace function public.admin_user(p_id uuid)
returns json language plpgsql stable security definer set search_path = public, auth as $$
declare r json; h uuid;
begin
  perform public._require_admin();
  select household_id into h from public.members where user_id = p_id order by created_at limit 1;
  select json_build_object(
    'daily', (select json_agg(c order by d) from (select d::date as d, (select count(*) from public.taps t where t.user_id = p_id and t.created_at >= d and t.created_at < d + interval '1 day') as c
              from generate_series(date_trunc('day', now()) - interval '29 days', date_trunc('day', now()), interval '1 day') d) x),
    'joined_household', (select created_at from public.members where user_id = p_id and household_id = h),
    'first_sticker', (select min(created_at) from public.tags where household_id = h),
    'first_tap', (select min(created_at) from public.taps where user_id = p_id),
    'first_nfc_tap', (select min(created_at) from public.taps where user_id = p_id and source = 'nfc'),
    'nfc_share', (select coalesce(round(100.0 * count(*) filter (where source = 'nfc') / nullif(count(*), 0)), 0) from public.taps where user_id = p_id),
    'notes', coalesce((select json_agg(json_build_object('id', n.id, 'body', n.body, 'created_at', n.created_at, 'author', coalesce((select name from public.members where user_id = n.author_id limit 1), 'Admin')) order by n.created_at desc) from public.admin_notes n where n.user_id = p_id), '[]'::json),
    'tags', coalesce((select json_agg(tag) from public.customer_tags where user_id = p_id), '[]'::json),
    'threads', coalesce((select json_agg(json_build_object('id', t.id, 'subject', t.subject, 'status', t.status, 'type', t.type, 'updated_at', t.updated_at) order by t.updated_at desc) from public.support_threads t where t.user_id = p_id), '[]'::json)
  ) into r;
  return r;
end $$;

drop function if exists public.admin_households();
create or replace function public.admin_households()
returns table(id uuid, name text, invite_code text, created_at timestamptz, members bigint, stickers bigint, taps_7d bigint, taps_total bigint, last_tap_at timestamptz)
language plpgsql stable security definer set search_path = public as $$
begin
  perform public._require_admin();
  return query
  select h.id, h.name, h.invite_code, h.created_at,
    (select count(*) from public.members m where m.household_id = h.id),
    (select count(*) from public.tags g where g.household_id = h.id),
    (select count(*) from public.taps t where t.household_id = h.id and t.created_at > now() - interval '7 days'),
    (select count(*) from public.taps t where t.household_id = h.id),
    (select max(t.created_at) from public.taps t where t.household_id = h.id)
  from public.households h order by h.created_at desc;
end $$;

create or replace function public.admin_household(p_id uuid)
returns json language plpgsql stable security definer set search_path = public, auth as $$
declare r json;
begin
  perform public._require_admin();
  select json_build_object(
    'household', (select row_to_json(h) from public.households h where h.id = p_id),
    'members', coalesce((select json_agg(json_build_object('user_id', m.user_id, 'name', m.name, 'role', m.role, 'color', m.color, 'email', u.email, 'joined', m.created_at,
        'taps_7d', (select count(*) from public.taps t where t.user_id = m.user_id and t.household_id = p_id and t.created_at > now() - interval '7 days')) order by m.created_at)
      from public.members m join auth.users u on u.id = m.user_id where m.household_id = p_id), '[]'::json),
    'stickers', coalesce((select json_agg(json_build_object('name', g.name, 'icon', g.icon, 'color', g.color, 'room', g.room, 'sched_type', g.sched_type, 'sched_n', g.sched_n,
        'taps_total', (select count(*) from public.taps t where t.tag_id = g.id),
        'last_tap_at', (select max(t.created_at) from public.taps t where t.tag_id = g.id)) order by g.created_at)
      from public.tags g where g.household_id = p_id), '[]'::json),
    'daily', (select json_agg(c order by d) from (select d::date as d, (select count(*) from public.taps t where t.household_id = p_id and t.created_at >= d and t.created_at < d + interval '1 day') as c
              from generate_series(date_trunc('day', now()) - interval '6 days', date_trunc('day', now()), interval '1 day') d) x)
  ) into r;
  return r;
end $$;

drop function if exists public.admin_top_stickers();
create or replace function public.admin_top_stickers()
returns table(name text, icon text, color text, households bigint, taps_30d bigint)
language plpgsql stable security definer set search_path = public as $$
begin
  perform public._require_admin();
  return query
  select initcap(x.k), (array_agg(x.icon))[1], (array_agg(x.color))[1], count(distinct x.household_id), coalesce(sum(x.t30), 0)::bigint
  from (select lower(trim(g.name)) as k, g.icon, g.color, g.household_id,
          (select count(*) from public.taps t where t.tag_id = g.id and t.created_at > now() - interval '30 days') as t30
        from public.tags g) x
  group by x.k order by 4 desc, 5 desc limit 25;
end $$;

create or replace function public.admin_usage(p_tz text default 'UTC', p_days int default 30)
returns json language plpgsql stable security definer set search_path = public as $$
declare r json; tz text := case when exists (select 1 from pg_timezone_names where name = p_tz) then p_tz else 'UTC' end;
begin
  perform public._require_admin();
  select json_build_object(
    'heat', coalesce((select json_agg(json_build_object('dow', dow, 'hour', hr, 'n', n)) from (
       select extract(dow from created_at at time zone tz)::int dow, extract(hour from created_at at time zone tz)::int hr, count(*) n
       from public.taps where created_at > now() - make_interval(days => greatest(1, least(p_days, 365))) group by 1, 2) h), '[]'::json),
    'rooms', coalesce((select json_agg(json_build_object('room', room, 'n', n) order by n desc) from (
       select coalesce(nullif(trim(room), ''), 'No room') room, count(*) n from public.tags group by 1 order by 2 desc limit 10) r), '[]'::json),
    'shared_pct', (select coalesce(round(100.0 * count(*) filter (where c > 1) / nullif(count(*), 0), 1), 0) from (select count(*) c from public.members group by household_id) x),
    'remind_pct', (select coalesce(round(100.0 * count(*) filter (where remind is not null) / nullif(count(*), 0), 1), 0) from public.tags),
    'leaving_pct', (select coalesce(round(100.0 * count(distinct household_id) filter (where critical) / nullif(count(distinct household_id), 0), 1), 0) from public.tags),
    'nfc_pct', (select coalesce(round(100.0 * count(*) filter (where source = 'nfc') / nullif(count(*), 0), 1), 0) from public.taps where created_at > now() - make_interval(days => greatest(1, least(p_days, 365)))),
    'stickers_per_home', (select coalesce(round(avg(c), 1), 0) from (select count(*) c from public.tags group by household_id) x)
  ) into r;
  return r;
end $$;

create or replace function public.admin_growth()
returns json language plpgsql stable security definer set search_path = public, auth as $$
declare r json;
begin
  perform public._require_admin();
  with c as (select u.id, u.created_at from auth.users u where u.created_at > now() - interval '90 days')
  select json_build_object(
    'funnel', json_build_object(
      'accounts', (select count(*) from c),
      'home', (select count(*) from c where exists (select 1 from public.members m where m.user_id = c.id)),
      'sticker', (select count(*) from c where exists (select 1 from public.members m join public.tags g on g.household_id = m.household_id where m.user_id = c.id)),
      'nfc', (select count(*) from c where exists (select 1 from public.taps t where t.user_id = c.id and t.source = 'nfc')),
      'day7', (select count(*) from c where c.created_at < now() - interval '7 days' and exists (select 1 from public.taps t where t.user_id = c.id and t.created_at >= c.created_at + interval '7 days'))),
    'cohorts', coalesce((select json_agg(x order by x.week) from (
      select w.week, (select count(*) from auth.users u where u.created_at >= w.week and u.created_at < w.week + interval '7 days') as size,
        (select json_agg(p order by k) from (select k,
           case when w.week + make_interval(days => 7 * k) > now() then null
           else round(100.0 * (select count(*) from auth.users u where u.created_at >= w.week and u.created_at < w.week + interval '7 days'
                  and exists (select 1 from public.taps t where t.user_id = u.id and t.created_at >= w.week + make_interval(days => 7 * k) and t.created_at < w.week + make_interval(days => 7 * k + 7)))
                / nullif((select count(*) from auth.users u where u.created_at >= w.week and u.created_at < w.week + interval '7 days'), 0)) end as p
           from generate_series(0, 5) k) y) as pcts
      from (select generate_series(date_trunc('week', now()) - interval '7 weeks', date_trunc('week', now()), interval '1 week') as week) w) x), '[]'::json)
  ) into r;
  return r;
end $$;

create or replace function public.admin_recent()
returns json language plpgsql stable security definer set search_path = public, auth as $$
declare r json;
begin
  perform public._require_admin();
  select json_build_object(
    'taps', coalesce((select json_agg(x) from (select t.id, t.created_at, t.source, t.user_id, m.name as who, g.name as sticker, g.icon, g.color
        from public.taps t join public.tags g on g.id = t.tag_id left join public.members m on m.user_id = t.user_id and m.household_id = t.household_id
        order by t.created_at desc limit 12) x), '[]'::json),
    'signups', coalesce((select json_agg(x) from (select u.id, u.created_at, u.email, (select name from public.members where user_id = u.id limit 1) as name from auth.users u order by u.created_at desc limit 6) x), '[]'::json)
  ) into r;
  return r;
end $$;

-- ============ Admin actions ============
create or replace function public.admin_set_suspended(p_user uuid, p_suspend boolean)
returns void language plpgsql security definer set search_path = public, auth as $$
begin
  perform public._require_admin();
  if p_user = auth.uid() then raise exception 'You cannot suspend yourself'; end if;
  if p_suspend then insert into public.suspensions (user_id) values (p_user) on conflict do nothing;
  else delete from public.suspensions where user_id = p_user; end if;
  insert into public.admin_audit (action) values ((case when p_suspend then 'Suspended ' else 'Reactivated ' end) || coalesce((select email from auth.users where id = p_user), 'a customer'));
end $$;

create or replace function public.admin_export_user(p_user uuid)
returns json language plpgsql stable security definer set search_path = public, auth as $$
declare r json;
begin
  perform public._require_admin();
  select json_build_object(
    'account', (select json_build_object('id', id, 'email', email, 'created_at', created_at, 'last_sign_in_at', last_sign_in_at) from auth.users where id = p_user),
    'memberships', coalesce((select json_agg(m) from public.members m where m.user_id = p_user), '[]'::json),
    'households', coalesce((select json_agg(h) from public.households h where h.id in (select household_id from public.members where user_id = p_user)), '[]'::json),
    'stickers', coalesce((select json_agg(g) from public.tags g where g.household_id in (select household_id from public.members where user_id = p_user)), '[]'::json),
    'taps', coalesce((select json_agg(t order by t.created_at) from public.taps t where t.user_id = p_user), '[]'::json),
    'messages', coalesce((select json_agg(json_build_object('thread', s.thread_id, 'from_knowd', s.from_admin, 'body', s.body, 'created_at', s.created_at) order by s.created_at) from public.support_messages s where s.owner_id = p_user), '[]'::json)
  ) into r;
  return r;
end $$;

create or replace function public.admin_delete_user(p_user uuid)
returns void language plpgsql security definer set search_path = public, auth as $$
declare e text;
begin
  perform public._require_admin();
  if p_user = auth.uid() then raise exception 'You cannot delete your own account here'; end if;
  if exists (select 1 from public.admins where user_id = p_user) then raise exception 'Remove admin access first'; end if;
  select email into e from auth.users where id = p_user;
  delete from public.households h where exists (select 1 from public.members m where m.household_id = h.id and m.user_id = p_user)
    and not exists (select 1 from public.members m where m.household_id = h.id and m.user_id <> p_user);
  delete from auth.users where id = p_user;
  insert into public.admin_audit (action) values ('Deleted account ' || coalesce(e, p_user::text));
end $$;

create or replace function public.admin_list_admins()
returns table(user_id uuid, email text, name text, added_at timestamptz, last_sign_in_at timestamptz)
language plpgsql stable security definer set search_path = public, auth as $$
begin
  perform public._require_admin();
  return query select a.user_id, u.email::text, (select m.name from public.members m where m.user_id = a.user_id limit 1), a.created_at, u.last_sign_in_at
  from public.admins a join auth.users u on u.id = a.user_id order by a.created_at;
end $$;

create or replace function public.admin_add_admin(p_email text)
returns void language plpgsql security definer set search_path = public, auth as $$
declare u uuid;
begin
  perform public._require_admin();
  select id into u from auth.users where lower(email) = lower(trim(p_email));
  if u is null then raise exception 'No Knowd account uses that email. Ask them to sign up first.'; end if;
  insert into public.admins (user_id) values (u) on conflict do nothing;
  insert into public.admin_audit (action) values ('Gave admin access to ' || lower(trim(p_email)));
end $$;

create or replace function public.admin_remove_admin(p_user uuid)
returns void language plpgsql security definer set search_path = public, auth as $$
begin
  perform public._require_admin();
  if p_user = auth.uid() then raise exception 'You cannot remove yourself'; end if;
  delete from public.admins where user_id = p_user;
  insert into public.admin_audit (action) values ('Removed admin access from ' || coalesce((select email from auth.users where id = p_user), 'a user'));
end $$;

-- ============ Permissions ============
revoke all on function public._require_admin() from public, anon;
do $$ declare f text; begin
  foreach f in array array['is_admin()','am_suspended()','support_new(text,text)','support_reply(uuid,text)','support_mark_read(uuid)',
    'admin_reply(uuid,text)','admin_thread_update(uuid,text,text,boolean)','admin_message_user(uuid,text,text)','admin_threads()','admin_overview()','admin_daily(int)',
    'admin_users()','admin_user(uuid)','admin_households()','admin_household(uuid)','admin_top_stickers()','admin_usage(text,int)','admin_growth()','admin_recent()',
    'admin_set_suspended(uuid,boolean)','admin_export_user(uuid)','admin_delete_user(uuid)','admin_list_admins()','admin_add_admin(text)','admin_remove_admin(uuid)'] loop
    execute 'revoke execute on function public.' || f || ' from anon';
    execute 'grant execute on function public.' || f || ' to authenticated';
  end loop;
end $$;

-- Live updates
do $$ begin
  begin alter publication supabase_realtime add table public.support_threads; exception when duplicate_object then null; end;
  begin alter publication supabase_realtime add table public.support_messages; exception when duplicate_object then null; end;
end $$;
