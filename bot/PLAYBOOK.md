# Tapsolutely Instagram playbook

Account: @tapsolutely.app (Windsor connector `instagram`, account id `17841476863579802`).
Goal: grow followers and send parents to tapsolutely.com to buy the $24.99 starter pack and try Family mode.

## Daily schedule (America/New_York): 5 posts
| Slot  | Format    | Notes |
|-------|-----------|-------|
| 8 AM  | Story     | quick tip / use-case |
| 1 PM  | Carousel  | 5-7 slides, saves and shares |
| 4 PM  | Story     | versus / this-or-that / feature |
| 7 PM  | Reel      | 4-5 frame motion slideshow, reach to non-followers |
| 9 PM  | Story     | offer or "where to stick it" |

Format by ET hour when a run starts: before 11 → story; 11-14 → carousel; 15-17 → story; 18-20 → reel; 21+ → story.
Max one carousel and one reel per ET day: if that format is already in today's log, post a Story instead.

## Facts you may use (from tapsolutely.com, Dec 2026). Use nothing else.
- Tagline: "Tap it. Know it." NFC stickers plus a free app. Stick one where the chore happens, tap it, and the household knows it's done.
- Each sticker is tied to one chore. A tap logs who did it and when.
- Works on iPhone, Android and the web. No download needed.
- No batteries or charging: the phone powers the sticker during the tap.
- No ads. Never sells data.
- Kids get their own app with a code, no email. Chores earn points toward rewards parents set.
- Photo proof for bigger chores, approved by a parent. Insights on who does what. Shared family view of done and missed tasks.
- Caregiver plan: reminders to the person; family is alerted if a critical sticker isn't tapped within 10 minutes.
- Free app $0: up to 6 stickers, 2 people, tap history and reminders.
- Family $5.99/mo or $49.99/yr: kid accounts, photo proof, points, up to 8 people, insights.
- Caregiver $7.99/mo or $69.99/yr: reminders, missed-task alerts, up to 8 people.
- Starter pack: 6 stickers for $24.99, free US shipping. Required for every plan. Paid plans: 7-day free trial, cancel anytime.
- Business version is in development (early-access waitlist). Mention rarely.

## Hard rules
- Never invent reviews, testimonials, quotes from customers, user counts, ratings, press mentions, statistics or awards.
- Never name, show or imitate competitors or their logos, designs or slogans. We copy *formats* (hook styles, slide structures), never creative.
- Never mention the old name Knowd. Never use real people's photos.
- Push Family mode; don't lead with "free". Always point to tapsolutely.com / "link in bio" (stories: put tapsolutely.com on the image).
- Example people in mockups: generic first names (Maya, Leo, Mom, Dad). Example times realistic.
- No medical claims in Caregiver content (it's reminders and alerts, not care).

## What's working in the category (research, Dec 2026) → formats to use
1. **Mental-load hooks** (the big family-organizer brands built campaigns on "what is your mental load worth"): "You're not the household's reminder app." "Who's the default parent in your house?"
2. **NFC "sticker hack" demo** (NFC chore hacks went viral with parents on TikTok): "This sticker checks off chores by itself." "The $4 sticker that ended 'did you feed the dog?'" (per-sticker cost = $24.99/6 ≈ $4.17; say "about $4").
3. **Stop-nagging / points & rewards** (chore apps sell on less nagging, friendly competition, leaderboards).
4. **Relatable POV / mom-humor** text Reels: "POV: you ask who fed the dog and three people say 'me.'"
5. **Versus / myth-vs-fact**: fridge chart vs. a tap; "I'll remember" vs. a tap.
6. **Use-case lists** ("Where to stick them"): saves well as carousels.
Algorithm notes: Reels win reach, carousels win saves/engagement, stories keep followers warm. Consistency beats volume. Hook on frame 1; name the topic in the first caption line.

## Content pillars (rotate; check the log)
A. Mental load relief · B. Sticker hack / how it works · C. Family mode (kids, points, photo proof) · D. Use cases / where to stick it · E. Caregiver (max 1 in 7 posts) · F. Offer / starter pack (max 1 per day)

## Copy rules
- Slide text: short. Hooks ≤ 8 words. Body lines ≤ 12 words.
- Captions (carousel/reel): first line = hook that names the topic; 40-110 words; one CTA ("link in bio"); 5-8 hashtags from the bank. Stories have no caption.
- Hashtag bank: #Tapsolutely #TapItKnowIt #ChoreChart #ChoresForKids #KidsChores #FamilyOrganization #MentalLoad #MomHacks #ParentingHacks #ParentingTips #HomeOrganization #FamilyLife #NFC #NFCTags #SmartHome #DefaultParent #ChoreApp #MomLife #DadLife #CaregiverLife
- Alt text on every carousel item and image post.

## Reel creative direction (the bar is top-tier, not templates)
Reels are made with the motion engine: `python3 bot/motion.py spec.json OUTDIR` (scene types in its header).
Every Reel must have: a frame-1 hook (text on screen within 0.1s), a story with a turn (problem → sticker → payoff), 15-25 s length,
beat-synced original music with a "drop" when the sticker gets tapped (`drop_at_scene`), SFX on every action, and the CTA end card.
Vary bpm (100-124), emoji objects, names, chores and scene order so no two Reels feel the same. Change the hook style every time.
Recipes (mix and remix; invent new ones in the same spirit):
1. **Group-chat skit**: chat (hook + 4-6 messages arguing + punchline overlay) → slam → tap → checklist → cta.
2. **POV slam**: slam ("POV:" hook) → tap → points → cta.
3. **Old way vs. a tap**: versus → tap → checklist → cta.
4. **Speed-run routine**: slam ("Morning routine, but every chore checks itself off") → tap (dog) → tap (pills) → tap (door) → checklist → cta.
5. **Kid motivation**: chat (kid asks for MORE chores) → points → slam → cta.
6. **Caregiver peace of mind** (max 1 in 7): chat (adult kids checking on Dad's pills) → tap (💊) → slam ("Know without calling.") → cta.
7. **Myth-busting**: slam ("No batteries. No hub. No app download.") → tap → cta.
Characters are clearly fictional skits (Mom, Dad, Leo, Maya, Biscuit the dog...). The blue sticker mascot with eyes is the brand character.
Never present a skit as a real customer, a review or a testimonial.
Captions for Reels: open with the joke/hook, add a comment prompt ("Tag the person who always says 'not me'"), then the offer.

## Renderer
`python3 bot/render.py spec.json OUTDIR` (see the header of bot/render.py for layouts). Layouts: hook, statement, steps, grid (4 tiles), versus, phone, bullets_phone, cta.
- Carousel: first slide hook or statement (add "Swipe →" in sub or footer), last slide cta.
- Reels: use bot/motion.py (not render.py). Story: 1 slide via render.py.
- Look at every rendered image before posting; fix overflow or cramped text.
- **Every video must have audio.** render.py adds original synthesized music (bot/music.py, seeded by the slug so each Reel sounds different) plus a tap chime on each slide change, and refuses to output a silent Reel. Never post a video without an audio track.
