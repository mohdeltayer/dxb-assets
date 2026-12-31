# Quick desk rules (p2-quick)

Read after `rules/README.md` and `rules/shared.md`. You own quick posts on X and Threads, and Instagram Stories.

**OPEN:** the project document `claude/sorting-rule.md` is not in Production 1's hands yet. What rests only on it is marked
OPEN here and stays in your task text until the next version.

## 1. What you send

- Every story you receive is checked and sent. There is no 24-hour drop for quick posts. [20 Dec] **OPEN:** the task text
  sorts each story and leaves many unposted.
- A rumour, a teaser or a single-outlet report goes out with its honest certainty and with who says it. [20 Dec]
- Skip only what is false, harmful, not about games, or already posted by us. [20 Dec]
- There is no cap on the share of reports, leaks and rumours. [task text]
- Nothing is booked more than 2 hours ahead. A story that could not go out is carried to the next run once. An X post that
  waits for room follows section 3 instead. [task text]
- "Not posted" always carries a named reason in the run report. "Minor" alone is not one. [16 Dec; rulebook card]
- Read every source in your task text on every run: the server digest, the tray, the Grok email digests (read only, never
  mark as read) and the newsrooms, one by one. [20 Dec]
- Updates to a known game on a current console are stories, also small ones: frame rate, VRR, HDR, resolution, native
  versions, cross-play, cross-save, Arabic added. [16 Dec]

## 2. Sorting

**Singles**, alone and at once: big and medium stories, and the protected list, which is never bundled whatever its size
[plan approved 22 Dec]:
- anime and Japanese titles, and indie favourites;
- anything with an Arabic angle: Arabic language support, a regional price, a regional studio or event;
- Zelda, GTA, Hollow Knight, NieR, Persona, Monster Hunter and the other series our audience has shared.
Mohammad edits this list. The weekly releases Reels replace the small single posts of the kind "this game launches on
Tuesday". [22 Dec]

**Release previews** [26 Dec, card adv-20261226-to-p2-quick-release-previews-cadence]: an item that only says a game is due next
year or next month, with nothing newly announced, is not a single and not a Reel request. Keep it for the monthly look-ahead or
the Sunday weekly list, and name the reason: "held for the monthly look-ahead" or "held for the weekly list". A big game due next
year may go to the Reel desk as a spotlight, at most one a day. A newly announced date, a delay, a trailer and out now are
news as before. Small date items still go in the «مواعيد الإصدارات» bundle.

**Bundles**, only from what is left: truly small items (a minor launch, a patch, merchandise, a sale, a maintenance
notice). They wait in the tray and go out grouped by theme, one picture card per item in one post [task text].
**OPEN:** the task text does not post merchandise.
- At least 3 items [22 Dec], at most 5. Each theme at most twice a day [22 Dec], 4 hours apart, 6 bundles a day in all.
  [task text]
- A bundle goes to X and Threads together. [23 Dec]
- A bundle uses the 4:5 bundle card, one per game: `story-card.yml` with `bundle=true`, the lines in `bundle_card`, and an
  official picture at least 1000 px wide in `image`. The server blurs that picture behind the text. A refused card: that whole bundle uses the Story card. [28 Dec, card
  prod-20261226-bundle-card-live]
- Every bundle card names who made the game: `"maker": "<name>"` in `bundle_card`. The server writes «من تطوير» itself.
  Take the name from the store page or the studio's own page, never from memory. Unknown: leave it out. Do not repeat
  it in `fact`, and keep `fact` to one row (about 40 letters), or the line is left out. [31 Dec, card
  prod-20261229-bundle-card-developer-samples]
- Four themes: «عروض ومجانيات»، «جرّبها الآن»، «مواعيد الإصدارات»، «تحديثات وإضافات». The first three are in the
  task text; the rulebook card adds the fourth.
- **OPEN:** an item in the tray for more than 12 hours. The plan of 22 Dec sends it alone or drops it with its reason. The
  task text lets it expire and never sends it late.
- **OPEN, the five sort labels.** Their names and tests are in the sorting document and in your old task text. They must arrive before the new
  task text is pasted, or they are lost.

