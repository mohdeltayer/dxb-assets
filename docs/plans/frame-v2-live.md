# Plan: the v2 frame as the live Reel layout (written 8 Dec 2026; live only on Mohammad's yes)

Mohammad answered Adopt on the frame samples v2 card (7 Dec 21:57 Dubai): "write the plan and replay the last 10 Reels
first; the frame goes live only on his yes to that plan". Publishing stays on hold. This plan replaces "The Reel layout,
locked (7 Dec)" only once he says yes to it; until then nothing in render_job, the slip lane or the rule files changes.

## What the frame is
- Cover, about 1 s: the game's key art placed once with the hook (the adopted 7 Dec cover rules, merged 8 Dec); store
  banners and art with stickers shown whole in a rounded frame on their blurred copy, the hook above.
- Body: the key art blurred and dimmed as the ground; the section pill (news kind) and the game's title on the top row;
  one rounded 16:9 window (900 to 980 px wide) playing the job's own shots in order, never cropped, ultrawide sources with
  soft bars of their own picture, opening on a bright clear frame; up to two fact tiles (date, price, figure, status);
  the story card, its sentences one after another, each up long enough to read; our platform chips; the slim footer.
- End card unchanged.

## Where it plugs in
1. `templates/frame.py` (promoted from `templates/samples/frame7dec.py` and `framereplay.py`): `build(job, video)`
   renders the body and joins the cover from `opener.build` (the live cover code, not the samples' own cover: the
   replay's Fortnite Crew cover put the hook on the FORTNITE logo, which the live cover now refuses).
2. `render_job.default_layout`: footage-led jobs take `"layout": "frame"`. Kept out, as today: designed pieces
   (Famitsu weekly, series episodes, spotlights, retro, editions with cut-outs, tribute, the T0 breaking card), voiced
   Reels (the voice is master; a narrated frame is a later step), and `"frame": false` on one job.
3. Text: the card lines are written for the frame, as in the samples: the slip and the job carry `"frame_card"`, two
   to four short card lines (one sentence each, the key figure in [brackets] for the accent), written with the other
   texts and through the grammar stage. The replay showed why: cards cut automatically from the spoken paragraph read
   as fragments at both sizes («وهي لعبة جانبية من»، «Xbox و PS5 و», a platform name split). Without `frame_card`
   the server falls back to whole sentences of the spoken paragraph at 64 px, never a half sentence. Every line opens
   on an Arabic word; a name wider than the card drops its Latin bracket, then takes the short game name.
4. Facts: tiles read from the job (`"frame_rows"` when the slip or job names them; else a date, a price word, the
   headline figure, «غير مؤكد» for تقرير/تسريب/شائعة). One fact, one place: a card sentence that only repeats a tile is
   dropped from the card.
5. Content gives way, never refuses: when the window, tiles, card and chips do not fit the height, a tile goes, then
   the chips; the window never goes under 900 px.
6. Sound: the sound ladder unchanged (trailer, music stem, franchise theme, our bed).
7. Lists and numbers: a list Reel keeps one item per shot in the window with the card naming the item; a numbers Reel
   shows its figure in the first tile with the count-up.
8. Checks: the four hard stops only. qc reads the card band and the tiles for text outside the safe zone.

## Rule files on his yes
CLAUDE.md, STYLE.md, docs/history.md and ops/READ-FIRST.md: "The Reel layout, locked (7 Dec)" is replaced by "The
frame (Mohammad, <date>)", with the sizes he picks below.

## The replay (8 Dec, branch frame-samples, cards/test/frame-replay and frame-replay-64)
The last 10 published jobs rebuilt on the frame from the job alone (no hand-written spec), cards at 76 and at 64 px.
- Built: 7 of 10 at both sizes (Drake, Attack on Titan 3, Taskbar & Dragons, GT7, Fortnite Crew, Mjolnir, Spyro).
- Not built: Rayman (a picture in its job has no link; fails on main too); the GOTY list (a list needs its item
  layout, item 7 of this plan; the Ocarina name is wider than the card); Galactic Racer (the samples' own cover search
  ran past 10 minutes; the live frame uses the live cover, item 1).
- Fortnite Crew: stretches of the replay file show broken picture though it decodes without errors: a fault in the
  replay script's joining step, not the frame; the live lane's smear and decode checks stand, and the merged code is
  replayed again before it goes live.
- Picture: the window, tiles, chips and footer held on every built job; ultrawide GT7 kept its soft bars; the window
  opened on a bright frame.
- Text: fragments at both sizes (item 3). A card also repeated the date tile («يوم 5 ديسمبر»): item 4 drops it.
- Covers: the samples' own cover put the Mjolnir hook over the FORTNITE logo; the live cover (adopted 8 Dec) refuses
  that place (item 1).

## Decisions needed
1. Card size: 76 px (v2; about 18 Arabic characters a line, two lines) or 64 px (about 24 a line, three lines, a
   whole sentence). Recommended: 64 px with written card lines.
2. Written card lines (`frame_card`) on every story: yes or no.

## Roll-out after his yes
1. Merge, then the replay rule (last 10 jobs in jobs/done on render-replay) on the merged code.
2. The first three live Reels on the frame are the samples (he reviews in Publer); publishing resumes only on his word.
