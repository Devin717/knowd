-- Knowd: account deletion (App Store 5.1.1(v) + Google Play)
-- Paste into Supabase → SQL Editor → New query → Run. Safe to run more than once.
-- Only the delete-account Edge Function (service role) can call this.

create or replace function public.finish_account_deletion(p_uid uuid)
returns jsonb language plpgsql security definer set search_path = public as $$
declare r record; nxt uuid; e text; deleted int := 0; moved int := 0;
begin
  if p_uid is null then raise exception 'No user'; end if;

  -- Homes this person owns: hand them to the next adult, or delete them if nobody else is left
  for r in select household_id from public.members where user_id = p_uid and role = 'owner' loop
    select m.user_id into nxt from public.members m
     where m.household_id = r.household_id and m.user_id <> p_uid and m.role in ('owner','adult')
     order by (exists (select 1 from public.suspensions s where s.user_id = m.user_id)), m.created_at
     limit 1;
    if nxt is null then
      delete from public.households where id = r.household_id;   -- removes stickers, taps, kids, photos, billing row
      deleted := deleted + 1;
    else
      update public.members set role = 'owner' where household_id = r.household_id and user_id = nxt;
      moved := moved + 1;
    end if;
  end loop;

  -- Business waitlist entry tied to their email
  select email into e from auth.users where id = p_uid;
  if e is not null then delete from public.leads where lower(email) = lower(e) and type = 'Waitlist'; end if;

  -- Their memberships and taps go with the auth user (on delete cascade); remove memberships now to be explicit
  delete from public.members where user_id = p_uid;
  return jsonb_build_object('homes_deleted', deleted, 'homes_transferred', moved);
end $$;

revoke all on function public.finish_account_deletion(uuid) from public, anon, authenticated;
grant execute on function public.finish_account_deletion(uuid) to service_role;
