# Choosing a cover by eye: design for the live line

Status: design only (22 Dec 2026). Nothing here is built or switched on. Replay 16 tested the method in shadow.

## Why

Replays 10 to 15 tuned thresholds on a detector's box. The box does not know what a viewer sees: a back view, a speck, a
fist and a face in shadow can all score well. Mohammad's rule is about seeing (a full picture, a recognisable character,
the face and head fully in frame, clearly lit), so the picture is chosen by looking.

## What separates a cover that passes from one that fails

- Passes: one figure owns the frame, the head sits in the clear band above the headline, there is light on the face or
  helmet, and the headline lies on the chest. Mostly made art: key art, portraits, a held shot in a trailer.
- Fails: a gameplay screenshot cut down to a phone shape. A back view, a tiny figure, a face in shadow, a head running
  into an edge, a HUD, or the headline over the only face.
- So which picture is used matters more than how it is cropped.

## What replay 16 measured (22 Dec 2026)

228 stories, the same as replay 14, judged twice by fresh viewers under the brief used for replays 14 and 15.
On target: 161 (70.6%) and 158 (69.3%). Replay 14 had 45%, replay 15 had 28%. Both viewings pass the same 148 covers.
Both fail the same 42: 25 for a head cut by an edge, 9 too small or lost in a busy scene, 4 too dark or unreadable, 2 with no
character, 2 logos too thin.

The lesson for step 2: the chooser's own reviewers were told a tight face crop is fine, and the rule says it is not. Whoever
chooses, reviews or scores must work from the same words: the whole head, with hair, hat, ears
and horns, inside the frame. These covers also had two rounds of review, so a live choice made in one go will score lower.

## The steps

1. **Server, no key.** When a story's facts are fixed, `candidates.py` collects the official pictures (hero, portrait,
   capsule, screenshots, page art) and the trailers' key frames. It writes one numbered contact sheet with a ruler on two
   edges, plus `candidates.json` (number, address, second of the trailer, size). It judges nothing.
2. **A Claude run looks.** The Reel desk already views every cover. It opens the sheet, picks one picture and writes one
   line per story into `choice.json`:
   `{"n": 11, "x": 0.50, "y": 0.20, "head": 0.28}`: which picture, where the centre of the head is, how tall the head is.
   Optional: `bottom` (show nothing below this point: subtitles, a HUD), `lift` (a dark picture, at most 2.0), `s` and `yc`
   (size and height asked for by eye), or `{"logo": true, "why": "..."}` when no picture has a character.
3. **Server, no key.** `choose.py` cuts exactly that crop, the kit composes the cover and runs its own checks (size, text
   fit, text over the headline, no picture used on another story).
4. **The same run looks at the finished cover** and may correct the numbers, twice at most. Then it takes another picture,
   and the logo only after that.
5. **A different fresh viewer says pass or fail.** Whoever chose never approves its own cover. Only a pass is used.
6. **If any step is late or fails, today's live cover goes out.** The kit never holds a Reel back.

## Rules the server enforces, whatever the choice says

- Only addresses that were on the server's own contact sheet: the choice gives a number, not a link.
- One picture never covers two stories (kept in a used-pictures list, by address and second).
- Numbers are clamped (zoom, lift, position), so a slip gives a weak cover, never a broken file.
- No key, token or login is needed on the server, and none is stored there.

## What it costs

- One contact sheet and one finished cover per story for the chooser, one finished cover for the approver.
- Trailers: only the key frames are read, so a sheet takes seconds to a couple of minutes, mostly the download. It should
  run when the story is briefed, not when the Reel is due.

## Open before it could be built

- Games with no Steam page need their own source of official pictures (the publisher's page or the Reel's own footage).
- Where `choice.json` travels: the desk's existing slip is the natural place, so no new permission is needed.
- Breaking stories may be too fast for it. They would keep today's cover.

## What replay 17 measured (23 Dec 2026)

100 stories the kit never saw, one per game, chosen once by fresh viewers who never saw a finished cover. The choice now
names the four edges of the whole head and the kit refuses a picture that cannot show it whole.

- 54 covers were made. On target: 36 (67%) and 35 (65%) in two viewings; with the logo fallback 48 (89%) and 46 (85%).
- 46 stories got no cover: 33 headlines did not fit (replay 16 had headlines written short by hand), 11 had no official
  picture source, 1 picture was refused with no logo, 1 had no logo.
- 14 of the 42 picture covers show cut game titles or other text from the art, which breaks the house rule on readable
  text. The viewing brief does not ask about it. Without those covers, 25 and 24 of 54 are on target (46%, 44%).
- 7 choices were refused because the chooser's fit check did not test the `bottom` limit and the kit did.