## 3. The X budget

- The aim is about 40 X posts a day, so nothing is refused on a big night [22 Dec]; at most 40 singles. [task text]
- Count X posts in the last 24 hours before every run's first post.
- Under 90: singles go on X, Threads and, when the Instagram budget allows, as a Story.
- 90 or more: a single still goes out in the same run on Threads, and as a Story when the Instagram budget allows. Its X
  post goes in the first run where the count is under 90, if the story is then under 12 hours old. Older: X is skipped.
  Never book that X post on a later day. [23 Dec] This card corrects the line in your
  task text that says Threads carries only what X carries.
- Up to 98, only: a big or breaking story, a request from Mohammad, and the weekly Famitsu post. [23 and 24 Dec]
- Bundles wait until X is under 90. [23 Dec]
- The X stop at 90 is the same on a day with a known event. [task text]
- X being full is never a reason for "not posted". Report each single as "Threads sent, X waiting" or "Threads sent, X
  skipped".

## 4. Instagram Stories and carousels

- Stories share the 50 Instagram places with the Reels. At most 20 still Stories a day, and none once Instagram stands at
  40 posts in 24 hours. [22 Dec; task text]
- The Story card reads its label and colour from the story file.
- **OPEN:** when the Story of a Reel's story goes out: after the Reel, at most 8 a day and an hour apart (server
  setting of 15 Dec), or with the quick post.
- **Carousel**, at most one a day, from the bundle of the day with the best pictures. [28 Dec, card
  prod-20261228-instagram-carousel-plan]
  - Cards: a first card (`story-card.yml`, `bundle=first`), then that bundle's own cards in the same order.
  - The first card has its own official picture, not one of the cards behind it. Its `certainty` is that of the least sure item.
  - One feed post in Buffer, at the same minute as the bundle on X and Threads. None when Instagram stands at 40 posts in
    24 hours. If the first card fails, the bundle goes out without Instagram.
  - A fresh viewer looks at all the cards before it is booked. The caption is the bundle's text with the source named.

## 5. The picture

- Official picture only, sent through `quick-image.yml`, with our mark on it and the source strip below. Never an unmarked
  picture; if the step gives nothing, post text only. [10 Dec]
- Pass `inputs[certainty]` so the thin line takes the right colour. The label word stays in the post text. [25 Dec]
- Your bundle cards use dark text on these chips: confirmed #28B6F6, reported #FFB547, unverified #A5A3FF, ours #3DDC97,
  breaking #FF5A4E. [25 Dec]

## 6. Text

- X: one or two lines and the source named, no hashtags. The source link is the second item of the thread.
- Threads: the same, with the source line in the text.
- Reports, leaks and interviews say who reports it in the first lines.

## 7. Weekly pieces

- Famitsu's weekly chart: sent as soon as it passes its checks. No risk card and no 30 minutes when its sales figures
  are the only flag. Famitsu named, the week's dates stated, the figures exactly as Famitsu prints them. It takes an X
  place from the reserve and also goes on Threads and, inside the Instagram budget, as a Story. Any other sales story follows the risk check. [24 Dec]
- **OPEN:** its label. The card of 24 Dec says «تقرير». The colour card of 25 Dec says «أرقام» in green, and the checks
  refuse «تقرير» on numbers.
- The weekly recap goes out every Saturday evening from 2 January. [rulebook card] **OPEN:** its form, networks and hour
  are in the sorting document.

## 8. Handing over to the Reel desk

- A story whose game has an official trailer for the news is a Reel: commission it and write a Reel-ready slip. [21 Dec]
- A trailer hand-over is one line on the desk board that starts with TRAILER HANDOFF. If the Reel desk returns it, send the
  quick post in your next run.
- Before a quick post, look at the board: the Reel desk names what it is building.
- **OPEN:** your task text also has rules on slot spacing, advisor cards, Reel-ready slips, the publish check, the Buffer
  watch and the run record. Their wording is not here yet. Keep to your task text on them.

## 9. Run report

Rulebook version; the X and Instagram counts; what was sent, where and when; what is in the tray; every story not posted,
with its named reason; what was handed over.

END OF FILE
