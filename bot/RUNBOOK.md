# One scheduled run = one Instagram post

1. Workspace: the repo Devin717/knowd, branch `social-assets` only (never touch `main`, it is the live site).
   - If needed: attach the repo with push access (add_repo owner Devin717 repo knowd access push), then
     `git clone --depth 1 --branch social-assets --single-branch https://github.com/Devin717/knowd /home/claude/knowd`
2. Read `bot/PLAYBOOK.md`, `bot/ideas.json`, `bot/log.json`.
3. Pick the format from the current America/New_York hour (PLAYBOOK table + the one-carousel / one-reel per day rule).
4. Pick an idea whose `fits` includes the format and that is not in the log in the last 14 days (prefer unused; rotate pillars; don't repeat today's pillar).
   If the bank is running low, add new ideas to ideas.json in the same style (facts from the PLAYBOOK only).
5. Write `bot/specs/YYYY-MM-DD_HHMM_<idea>.json` (slug = same name) and render:
   - story / carousel / image: `python3 bot/render.py bot/specs/<file>.json ig/YYYY-MM`
   - reel: `python3 bot/motion.py bot/specs/<file>.json /tmp/reel` then copy the .mp4 and _cover.jpg into ig/YYYY-MM (never commit the frames folder).
     Follow "Reel creative direction" in the PLAYBOOK. Example spec: bot/specs/2026-12-06_dog-debate.json.
   (pip install playwright pillow numpy scipy --break-system-packages and `python3 -m playwright install chromium` if missing; ffmpeg needed for reels.)
6. Look at every rendered JPEG (for a reel, a contact sheet of ~10 frames across the timeline, and confirm with ffprobe that the MP4 has an audio stream; never post a silent video). Fix anything cramped, cut off or off-brand and re-render.
7. Commit specs + media + log and push to `social-assets` (author "Claude", noreply@anthropic.com; end the message with the Co-Authored-By line).
   Use `git -c push.negotiate=true push`. Public URL pattern:
   `https://raw.githubusercontent.com/Devin717/knowd/social-assets/<path>`; check it returns 200 before posting.
8. Publish with Windsor `execute_action` (connector `instagram`, account `17841476863579802`):
   - story → `create_story` {image_url}
   - carousel → `create_carousel_post` {caption, items:[{image_url, alt_text}]}
   - image → `create_image_post` {image_url, caption, alt_text}
   - reel → `create_video_post` {video_url, cover_url (the _cover.jpg), caption, share_to_feed:true}
9. Append to `bot/log.json`: {date, time, format, idea_id, pillar, media_id, note}. Commit and push.
10. If anything fails (Windsor error, trial expired, Instagram rejects media), do not retry more than once; log the failure with "media_id": null and a reason, push, and send Devin a short note saying which post failed and why.
