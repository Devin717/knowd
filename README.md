# Knowd

Tap it. Know it. NFC stickers + a shared app that logs household tasks with timestamps.

This is the web version: each sticker holds a link (`…/?t=<sticker-id>`). Tapping a sticker with an iPhone (XS or newer) or an Android phone opens Knowd and logs the tap.

## Admin dashboard
Open `admin.html` (e.g. devin717.github.io/knowd/admin.html). Only accounts on the admin list can see it. Run `admin2.sql` once to set it up; the first account ever created becomes the admin.

## Files
- `index.html`: the whole app
- `config.js`: your Supabase Project URL and publishable/anon key (never the secret/service_role key)
- `schema.sql`: database tables and security rules. Run once in Supabase → SQL Editor.
- `admin2.sql`: admin dashboard + customer messaging. Run once after schema.sql.
- `kids-play.sql`: kids' games, Tappy outfits/XP, daily bonus and family goal.
- `tappy-controls.sql`: Tappy daily time limit, "chores first", the weekly Tappy report and the family board. Run once after kids-play.sql.
- `sw.js`: service worker (fast repeat loads, offline pictures). `version.json`: bump with every release so phones reload the newest app.
- `admin.html`: the admin dashboard
- `supabase.js`: Supabase client library (v2.115.0)
- `manifest.webmanifest`, icons: Add to Home Screen support

## Setup
1. Supabase → SQL Editor → paste `schema.sql` → Run
2. Put your Project URL and publishable key in `config.js`
3. Host the folder (GitHub Pages: Settings → Pages → Deploy from branch → main / root)
4. Supabase → Authentication → URL Configuration → Site URL = your GitHub Pages link
5. Optional while testing: Authentication → Sign In / Providers → Email → turn off "Confirm email"

## Writing a sticker
In the app, open a sticker → Copy sticker link → in the free NFC Tools app: Write → Add a record → URL → paste → Write → hold the sticker to the phone.
