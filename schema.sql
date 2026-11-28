-- Knowd database setup
-- Paste this whole file into Supabase → SQL Editor → New query → Run.
-- Safe to run once on a fresh project.

create extension if not exists pgcrypto;

-- Households (a family / home)
create table if not exists public.households (
  id uuid primary key default gen_random_uuid(),
  name text not null default 'Our home' check (char_length(name) between 1 and 40),
  invite_code text unique not null default upper(substr(md5(random()::text || clock_timestamp()::text), 1, 6)),
  created_at timestamptz not null default now()
);

-- People in a household
create table if not exists public.members (
  household_id uuid not null references public.households(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  name text not null check (char_length(name) between 1 and 24),
  color text not null default '#2f6bff',
  role text not null default 'adult' check (role in ('owner','adult','kid')),
  created_at timestamptz not null default now(),
  primary key (household_id, user_id)
);

-- Stickers
create table if not exists public.tags (
  id uuid primary key default gen_random_uuid(),
  household_id uuid not null references public.households(id) on delete cascade,
  name text not null check (char_length(name) between 1 and 40),
  icon text not null default 'tag',
  color text not null default 'blue',
  room text,
  sched_type text not null default 'daily' check (sched_type in ('daily','every','anytime')),
  sched_n int check (sched_n is null or sched_n between 1 and 365),
  remind time,
  assign uuid references auth.users(id) on delete set null,
  critical boolean not null default false,
  created_at timestamptz not null default now()
);

-- Every tap
create table if not exists public.taps (
  id uuid primary key default gen_random_uuid(),
  tag_id uuid not null references public.tags(id) on delete cascade,
  household_id uuid not null references public.households(id) on delete cascade,
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  source text not null default 'app' check (source in ('app','nfc')),
  created_at timestamptz not null default now()
);
create index if not exists taps_household_time on public.taps (household_id, created_at desc);
create index if not exists taps_tag_time on public.taps (tag_id, created_at desc);
create index if not exists members_user on public.members (user_id);
create index if not exists tags_household on public.tags (household_id);

-- Helper: is the signed-in user in this household?
create or replace function public.is_member(h uuid)
returns boolean language sql stable security definer set search_path = public as $$
  select exists (select 1 from public.members where household_id = h and user_id = auth.uid());
$$;

-- Create a household and add the creator as owner
create or replace function public.create_household(p_name text, p_member_name text)
returns uuid language plpgsql security definer set search_path = public as $$
declare h uuid;
begin
  if auth.uid() is null then raise exception 'Not signed in'; end if;
  insert into public.households (name) values (coalesce(nullif(trim(p_name), ''), 'Our home')) returning id into h;
  insert into public.members (household_id, user_id, name, color, role)
  values (h, auth.uid(), coalesce(nullif(trim(p_member_name), ''), 'Me'), '#2f6bff', 'owner');
  return h;
end $$;

-- Join a household with its 6-letter invite code
create or replace function public.join_household(p_code text, p_member_name text)
returns uuid language plpgsql security definer set search_path = public as $$
declare h uuid; n int;
  palette text[] := array['#2f6bff','#ff9500','#ff2d55','#30b0c7','#34c759','#5856d6'];
begin
  if auth.uid() is null then raise exception 'Not signed in'; end if;
  select id into h from public.households where invite_code = upper(trim(p_code));
  if h is null then raise exception 'That invite code was not found'; end if;
  select count(*) into n from public.members where household_id = h;
  if n >= 6 and not exists (select 1 from public.members where household_id = h and user_id = auth.uid()) then
    raise exception 'This household is full (6 members)';
  end if;
  insert into public.members (household_id, user_id, name, color, role)
  values (h, auth.uid(), coalesce(nullif(trim(p_member_name), ''), 'Me'), palette[(n % 6) + 1], 'adult')
  on conflict (household_id, user_id) do nothing;
  return h;
end $$;

-- Row Level Security: people only ever see their own household's data
alter table public.households enable row level security;
alter table public.members enable row level security;
alter table public.tags enable row level security;
alter table public.taps enable row level security;

drop policy if exists "households read" on public.households;
create policy "households read" on public.households for select using (public.is_member(id));
drop policy if exists "households update" on public.households;
create policy "households update" on public.households for update using (public.is_member(id)) with check (public.is_member(id));

drop policy if exists "members read" on public.members;
create policy "members read" on public.members for select using (public.is_member(household_id));
drop policy if exists "members update self" on public.members;
create policy "members update self" on public.members for update using (user_id = auth.uid()) with check (user_id = auth.uid());
drop policy if exists "members leave" on public.members;
create policy "members leave" on public.members for delete using (user_id = auth.uid());

drop policy if exists "tags all" on public.tags;
create policy "tags all" on public.tags for all using (public.is_member(household_id)) with check (public.is_member(household_id));

drop policy if exists "taps read" on public.taps;
create policy "taps read" on public.taps for select using (public.is_member(household_id));
drop policy if exists "taps insert" on public.taps;
create policy "taps insert" on public.taps for insert with check (
  user_id = auth.uid()
  and public.is_member(household_id)
  and household_id = (select t.household_id from public.tags t where t.id = tag_id)
);
drop policy if exists "taps delete" on public.taps;
create policy "taps delete" on public.taps for delete using (public.is_member(household_id));

grant usage on schema public to anon, authenticated;
grant select, insert, update, delete on public.households, public.members, public.tags, public.taps to authenticated;
grant execute on function public.create_household(text, text) to authenticated;
grant execute on function public.join_household(text, text) to authenticated;
grant execute on function public.is_member(uuid) to authenticated;

-- Live updates for the family feed
do $$ begin
  begin alter publication supabase_realtime add table public.taps; exception when duplicate_object then null; end;
  begin alter publication supabase_realtime add table public.tags; exception when duplicate_object then null; end;
  begin alter publication supabase_realtime add table public.members; exception when duplicate_object then null; end;
end $$;
