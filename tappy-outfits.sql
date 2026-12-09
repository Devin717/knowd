-- Tappy update: lets kids save the new outfits (levels 1 to 30).
-- Run once in Supabase -> SQL Editor. Safe to run again.
create or replace function public.kid_set_outfit(p_token text, p_outfit text)
returns void language plpgsql security definer set search_path = public as $$
declare k uuid;
begin
  k := (public._kid_ctx(p_token)->'kid'->>'id')::uuid;
  if p_outfit not in ('none','hat','shades','bow','cape','phones','crown','chef','cowboy','wizard','pirate','flowers','ninja','mask','unicorn','tophat','viking','beanie','bunny','astro','stars','halo','bee') then raise exception 'Unknown outfit'; end if;
  insert into public.kid_play (kid_id, outfit) values (k, p_outfit)
    on conflict (kid_id) do update set outfit = excluded.outfit, updated_at = now();
end $$;
grant execute on function public.kid_set_outfit(text, text) to anon, authenticated;
