> From the switch to the rulebook (quick desk planned Monday 28 Dec 2026, Reel desk Tuesday 29 Dec), the rules in `rules/` win over this file, which stays as history. Until your task text names `rules/README.md`, nothing changes: keep following your task text and this file.

# Working on Digital Lounge (and DXB-KNIGHT)

The rules in force on 24 Nov 2026, grouped by topic. The full dated history (every case, test, number and the reason
behind each rule) is unchanged in `docs/history.md`; a heading here names its section there in brackets. When a rule
changes, update this file, `STYLE.md` and `docs/history.md` in the same commit. Where this file and the history differ
on a detail, the history wins and the difference is raised with Mohammad. No em dashes anywhere, in posts, cards or notes.

Reading order for a production run: `ops/READ-FIRST.md`, `STYLE.md`, this file, dxb-queue `desk/board.md` (trimmed daily
to the last 24 hours). Open `docs/history.md` only for the section a task needs.

## 1. The accounts

- **Digital Lounge (ديجيتال لاونج)**, the Arabic games news outlet ("the regional IGN"): X @the_digilounge, Instagram,
  Threads. Every story goes to all three at the same minute with the same Reel. Outlet voice, no first person. Games only:
  news, hardware, business, the Gulf and Arab scene, esports when big or regional; film or TV only for a game adaptation
  gamers talk about; no AI, phones or general tech. National days are not covered. [Two accounts]
- **DXB-KNIGHT (@DXBNIN)**, Mohammad's English personal account: on hold (option B, 11 Oct). No routine production; a
  hero piece or a take is built only when he brings one, and an opinion piece is DXB-KNIGHT only. Its card rules (ask
  for his take first, `single` with art on top, chips, fast lane) are in the history. [Two accounts; Always ask; Chips]
- **Off:** TikTok (dropped 1 Oct), YouTube Shorts except the original-material lane below, Snapchat (paused 9 Oct),
  Postiz (shut down 22 Oct; never used again). Threads, X and Instagram run through Publer.
- **YouTube original-material lane** (trial from 17 Oct): our own data and graphics only (Famitsu, numbers, lists, Gulf
  prices, retro, his hands-on), a cut under 35 s, Arabic-first title; trailers never go to YouTube. [Two accounts,
  YouTube lane]
- **Mohammad's inbox** (https://claude.ai/artifact/AwcHX88eyTrUAL9pc4j4AW, collection `items`): information only since
  21 Nov (failures, corrections, a one-line note that a special piece is scheduled). Publer is the review screen: he gives
  feedback in the advisor chat; nothing waits for a tap. Cards carry what he needs to decide without opening links; the
  Status tab fields (`picked_up_at`, `progress`, `outcome`) are kept. No tokens or ids in an item; done items older than 14 days are deleted. An advisor memo he approves in the inbox is
  applied as if he had pasted it and recorded in CLAUDE.md, STYLE.md and docs/history.md. [Mohammad's inbox]

## 2. News and sources

**What we cover.** The whole games slate for Arabic readers, regional stories leading more often than on English
outlets, plus anime-style, HoYoverse, mobile (PUBG Mobile, Free Fire, CoD Mobile, Supercell, Roblox) and football (EA
SPORTS FC, eFootball). No quotas; news value decides. Every story file carries `genre` ([primary, second]). [Wider
monitoring]

**Speed and age.** Being first in Arabic is the point. A story is dated from its first report anywhere, not from the
relay; an Arabic outlet is never a lead on its own (trace it to the first report). A story the Arabic press has not
carried is still news at 24 to 48 hours (the text says when it broke). Older than that with nothing new: drop it, unless
it is regional news the wider press missed. [Read every unread digest; Evergreen spacing 3]

**Urgency tiers** (games-news-editor skill): T0 breaking (showcase announced with its time, shadow drop, official
date/delay/cancel of a major game, hardware price or reveal, closures, deaths) publishes the minute it passes the checks,
simplest template, never into a slot; a message from Mohammad starting "T0:" is breaking by definition. T1 fresh reveal
under 45 minutes. T2 routine in the rolling queue. T3 evergreen fills gaps. Expansion passes and DLC with an official
trailer go out on announcement. [Publishing; desk/board.md standing orders]

**The ladder and labels.** رسمي / جديد when the primary confirms every fact on screen; تقرير when a credible outlet
reports it (text names the outlet and «لم تؤكد [الشركة] الخبر بعد»); تسريب leaked material; شائعة anonymous or social.
Never louder than the source. عاجل is rare (once or twice a week at most); most news is جديد. A country chip
(الإمارات، السعودية ... in bright indigo) only when the country is the story. Reports, leaks and rumours are welcome for reach, at most one post in three, never in the
breaking lane. When in doubt, publish with the honest label; what the text states stays verified. [Speculation for
reach; When in doubt]

**Colour and label are two signals** (Mohammad, 25 Dec 2026; `templates/certainty.py`; switch `colour_by_certainty` in
`ops/cadence.json`, false returns the colours and checks of before). The COLOUR of the hook block and the chip says how
sure the news is, the job, story or slip field `"certainty"`: `confirmed` azure (the company or a primary says it),
`reported` amber (a credible outlet, not confirmed), `unverified` periwinkle (rumour or leak), `ours` green (what we
compile: guides, lists, weekly episodes, on this day, recaps), `breaking` crimson. The LABEL says the kind of news, the
most specific that fits: متوفر الآن، موعد الإصدار، تأجيل، السعر، تحديث، نظرة أولى، أرقام، حوار، التقييمات، فعالية، دليل، في مثل هذا
اليوم، رأي، جديد. رسمي، تقرير، شائعة and تسريب are the label only when no kind fits. An outlet reports a delay: «تأجيل» in
amber, and the text still names the outlet and says «لم تؤكد [الشركة] الخبر بعد». Without the field it is read off the
label and the sources (outlets only = reported). One story, one label and one colour on every surface. The slip check and
the copy edit refuse رسمي or تقرير on a story of kind delay, price, numbers, interview, reviews, update or out now.
Published posts are never rebuilt for this.

**What counts as a source** (9 Nov, r4). A primary is the company's site or store page, its official YouTube or X post
(an official video is a primary for what it shows and says), a press wire or a filing. One credible outlet is a source
(تقرير). The scout searches for each story itself; a newsroom front page that does not show it proves nothing. A lead is
rejected only for: no_source (after a search, with what was searched, confirmed by the editor), denied by the primary,
harmful_or_out_of_scope, duplicate with nothing new. Not reasons: single outlet, no written primary, the date only in a
video, a relay, waiting for a statement, under 48 hours with no Arabic coverage, no trailer, variety. Orders and
handoffs come before the scout and only Mohammad drops one. No silent holds: a carried lead names what it waits for and the next run decides it. Store prices stay in the
currency the store returns (Xbox and PS Store UAE in USD, Xbox Saudi in SAR), never converted. Lists:
`newsroom/sources.md`. [Coverage over caution; Scout additive trial]

**Console and feature updates are filed; every unfiled item has a reason** (Mohammad, 16 Dec 2026; case: Warframe on Switch 2 adding a 40 Hz mode and docked VRR, GoNintendo 22:23 Dubai on 15 Dec, listed under Not filed with no reason). 1. Performance and feature updates for a known game on a current console are stories, filed as minor: new frame-rate or display modes (40 Hz, 60 or 120 fps, VRR, HDR), resolution upgrades, native Switch 2, PS5 Pro or Xbox versions, cross-play or cross-save added, Arabic language added; the primary is the developer's patch notes or post when it can be found. 2. Every item under Not filed carries its own reason in three or four words ("already filed <date>", "no new fact", "not gaming", "opinion only", "spoilers", "list only"); an item with no reason is not allowed, and when the only reason would be "minor" it is filed as minor (production decides what is too small). 3. A console or platform update is never skipped only because it is small; when unsure, file it as minor. 4. Overnight, never more than 3 hours between digests while new items exist.

**Excluded:** Al Jazeera and every affiliated outlet, institute or platform, on any topic, also through republishers.
[Verify against primary sources]

**Article text only** (Mohammad, 15 Dec 2026). Every source page is read as its headline, publication date and article body only (`sourcetext.article`: reader comments, related links, adverts, navigation, share blocks and review widgets removed by page structure, never cut to a length). Reader comments are never a source, for facts or for the risk level, on any site. The copy edit, the final viewing and the risk check read the same clean text. Test: templates/test_article_text.py (the Push Square Until Dawn 2 page; an injected comment must not change the risk). A failure after the encode is not a failed render: the failed step is run again on the same file (up to three times) and re-encoded only when the file itself is broken or gone; it never counts against the two-render limit. [Article text only, 15 Dec 2026]

**The pre-publish gate** (every post): check the primary, the reporting outlets and a news search for a denial or update
(10 minutes; 5 on the breaking lane), note `gate HH:MMZ: ...` in the approval note. Dates, times, prices, deadlines and
figures come from the primary itself; publisher over store, with the time zone. Read the whole primary (Update,
Correction, changed date). A post queued more than six hours ahead is gated again within the hour before it publishes;
a dated story built more than 12 hours before its slot is rechecked in full. Attribute a company's numbers to the
company. A change at the source after we post is an update (chip تحديث, or رسمي confirming a تقرير), never "correction"
wording; our own error is deleted and reposted within the first hour, after that Mohammad decides; an update never states or
implies that the source changed when the error was ours. Live posts are never changed afterwards unless Mohammad asks. Every case gets a line
in `newsroom/corrections.md`. [Verification without delay]

**Beat sheet and focus.** Every brief names its family from the advisor board «Beat sheets: nine story families»
(product, announcement, numbers, people, setback, leak or rumour, release, debate, fun) and writes the focus second by
second from `notes/scenario-recipes.md`: one thing on screen at a time (no story line while the person window or a card
opens, no strip coming in under a new line). Product, announcement, release and deal stories get the WHERE AND HOW MUCH
frame (every platform as a logo, the price beside each in AED with the dirham sign or USD marked, the date, unknowns said
«لم يُعلن السعر بعد», held 2 to 3 s). A new image and a new fact every few seconds, a payoff in the second half; no length
cap (12 to 20 s of story is a guide; handson and edition are exempt). A closing question only on stories readers argue
about, never on launches or prices. Event kits are prepared before predictable shows (TGA, Directs, State of Play).
[Beat sheets; Scenario recipes; Hook rule; Advisor memos C 13]

**Story brief before lines.** Every job gets four lines first (hook: the one surprising thing; why now; what it means for
players here; payoff) plus the story-type items in `newsroom/reel-check.md` (interview: who, where, two or three short
attributed quotes; delay: old date, new date, reason or none; out now: platforms, AED price, what it is; numbers: figure,
period, source, comparison; trailer: what is new in the footage; people: who, role, the news; event: Dubai time, where to
watch). Read `newsroom/editorial-memory.md` for the story type; add an entry the same day for each hold, correction or
praise. [Story brief and editorial memory]

**Sources and names on screen.** People are labelled by role at first mention («المخرج ...»), always when the name is
also a game or studio. X and Threads text names the source of every quote, report, rumour, leak or interview in a few
words. A reader's "source?" is answered from the story file (outlet, date, and link on X and Threads; no link on
Instagram), drafted for Mohammad. [Sources and names]

**Sensitive details.** The game always runs; the detail stays general. LGBTQ content: the general word («الزواج»،
«العلاقات العاطفية»، «خيارات العلاقات») everywhere, shots that do not show it, never a false detail or a denial; a
regional ban quotes the authority's own wording. Evolution, religion, politics and real conflicts: neutral, attributed
(«حسب وصف الاستوديو»), no first person, headline leads with the news. Legal, piracy, hacking and leak enforcement:
neutral and attributed, no how-to, no tool names or links, never the leaked material, official footage only, our bed.
Bans and censorship carry the official decision and the publisher's response only, no commentary (chip رسمي or
تقرير). Mods and community records need the creator's permission and an on-screen credit. A breach takes the عاجل skin
only on official confirmation and never shows methods. Every brief carries a "sensitive" line. Nothing graphic (blood, gore, finishing kills, sexual content) in any Reel;
pixel-art and stylised hit effects are not gore. No AI-generated visuals of hardware or people; any AI image used is
labelled an illustration; never add an AI label to official footage to get past a platform flag. [Culturally sensitive details; Legal, piracy; Full-screen format]

**Variety.** A game or series posted in the last few days does not come back without real news; no two posts in a row on
one game or publisher; spread a slot's picks across publishers. [Variety]

**Scout and work order.** Every Production 2 run starts at the keeper's work order (keeper-status branch
`keeper/work-order.md`) and executes it top to bottom: alarms, Mohammad's orders (T0 first), open handoffs, the digest
head and the scout's carried leads, the next slot, the caps; then a Haiku scout reads the server digest, the Grok email
digests (dxbknight-digest@agentmail.to, read only, never mark read) and the official newsrooms, and returns up to five
ranked leads. Scout verdicts parsed by the server (source_confirmed, source_unreadable, mismatch, DENIED) are on the
work order; a source_confirmed lead is built without another search. Each run writes `newsroom/scout/<stamp>.json`
(`newsroom/scout_file.py`). An unfinished run writes a row in desk/incomplete.json; the next run picks it up first.
[The work order; News scout; Scout verdicts; Server speed C to E]

**Evergreen.** News first. Evergreen (`kind:evergreen`, chip دليل, approved openers in `newsroom/names-ar.md` section 3,
never a «ليست خبرًا جديدًا» line) runs overnight (00:00 to 07:00 Dubai) and by day only when no news is buildable and the
board shows the search beyond the digest with each rejected lead. Never two evergreen in a row; none within 3 hours of
the last between 08:00 and 24:00 Dubai (the slot stays empty). Quiet hours, in order: fetch footage and warm the picture cache for the next day's dated stories, pre-build shell Reels
for news due at a known time, bank evergreen pieces. The bank is `newsroom/evergreen.md`; a used piece is marked
`used <date>`; the bank floor counts undated ready pieces. [No plain indigo ground 2; Evergreen spacing; Rules into the
gate 2, 7]

**Series and events.** «الطريق إلى GTA VI» and «الطريق إلى Ocarina» episodes open on the series intro, never reuse a shot
or audio stretch from an earlier episode (ledgers in `notes/`), and sit outside the look rotation. Famitsu weekly sales:
`famitsu-weekly.yml` every Thursday from 16:15 Dubai builds the sales_full Reel; the Thursday 18:10 Dubai check-in writes
the texts and schedules it. The weekly Famitsu sales Reel is exempt from the cadence (Mohammad, 26 Nov and 3 Dec 2026):
it is scheduled the moment it passes, at the next 5 minutes, on Instagram, X and Threads together; a Reel scheduled within
15 minutes either side of it moves to 15 minutes after it (never a published post); never a duplicate of Production 2's
short single-game Famitsu Reel. The Game Awards co-stream
(10 Dec, YouTube, his voice, OBS): countdown Reels from 3 Dec, the announcement Reel on 9 Dec with the Dubai time, clip
Reels from 06:30 Friday; plan `notes/tga-costream-plan.md`, check-in set for 3 Dec. Confirmed dates only in `newsroom/events.md`. [Series sections; Japan sales; TGA]

## 3. Arabic

- Written for Arabic readers, never translated from English. Two passes on every text: write with
  `arabic-games-film-editor`, then the `arabic-grammar-review` stage (required edits applied before anything is
  scheduled; suggestions and uncertain cases noted). On the slip lane the slip carries `grammar_review` for exactly its
  current texts (`slip.py grammar-sha`); any text change needs the stage again. Load the skills, the glossary and the
  references the text touches fresh for every batch; never from memory. [Arabic writing; Burning Sword 4]
- `arabic/house-glossary.md` overrides both outside skills; every correction Mohammad makes goes into it. Names and
  spellings: `newsroom/names-ar.md`.
- Names: games, series, characters and platforms stay in English as the publisher writes them (never in Arabic letters;
  the text check stops a game spelt in Arabic). Companies, studios, outlets and people: Arabic then the Latin in brackets
  at first mention, Arabic alone after (5 Dec 2026: on screen, the household companies in the glossary's list are Arabic only,
  no bracket; STYLE.md "Writing rules, 5 Dec 2026"); a name names-ar does not list is written in Latin as given (never a refusal) and
  goes to `names_to_review`. Credits use the credit ladder (section 4). [Two accounts; Names rule correction]
- Direction: every post, paragraph and on-screen visual line starts with an Arabic word. No Arabic prefix glued to a Latin
  name on screen («لجهاز Switch 2», not «لـSwitch 2»); no sign at the end of a Latin name or number on screen or in post
  text («43%» without +; New Game Plus spelt out; % on screen as «بالمئة»). Hashtag lines lead with #ألعاب
  #أخبار_الألعاب.
- Verb first and tense (Mohammad, 5 Dec 2026): hooks, headers and story lines are Arabic verbal sentences, verb first
  («سينتهي اللعب أونلاين في Power Rangers», not «اللعب أونلاين في Power Rangers ينتهي»). What has not happened yet takes
  سـ (سينتهي، ستصدر، سيصل); the present is for what is happening now; the past for what has happened (صدرت، أُعلن). Read
  every hook aloud before the job is committed and rewrite one that sounds translated; the grammar stage checks the cover
  line and the header too (glossary row "Verb first and tense").
- House words: release verbs (a release date still to come takes ستصدر; out now متوفرة الآن or صدرت اليوم; coming to a platform ستصل
  إلى or قادمة إلى + platform; announced with no date أُعلن عن; an event or product launch تُطلق; never a bare تصل for a
  date). A physical edition is «النسخة المطبوعة» only («المادية»، «ورقية» are refused). «حتى نفاد الكمية» for countable
  stock. Western digits. AED prices with the Central Bank dirham sign left of the digits.
- Plain words: write for an Arab reader who knows no English genre words; a term a casual reader would not know (ووشيا)
  fails "does it make sense". Say what a name is at first appearance («فريق ميامي هيت لكرة السلة»). Lines are one spoken
  paragraph cut into beats; the subject is named before any pronoun; no line opens on و unless it continues the line
  before. [Burning Sword 5; Say what a name is; Lines are one spoken paragraph]
- DeepL: the whole story in one piece (forward), plus stock phrases, retail terms, dates and prices in two to four
  English phrasings; pick the term an Arab reader expects, spell-check it (DeepL wrote نفاذ for نفاد), note the choice.
  The back-check confirms meaning only. DeepL output still gets the house rules. [DeepL both ways]
- Never «يتبقى» in the Ocarina countdown: «باقي N يومًا».

## 4. Reels: templates, picture, text and sound

**One Reel per story**, 9:16, 1080x1920, the same file to Instagram (Reel), X and Threads. Safe zone x 96 to 910, y 285
to 1480. End card `outro.py` (2 s, mark, platforms, jingle) on every Reel. [Full-screen format; Reel end card]

**Templates are closed and never refuse** (18 Nov; frozen until Mohammad approves a card; no new checks before 2 Dec).
The builder takes the template, adds clip, music and text in their places. Four hard stops only: a wrong fact flagged by
the brief (`fact_flag`), graphic content, unreadable text (outside the safe zone; a Latin word, digit or bracket first on
a visual line; a glued prefix; a flipping sign; the game in Arabic letters), a video that does not decode. Everything
else is a warning with an automatic fallback (qc.json `warnings`, `ladder`). The regression rule: a new or tightened
check runs on the last 20 published Reels first; any change to reel.py, render_job.py or softgate.py passes the last 10
jobs in jobs/done on render-replay before it goes live. [Templates never refuse; The 16:9 fallback, replay rule]

**Text is fixed, never refused** (Mohammad, 25 Nov 2026, after the 24 to 25 Nov outage, 16 hours with almost nothing
posted): only the four hard stops refuse. `textrules.split_sentences` never splits on a full stop inside a name or an
abbreviation (Bros., Dr., St., No., Vol., a version like 1.9.0; a full stop followed by a lowercase letter, a digit, or
a Latin word after a Latin word is not a sentence end). `textrules.fix` (render) and `slip.autofix` (slip lane) rewrap a
line or paragraph that opens on a Latin word (the break moves, «لعبة» goes before the game name, or the first Arabic
word moves to the front), shorten a headline too long for three lines at 60 px (platform and source words first, then
the news word and the game name), and fix em dashes, Arabic-Indic digits, flipping signs and hashtags on X and Threads.
The grammar review's hash is checked against the editor's text, before autofix. [Text is fixed, never refused]

**Crop fix: every shot framed, never refused** (Mohammad, 26 Nov 2026, after the Dragon Quest Monsters Reel: the monster
half out of the frame on the right, empty desert held for 5 s, HUD text cut at the left edge). Before the render,
`shotgate.frame_problems` reads three frames (start, middle, end) of the 9:16 window every footage shot uses, and the
server fixes what it finds:
1. Subject: a character, creature, face or vehicle cut by the window edge, or a window with no subject (ground, sky or
   wall), is re-aimed on the subject, then moved to the nearest stretch of the same trailer that has one (up to 3 s
   either way); if neither works, the Reel takes the 16:9 showcase layout. Never a half face or an empty frame.
2. Stylised and cartoon games (monsters, mascots, anime, Nintendo; `shotgate.stylised`: the job's genre or game name,
   or `"stylised": true/false`): the person, vehicle and animal detector cannot see their characters, so the Reel takes
   the 16:9 showcase, not a saliency guess. A character detector for stylised art is the next step.
3. HUD or on-screen text crossing the window edge: re-aim, another stretch, else the showcase.
4. No footage shot over 4 s unless it moves and its subject stays in the window: longer shots are trimmed to 4 s and
   the time goes to a neighbouring shot that stays clean.
The showcase covers the whole Reel (the layout's bands carry the headline and lines), not one shot. Autofixes, never
refusals; a long shot no trim could fix is a warning. A shot checked by eye can be waived with
`"frame_ok": [[file, start, reason]]`. [Crop fix, 26 Nov 2026]

**Trailer news shows the new trailer** (Mohammad, 28 Nov 2026, after the Hollow Knight: Silksong Sea of Sorrow Reel ran
the base game's old Steam trailers and viewers wrote "you showed the game trailer, not the DLC trailer"). Autofix only,
never a refusal; the Reel ships.
1. When a story is about a new trailer, DLC, expansion, update or reveal, `render_job.check` compares each footage video's
   publish date with the story's date (`templates/newfootage.py`: a Steam trailer's upload stamp in its path, a dated URL,
   the item's `"published"`, or the file's Last-Modified). Footage more than 3 days older than the announcement cannot
   carry the Reel: get the new trailer from the official source (publisher YouTube, press site, the official X post's
   video, the store page; the 26 Oct rule). A builder who has the new trailer's file sets `"published"` on its item. The official trailer of the exact content the story is about, released days before the story (a launch whose trailer came out earlier), is marked `"own_trailer": true` by the builder and skips the age check, never a false `"published"` date (8 Dec 2026, Teardown Rally: the 4 Dec Rally trailer counted as old and the Reel ran the base game).
2. If the new trailer is not reachable: official key art or screenshots of the new content with a slow pan, and the
   on-screen credit says what it is («اللقطات: صورة رسمية للمحتوى الجديد»). Never old footage presented as the new trailer.
3. The server's order: the new trailer from the same official source (`footage_source` read again for a video dated on
   or after the news); then official stills of the new content (the og:image of the story's official pages, then of the
   outlets that carried it, 1000 px wide or more), our bed under them; then, with neither, the old footage stays
   credited as the base game («اللقطات: من اللعبة الأساسية لا من العرض الجديد»). Each step is on the picture ladder.
4. Director QA asks: trailer news, is it the actual new trailer? Old footage carrying trailer news is a `wrong_subject`
   fix naming the new trailer's official source.
[Trailer news, 28 Nov 2026]

**Footage resolves the exact game** (Mohammad, 11 Dec 2026). Case: the new Ace Attorney game revealed at The Game Awards ran on Steam app 787480 (Phoenix Wright: Ace Attorney
Trilogy, 2019): every shot was the old game's brand movie with English promo text burnt in, and nothing on screen said
so. Autofixes (`templates/exactgame.py`); the four hard stops are unchanged.
1. A Steam app counts for a game only when its store name, normalised (letters and digits, a Roman numeral read as
   digits, either side of an «A / B» double title), equals the job's game or one of its "game_aliases"; a name that only
   contains it is no match (render_job `_steam_app` and `game_footage`, the watch finder, the opener's key art lookup,
   the slip lane's source and footage library entries). A DLC or edition story keeps its base game's app, never a
   sequel's predecessor. No match goes on to the publisher page and the other allowed routes, never YouTube.
2. A new-game story (a new game revealed or announced, a first trailer: "new_game", kind new_game or first_trailer, or
   «لعبة جديدة», «جديدة بالكامل», «لعبة X جديدة», «أول عرض للعبة», "new game", "first trailer" in its texts) never takes
   an app out before the story date. Older series footage is never its fallback: the reveal trailer (the game's own
   Steam app), then official stills of the story's primary page, then a quick post only (slip state `quick_only`, story
   file written, no job; a job with "quick_only": true and "quick_only_reason" stops at the render's assets station).
3. Stand-in footage (an item's "stand_in", or the job's "stand_in") carries an on-screen note naming it («لقطات من X»،
   «الصور: لعبة X») and a caption line; without both it is dropped at the assets station and the ladder above runs.
   A shot checked by eye is waived with "exact_game_ok": true on its footage item.
Replay case: `ops/replay-cases.json` (the Ace Attorney v1 job). On only with the assets station (ops/cadence.json "stations": {"assets": true}, Weekend rollout Block 1); "footage_exact_game": false turns this part off inside it.
[Exact game, 11 Dec 2026]

**New default Reel layout: opening card, then the trailer at 16:9** (Mohammad, 1 Dec 2026: 9:16 cropping is hit and
miss). Replaces "fill is the default, band is the exception" (7 Nov) for trailer and footage Reels. Default on every
lane from 2 Dec 2026 (Mohammad: no sample review; he reviews in Publer and the first three live Reels are the samples):
`render_job.default_layout` gives every footage-led job the layout, opening card, flat bands, whole-sentence blocks
(`showcase_rows` 3, `story_blocks`) and head 76, before the footage is fetched. Kept out: numbers, people, list, debate
and card-led templates, jobs with cards, person windows, products, the storybook page, the design pass, tribute or
inserts, breaking and عاجل, Famitsu, series episodes; `"new_layout": false` opts one job out.
1. Opening card, about 2 s (`templates/opener.py`, job key `"opener"`; final look, Mohammad, 1 Dec 2026, after two
   mockups): a frame of the news itself (the new trailer or the item the story is about) fills the whole 9:16 screen edge
   to edge, cropped to its subject; never generic or unrelated art, and no solid indigo ground or band over it. The text
   sits straight on the picture in our colours: the news-kind line large in the theme accent («عرض جديد»، «موعد الإصدار»،
   «تحديث مجاني»، «تأجيل»، «متوفر الآن»، «تقرير»), the game and the key fact in ink white under it («من Professor Layton»،
   «للعبة Xenoblade Chronicles 3»، «على Switch في 17 ديسمبر»), the chip in azure, the play mark and a short source line;
   only a soft dark shadow and a light gradient behind the text. Every line opens on an Arabic word; all text inside the
   3:4 grid window and clear of the Reels icon corner. Before the encode the frame behind the text is measured (mean
   brightness and spread): a bright or busy frame gets a stronger shadow, and one too bright moves to another frame from
   the same trailer. The first frame is the grid cover; the sound is the trailer's own, running on into the Reel.
2. Then the trailer at 16:9, full width, uncropped, in the middle, its own sound (the showcase box). Above it the chip and
   headline for the whole Reel. Below it the story as whole sentences, two to three full lines a block, each block up long
   enough to read once (`"story_blocks": true`, `"showcase_rows": 3`); the source and credit line under the text.
3. The bands are designed: house indigo or the game's skin colours with the wave lines (`"showcase_bg": "flat"`); never a
   blurred copy of the clip. Everything inside the safe zone (x 96 to 910, y 285 to 1480).
4. Kept: the end card, chips, Arabic-first lines, the content and shot rules. The crop checks (half face, cut text,
   subject) apply to the opening card only.
5. Numbers, people and list templates keep their own layouts for now. [New default layout, 1 Dec 2026]


**New layout on every template** (Mohammad, 2 Dec 2026, after the Rayman Legends Retold reviews Reel went out in the
old look). No exemption for numbers, people, list, reviews, explainer or quote. 1. Every Reel opens on the opening card,
the cover: a still frame of the news (2% push-in), the news kind large with the game («التقييمات»، «أرقام»، «مقابلة»،
«قائمة», then «للعبة …»), the chip, the source and its jingle. 2. The body is the 16:9 window: footage uncropped, headline
above, 2 to 3 full lines below. Our cards (numbers, reviews, list, explainer, quote) sit in the window over the game's
trailer, dimmed, the count-up kept (`showbox.card16`); a people story's photo and name plate sit in the window on the
first footage shot (`showbox.person16`) and the opening card takes the photo. The design pass and inserts (frame, kit,
insert) are dropped in the new layout. 3. Pieces designed full-screen keep their body and still get the opening card
(`render_job.designed`): Famitsu weekly, series episodes and the spotlights (Ocarina, GTA VI, the storybook), retro and
on-this-day, editions with product cut-outs, the tribute variant and the T0 breaking card; with no footage shot the
opening card takes a still of the Reel itself. "new_layout": false keeps a job's old body (the opening card stays).
4. The chip matches the kind of piece, whatever template builds it (`render_job.piece_label`): a review roundup or a
review (template reviewscores, kind reviews or scores, or Metacritic, OpenCritic or «مراجعة» in the headline or spoken
text) carries «التقييمات», never «تقرير», on the chip and the opening card («التقييمات» then «للعبة <game>»), with the
stats jingle; an interview piece (a people or quote story with the person speaking or interviewed) carries the
INTERVIEW chip «حوار» and the opening card says «مقابلة»; عاجل is never changed. Captions open with the same word.
A story that only names a person on another template takes «حوار» only when its text says the person spoke to an outlet
or in an interview («لموقع»، «في مقابلة»); a statement in a post or a press release stays a report (14 Dec 2026, nWay:
«أكد رئيس الاستوديو ... في منشور على LinkedIn» had taken «حوار»; `render_job.is_interview`, INTERVIEW_WORDS).

**Blurred backdrop behind the window** (Mohammad, 3 Dec 2026). In the new layout the bands above and below the 16:9
window are a blurred copy of the same clip (`showcase_bg` "blur", the default from `default_layout`): the clip enlarged
to fill 9:16, heavily blurred (`reel.SHOW_BG_BLUR` 40, nothing readable), at about half brightness (`SHOW_BG_DIM` 0.50),
moving with the clip. The sharp 16:9 picture stays where it is with a soft feathered edge (`SHOW_FEATHER` 28 px, the
backdrop laid back over the box edge), no hard line. Headline and lines stay as they are on a soft dark shade behind the
text. This reverses the 30 Oct "no blurred fill" rule for this layout only: `fillcheck.blur_backdrop` exempts it from the
blurred-fill and empty-band checks. Opening card and jingle unchanged.

**Sourcing, cover quality, fixed text size, platform chips** (Mohammad, 4 Dec 2026; case: Marvel's Iron Man, revealed 3 Dec
about 20:00 Dubai, its official trailer on IGN's video page as a clean 4K file from 21:00; the server's first trace was a
4Gamer item at 05:58 and there was no Reel 12 hours later; the same for the Pokémon Emerald and Crystal Collection and the
six Devolver games). All autofixes: they repair and continue, never refuse a Reel.
- A. Watch feeds (`ops/backoffice/watch/sources.yaml`, detection only: title, link, time; no YouTube download, no logins,
  no cookies, no yt-dlp): Electronic Arts (the channel at @ElectronicArts; @EA is an unrelated channel), Marvel
  Entertainment (it carried the Iron Man reveal at 13:00Z), Konami, Activision (@ActivisionGames: the feed works, last
  upload June 2024) and IGN's video listing (feedburner ign/videos, every 10 minutes, read as an outlet).
- B. Big-story signal: every digest item carries `big` and, when true, `big_reason`; big items are listed first
  (`ops/backoffice/watch/big.py`). True when three or more outlets carry the story within two hours, or the title names a
  name on `newsroom/big-names.txt` (editable; platform names count only for platform news, never from a channel's
  "| PS5 Games" tag), or a first-party reveal, release date or price for such a name. An outlet story can be big; the
  breaking list is unchanged.
- C. Footage finder (`ops/backoffice/watch/finder.py`, on every big item and trailer story at each hourly digest, 170 s a
  digest, cached per item): the publisher's own page (a vertical cut first), IGN's video page (largest file, 4K where
  offered; `templates/footage.py` reads IGN's newer mediaconvert files too), Steam (store search, name must match), the
  Nintendo and PlayStation store pages. Each entry: link, resolution, length, from; the copy checked carries the decode
  check (whole file) and the logo check (frames across the file read for an outlet's name and a fixed corner bug): a copy
  with a third-party logo, bug or sting through the picture is skipped, a bumper at the start or end is cut around
  (`trim`); a logo is never cropped or blurred out. Nothing found: `"footage": "none"`.
- D. Cover and stills: every candidate frame is scored (framepick: a clear subject, sharp, well lit, centred, no burnt-in
  text, slate or black); the best one is used; none qualifies: the official key art (the job's key art, the art file, then
  Steam's library art). The hook's contrast is read on the chosen frame and the shadow strengthened when needed. The same
  scoring on every still, and each Famitsu row prefers a screenshot with a clear subject.
- E. One fixed text size, locked: story lines 56 px Dubai Bold, three lines at most (about 32 characters a line); the
  header above the trailer 76 px, two lines (about 24 characters a line; a third line at the same size before anything
  shrinks); the cover hook 84 px, two lines (about 22 characters a line; three at the same size, else the headline). Type
  never shrinks or grows; a block over three lines is split into the next beat.
- F. Platform chips: a job's `"platforms"` list (a slip's `platforms` passes through) draws small chips in each console's
  colour (no pink) under the hook on the cover and under the header for the first 4 s of the body, inside the safe zone and
  clear of the top right corner. No list, no chips. More than four: two rows, then the four main ones, then none in the body
  when the picture would be too small.
- **Opening, every Reel (Mohammad, 25 Dec 2026): hook-first.** The first 2.5 s are one official picture full screen with one
  block (the new thing in the story), then the chip and one line (its one fact). It replaces the still cover of the rules
  below on every kind of Reel (charts, breaking, voiced, full trailers). "hook_first": {"block", "line"} in the job gives the
  two texts (block one or two rows, line optional); without it the cover hook gives them. The server picks the picture
  (`hookpick.py`: a clear character first, no printed title) and places the block clear of faces and titles. Undo:
  ops/cadence.json "cover_hook_first": false. Frozen: no change to the opening without a card Mohammad approves.
  The grid tile is the first frame, the block only (Mohammad, 25 Dec 2026): in Buffer the thumbnail offset stays empty or
  0, never a later moment, or the tile shows the chip and the line. The render stops when the first frame carries either.
- Cover (same day, points 5 to 7; case: Monster Hunter Wilds on Switch 2, 4 Dec: the cover was the "Capcom Presents"
  slate cut at the edge, on dark rocks, with the whole news in three lines over a dark band). The cover text is a hook,
  never the news sentence: two lines at most, about six words (`opener.short_hook` cuts a longer hook or headline at a
  clause, never inside a Latin name or on a connector, drops a «رسمي:» label and puts «لعبة» before a leading game name).
  No band or dimmed strip behind it: our colours with the soft shadow on the letters only; a frame the text does not read
  on is replaced by another candidate, the picture is never darkened. A publisher slate, a title card, a ratings card or
  text cut by the frame's edge is never the cover (`framepick.judge(strict=True)` on cover candidates).
- Strip findings (same day, evening; Thief Remastered, Devolver six games, Dragon's Dogma 2 discount, Digging A Hole
  Together, Sea of Solitude, Wild Wild Eden). Autofixes, never refusals: 1. the cover is searched across the whole trailer
  (`opener.SPREAD`, eight moments from 6 to 86% of each of the first two files), every candidate ranked with a creature,
  character or face first; 2. the body never starts or ends on a fade, black, a logo or title card, an age rating or a
  pre-order slate: `frame_pick` judges each shot's first, middle and last frame, and `framepick.judge` reads slate words
  (presents, productions, rated, ESRB, PEGI, CERO, copyright, pre-order, wishlist, available now, coming soon) on every
  frame, moving the shot to a clean stretch; 3. burnt-in subtitles and title cards inside a stretch count the same;
  4. footage matches the story: when the spoken paragraph names two or more games, `game_footage` adds each named game's
  own Steam trailer that the job lacks (at most three, official store video only; none found is a warning;
  since 28 Dec 2026 only a game the job declares: its own, an alias, `"games": [...]` or a desk footage item's `game`) and
  `game_shots` puts each story block's shots on the footage of the game it names. A hook that names something specific
  (a monster, a character, a mode) needs footage or an official image showing it as the line says it; if none exists,
  the hook does not promise it (the slip writer and the director check this); 5. one look on the new layout: the house
  header drawn the same on every Reel (`ONE_STYLE` lines, skin house; no gold frame) and one chip colour from cover to
  body (the theme accent); 6. a long sentence breaks at a comma or a conjunction (و, التي, الذي, حيث, بينما, لكن, ثم,
  كما, بعد أن, قبل أن) before any middle cut.
- Cover corrections (same day, 20:30 Dubai; case: Guilty Gear Strive's new control scheme). 1. At least half a line of the
  hook's size clear between the hook's letter tails and the platform chips (`opener.PLAT_GAP`, `DESCENT`). 2. At most four
  chips on the cover, one row: with more, the four main current platforms (`platchips.cover`, PS5, Xbox Series X|S,
  Switch 2, PC first); the full list stays inside the Reel. 3. The hook sits in the upper half straight under the news
  chip, the chips directly under it (`opener.layout_top`), and the whole figure, legs included, stays clear of it
  (`framepick.judge(strict=True)`). 4. No source line on the cover; it stays inside the Reel during the clip. 5. A frame
  with a known character first (cover candidates ranked: passes, no source text, nothing under our text, face or figure,
  then readability); a sign or text cut by the frame's edge fails the cover ("POLAR S").
- Picture size, quality, opening (Mohammad, 5 Dec 2026; case: our Iron Man Reel against another outlet's). 1. The
  trailer runs edge to edge (`showcase_fit` "hero", the new default): 1080 wide and as tall as the bands allow, up to 5:4
  (`reel.showcase_box`, 610 to 760 px with today's two-line header), each shot cropped around its subject
  (`render_job.hero_crop`, judged at 80% of the width); a shot the crop would cut (a face, a figure, text) and every card
  or still stays full-width 16:9 (`reel.HERO_FULL`); never the 9:16 crop. One or two story lines at a time
  (`reel.SHOW_TEXT_ROWS`), the type unchanged; the body's platform chips go before the picture shrinks (the cover keeps
  them); a header over two lines is re-flowed into two with every word, else one middle line drops (never the game's
  line or the news line, the last), else it keeps its lines and the picture takes the old box (`reel.HEAD_TWO`;
  PlayerUnknown, 5 Dec: a phrase cut had dropped «قدّم طلب إفلاس»). 2. No feather, no denoise on
  the picture (`SHOW_FEATHER` 0; a light sharpen and the grade only); the blurred copy is only the backdrop; the
  largest official file first (footage resolver), 4K converted once to 1080p (`render_job.mezzanine`). 3. The body and
  the cover open on the hero shot: the story's shots and eight moments are judged in the cover's 9:16 window, strict,
  face first, sharpest first (`render_job.hero_first`, `job["hero_at"]`); a cover frame under `framepick.SOFT_COVER` is
  never chosen while a sharp one exists; a dark scene with a lit face is not "too dark".
- The opening comes alive (Mohammad, 5 Dec 2026): the cover still continues as one silent 2.5 s shot under the jingle
  (`opener.SECS`), hook and chips fixed over it; the candidates are ranked for calm motion after them (`opener.motion`:
  no cut, flash, shaking or fast pan, not frozen); key art, a still, or no calm motion after the best still: one slow 3%
  push-in in one direction.
- Cover frame rules (Mohammad, 5 Dec 2026; 4 of 6 covers wrong: Ocarina Metacritic a fairy, Genshin 7.3 side-on and
  cut, PUBG studio a hand with a note, GTA VI archive letterboxed with a head cut). The cover is judged with
  `framepick.judge(..., cover=True)`: 1. a face the face model found, else a whole figure at least 35% of the height
  (`COVER_FIGURE_H`); a head guessed from a body box, a hand, an object or scenery fails; 2. the subject whole (a figure
  with a face not cut at the sides or top, without one not cut at all) and the hook on none of the face (2%) and at
  most 15% of the figure; 3. no readable text in the picture; 4. black bars cropped first (`framepick.unbar`); 5. a story
  with footage of two games (each footage item's `game`, the story's own footage counting as `job["game"]`, or
  `"cover_games"`) gets a split cover, the first game named on the right, each half judged as a half, a game with no
  passing frame on its key art (`opener.split_cover`); 6. no frame passes: the official key art (`framepick.keyart`: the
  job's key art, the game-art file, Steam's 600x900 library art and hero, the og:image of the official game page), never
  a weak frame; only with no key art at all is the best frame used, and the log says so. `render_job.hero_first` uses
  the same rules for the body's first shot.
- His voice as the opening sound (Mohammad, 5 Dec 2026, D; ready, dormant until his first recording): a job with
  `"voice_open"` (an uploads file, a `live/voice/...` path, or {"file", "gain_db"}) opens on silence where the jingle was,
  and `templates/voiceopen.py` lays the voice from 0 s over the finished Reel with the Reel's own sound ducked about 20 dB
  under it (sidechain, back up in his pauses), picture copied. Process the read with `templates/voice.py` first. No key:
  unchanged; a missing file or a failed mix keeps the Reel's own sound.
- The prepared catalogue feeds the cover and the crop (Mohammad, 5 Dec 2026). The phase 1 intake's manifests
  (`$DXB_CACHE/prepared/<key>/manifest.json`: scenes, faces, side-on flag, subjects, burnt-in text, focus) are read by
  `templates/catalogue.py`, matched to a job's footage by Steam trailer id, appid and trailer name, or file URL, with the
  item's `start` as offset. Its clean scenes with a face (then a person or animal) come first among the hero opening's
  moments (`render_job.hero_first`) and the cover candidates (`opener.build`); a shot inside one clean catalogued scene
  (no text, no cut text, no side-on face) takes the scene's subject as its hero crop without a detector pass
  (`render_job.hero_crop`). Every frame is still judged by framepick; no store or no match (GitHub-hosted runners, IGN
  copies the intake does not fetch) works as before. Check a job on the server: prerender mode `catalogue`.

**Image and scene selection, every picture** (Mohammad, 3 Dec 2026; case: the Famitsu Reel's Expelled from Paradise
frame, a face cut at the edge, the game's dialogue box sliced by the crop, an empty wall behind our text). Every picture
we show (opening cards, stills, list and chart rows, each trailer shot) is judged as it is cropped (`templates/framepick.py`):
1. a clear subject (a face, a character, a creature, a vehicle, the product, or a recognisable scene); a frame that is
   mostly wall, sky, ground, fog, a loading screen or black fails; 2. no on-screen text from the source in our window
   (dialogue boxes, subtitles, menus, HUD, title cards, ratings slates, other outlets' logos; tesseract on every
   candidate); 3. the face or main figure whole, never cut by an edge of our window, and clear of where our headline,
   lines and figures sit (the frame is judged under our own text layer). Choice order: official key art (footage items
   with `"kind": "keyart"`, then the art file), a clean trailer frame (candidate moments scanned and ranked by these
   rules, not fixed times), a clean screenshot, then box art (or the best screenshot) whole on a blurred copy of itself.
   Autofix, never a refusal: the window moves across the same frame, then the shot moves to the best clean moment of its
   file (then the job's other footage, never a blocked stretch), and with nothing clean it stays with a warning. Famitsu
   rows take the row's crop, then the product's other Nintendo store screenshots (`alts`), then the contained fallback.
   Every render writes `<name>-frames.jpg` (every chosen frame as cropped, our text area tinted, PASS or FIX), committed
   with the Reel. Good picks are kept in `templates/assets/game-art.json` per game (merged by the render workflows) and
   used first next time; Famitsu's library learns the row that was shown. Budget 150 s a job (`FRAMEPICK_BUDGET`); the
   breaking profile skips it.

**Opening card hook** (Mohammad, 3 Dec 2026). The opening card's large line is a free hook sentence from the story, not
"news kind: game": the slip's optional `hook` (job `opener_hook`, or the job's `opener.hook`), else the headline. Up to
two lines in the theme accent, autofit like headlines (two lines from 118 down to 60 px, then three from 72 down to 60;
the story's own break kept, else re-wrapped), every line opening on an Arabic word; a hook that cannot fit gives way to
the headline. The news kind shows only in the chip. The card shows the hook exactly as the story supplies it (Mohammad, 3 Dec 2026:
nothing joined to it, after «متوفرة الآن للعبة X»), so the hook names the game itself (a slip warning flags one that
does not). The headline and the cover line go through the grammar-review stage with the other texts. The fact line is
gone; the source line stays.

**Opening jingle by news kind** (Mohammad, 2 Dec 2026). The 2 s opening card plays a sonic.py jingle chosen by the news
kind (`opener.flavour`), the same four-note motif in every one, cut to the card's length with a 0.3 s fade: عاجل
breaking; متوفر الآن, موعد الإصدار, new trailer and reveal launch; رسمي and updates neon; numbers, sales, Famitsu and
records stats; تقرير, شائعة and تسريب the calmer neon_c (its jingle slowed to 0.22 s a note), so a report never sounds
like a confirmed launch; retro and on-this-day retro; regional and Arabic-support guides hijaz; recaps and lists digest;
anything unmapped neon. One flavour per Reel: the end card and, on a Reel with no trailer sound, the bed under the body
take the same flavour (`job["jingle"]`, `reel(sound_fixed=True)`, no everyday-bed rotation). Reels without an opening
card (numbers, people, list, breaking, Famitsu, series) keep their end-card flavour as before.
**Stills: no pan, one push-in, cut to change** (Mohammad, 1 Dec 2026, after the Helldivers 2 Warbond Reel: one still kept
panning left and right and made him dizzy). Autofix only, never a refusal.
1. A still never pans back and forth and never reverses. Its only motion: none, or one slow push-in of 2 to 4% over the
   whole shot, in one direction (`reel.STILL_PUSH`, 3%; `reel.montage` makes a (from, to) focus one fixed crop at its
   middle, on every lane). The showcase box shows a still uncropped and still.
2. The picture changes by cutting to the next still, 3 s each (`newfootage.STILL_SECS`), never by moving across one; a
   still is not repeated over the Reel.
3. The cause was the trailer-news fallback (28 Nov): one official still on every shot with alternating 0.42 and 0.58
   pans. Now each official still of the new content is used once for 3 s, then the Reel runs on the game's own official
   trailers (motion), credited as the base game, never presented as the new trailer.
4. Before stills, motion in the usual order: the new trailer from the official source, a video file on the story's
   official pages (`newfootage.page_videos`: og:video, video tags, mp4 and m3u8 links), the game's other official
   trailers, the publisher's clips, the store page video. A trailer that is on YouTube only is named in the ladder and
   not fetched (no sign-in downloads). [Stills motion, 1 Dec 2026]

**People plate: a name or no plate** (Mohammad, 1 Dec 2026, after the Atlus / Persona 3 Reel showed a plate with only
«المنتج», no name and no photo). Autofix only (`templates/personfix.py`), never a refusal; every decision is printed
(`personfix: case ...`) and kept in the job as `person_fix`.
1. The plate needs a name. An empty name, a bare role word, or text that is not a person the story names is replaced by
   the person the story quotes, in the house form «Arabic (Latin)» (names-ar's Arabic where it lists them); the role row
   takes the story's own role phrase («المنتج الإبداعي والمخرج الرئيسي»).
2. Never a role-only plate, never an empty photo box: photo + name + role; no photo = name + role as a text plate (the
   name card); no name found = no plate at all, and the story's line carries the role.
3. The person goes into `templates/assets/people.json` with an official photo when one exists (the company's press page);
   with none, the entry is pending with what was searched, so the next story about them gets the name card.
4. It runs at slip time (`storykind.person` reads «Arabic (Latin)» beside a role word), in the text step (`autofix.text`,
   on every job, autofix on or off) and at render start. [People plate, 1 Dec 2026]

**Shot rules: nothing intimate, the shot matches the line, fill not band** (Mohammad, 27 Nov 2026). Autofixes only:
none refuses, holds or delays a Reel, and none adds a stop; the four hard stops stay the only ones.
1. Content: Reels are for a general Gulf audience. A kiss is fine; anything more intimate is not (kissing in a shower
   or bed, partial nudity, lingerie or swimwear close-ups, suggestive dancing, strip-club scenes).
   `templates/assets/blocked-stretches.json` lists such stretches per trailer ([start, end, reason], with the file names,
   repo copies and URLs on the same timeline); `templates/blocked.py` moves any shot that overlaps one, on every lane
   (auto picks, the library, respread, the hook, hand-timed shots), and the curated library never offers them. Seeded
   27 Nov by eye from the three GTA VI trailers (21 stretches; the launch trailer's two shower scenes at 36 and 43 s,
   which the car-physics Reel's 42.8 s shot ran into). A mature-rated trailer the ledger does not know (job
   `"mature": true`, a listed game, or a rating card read in its first or last seconds) is scanned once on first use by
   an image classifier at one frame a second (Falconsai/nsfw_image_detection, Apache-2.0, CPU) and the entry is
   committed with the render; a scan that cannot run is a warning. The classifier catches nudity and underwear, not
   suggestive dancing, so the director's eye stays the second check. Add by hand: `python3 templates/blocked.py add
   <trailer or file> <start> <end> <reason>`.
2. Shot matches line: `templates/subjectmatch.py` reads each shot's line (the headline for the first shot) for its
   subject (a vehicle for a driving story, a person or a named character, an animal) and the shot's middle frame with
   the autofocus detector; a shot that does not show it moves to a curated stretch tagged for it, then to a clean read
   stretch whose frame shows it. No match: the shot stands, unless it is a romance stretch, which moves to the nearest
   clean action shot.
3. (Superseded by the 1 and 7 Dec layout, see "The 1 and 7 Dec layout stands", 12 Dec 2026.) Fill, not band: a 16:9 source with 960 or more picture rows fills 9:16 at up to 2x and keeps the crop when the shot
   scan stops at its cap or finds no clean stretch (`render_job.band_or_fill`); the band (showcase) layout is for a
   source that cannot fill. The GTA VI car-physics Reel of 27 Nov took the band wrongly.
4. Fallback when no clean, matching shot exists: another shot of the same trailer, another official trailer of the
   game in the job, an official still or key art with slow motion, then the 16:9 showcase. The Reel always ships; every
   step is on the picture ladder in qc.json.
5. Director: "nothing intimate beyond a kiss" and "shot matches line" are checks it fixes, not reasons to fail. An
   intimate shot: a `graphic` fix whose `job_patch` is `{"blocked_add": [[file, start, end, reason]]}` (the stretch joins
   the ledger and the shot moves on the re-render); a shot that does not match: `wrong_subject`, the showcase step.
[Shot rules, 27 Nov 2026]

**Template by story kind** (21 Nov; the slip states its kind, `templates/storykind.py` picks): numbers (sales, scores,
charts, player counts, results) take the numbers template, a figure card counting up on the game's own moving footage
after the hook; people (interview, quote, hire, departure) take the people template; debate takes hook and fact, one
view per beat, the question last; reveal, date, delay, update, deal, free release and launch take trailer. Unclear: a
trailer Reel. Review roundups of one game take `reviewscores` (numbers fetched by `templates/reviewscores.py`, never
typed; totals read within 180 minutes; on the slip lane from 2 Dec 2026: label «التقييمات» plus a `review_scores` block
with `mc`, `oc`, 4 to 6 `spread` rows and `high` and `low` verdicts, format in `templates/slip.py` review_problems;
the build reads both aggregators and leaves the totals card out when the read fails). Editions and bundles take `edition`. T0 takes the simplest template. Formats and
caps: `templates/formats.py` (no template a third time in a row, card-led at most two in six, four per template per
Dubai day; the gap rule may override caps only on Mohammad's word). [Audit of 21 Nov 1; Review-scores; formats]

**Picture.**
- Footage first: official trailers, gameplay, the publisher's own clips (publisher vertical cut, 4K, then 1080p; never
  social downloaders, fan uploads or YouTube downloaders). Trailer news shows that trailer, credited. Stills only when
  no motion exists; stills move smoothly (4x zoompan). Stand-in footage is named on screen («لقطات من Fortnite»).
- Picture ladder: a crop to the subject inside the 2x enlargement cap; then the showcase layout (the 16:9 trailer full
  width in the middle, headline above for the whole Reel, lines, facts and credit below, the same footage blurred and
  moving behind; never a small box in a blur of itself on other layouts); then stills; then our card. The server takes the
  showcase on its own for letterboxed footage, burnt-in text under our text, a scan with no clean stretch, three renders
  of one story in 24 hours, or a Director picture fault. [Full frame; The 16:9 fallback; No rejection]
- Shots: picked from the server's shot read (`prerender.yml` mode shots, `"shots": "auto"`) or the footage library
  (`templates/footlib.py`, `templates/assets/game-stretches.json` for curated stretches), in source order, centred
  subjects that fit a 9:16 column, faces with look room, no title cards, slates, burnt-in subtitles or text cut by the crop,
  no shot repeated or overlapping (`render_job.respread`). Every beat says what must be seen and why that frame; footage
  is illustration unless it demonstrates the claim (a trailer never proves a frame rate or player count). Something
  changes every 3 to 4 s; the news line lands on the strongest shot; the last two seconds before the end card are a
  picture. [Every beat says what must be seen; Shots that work vertically]
- Cover variety: the hook may not repeat a recent opener or cover; the server goes down story stretch, another stretch,
  another trailer, key art with motion, showcase (`render_job.hook_pick`, `templates/variety.py`). Check the cover by eye:
  a library label can be wrong (24 Nov: "lowrider crew 15.5 s" was the title card; removed).
- No plain indigo ground behind any card: card-led Reels sit on the game's moving footage or key art, dimmed and credited;
  multi-game charts put each game's art beside its row. Numbers wear their game (official logo plate, theme near the
  game's palette). The end card keeps its indigo. [No plain indigo ground; Numbers wear their game]
- Skin by genre (`storykind.skin_for`): sci-fi kit for sci-fi, cyberpunk, space, mecha; fantasy kit for RPG, fantasy,
  soulslike, MMORPG, metroidvania; house for the rest, multi-game, business, hardware and عاجل. Look rotation
  (`templates/looks.py`) keeps styles and themes from a third in a row; series episodes are outside it. No pink or magenta
  in our own colours (game footage may be pink); عاجل is crimson.
- People stories show the person: the official photo (library `templates/assets/people.json`, then a build-time
  Wikidata/Commons lookup, credited with licence) in the window with the name and role on frame 0 beside the headline,
  stepping aside at 3.5 s; no photo: a lower-third name plate, never an empty box or a game frame. A person joins the
  library the second time they are in the news; after a slip leaves someone `pending`, run `people-library.yml`. Never social crops,
  fan edits or AI likenesses. [People Reels; People photo at build time]

**Text on screen.**
- Headlines sit in the safe band, never over a face or the subject of the shot. In a collaboration story the other
  side's footage is illustration only; the game's own official trailer leads. Avoid stills with someone else's watermark
  or low-resolution art that needs upscaling.
- Headline: a hook in news words (number, stakes or surprise; never a question first, never a label), never louder than
  the source, names the game for a one-game story (the server adds «لعبة <name>» if missing), at most two lines at 100 px
  stepping down to 60 (three lines only on the live fallback), never repeating the chip word. The first frame is the grid
  tile: recognisable subject, moving, readable at grid size, clear of the top-right 140 px corner of the 3:4 window.
- Lines: full sentences or clauses (`templates/linecut.py`), up to two visual lines each, 3 to 6 per Reel, cut only at a
  sentence end or comma, never inside a name, a Latin run, a number with its unit or a phrase; not tied to shots; each up
  long enough to read (`reel.read_secs`, about 14 characters a second plus 0.5 s, 2.2 s minimum); no line before the
  headline band clears. One fact, one place: never the same fact on a card and in a line; over one of our cards a line is
  one visual line at most and clear of the card's text. Every job carries `spoken`, the story as one paragraph of 2 to 3
  sentences; the lines are that paragraph. [Story lines are sentences; Headline rules]
- Credits: every clip that is not ours carries an on-screen credit while it shows. The source line under the headline
  carries source and date only; «لقطات من ...» is its own credit lower down. The credit ladder (`templates/creditfit.py`,
  `reel.source_forms`): full form, Latin names only, short names (names-ar section 4), primary source alone, date dropped,
  then 32, 30, 28 px, then two lines; measured on the rendered pixels; never dropped or off the frame. [Credit ladder;
  People photo at build time 2]

**Sound.**
- The footage's own sound by default. Ladder (`render_job.sound_ladder`): the trailer's audio split (Cocktail Fork: music
  stem under the whole Reel, each shot's own effects back, speech dropped); its music stem alone; the franchise theme
  from the franchise library (`templates/franchise.py`, publisher's own trailers only); our bed. Our bed first only for
  stories with no game (Famitsu chart), our graphics, stills, retro (8-bit flavour), tribute (calm bed) and legal stories.
  `"music_only": true` keeps only a clean music stem or fails. [Audit of 21 Nov 2; Trailer audio split; Music-only]
- Voiced stretches: whole sentences, story lines in the pauses, a faithful Arabic subtitle when the speech is the news.
  English speech under unrelated Arabic text reads as a wrong subtitle: avoid it.
- No added effects over footage; our effects belong to our graphics only (a card entering, a counter, the end card), one
  family per Reel. Beds come from `templates/sonic.py` (our own motif; rotated through the bed ledger; evolving palettes
  on long clips). [Sound effects match the picture; Sound]

**Director.** A separate agent, never the builder, looks once at the look frames and the strip and asks two things: is
the text true (factual_error), and does it make sense to an Arab reader (unclear_text); graphic content stays a stop.
It writes `jobs/director/<job>.json` (format in `jobs/director/README.md`) and pushes it; it never runs presubmit. A
picture fault is never a send-back: the server renders the showcase once and that version posts. [Director verdict is a
file; No rejection 2]

## 5. Publishing and Publer

- **Publer is the main storyboard** (23 Nov): the only record of what is scheduled and posted (workspace "The
  Digi-Lounge", UTC+4). The board, logs and story-file statuses are notes. Before preparing any story and again before
  every submit, read Publer's scheduled posts and the last 48 hours of published posts and run
  `python3 templates/publercheck.py posts <saved lists.json> --story <id>` (exit 0 prepare, 3 replace, 1 stop). Same story
  (label `story:<job>`) or same game and news: skip it and note it on the board. A v2 replaces v1 only while v1 has not
  posted (delete v1's scheduled posts, schedule v2 at v1's minute); if v1 posted, v2 is not posted. [Publer is the source
  of truth; Publer is the main storyboard]
- **Who schedules:** Production 2 is the posting lane. Production 1 never schedules a Production 2 story; it hands it over
  on the board (Mohammad's direct order overrides for that story). Special pieces (debates, first-of-their-kind, series)
  are scheduled at least 60 minutes ahead where timing allows, with a one-line inbox note.
- **How:** the server step (`templates/serverpost.py sweep`, `server-post.yml` on every keeper tick) schedules a Reel on
  a Director pass, renders once more on a fix, and schedules anyway 20 minutes after the render with no verdict. Until
  `PUBLER_POST_KEY` exists it writes the Reel "ready": the work order shows a serverpost-ready alarm with its slot, and
  Production 2 submits it with the connector: one `submit_publer_posts` call per account (Instagram as a Reel, X,
  Threads; accounts from `lookup_publer_accounts`, never written into files), same minute, story-file texts,
  `media_url` from the public dxb-assets raw URL, then `get_publer_job_status`, then `serverpost.py scheduled <story>
  --slot <ISO>`. No ids, keys or response bodies in the repository, logs or board.
- **Labels on every post:** `kind:<news|evergreen|series|breaking>`, `tpl:<template>` (tpl:showcase for the showcase),
  `skin:`, `sound:` (trailer, franchise, bed), `genre:`, `story:<job name>`; reuse existing spellings
  (`list_publer_labels`, `newsroom/publer-labels.md`).
- **Split by platform** (Mohammad, 24 Nov 2026): X and Threads get the quick post, Instagram gets the Reel. For every
  verified news story the server renders an image card with `templates/quickpost.py` (fast_ar: official key art, a Steam
  screenshot, a curated stretch of the game or a frame of its official trailer; our chip and footer, Dubai type, never
  another outlet's logo) in seconds (`quick-post.yml`; the slip lane starts it, the server tick picks up any verified
  story without one) and schedules it on X and Threads with the story's short text (`quick_x`/`x`, `quick_threads`/
  `threads`: one or two lines, the source named, no hashtags on X, the source line on Threads), labels `kind:quick
  tpl:quick story:<job>`. Publer check as for Reels. Quick posts are spaced `quick_spacing_min` (10) among themselves,
  apart from the Reel spacing, and do not count toward the Reel buffer, the ahead alert or the gap alarm. T0: the quick
  post first, within 10 minutes of detection (dispatch `quick-post.yml` at once; the server schedules it 2 minutes out).
  The Reel goes to Instagram as before and to X and Threads as its own post at least 2 hours after the quick post, with
  the story's `reel_x` and `reel_threads` (a different first line that leads with what the video shows; without them
  Instagram only); a quick post older than 24 hours keeps the Reel off X and Threads. A story with no quick post keeps
  the Reel on all three at one time. Without `PUBLER_POST_KEY` both are written ready (alarms quickpost-ready and
  serverpost-ready with each network's time) for the connector, then `quickpost.py scheduled` / `serverpost.py
  scheduled`. Switch: `ops/cadence.json` quick_live. [Split by platform]
- **Texts:** X and Threads short (one or two lines that hook, source named, no hashtags; Threads may add a source line).
  Instagram caption: a first-line hook that differs from the headline with the game's name and the news word in its first
  five words, the full story, then `#ألعاب #أخبار_الألعاب` and two story hashtags; no links; the caption stands alone and
  names the game by the second sentence. Source follow-up: one X reply with the source link; on Instagram the source in a
  short Arabic line, no link. Post text and the Reel never carry the same text word for word. [Caption; Publishing through
  Publer 4]
- **Cadence** (`ops/cadence.json`, read through `ops/cadence.py`; nothing hard-codes spacing): 30 minutes between posts by
  day, 60 at night (00:00 to 08:00 Dubai); never more than 60 minutes without a post by day or 2 hours at night; a
  finished Reel takes the earliest free slot unless the note gives a reason (embargo, dated launch, Mohammad's hold);
  the bank floor is 6 ready evergreen pieces (buffer_target); Mohammad is pushed when fewer than 2 Reels are scheduled
  ahead in Publer (08:00 to 24:00 Dubai). Breaking news may break the spacing. Strongest non-urgent
  Reels go to Thursday 17:00 to 21:00 and Friday 19:00 to 22:00 Dubai. Round the clock: verified news posts at night too.
  Never ask Mohammad for a time (29 Nov 2026): the cadence decides. A finished Reel takes the next free slot; when the
  slots ahead are taken it goes in between two posts, at least 15 minutes from each. A submit cut off (worker restart,
  time passed) is retried on the next run at the next free slot, never parked. No card or digest says "needs a time
  from you". [Constant coverage; Overnight cadence; cadence]
- **After each slot** check all three posts read Published. Instagram gets the full-quality file (on "download failed"
  retry the same file once before a smaller copy). Captions stop at 2200 characters on Instagram, 500 on Threads; before
  reusing a caption, check its last line starts with #ألعاب. Trial Reels for pilots only, never news. Not used: RSS
  automation, AI captions, recycling, recurring posts, spintax, AutoShare.
- **Hard stops before posting:** never a known wrong fact, graphic content, unreadable text or a broken video. Published
  posts are deleted only by Mohammad; production may delete its own scheduled, unpublished post when the gate fails, then
  requeue. A failed post is rescheduled once, then reported with Publer's reason.
- **dxb-queue publish.yml stays disabled** (`if: false`); never push `queue/**` to any branch of dxb-queue.
- **Morning digest** by 07:30 Dubai: every post since 23:00, one line each, strip path in `cards/`.

## 6. Server, runs and safety

- **Rendering:** every Reel renders on the server (`render-live.yml` on the self-hosted dxb-render-1; two render slots
  once lanes 2 and 3 are registered; a job past the free slots overflows to the GitHub runner, `render.yml`, at once,
  `templates/assets/server-lanes.json`). The runner keeps its Python packages in a cache keyed on
  `templates/requirements-render.txt`; an install step that hangs past 5 minutes is re-dispatched once; a runner render
  that fails falls back to the server queue (render-live `lane=server`), never to nothing. Read a run's step times
  before cancelling it; never call a render hung under 15 minutes; never re-run an old run, dispatch a fresh one on main. Breaking renders: `render-breaking`. The container has no Dubai font: never
  commit the fonts (EULA), never print or upload them; the runner fetches `dubai.zip` from the private dxb-fonts repo with
  `FONTS_TOKEN`. [Render runner; Server lanes]
- **Jobs:** a job file in `jobs/live/<name>.json` (format in `render_job.py`) is dispatched by name; after the render it
  moves to `jobs/done/`. The slip lane (`slip.yml`, a slip in dxb-queue `desk/slips/`) builds story file and job with no
  model step. A third render of one story, or any render after a Director PASS, needs `"rerender": {"reason", "note"}`; the fourth in 24 hours takes the
  showcase. Target one dispatch per Reel: run `textrules.py <job>` locally and prerender mode text (all text faults at
  once) before dispatching. [One render per Reel; Story slip]
- **What the server writes:** `<name>-qc.json` (verdict, warnings, ladder, sound, stage minutes), strip, sheet, dense
  strip and look frames in `cards/YYYY-MM/`, a render-times entry; a qc fail never posts. Read the strip before
  scheduling.
- **Decode and source checks** (warnings except a decode failure): full decode of every source and of the finished Reel,
  smear check, bitrate floor, block check, `lowres_ok` names the copies searched. [Damaged source footage; Source quality]
- **Keeper** (dxb-render-1 timer every 10 minutes, keeper.yml): reads Publer, writes the work order hourly from :25
  Dubai, raises one work-order alarm, no post in the last 90 minutes by day (08:00 to 24:00 Dubai), plus serverpost-ready and
  incomplete-run rows; the other checks are notes. Promises whose slot is over 3 days old are cleared. Every scheduled session prints 'overdue commitments:
  N, at risk: M' and clears alarms first. [The work order; Promises; Templates never refuse D]
- **Desk board** (dxb-queue branch desk): `desk/board.md` and `board.json` (edited together). Read it first, write your
  handoff and one run line last. It holds roles, standing orders, open handoffs, questions and the last 24 hours of run
  lines (under 30 KB), trimmed daily at 04:00 Dubai by dxb-queue `boardtrim.yml`; older lines in `desk/archive/`.
  Digest lock before dispatching watch-digest.yml. [Desk board]
- **Repos and disk:** dxb-assets is public: no tokens, Publer or Postiz ids, keys, or unreleased material in it or its
  logs. Clone it shallow, partial and sparse (`--depth 1 --filter=blob:none --sparse`); never `git log --stat` or `-p`,
  `git show` of old commits or blame (they pull every media blob); read history with `git log --format`. Delete
  downloaded footage and finished renders at the end of a run.
- **Network:** press sites, Steam, PlayStation Blog, Nintendo and their CDNs load; Google Patents, pbs.twimg.com and
  news.xbox.com refuse automated reads (use a press article with the same image); YouTube needs a sign-in, so no
  yt-dlp logins or third-party downloaders. Say when a fact is corroborated by search rather than read from the primary.
- **Skills:** `games-news-editor` for triage, ranking and scheduling; `reel-director` for briefs, builds and reviews;
  the Arabic skills above. Repo rules win on numbers and wording.
- **Delegation:** the main session keeps story choice, verification, the Arabic, judging frames and everything said to
  Mohammad; repeated work goes to cheaper helpers with the task cards in `newsroom/delegation.md`.
- **Pilots off the live path:** HyperFrames inserts (pinned 0.8.143; numbers and character cards, fallback to numgfx),
  the motion kit, web-style motion and the design pass are live only as their memos say; other pilots stay on branches
  until Mohammad approves. Parked until he reopens them: server publishing beyond the ready flow, quick bites, tiers,
  Stories, DeepL on the server, other channels.

## The cover hook is never cut (Mohammad, 5 Dec 2026)

Crusader Kings 3 director cover, 19:11: the hook went out cut mid-sentence and the king's face was cut by the edge. The
cover draws "hook" whole (two lines at 84 px), else "hook_short" whole, else the Reel stops as unreadable text (checked
in the text step before render, last word and every word compared with the job). Headers re-flow, never drop words. Limit
about 23 characters a line with a long English name, 24 in Arabic only. A face or head the crop cuts fails the cover; the
opening shot must stay clean to its end. Detail: STYLE.md "The cover hook is never cut".

## Voiced Reels: the voice is master (Mohammad, 6 Dec 2026)

One unbroken take, never cut or stretched; picture and captions timed to it (body = take + 0.5 s lead + 1 s tail, no
opening card). Captions are the script's phrases at the take's own word times; one fact card only while the voice says it;
every image fits the story and the cover names the subject (an event opens on its own material, never one game); the music
dips once and holds through the pauses. Three checks before scheduling (templates/voicecheck.py: take whole and aligned,
captions within 0.3 s of their words, last word before the end card), results on the desk board. Job keys:
"voice_master", "captions", "voice_open" with "offset". Detail: STYLE.md "Voiced Reels: the voice is master".

## Narrated news Reels, standing format (Mohammad, 6 Dec 2026)
1. What gets a voice: the top stories only, at most 7 narrated Reels per Dubai day, picked by news value (big stories
   first, then the top of Production 2's ranked list), placed in prime time where possible. Small items, roundups and
   quick posts stay text only. Breaking news never waits for a voice: it posts as text first.
2. Voice: the ElevenLabs connector, creative_generate_speech, voice HMIDA (voice_id JjTirzdD7T3GMLkwdd3a), model eleven_v4,
   generations_count 1. Never retry or repeat a generation: it spends credits. Connector missing or the take failed: the
   Reel goes out as a normal text Reel, and one line on the desk board says so.
3. Budget: 131,000 credits a month, about 600 per Reel (a 320-character take costs about 320). Before the first narrated
   Reel of each Dubai day, read account_get_usage once and write "voice credits left: N" on the board. Fewer than 5,000
   left: stop narrating for the month and write that on the board. Each narration under 350 characters
   (`python3 templates/narrate.py check "<script>"`).
4. Script: the story's lines as one spoken paragraph, plain news Arabic, verb first or the subject followed at once by its
   verb; game names in English as written, companies in Arabic only in the spoken text (كابكوم, not the bracket); numbers
   and dates as they are spoken (العاشر من ديسمبر، ألفين وسبعة وعشرين). The grammar stage runs on it before the take is
   generated, like any Arabic text. No ElevenLabs line anywhere (paid plan; Mohammad, 6 Dec 2026).
5. Build: the voice is the master (STYLE.md "Voiced Reels: the voice is master").
   a. One unbroken take, never cut, paused, stretched or re-ordered; the Reel length is set from the audio.
   b. Captions are the narration in full phrases, timed from the audio's own word times, in the script's exact wording
      (digits on screen where the voice says the number; a company may take its Latin bracket on screen).
   c. Every shot fits the sentence spoken over it; the cover (first shot) names the story's subject (the game's title
      card, the event's logo); nothing graphic.
   d. The footage sound runs ducked under the voice for the whole read (one music-led stretch; our bed only when the
      footage has no usable sound).
   e. Three checks before scheduling (`python3 templates/voicecheck.py <final.mp4> <take.mp3> <job.json>`): the take is
      carried whole (within 0.05 s), each caption within 0.3 s of its first spoken word, the last word ends before the
      end card. A failed check is fixed by re-timing picture or captions, never the audio. Results on the board.
   How, in a job (templates/narrate.py; the server does the timing):
   - the take: save the connector's mp3 to `live/<date>/voice/<name>.mp3` and list it in "footage" as
     {"file", "repo", "kind": "voice"};
   - "narration": {"file", "phrases" (the caption phrases in order, one "\n" at most), "words" (the connector's
     generations[].words as [start, end, word]; without them the server transcribes the take), "fact_at" [k, m]
     (optional: the fact row from phrase k to m), "beats": [{"phrases": [i, ...], "shots": [[file, start, focus], ...]},
     ...] (every phrase in one beat, in order; each beat's seconds split over its shots, cuts in the pauses; a shot
     written [file, start, focus, "full"] keeps its whole 16:9 frame, for a title or date card); the server never moves a
     voiced shot (no end-slate or line-match swap), so pick each one by eye on the trailer's own frames};
   - "track" [trailer, start] for the ducked footage sound (with "sfx_ok" naming the stretch) or "track": "bed" with
     "bed_reason"; "strip" for the fact row; "credits" per shot; no "lines", no "hook", no opener.
   The server writes voice_master, voice_open, captions and the shot lengths from the take; `narrate.py expand <job>
   <take.mp3>` shows the same result in a session before the job is committed. Exemplar:
   jobs/done/resident-evil-veronica-game-awards-narrated.json.
6. Labels and records: every narrated Reel takes the Publer label "sound:voiced" (in place of sound:trailer or
   sound:bed), and a line in the format ledger (`python3 templates/formats.py add <name> <template> house --voiced`), so views can be compared with text Reels at the Tuesday audit.

## Tashkeel for narration (Mohammad, 9 Dec 2026, order Part 1)
Every narrated job carries two texts with the same wording and order: "voice_script" (sent to ElevenLabs) and the plain
captions (narration.phrases). The voice script gets targeted diacritics only: numbers as vocalised words («سِتُّ ألعاب»,
never «6» or a bare «ست»; digits inside a Latin title such as «007 First Light» stay), passive verbs («يُعلَن»، «أُعلِن»), and
any word with two readings; Latin names as they are. Captions stay plain; a caption may show digits while the voice says
the word, and the timing aligns them with diacritics stripped. The pronunciation list is arabic/house-glossary.md
"Pronunciation (voice script)" (first row ست = سِتّ); add a row each time Mohammad catches a wrong reading. Tools:
`narrate.py pair <job>` (same words, no digits, list applied) before the take; after each generation `narrate.py verify
<job> <take>` (the take transcribed against the script). A wrong word: correct the vocalisation and generate once more,
never the same text twice; still wrong: a Publer draft with a note for Mohammad. This catches wrong words, not every vowel.

## Publish check, draft flag, Instagram silence (Mohammad, 9 Dec 2026, order Part 2)
The keeper (dxb-render-1 timer, keeper.yml, ops/backoffice/keeper/workorder.py) also reads Publer's drafts and failed
posts. 1. A Reel counts as done only when Publer shows it published on Instagram, X and Threads; a failed post is
rescheduled once by production, then reported with Publer's reason (alarm post-failed; not-published when a platform
is still missing 20 minutes after its time). 2. A dated DRAFT not labelled hold (hold, held, held for Mohammad) is
flagged from 30 minutes before its date ("this is a draft and will not publish"); never published or scheduled
automatically. Drafts made on his order carry the Publer label "hold". 3. Instagram silence: nothing published on
Instagram for 90 minutes between 12:00 and 24:00 Dubai gives one push and one inbox card (how long, what is next), one
per silence, silent while a hold from Mohammad is on the desk board (board.json "holds", or a line starting «- HOLD»).
Alerts only. Pushes go by ntfy (one per alarm key); cards come from keeper-status keeper/inbox.json through the inbox
mirror. No Publer ids, links or tokens in any card, log or public file. It needs the read key on the server
(/etc/dxb-keeper/publer.key); without it the keeper says "publer: not read".

## Build desk paused (Mohammad, 9 Dec 2026, order Part 4)
The nightly build desk tasks are disabled and the keeper's build alarms are off (ops/cadence.json "build_desk":
"paused", ops/desks.json PAUSED). Back only after its missing repos are added, on his word. Detail: docs/history.md.

## One story, one post: the Publer gate (Mohammad, 6 Dec 2026, after Overwatch Hudson went out twice)
Case: one Production 2 job posted on all three platforms at 10:51 and 13:00 Dubai, labelled
story:2026-12-06-overwatch-hudson-gameplay-trailer-season-6-dec-8 and story:overwatch-hudson-gameplay-trailer-season-6.
1. The duplicate check matches by game and topic, never by story name: `templates/publercheck.py gate <story id> --stage
   build` before any build, and `--stage schedule` again right before every submit, each on a fresh connector read saved
   as JSON: the scheduled posts AND the published posts of the last 2 days, every page (`--posts <scheduled.json>
   <published.json>`). A read that does not reach back 40 hours is refused. Same game plus the same story name
   (Hudson, a DLC title, a person) or the same words is a match. A match stops the job, unless the job or slip says it
   is an update and names what is new: "update": {"new": "<what is new, 4 words or more>"}.
   Each run writes a row to newsroom/publer-gate.jsonl (commit it); slip.py refuses a live slip without a passing build
   row of the last 2 hours, and checks the read's snapshot (newsroom/publer-48h.json) again.
2. A story already live is never scheduled as a second post (gate verdict "offer", exit 4). A rebuild of it is offered to
   Mohammad on the desk board, in "Questions for Mohammad", as a replacement; it goes out only on his word.
3. One naming rule: the story id is YYYY-MM-DD-<slug> (lower case), set when the slip or job is created (slip.py, t0make
   --story, the gate all refuse anything else), and the Publer label is story:<story id>, with the date, on every
   platform. The job file name may stay short; the label never uses it.
4. A work-order alarm "serverpost ready" is not proof that a post is missing: the gate (schedule) decides. The work order
   now turns a ready row whose story is already in Publer into a note: record it with `serverpost.py scheduled`.
5. Trailer news shows that trailer (26 Oct rule, now in code). A slip whose headline is about a trailer («عرض لعب»،
   «العرض الرسمي»، «تريلر») is refused when its footage is another video (the Hudson Reel ran the DMon hero trailer) or when
   any text says the shots are from an older trailer («وليست من عرض»، «من عرض سابق»). If the trailer cannot be fetched by
   an allowed route (publisher, Steam, press site, platform store; never YouTube), the story waits, or is built as a full
   job on the official key art with motion. The caption never apologises for the footage.
6. A slip starts its own render: slip.yml dispatches render-live itself. Never dispatch render-live again for a slip's
   job (on 6 Dec a hand dispatch 40 s later sent the same Hudson job to the GitHub runner as overflow while the server
   rendered it, so two copies were uploaded to Publer).

7. Same game, different fact (Mohammad, 11 Dec 2026, after the GOTY Reel was held as a duplicate of the Iraq ban
   story): the gate holds a Reel only when the game AND the news fact are the same. The game's own names (every alias in
   gamekey, «GTA VI» bringing Grand, Theft, Auto) and company or outlet names never count as the fact. Same game, another
   fact: it passes as a follow-up (Publer label "followup"). Replayed before the switch: GOTY, Iraq ban, GTA VI Online
   summer 2027 and Cyberpunk Night City Stories pass; Stranger Than Heaven's final trailer (the same 17 Dec show) stays held.

## Never hold a story for a primary source (Mohammad, 6 Dec 2026; read this before anything else)
Case: from 13:00 to 16:40 Dubai on 6 Dec nothing was built while the server offered real stories: every story was held
for an official primary, the roundups were held for want of a list exemplar, and a grammar stamp stopped a run.
1. A story with no official source within the time box (10 minutes; 5 for breaking) is published now, labelled by who
   said it: تقرير (a credible outlet), تسريب (leaked material) or شائعة (anonymous or social claims), with the outlet
   named and «لم تؤكد [الشركة] الخبر بعد» in the text. Holding a verified report for official confirmation is a fault.
2. Only the four hard stops may refuse a story: a wrong fact, graphic content, unreadable text, a broken video. "No
   primary", "single outlet", "no exemplar", "the grammar stamp", "small" and "roundup only" are not reasons.
3. Roundups (12:00, 17:00 and 22:00 Dubai) are built on the list template from `ops/exemplars/exemplar-list-goty-
   nominees-6.json` (6 items, rendered and passing on 6 Dec; its strip beside it). One item per shot on that game's
   official trailer, one line per item carrying the fact, the credit «البند n من N · المصدر: <publisher or store>», our
   bed, a closing picture.
4. A line changed after the grammar review goes back to the reviewer for that line only (`python3 templates/slip.py
   grammar-diff <slip>` lists it; the reviewer reviews it and runs `slip.py grammar-stamp <slip> --by <reviewer>
   --fields <field>` in the same run). It is never a stop: if the reviewer cannot be reached, the slip lane uses the
   reviewed wording from before the change and builds the Reel.
5. A run that builds nothing writes one line on the desk board, `- HH:MMZ p2-run ended: built nothing; ...`, naming what
   stopped each story (#1 ..., #2 ...). Two such runs in a row between 08:00 and 24:00 Dubai while the server's list
   holds a story marked big raise the keeper alarm `empty-runs` on the work order; the next run clears it by building
   the biggest lead.
6. The server's titles are leads, not facts. Before a story is ranked, read the kind of product and the date from the
   source itself (6 Dec: the server listed «Elden Ring: Raging Wolf Releases This December» as a big game story; it is
   a statue, and the date conflicts with the publisher's store).

## Full frame, and covers that pass (Mohammad, 6 Dec 2026)
1. The body is full frame: the trailer fills 9:16, cropped around its subject, with the header and lines on the soft
   bands over it. The 16:9 window is used only when the source cannot fill 9:16 inside the 2x cap, and then the job
   names the sources it tried in "lowres_ok" (or sets "layout": "showcase" with "showcase_reason" naming them). Since
   1 Dec every job had taken the window by default (render_job.default_layout); the automatic fallbacks (burnt-in text,
   stylised art, a subject the crop cuts, three tries) now keep the full frame whenever the source can fill.
2. The cover rules: a face toward the camera (a figure from behind, a helmet or a side is not a cover), whole, not
   tilted off its subject, the hook off the face, no readable text. A cover never stops the Reel (Mohammad, 6 Dec 2026
   evening): when no frame passes, the official key art, cropped to pass the same rules; when no key art passes, a
   designed cover (the game's official logo on the house ground with the hook; the name in Dubai Bold when no logo is on
   disk). Each fallback prints `opener: cover fallback: key art|designed`, goes into render-times.json and qc's log, and
   is counted in the work order's section 7b; the board line of a Reel with a fallback cover names it. Only the four
   hard stops refuse a story: wrong fact, graphic content, unreadable text, broken video.
   Cover audit additions (advisor, 6 Dec 2026 evening):
   a. The cover hook is white (ink) with a dark edge and its soft shadow on every theme; the theme colour is the
      chip's only (the teal hook on a teal Overwatch frame could not be read at grid size).
   b. The hook names the subject: every form ("hook"/"opener_hook" and "hook_short") carries the game's or the person's
      name («Persona 3 Reload تبيع 4 ملايين», never «أربعة ملايين نسخة» alone). The game, its short form, the part
      before or after a colon («Spyro», «Arkham»), "game_aliases", "hook_names" (a studio story: «PUBG») and the
      person's name in Latin or as names-ar writes it all count. A hook with no name stops at the text check
      (`hook_names_subject`) and is rewritten. List and roundup Reels are outside it.
   c. The cover shows the story's subject. A job may name it ("cover_subject"); a character-led series locks on its
      character by itself (Batman, Spyro, Mario, Sonic, Iron Man, Wolverine and the rest of opener.CHARACTER_LED). With
      a lock a footage frame is used only where someone looked and named it in "cover_at": [[file, seconds]]; with
      none named, the official key art, then the logo cover. A people story's photo already covers it.
   Cover source order, a new approach (Mohammad, 7 Dec 2026; replaces "footage frame first, key art as the fallback"):
   a. The game's official key art: the key art already kept for the game (game-art file), Steam's portrait capsule
      (library_600x900_2x; the job's Steam app, or the app the Steam store search names), the store hero art of the
      official PlayStation, Nintendo or Xbox page, the press kit's key art in the job. Portrait first; a landscape one is
      cropped around its main character. Key art used once is kept for the game, so the next story reuses it.
   b. People stories: the person's credited photo. Event stories: the event's official art or logo ("event_art" url, or
      a footage item with "kind": "event").
   c. Only when none of these exists: a trailer frame under the cover rules (then the key art and logo-cover fallbacks).
   Layout on key art: the hook white with a dark edge in the upper half, never across a face, the platform chips under
   it, the bottom fifth free; when the art's own logo or a face sits where the hook goes, the hook block moves down clear
   of it (opener.hook_shift). The Reel opens on the key art cover, holds about 1 s, then cuts into the trailer (the body
   rules are unchanged). The hook is complete: a hook_short that drops the full hook's number, or keeps the number but
   drops the word after it (its unit), and any hook that ends on a bare number (a year excepted), fails the text check
   (`hook_complete`) and is rewritten (Fortnite Crew, 6 Dec: «لعبة Fortnite Crew: حتى 1600» dropped V-Bucks). Numbers in
   the game's own name (STALKER 2, Persona 3) do not count.
3. A rebuild keeps its job name and raises the Reel version, so its strip, sheet and look frames are replaced. A new
   job name for the same story leaves the old strip behind (the Game Awards voice-test strip of 5 Dec).

## People stories show the person (Mohammad, 6 Dec 2026, the 103-year-old Tekken 8 entrant)
1. A story about a person (an age, a person or a role in the headline or spoken text, a people kind, or
   "subject_person") stops before render unless the job carries the person's photo ("person" opening at 0.0, credited
   on screen) or "person_photo": "none" with "searched": at least three entries "<place>: <what it had>".
2. Places, in order: the team's or organiser's own site and press release; the event's official account or page; the
   company press kit; the awarding body; Wikimedia Commons with its licence. Never: social-media crops of unknown
   origin, fan edits, AI-made likenesses, or another outlet's own photography.
3. Human-interest stories lead with the human: the cover is the person's face with the one striking fact in the hook
   (the age); the game's footage follows as illustration. The slip lane cannot draw a person: build these as full jobs.
4. The Tekken 8 story is not reposted. A follow-up only with something new (her result on 6 Dec, a Guinness
   confirmation), with her credited photo.

## Dated from the first report anywhere (Mohammad, 6 Dec 2026)
1. "first_report_at" is the earliest report found anywhere, the original-language press included, never the outlet that
   relayed it; "first_report_search" lists at least two places looked (the publisher or organiser, the Japanese,
   Korean or Chinese press, the event's own account). The slip lane and t0make refuse a story without them.
2. Older than 24 hours at its first report with nothing new is dropped; "update": {"new": "<what is new>"} lets a real
   follow-up through. (This replaces the 9 Nov "24 to 48 hours with no Arabic coverage" allowance.)
3. The watch reads more Japanese outlets from 6 Dec (ASCII, Game Watch, Inside Games, Game*Spark, KAI-YOU and Famitsu
   through Google News), so a story first reported in Japan reaches the list the day it breaks.

## The Reel layout, locked (Mohammad, 7 Dec 2026; replaces "Full frame" of 6 Dec, item 1, and every earlier body layout)
Every news Reel from a 16:9 trailer: the key art cover with the hook, held about a second; the trailer at full width in
its own 16:9 shape (1080x608), never cropped and never smaller; the headline above in its band for the whole Reel; the
story lines below in the one fixed size, each long enough to read; credit and platform chips in their places; the bands
above and below in the template colours, never a blur, never empty; trailer furniture (logo slates, title cards, rating
screens) skipped. Exceptions: a publisher's vertical cut runs full screen; a full-screen crop only with "full_crop" and
"full_crop_reason", on shots without on-screen text. Code: render_job.default_layout (showcase_fit 'full', showcase_bg
'flat'), slip lane included. Contract: ops/READ-FIRST.md "The Reel layout". A change needs an order from Mohammad that
names the layout; a finding or a fix for something else never changes it.

## Narrated Reels: captions on the voice, music under it, the item's own art (Mohammad, 7 Dec 2026)
Case: the narrated Fire Emblem wave 2 rebuild (v5). The captions ran about 2.8 s behind the voice (the key art cover was
joined ahead of the body after the captions were placed, while the voice was laid from 0.5 s); the music sat a median
11.3 dB under the voice (duck 12 dB); the Reel used the base game's art for a story about the DLC's second wave. The
three timing checks had never run on the server, only by hand.
1. Captions: each caption appears within 0.3 s of its first spoken word and stays until the next begins. The times come
   from the take's own audio (the transcriber's word starts moved to the voice's onset after a pause; the connector's
   word times only when there is no transcriber), never an estimate or even spacing (`narrate.phrase_times`). When a
   cover is joined ahead of the body, the voice moves by the cover's length (`render_job`, `voice_master.cover_s`).
2. Music under the voice: while the narrator speaks, everything else sits at least 18 dB below the voice, and comes back
   up only in pauses longer than 1 s and after the last word (`voiceopen` mode "speech": the depth is measured frame by
   frame on the voice and the Reel's sound, aimed 23 dB, at least 18 dB of cut).
3. Checks on every narrated Reel, run by the render on the file that ships (`voicecheck.py`): a the take whole and in
   place; b each caption against its first spoken word read from the audio, and held until the next (a blank over 0.3 s
   between two captions fails); c the last word before the end card; d the voice and music levels while he speaks, a
   median gap under 15 dB fails. Any failure, or a check that cannot run, fails qc, so the Reel never posts.
4. The image comes from the thing the story is about. A story about a DLC, an update, an edition or an event uses that
   item's own official art first (footage items with "kind": "keyart", "subject": true; the job's "art_subject", or read
   from the headline and hook), from the publisher's own announcement or press page, and in the body on the lines about
   it. The base game's art only when none exists: the render logs "base game art for a <kind> story" and the board line
   of that Reel says so.

## Key art placed once, the hook off faces and logos (Mohammad, 7 Dec 2026; adopted 8 Dec 2026)
The cover's key art is placed once (a split cover only for two different games; a repeat or seam is refused as a
cover); every hook place is confirmed by the cover judge (no face or figure under it, a face counts as the whole head);
the art's own logo, read on the original art, blocks the hook. Detail: STYLE.md under the same heading.

## Covers: the story's own picture first, never the same art twice in a row (Mohammad, 9 Dec 2026)
Case: the grid on 9 Dec showed the same GTA VI Ultimate Edition box art on three covers (Samsung TVs, the mission fix,
the BAFTA longlist), while the PlayStation Wrap-Up cover, the story's own official card, read best. Autofixes, never
refusals. 1. The story's own official picture comes first among the cover sources: a job's "story_image", then the
og:image of the story's primary page when it is an official one (publisher, platform, store, PlayStation Blog, Xbox
Wire), 1000 px wide or more; never another outlet's picture. It ranks above key art when it passes the cover rules.
2. Every cover's art is remembered per game (game-art file, kind "cover", url and picture hash). Art one of the
game's covers used in the last 14 days is left out, by url or by a picture within 10 bits of 64; with nothing else
left, the cover is a clean trailer frame under the cover rules. A game is often one collage in several crops (GTA VI):
after a cover on its key art, the game's covers for the next 3 days skip key art altogether (the story's own picture,
then a trailer frame). "cover_repeat_ok": true lets a job reuse it.
Detail: STYLE.md under the same heading.

## Two fast steps on every Reel: freshness and quality (Mohammad, 8 Dec 2026)
Freshness before building (2 minutes at most): every asset dated; a newer official trailer before footage older than the
game's latest release; a DLC, update, edition or event story uses the item's own official art, else the game's newest key
art with the caption saying so. Quality after render (30 s at most): enlargement up to 1.5x (above it the art is shown
whole and smaller in its own frame), cover sharpness, text 56 to 84 px, at most 3 lines a card, and a small model's look
when its key is set; output a Publer label qc:ok, qc:check or qc:skipped and a board line per flagged Reel. Neither step
stops or delays a story. Detail: STYLE.md under the same heading.

## Six render guards (Mohammad, 9 Dec 2026, order Part 3)
Autofixes on every Reel, never a stop. 1. A 16:9 trailer always runs at full frame width, never inset with margins (the
text and chips give way first). 2. A still that is not 16:9 fills the window cropped around its subject when nothing
important is cut and it is enlarged 1.5x at most (`render_job.still_fill`); a stats card, page screenshot, our cards or
an item marked "whole": true stay whole; no blurred fill. 3. The same cover art is not reused by any two Reels within 24
hours (across games); with no other official art, reuse is allowed. 4. No on-screen line opens on «و» with a Latin name
(the break moves); the header is two lines at most with no lone word on a line, cutting words (a source clause first)
rather than shrinking. 5. The first body frame is never a slate, title card, fade or black: shot 0 starts at the first
clean frame and the trailer sound starts with it (`render_job.clean_open`). 6. The source line is 40 px at least; when it
no longer fits on one line, the footage credit moves to a second line. Detail: STYLE.md under the same heading.

## Production 2 writes the slip only; the server stamps, gates and builds (Mohammad, 9 Dec 2026)
Case: Production 2's unattended runs wrote slips, but their grammar-stamp step was denied, they never wrote the gate row
or dispatched slip.yml, and four of five slips had no first_report_at; Publer had nothing scheduled. On every keeper
tick the server (`templates/slipwatch.py`, server-post.yml) now does all three for every incoming slip: (a) the grammar
stage (`slip.server_grammar`, `templates/servergrammar.py`): a slip with no grammar_review is reviewed by a model under
the arabic-grammar-review rules when ANTHROPIC_API_KEY is on the runner, else it gets the mechanical house pass and the
stamp "server-mechanical" with a note; never dropped; (b) the Publer build gate (`publercheck.server_gate`, on the
repository's schedule logs and the last session snapshot when the server has no Publer key; row "by": "server"); (c) the
slip.yml dispatch. first_report_at missing: filled from the slip's own first_report («07:35Z», «11:11 UTC»; a date alone
takes the start of that day), noted. Every Reel from a Production 2 slip carries the Publer label "p2" (`slip.made_by`:
every slip unless its "by" or a note opening on p1 says Production 1). The schedule stage stays a fresh connector read. Switch back: in
slipwatch.writer_problems and slip.build remove the server_grammar call, and in slipwatch.run and slip.build remove the
server_gate fallback (the old refusal returns). Detail: STYLE.md and docs/history.md under the same heading.

## A cover never shows another game's logo (Mohammad, 9 Dec 2026; a fix, not a layout change)
Case: Injustice 3 went to cover on the «INJUSTICE 2» poster, the Fallout TV show on the Fallout 76 poster. When a job's
pictures are another game's (its credit or spoken text says «اللقطات من لعبة X» or «الصور: لعبة X», or "stand_in": "X",
and X is not in the headline), `opener.cover_sources` uses only logo-free art: Steam's wide hero art in place of the
portrait capsule, no kept or store art (both carry the logo). A cover may show the other game's logo only when the
caption and a small on-screen credit say which game the art is from. Each Reel is uploaded to Publer once and that
upload is reused for Instagram, X and Threads (the server's upload by file name first, `lookup_publer_media`).

## Roles, time limits, two ahead (Mohammad, 10 Dec 2026, 03:00 Dubai; overrides the freeze: it fixes posts not going out)
Server: the clock and all mechanics (checks, mechanical fixes, builds, scheduling, expiry, alarms). Production 2: writes
slips from the hand-off, nothing else. Production 1: the exceptions desk, two Reels always scheduled ahead, events,
narrated pieces, every change to code and rules. Limits: a slip building within 15 minutes; exceptions resolved within two
hours (fixed, built simpler, or dropped with a reason); two render attempts per story, the second steps down (official
stills, shorter text), never a third; a finished Reel scheduled within 10 minutes; no gap over 60 minutes by day or 120 at
night. Dashboard rows that stop carry a reason: old, overlap, unverified, language, credit, cover, footage, detail, render,
hold, other (overlap names the earlier post and its date). Server switches in ops/cadence.json: slip_autoexpire (24 h from
the first report, no update.new: dropped, reason old), corrected_versions (only posts live or scheduled in Publer make a
duplicate), slip_stills_fallback (no decode-clean official video: official stills). A half-hourly scheduled task at :42
schedules built Reels until PUBLER_POST_KEY is on the repository. Detail: docs/history.md under the same heading.

## Quick-post image: watermark on the picture, strip below it (Mohammad, 10 Dec 2026)
X and Threads quick posts carry one official image made by quick-image.yml (templates/quickmark.py): the picture whole,
the watermark on it (play mark, «ديجيتال لاونج», @the_digilounge, about 70% on a soft dark fade, inset 5%; bottom right,
else bottom left, else top left, else the cleanest stretch of an edge; never on a face, logo or printed text) and a
strip of about 6% added below it (ground #141332, azure rule; mark and name right, «المصدر: ...» centre, date left in
Western digits; Dubai type). JPEG, long side up to 2048 px, under 5 MB. Official image URLs only. A failure or 2 minutes
without the image: text only; an unmarked image is never posted. Labels lane:quick (the Reel duplicate gate ignores
them; cadence counts them apart from Reels). Switch: ops/cadence.json quick_watermark. The call: ops/READ-FIRST.md 4l.

## Full trailer, the 2x cap, the sound label from the render (Mohammad, 10 Dec 2026, after KOTOR leak v1)
Case: Mohammad uploaded the leaked KOTOR remake trailer and said post the full trailer; v1 (16:35 Dubai) cut it into 9
shuffled shots, put our bed under it (audio split not clean, ladder d), and its cover cropped a letterboxed 720p frame
to fill 9:16 at 3.6x; the post said sound:trailer. 1. Full-trailer mode: when Mohammad supplies a video and says full
trailer (or post it as it is), the job carries "full_trailer" ({"file", "start", "end", "cover_at"}): the whole video in
its own order, its own sound, the band layout (the template ground above and below, never a blur of itself; chip and
headline in the top band, source and footage credit and two or three story lines in the lower band, never over the
picture), at most 1.5x, the cover the clearest frame inside the same layout. Code: templates/fulltrailer.py, called
first by render_job.run (full_trailer_run); no softgate ladder, shot list, audio split, bed, opener or picture ladder
runs on it. The only automatic steps: a black lead-in or end slate trimmed (start, end), the black-bar crop (only bars
held for the whole video), the loudness pass (two-pass, linear) and the end card; the four hard stops stay. 2. Any
footage that would be enlarged past 2x to fill 9:16 takes the band layout by itself, never the crop: a cover frame is
shown whole on the template ground (opener.band_frame), a body source makes the Reel take the band layout after fetch
(render_job). 3. The sound label on a post is what was rendered (qc.json "sound", from the render log), never the job's
request: `python3 templates/serverpost.py labels <job>` prints the labels a hand submit uses. Detail: STYLE.md and
docs/history.md under the same heading.

## System changelog and the platform change watch (Mohammad, 10 Dec 2026)
1. `ops/CHANGELOG.md` holds one dated line for every change to a rule, check, template or workflow: what was added, what
   stays unchanged, the off switch. Every order from the advisor or Mohammad that changes the system gets its line there
   in the same commit (with this file, STYLE.md and docs/history.md as before).
2. The Claude changelog (claude.com/changelog/rss.xml) is a system feed (`ops/backoffice/watch/sources.yaml` `system`),
   read only by the keeper (`ops/backoffice/keeper/platformwatch.py`), never a story. A new entry that mentions scheduled
   tasks, connectors, artifacts, Claude Code, models, usage or limits becomes one fyi card in the inbox with its date,
   its text and one line on what in our setup it could affect. Off: ops/cadence.json "platform_watch": false.

## Weekend rollout Block 1: the factory line (Mohammad, 11 Dec 2026)
Each queue works like a factory line: five stations (assets, text fit, duplicate, date and deadline, sound), each
checks its point, fixes it itself, records "pass", "fixed: what" or "fallback: why" with the time and hands the story
on; nothing goes back to the start, and a station reads its limits from the story's template. Record:
`templates/stations.py` (story file "stations", dashboard field "stations"). Each station is off in ops/cadence.json
"stations" until its replay passes (`python3 ops/replay/run.py <station>` on ops/replay-set.json: it fixes its cases
and no earlier case comes back), switched on a few hours apart (assets, text fit, duplicate tonight; date, sound
Saturday), one fyi card each. Daily count by cause against the 10 Dec baseline (16 stopped in the records, 13 dropped and 3 held:
old 2, wrong asset 7, text fit 0, duplicate 2, other 5; Mohammad, 12 Dec 2026): `python3 templates/stations.py count <day> --write`, on the dashboard and in the
morning digest. Additive: no existing check is removed or weakened; the four hard stops are unchanged.
Station B, assets (Mohammad, 11 Dec 2026, B1 to B8; `templates/station_assets.py`, run by render_job before any fetch,
on only with "stations": {"assets": true}): the story's primary page is read for its official images (an outlet page
carrying the press text is followed one hop to the official pages it links) before "no official picture"; the exact
game (exactgame, folded under this switch; a new game revealed under its series name takes the series' unreleased
Steam app); a hero's or person's name is never a game (its added footage dropped) and kept art of another game is
skipped (framepick.SKIP); a file left in uploads by another source is fetched again (`.src` stamp); no image twice
(Famitsu rows each their own art); list beats paired (line and its own game's picture, a beat with none left out);
the headline's new thing on the cover and first shot (an item that shows it, the game's own Steam trailer named for
it, the primary page's image); never an outlet's picture as the first shot; the band picture capped at 2x
(reel.SHOW_MAX_ZOOM), a still past 2x takes the band, a split cover past 2x gives way; a named stand-in gets its
on-screen note and caption line written. Ladder: trailer, stills, key art, logo cover; a new game with nothing of its
own is quick only and its Reel waits (B5); a new character or DLC with no official picture goes out on the base game,
credited, unless "assets_b5_wait": true. Record: job["stations"]["assets"]. Replay: 8 of 8 named cases met, no
published Reel dropped (`python3 ops/replay/run.py assets`).

Station C, text fit (`templates/textfit.py`, switch "text_fit", off). Runs first in autofix.text (the render's Text
check) and in slip.autofix and slip.build. A line, hook or credit that does not fit its block or its reading time is
re-broken at whole clauses (a long clause at a comma, then a conjunction, then a preposition), then shortened by rule
(bracketed Latin after its first mention, filler words, the source clause moved to the credit), then set in the next
size down (linecut.SIZES, 44 px at least). A line never opens on a Latin word, digit or bracket (it joins the clause
before it, or «لعبة» goes before the game's name), never cuts inside a clause, an «Arabic (Latin)» name or a Latin run
("Xbox Series X|S", "Switch 2،"), never leaves a fragment («في 2027.» joins its clause), and never empties or refuses:
with nothing fitting, the clause whole on three rows, then a cut at a phrase boundary ("fallback"). Its lines are
marked "text_fit": {"fitted": true} and linecut.merge_job leaves them alone while the switch is on. Case: Tales of the
Abyss Reprise, 11 Dec (a35c70110): merge_job re-cut the run inside clauses and textrules.arabic_first put «وإلى» before
Xbox Series X|S. Replay: `python3 ops/replay/run.py text_fit` (fixture ops/replay/textfit-fixture.json).
Station E, date and deadline (Mohammad, 11 Dec 2026, E1 to E5; `templates/station_date.py`, switch "date", off). E1:
the age is counted from the first report, read at the door (slipwatch, slip.build, autoexpire): every dated time in
"first_report" and "first_report_search" is read in its own zone (JST, Dubai, PT, UTC); a relay's time (via, relayed
by, carrying, citing, then) or our own read (digest, read, seen) is never used; with only such times, 6 hours before
the earliest, never before its day ("date_relay_back_h"); first_report_at only ever moves earlier. E2: "deadline" 24
hours from the first report (an update from its own "at"; evergreen none) and "big" are stamped on the slip and the
story; slipwatch dispatches and serverpost.sweep slots nearest deadline first, Big before Small within the hour; a slot
after the deadline moves in between two posts before it (15 minutes from each), else stays with a note. E3: each
station's budget (ops/cadence.json "station_budget_min", `stations.budgeted`); when it runs out the station records
its fallback and hands on (the date station; the assets station in render_job on a copy). E4: a ready Reel whose slot
passed unscheduled gets the next free slot again; without a Publer read the row says the slot is from the records;
built and not scheduled over 30 minutes is the work-order alarm "built-unscheduled". E5: during a live event
(events.md rows with a Dubai time, ops/cadence.json "live_events") the Instagram silence alarm runs at every hour, and
a board line keeping Instagram clear with no hold from Mohammad is the alarm "ig-kept-clear". Never a stop; the four
hard stops and the 24-hour drop are unchanged. Replay: `python3 ops/replay/run.py date`.

Station F, sound (Mohammad, 11 Dec 2026, F1 to F5; `templates/station_sound.py`, switch "sound", off). F1: charts,
sales and numbers Reels (template numbers, story class numbers, kind famitsu, or news kind numbers, sales, chart) take
our bed; a trailer track in such a job is ignored (render_job.run and check, before anything reads the track). F2: when
the audio split does not apply because the music is under 40% of the track stretch and the track runs under shots from
other moments, the trailer's mix is not shipped: one try on a music-led stretch of the same trailer (the window of the
Reel's length that reads least like effects, split once inside the station's budget), then our bed, labelled
sound:bed-auto; this takes the place of the ladder's steps b and c for that case only (inside audio_split, before the
music_only branch and sfxplan.guard). F3: the body evened to -14 LUFS with one plain gain, never past -1 dBTP, the end
card and its jingle untouched (once the sound is final, on run, famitsu and breaking; the full trailer keeps its own
pass to the same standard). F4: full_trailer, voiced (voice_master, narration, voice_open) and music_only jobs are
exempt from F1 and F2. F5: the label is the render's (qc.json "sound", the log's last "render_job: sound:" line); a
qc.json without a sound reads the render-times entry before the old default. The keeper's bed alarm counts bed-auto as
our bed and leaves out numbers Reels on our bed by F1. Every step is stamped in job["stations"]["sound"]. Replay:
`python3 ops/replay/run.py sound` (fixture ops/replay/sound-fixture.json).

## The continuous line (Mohammad, 12 Dec 2026, order "Stations: work as a continuous line", part 1)
Every station is a worker with its own queue (`templates/line.py`). It takes the next story (nearest deadline first, Big
before Small, `station_date.order_key`), does its check and fix inside its budget (`stations.budgeted`; out of time: its
fallback, and it hands on), writes its record and puts the story in the next queue, then takes its next story at once,
never waiting for the stations after it. Order: date, duplicate, the slip build (slip.yml, under "template"), assets and
text fit side by side on their own copies of the job (joined by keys; a key both changed: text fit runs again on the
assets result, said in its note; both records kept), sound (F4, F1 before the render), build, schedule. F2, F3 and qc
need the encoded sound, so they stay inside the render: the build station is render-live, one job per free render slot
(server-lanes.json render_slots, never overflowed by the line), its result read from the render's commit (jobs/done and
qc.json). Schedule is `serverpost.sweep(only=...)` for that story (Director wait and slot rules unchanged); the tick's
general sweep leaves line stories to it. Hand-over by the story's record, newsroom/line/stories/<id>.json: a restart
rebuilds every queue from the records (each story at the station it reached; a render in flight is polled again, never
started twice). State for the dashboard: newsroom/line/state.json. The render skips the stations the line stamped for
exactly that job version (job "line": {"hash", "done"}; `line.mark_loaded`, `line.skip`; its own text step carries
the stamp forward); an edited job has another hash and every station runs in the render as before. Driver: line.yml on
every keeper tick, 9 minutes a pass, GitHub-hosted (a dxb-render job would hold a render runner); it captures slips
every 2 minutes (slipwatch with the line on enters them, server-post's slip step stands down) and syncs records to main
every 45 s. Switch: ops/cadence.json "line" (false); off, slipwatch, slip.yml and server-post work exactly as before.
Unchanged: every station's own rule and switch, the four hard stops, no YouTube downloads, nothing waits for Mohammad.
Replay (`python3 ops/replay/run.py line`, ops/replay/results/line.json): the last 20 rendered stories, same result 20 of
20; first station to scheduled, sum 5497 min old against 753 min modelled on the line (919 with every pre-render
station at its full budget), median 55.0 against 35.8; without the two stories scheduled by hand a day later, 1489
against 660. Wider render: a second render slot is a second runner instance (docs/history.md, same heading).
## The 1 and 7 Dec layout stands; "fill the screen" withdrawn (Mohammad, 12 Dec 2026)
The advisor's block "PICTURE: FILL THE SCREEN BY DEFAULT" (12 Dec, restoring the 7 Nov "fills 9:16" default) was a mistake
and is withdrawn. The approved layout (1 Dec and 7 Dec 2026, "The Reel layout, locked") supersedes the 7 Nov default and
every "fill, not band" or "full frame" line written before it: a full-screen cover, then the trailer at full width in its
own 16:9 shape, uncropped, the headline above for the whole Reel and the story lines below on the designed band. A
trailer is never cropped to fill 9:16 and never shown smaller than full width. Do not raise the fill default again.
The fill work (branch fill-default) never reached main: no Reel was built or posted in it. Kept, because it does not
change the look: the 4K to 1080p mezzanine on the approved layout (already on main since 4 Dec) and the 2x cap for stills
and band pictures (reel.SHOW_MAX_ZOOM, assets station B7, on). [Fill withdrawn, 12 Dec 2026]

## Arabic player's guide: a weekly spotlight, not a gap filler (Mohammad, 12 Dec 2026)
1. «دليل اللاعب العربي» is published at most once in any seven days: one Reel at the week's guide slot (ops/cadence.json
   "arabic_guide": Saturday 19:30 Dubai). A week with nothing worth spotlighting is skipped.
2. It is not a gap filler. The server and both desks never use it to fill a gap. The guide rows in newsroom/evergreen.md
   are weekly material ("weekly guide material"), not "ready" bank pieces, and never count toward buffer_target.
3. A real spotlight: one Reel may cover several titles that gained or have Arabic support (interface, subtitles, dub shown
   per title), strongest first, each with its own official picture; one big title may have the whole Reel.
4. A game adding Arabic as news this week (announced or released) is a normal news story with the «بالعربية» chip, on its
   own day; this rule covers the evergreen guide pieces only.
5. Gap filling without the guide: the next verified news story first; then the other evergreen kinds (lists, retro, on
   this day, explainers), no kind more than once a Dubai day; if nothing suitable is ready, the gap stays and the gap alarm
   reports it. A gap is better than a repeated filler.
6. The keeper flags a guide posted within 7 days of the last one (ops/backoffice/keeper/workorder.py is_guide, GUIDE_DAYS).
Record at the order: 10 guide Reels in the 14 days to 12 Dec (Dubai days): 28 Nov 1 (Horizon Zero Dawn Remastered), 29 Nov
4 (EA SPORTS FC 26, Ghost of Tsushima, Watch Dogs: Legion, ELDEN RING NIGHTREIGN), 10 Dec 1 (Marvel's Spider-Man 2),
11 Dec 2 (Sackboy, TEKKEN 8), 12 Dec 2 (DEATH STRANDING DIRECTOR'S CUT, Avatar: Frontiers of Pandora). First weekly
spotlight: Saturday 19 Dec, 19:30 Dubai. Unchanged: the news gap and spacing rules, variety, the stations, official
pictures only. [Arabic guide weekly, 12 Dec 2026]

## The same picture in different versions is one picture (Mohammad, 12 Dec 2026)
Case: until-dawn-2-music-blanck-mass-ella-boh-playstation-blog-reel-v1 (12 Dec 07:49Z) showed six stills that were all
the same skull key art (with and without the logo, two crops, the red Digital Deluxe version, the Deluxe pack shot);
"no image twice" compared files, so it passed them, and the body header was cut to «يؤلف Blanck Mass موسيقى».
1. "No image twice" (assets station B3) compares what the picture shows: the same artwork in another crop, size, colour
   grade or edition, or with and without a logo, is one picture (`templates/samepic.py`: a perceptual hash, then local
   features with a geometric check; the model's look is a second opinion once its key is set).
2. One distinct picture: it is shown once, held with gentle motion for its beat; the other beats take other official
   material of the story, in order: an unused still of another artwork, the primary page's own images (B1, full size,
   1000 px or more), the job's official video. Never versions of one picture to fill time.
3. Nothing else official: the Reel is shorter (fewer beats, a line whose shots are gone leaves with them); under about
   8 s of story the story goes out as a quick post, not a Reel (`station_assets.same_art`, MIN_REEL_S).
4. The primary page is read for images first (B1); a story about people shows them (the people rule: official photo
   with name and role, or the name and role on a plate).
5. A header cut to two lines never drops the game's name (`reel.headline_cuts`, `reel.HEAD_NAMES` from the job's game
   names): with no cut that keeps it, the header keeps every word. Text fit passed v1 because it reads the job's
   two written lines; the cut is made later at render, when the real font finds the first line too wide at the
   fixed 76 px.
Replay: "Until Dawn 2 music v1" in ops/replay-set.json for assets and text_fit. Unchanged: official pictures only,
the 2x cap, the 1 and 7 Dec layout, the four hard stops. [Same picture, 12 Dec 2026]

## A Reel never goes out without a cover (Mohammad, 13 Dec 2026, covers round 2, item 1)
Case: 007, Crossfire, Humankind II, Lords of the Fallen II, Game Pass and The Witcher 4 wishlists went out with the body
as the first frame: the cover step crashed (`opener.band_frame` had no frame size, a NameError; Rayman's hook glued «و»
to a Latin name). Fixed: band_frame takes reel's size; a glued prefix on the cover hook is spaced («و Xbox»); when the
cover step still fails, `opener.safe_cover` puts the story's own official picture (a still in its footage, else a frame
of its first clip) whole on our ground with the hook and the jingle ahead of the Reel. A rebuild keeps its own cover
art (the repeat rule counts other stories' covers only). Render replay 49020777055: 10 of 10 pass, each with a cover.
Unchanged: today's covers, the one-pattern switch (off), the four hard stops.

## No drop without a hard stop (Mohammad, 13 Dec 2026)
Only the four hard stops end a story (wrong fact, graphic content, unreadable text, broken video). Every other problem
is fixed at its station or takes that station's fallback, and every story from the hand-off gets a recorded result:
Reel, quick post, roundup tray, or a hard stop by name. 1. Another game in the shots: the assets station removes those
shots (a mode, map or feature name is never another game, render_job.games_named) and continues on what is left, then
stills, then key art; nothing of the right game left: a quick post with its official image. A story whose two renders
are spent goes out as a quick post. 2. A cover hook never ends a story: a hook_short that drops the full hook's number,
unit or subject is replaced by the full hook, a complete shortened form or the plain headline (textfit.complete_hook,
on the slip lane and the render's text step). 3. A footage source the resolver refuses or that gives nothing builds on
the story's official stills, else a quick post (slip.build, slip.quick_only); never a failed slip. 4. Old: a story is
seen and decided within its first hours; one older than 24 hours from its first report is not built as a Reel and is
recorded with when it was first seen and what it waited for. 5. Small and medium stories without good footage go to
the roundup tray (newsroom/tray.json); the roundup is built in today's list template twice a day when the tray holds
four or more. 6. The daily count (templates/outcomes.py) reports stories in, Reels out, quick posts out, to the tray,
hard stops by name, and anything else, which should be zero. 7. The evergreen bank keeps 6 ready pieces without the
Arabic guides (on this day, top lists from our own numbers, explainers on a current big game, what is coming this
week; no kind twice a day); they fill a gap only when no news is ready. Detail: docs/history.md under the same heading.

## Age picks the line, never the end (Mohammad, 13 Dec 2026)
Nothing is dropped for age. A story captured inside its 24 hours (first seen by us no later than 24 hours after its first
report anywhere) ends only as published or on one of the four hard stops. Its hours left choose its line
(templates/agelane.py): 6 h or less with no render started, a stills Reel on its official stills (two or more; one
picture is a quick post, as the assets station says); 3 h or less, the roundup tray; 1 h or less, or already past, a
quick post on X and Threads with the official image, watermark and strip (quick-image.yml, written ready in
newsroom/quickpost.jsonl for the connector). A slip stalled in "dispatched" or failed is sent once more at 6 h left; a
tray item with 1 h left and no roundup goes out as a quick post. Queues: Big before Small, then the shortest time left
first. Every move is on the station status ("moved to stills", "moved to roundup", "moved to quick", with the reason);
"dropped" appears only next to a hard stop. Official images only: the story's official pages, a press wire, the
platform stores or the game's own Steam app, never an outlet's page. Unchanged: every check, the four hard stops, the
Reel layout, the duplicate station (a story the Publer gate holds is recorded as overlap, never moved), and a story
first seen after its 24 hours is not picked up. Switch: ops/cadence.json "no_drop_on_age" (on). Replay of the 11
stories that ended "old" from 10 to 12 Dec: `python3 templates/agelane.py replay` (ops/replay/results/agelane.json).

## Nothing waits for a key (Mohammad, 13 Dec 2026)
The keys are the last part. Every station runs now without them (templates/keysless.py, finalfile.py):
1. Schedule, through the session's Publer connector, first in every hourly and half-hourly run: `keysless.py backlog`
   lists every Reel rendered (qc pass, 72 h) and not recorded as scheduled; each is read in Publer by the game's name
   (a timed-out list is searched by name, then the records decide, one retry on the next run) and scheduled on
   Instagram, X and Threads at the next free slot under ops/cadence.json, the Publer gate unchanged. A built Reel is
   never left past one run with a readable Publer.
2. Publish check, through the connector, every run: each passed slot reads Published on all three; a failed post is
   rescheduled once, then reported with Publer's reason.
3. Capture (slipwatch: every slip taken in, once, with its first report) and Final file (render-live and render, before
   the commit: full decode, smear, the body's loudness at -14 LUFS under -1 dBTP with the end card untouched, length,
   first frame; fixes by re-encode, re-level and a trimmed black lead-in; only broken video that cannot be fixed stops)
   run on the server.
4. The judgment stations (score, route, template, brief, facts, picture) are run by the session, one record per story
   (`keysless.py judge` does the mechanical part; the session checks, fixes and logs). None sends a story back. Their
   contract is keysless.JUDGES; with the model key they move to the server unchanged.
5. The station board: all sixteen report from the story records, the render's qc.json and newsroom/stations/*.jsonl;
   a station shows "not built" until built, "off" only when built and switched off.
Switches: ops/cadence.json "stations" (capture, score, route, facts, template, brief, picture, final, publish_check).
Unchanged: every check, the four hard stops, nothing dropped, the Reel layout, the five Block 1 stations, no keys or
tokens in any chat or file. Replays: ops/replay/results/final.json (10 Reels) and judgment.json (19 stories).

## One cover pattern, on (Mohammad, 13 Dec 2026)
His "Yes, switch it on" on card prod-20261212-cover-one-pattern-samples (12 Dec 20:13Z) sat unacted for 15 hours; on
13 Dec he ordered it carried out. ops/cadence.json "cover_one_pattern": true (templates/opener.py one_pattern, round 2
logic, branch cover-one-pattern up to 799914b90). Every Reel opens on one official picture full screen, one clear subject,
the hook in the empty area: no window, no blurred copy, no card behind the picture; never the body as the first frame (a
failed cover falls back to the game's logo or name on our ground). Decisions closed the same day: (a) a cover picture may
be enlarged up to 2.15x (opener.COVER_MAX_ZOOM) so Steam's 600x900 portrait art fills; covers only, the 2x cap stays for
everything else; (b) voiced Reels open on the same cover (render_job.default_layout; the voice and captions move by the
cover's length); (c) the crash fix stays as merged. Platform chips: none on the cover (most jobs carry no platform list, so
"on every game Reel" could not hold); they stay under the header in the body. A finished Reel's cover can be rebuilt
alone, the body untouched: jobs/cover/<name>.json with "cover_only": {"from", "out"}, dispatched with cover-only.yml
(render_job.cover_only_run cuts the old held cover at its first hard cut and joins the new one). Answered inbox cards are
read and acted on at the start of every run, before building (both run prompts). Unchanged: the 1 and 7 Dec body layout,
hook wording, official pictures only, the four hard stops, nothing dropped.

## Roundup template «حصاد اليوم» (Mohammad, 12 Dec 2026, on main 13 Dec 2026)
Roundups from the tray (four or more items inside their 24 hours, at most twice a Dubai day) are built on the roundup
cards template: jobs/roundup/<name>.json {"name", "date_label", "chip", "stories": [{"game", "lines", "highlight",
"picture" (official, whole), "credit"}]}, rendered by roundup-cards.yml (templates/roundupcards.py: our indigo and wave
lines, one full-width card per story using the lower third, one bar with one highlighted word, a progress line, the
digest bed and a tick per card, the end card). The list template stays for other lists. Covers: round 2 on with 2.15x;
round 3 (screenshots and wide art held to the trailer-frame cover judge) is the next fix.

## A cover is never made worse (Mohammad, 13 Dec 2026, after DokeV)
Case: the DokeV Reel, rendered 10 Dec with a picture cover, went out about 17:00 Dubai on 13 Dec with the game's name on
our ground: the cover-only rebuild reached the last rung and replaced the picture. Autofixes, never a stop.
1. Name or logo on our ground is never a silent pass. When the ladder reaches it, the cover step first takes a frame of
   the Reel's own trailer (its footage on disk, 14 moments a file) or of its finished file (the trailer rows only), judged
   by the cover rules (a face or a whole figure, no readable text, the hook off the subject, at most 2.15x)
   (`opener.own_frame_cover`); in a cover-only rebuild, with no frame passing, the cover the Reel already had stays; in a
   full render, the story's own picture on our ground (`safe_cover`). The name on our ground is left only for a story
   with no official picture and no footage at all, and then it is recorded as a fallback, never as passed.
2. A cover-only rebuild never makes a cover worse: the old cover's rung (a held picture, or none) is read first
   (`render_job.old_cover_end`); a new cover on a lower rung is dropped and the old Reel stands (`opener.RUNG_RANK`).
3. Cover-only rebuilds go through the Picture and Final file stations like any render: `<out>-cover.json` carries the
   old and new rung and both station results (the Final file check decodes the whole file and compares its length), and
   the session logs them with `keysless.py log picture|final`.
4. Replay case: DokeV (`ops/replay-cases.json`, dir cover). Tests: `templates/test_cover_never_worse.py`.
Unchanged: cover_one_pattern on, the body layout of 1 and 7 Dec, official pictures only, the four hard stops, nothing
dropped. Off: revert the commit (no switch: it only adds rungs above the name).

## The waiting clock (advisor order, 14 Dec 2026, recorded on the in-force card)
A story waiting more than 20 minutes for any station is passed forward by the server (`templates/waitclock.py`; the line
driver runs it at every sync and every session run does it first: `python3 templates/waitclock.py run`). Waiting means
queued and not started. The line's own stations (date, duplicate, assets, text fit, sound) record "fallback: passed
forward by the server" and the story goes on as it came; the started-and-polled stations (the slip build, the render,
schedule) start it past their capacity, and a render passed forward goes out on lane auto (it may overflow to the
runner). The chat-run stations (Score, Route, Type and template, Brief and words, Picture) pass on defaults, recorded
"passed on default: ...": Small; the lane its hours left give; the standard template for its type; the plain headline
as the hook; the first verified official picture. Facts stays strict: never a default, it stays red until decided. The
station board shows each station's longest wait (`longest_wait_min`) and turns red past 20 minutes. Switch:
ops/cadence.json "line_wait_clock" (on), limit "line_wait_min" (20). Unchanged: the 1 and 7 Dec body layout, official
pictures only, the four hard stops, nothing dropped.

## "Ready" is not a finished state (Mohammad, 14 Dec 2026)
Case: nothing published from 13:46 Dubai on 14 Dec while Reels sat "ready, waits for a hand submit"; Publer answered
(the advisor tested it at 17:50). Every run (hourly, half-hourly) and every waiting-clock pass submits all ready Reels
before it does anything else: `python3 templates/keysless.py ready` lists every Reel whose latest schedule-ledger row is
"ready" (newsroom/serverpost.jsonl), with how long it has waited; each goes to Instagram, X and Threads at the next free
minute under the cadence (then 30 minutes apart), the Publer gate first, then `serverpost.py scheduled`; a Reel that
cannot go (a hard stop, a dated bank piece, already in Publer) gets a "held" or "scheduled" row with the reason, so it
leaves the list. A Reel ready for more than 20 minutes and not in Publer turns the Schedule station red on the board
(waitclock.ready_waits, longest_wait_min). Unchanged: the gate before scheduling, cadence spacing, the four hard stops,
nothing dropped.

## Copy and fact edit, final viewing, risk (Mohammad and the advisor, 14 Dec 2026; on 18:45Z)
Station line v2, stages 1 and 2 ("Digital Lounge station line", version 2). Switched on by Mohammad ("Switch both stages
on now") after the replay: nWay stopped for its label, Silksong 253k sent back for its line and passed corrected, 0 false
holds; the ten recent Reels were sent back for real faults, not passed.
1. Copy and fact edit, before any build (`templates/copyedit.py`, `templates/sourcetext.py`). A fresh helper that did
   not write the story sees only the source text and the finished Arabic (hook, headline, label, lines, captions, X and
   Threads). The server part checks every number, date, Latin name and currency against the source, and the label
   against a fixed table («حوار» only for an interview; a closure, layoffs or shutdown take «تقرير» or «رسمي»; «رسمي»
   needs a primary page that was read). Mechanical faults (grammar, spelling, glossary) are fixed on the spot; editorial
   faults go back to the writer (`copyedit.py faults <story>`) and a new helper reads again; two send-backs, then HELD
   with the reason. Approval is bound to the exact words (`ce-<hash>`); the build does not start without it (the line's
   Build station, render-live's route job, slip.yml). The waiting clock never passes it.
2. Final viewing, before any submit (`templates/finalview.py`). A fresh helper gets the finished file read back (frames
   with OCR, the narration's words), the captions and the source, and asks what an ordinary Arab viewer would believe
   happened and whether the source supports it. It fixes nothing: each fault goes to the station that owns it; two
   send-backs, then HELD. Approval is bound to the file's sha and the captions (`fv-...`). `finalview.py submit_gate`
   before every submit (Reel, quick post, cover-only rebuild, the ready-first pass): copy edit not held, no hold row, not a
   superseded version, a current approval, risk cleared. Every submit is logged with its approval (newsroom/submits.jsonl).
3. Risk (`templates/risk.py`): ROUTINE posts after the viewing approves; RISKY (closures, layoffs, leaks, rumours, money
   figures, accusations, disputes, deaths) gets an inbox approval card and a push, and posts after 30 minutes with no
   answer, on the certainty ladder with the source named; EXCEPTIONAL (could defame, privacy, disputed evidence) is held
   until he answers.
4. Who runs the helpers: the session's hourly and half-hourly runs (`copyedit.py pending`, packet, reader, ingest;
   `finalview.py packet`, viewer, ingest), until the server has a model key. Target under 2 minutes a station (replay:
   reader 11 to 51 s, viewer 18 to 27 s, read-back 7 to 12 s).
Unchanged: every existing check, the four hard stops, nothing dropped for being late or stuck, the 1 and 7 Dec layout,
the cover ruling, the waiting clock. Production never deletes a published post. Off: ops/cadence.json "copy_edit",
"final_viewing", "risk_ping": false. Replay: ops/replay/results/copy_view.json.

## Quick first, Reel after; Stories fed from the quick lane (Mohammad via the advisor, 15 Dec 2026)
Case: on 15 Dec quick posts ran at about the Reels' rate, one every 90 minutes. The order is now quick first.
1. Every story that passes Commission gets its X and Threads quick post as soon as its two lines (x, threads) pass the
   copy and fact edit and its official image is made (quick-image.yml: official picture, our watermark and strip).
   It never waits for the Reel, the render or the tray; the Reel follows on its own path with its own checks.
2. Small stories in the roundup tray go out as a quick post at once and stay eligible for a roundup Reel.
3. Pace: one quick post every 30 minutes from 08:00 to 24:00 Dubai (ops/cadence.json "quick_target_min"), at least
   10 minutes apart ("quick_spacing_min"), never two in a row on one game; quick posts are submitted on every run,
   before Reels. The scout's digest and the server watch are read on every half-hourly run, not only hourly.
4. Instagram Stories: the strongest quick posts also go to Instagram as a Story at the same minute as the quick post:
   every story marked Big, then the best of the rest, at most 8 a Dubai day, at least 60 minutes apart, spread across
   the day (ops/cadence.json "story_lane", "story_max_per_day", "story_spacing_min"; label lane:story). The card is
   templates/storycard.py v2 (story file "story_card"): a large headline and a smaller supporting line, no break inside
   a date or phrase, the picture near full width with the block centred, the source named once.
5. Risky stories still go to Mohammad first (risk.py card; posts after 30 minutes without an answer); exceptional ones
   are held. The final viewing reads the finished quick-post image and the finished Story card before either is
   submitted (finalview.py packet/ingest/gate with --file).
6. Dashboard: every story row carries "published": [{"kind": "reel"|"quick"|"story", "published_at": ISO}], one entry
   per form that published.
Switches: ops/cadence.json "quick_first", "story_lane" (both on). Unchanged: the Reel lane and its checks, official
images with our watermark and strip, the four endings.

## Story records close themselves (Mohammad via the advisor, 15 Dec 2026)
Case: the dashboard "stories" collection held 105 records from 9 to 15 Dec in "scheduled", "built", "held" or "failed"
although the stories had gone out or been abandoned days before. Cleanup on 15 Dec, records only (nothing rebuilt,
rescheduled or reposted), proof read from Publer (530 published posts, 9 to 15 Dec): 90 closed as published with the
real published_at, 2 as bank, 4 as done (replaced or not a story), 9 as dropped (5 held whose story is now too old, 2
renders spent, 2 with no proof of publish), and 3 old "status" records given a "state". No held record remains.
1. templates/storyrecords.py keeps one record per story in newsroom/records.json: building, built, scheduled,
   published, held (with a reason), bank, dropped (with a reason), done (replaced, "replaced_by" names the new one),
   overdue. The Release station writes "published" and "published_at" in the same step that confirms the post is live
   (keysless.log publish_check pass); serverpost and quickpost record "scheduled" with the slot; an Instagram Story
   submit records the story form. A replaced version: `storyrecords.py replaced <old> <new>`. Bank pieces: state "bank".
2. No record stays "scheduled" or "built" more than 2 hours past its slot: serverpost.sweep (every keeper tick) moves it
   to "overdue" for the publish check to prove or close. Never "published" without proof.
3. The daily desk audit (`outcomes.py`) prints "stale records": records over 24 hours not published, dropped, done,
   bank or held with a reason. Target zero.

## A quick post never replaces the Reel (Mohammad via the advisor, 15 Dec 2026, 20:04 Dubai)
His words: "posting news quickly doesn't drop posting the reels. I can post a story about a new trailer quickly and then
post it as a reel + story." Switch: ops/cadence.json "quick_then_reel" (on).
1. One story, three outputs, one record. A story worth a Reel (a new trailer, a reveal, a date, a big number, an
   official announcement): (a) the quick post on X and Threads first, as soon as the facts pass the copy edit; (b) the
   Reel next, through the full line (every station, the final viewing), to Instagram, X and Threads; (c) the Instagram
   Story after the Reel is live, on the approved Story card. quick_at, reel_at and story_at, each with its Publer
   evidence, on the same record (templates/storyrecords.py).
2. A quick post does not close the story: the record stays "quick_out" (Reel owed) until the Reel is published or the
   story takes an allowed ending (Not for us at the start, Held with a reason, Stopped). "Published as a quick post" is
   not an ending for a story commissioned as a Reel.
3. A failed render never downgrades a story to quick-post-only. The station that hit the failure names the fault, fixes
   it and retries; if the first route cannot work, a simpler template (stills, split, our graphics, the fast profile),
   never no Reel.
4. Timing: the Reel within 3 hours of the quick post (`storyrecords.py owed`; the audit line counts a Reel owed over 3
   hours). Anything new since the quick post (a statement, a number, a date) is in the Reel; its X and Threads text is
   written fresh, never the quick post's text again.
5. Small stories never worth a Reel stay quick-post-only, decided at Commission (station 2: `storyrecords.py commission
   <id> quick`), never after a failure.
6. The dashboard record keeps "kind" and "published_at" for each output, so the Posted today counts are right.
This replaces, for Reel stories, "Quick first" item 4: the Instagram Story now follows the Reel, not the quick post.

## Lane split: quick posts through Buffer, Reels and Stories through Publer (Mohammad via the advisor, 15 Dec 2026; one-week test to 22 Dec)
1. Production 2 posts the X and Threads quick posts through Buffer. Production 1 stops posting quick posts, except one
   that Production 2 hands it on the desk board after a Buffer failure; before sending a handed post, Production 1
   checks the desk board (and Publer) so nothing goes out twice, then sends it through Publer with the usual gates.
2. Production 1 keeps Reels and Instagram Stories through Publer, unchanged (copy edit, final viewing, risk, cadence,
   one post per submit call). Production 1 never posts through the Buffer connector.
3. Ledger newsroom/lanes.jsonl (templates/lanes.py): Production 2 logs every Buffer quick post sent or failed
   (`lanes.py log buffer quick <story> <x|threads> sent|failed "<reason>" --by p2`); every Publer submit Production 1
   logs with `finalview.py submitted ... --file F` writes its own row; a Publer failure is logged by hand.
4. The daily desk audit (`python3 templates/outcomes.py 1`) prints two lines: quick posts sent through Buffer and how
   many failed; Reels and Stories sent through Publer and how many failed.
Switch: ops/cadence.json "quick_lane" ("buffer_p2"; "publer" is the old lane). Unchanged: quick first, a quick post
never replaces the Reel, the four hard stops, nothing dropped.

## Buffer is the only scheduler; Publer is cancelled (Mohammad via the advisor, 15 Dec 2026, 22:29 Dubai)
This replaces the same evening's "Lane split" line about keeping Reels on Publer, and it overrides every rule above:
wherever a rule, card, task or note says Publer, read Buffer. Old Publer records stay as history; nothing is removed.
1. Never use Publer again, connector or API.
2. Lanes: Production 1 posts Reels (Instagram, X and Threads at the same minute) and Instagram Stories. Production 2
   posts the X and Threads quick posts. Production 1 sends a quick post only when Production 2 hands it over on the
   desk board, after checking the board and Buffer so nothing goes out twice.
3. How (Buffer connector): get_account once, then list_channels; the channels named the_digilounge on instagram,
   twitter and threads; never the youtube channel. upload_asset once per video from its public dxb-assets raw link
   (if it returns processing, list_assets until ready) and reuse the asset id on all three. One create_post per
   channel: schedulingType automatic, mode customScheduled, dueAt in Dubai time (+04:00); never addToQueue. Instagram
   Reel: metadata.instagram type "reel", shouldShareToFeed true, the caption as text; Instagram Story: type "story".
   X and Threads: the short text with the same video.
4. Source: Instagram firstComment with the Arabic source line (if Buffer refuses it as a paid feature, the source line
   goes at the end of the caption and Mohammad is told once); X: the source link as the second thread item; Threads:
   the source stays in the text.
5. Tags replace labels: template, skin, sound, genre (tpl:, skin:, sound:, genre:); list_tags first and reuse the
   spelling, create_tag only for a new value.
6. Evidence: after each slot, list_posts for the post and confirm status sent on all three channels. An error: retry
   once, then Buffer's exact error on the desk board and in an inbox card. The published log (newsroom/lanes.jsonl,
   lane "buffer") and the story record (`storyrecords.py published <id> --kind ... --via buffer`) carry "via buffer".
7. Never delete a published post. Never write channel ids, tokens or keys in any file, card or log. Copy edit, final
   viewing, risk ping and every station rule are unchanged; only the last step's tool changed.
8. The first Reel through Buffer was a watched test (KOTOR combat, 22:40 Dubai); the normal line resumes once it passes.
Switch: ops/cadence.json "scheduler": "buffer".

## The TGA viewers cover: route, cover, picture, viewing, repeat renders (advisor order, 15 Dec 2026, 22:45 Dubai)
Case: the TGA 5.77 million viewers Reel (a Streams Charts report, numbers template) went to Buffer at 23:00 Dubai with its
cover a 16:9 band of GTA VI footage on our empty ground and the hook across the picture's edge; pulled to drafts at 22:46,
nothing posted. It had taken the breaking profile as a render step-down, rendered four times as reel-v1, and on the server
the one cover pattern gave up and its fallback drew the frame whole on our ground (rule 10, the frame needed just over 2x).
a. (Withdrawn the same evening, see "Breaking only saves time" below: no story is barred from the breaking profile.)
b. Cover: while "cover_one_pattern" is on, every cover path, every profile and the pattern's own today fallback fill the
   frame (`opener.switch_on`, place and safe_cover: a picture up to 2.15x fills, never a band or window). A cover whose
   picture fills less than the frame fails Final file (`finalfile.run` "cover_fail", `templates/emptyground.py`) and the
   final viewing (flag cover_not_full, which no viewer can clear); the cover is rebuilt with cover-only.yml.
c. Picture: covers as in b. The body keeps the trailer at full width in its own 16:9 shape (see the backdrop below).
d. Final viewing: in the cover's frames (the first second), more than 40% of the frame empty ground, or a line of our text
   across the picture's edge, fails. The body's designed bands are the layout and are not measured.
e. More than two renders of the same output file (render-times.json) fail the final viewing (flag renders) until
   `finalview.py renders-carded <job> <card id>` records the inbox card saying what keeps failing.

## Breaking only saves time; the blurred backdrop restored (Mohammad via the advisor, 15 Dec 2026, 22:46 and 22:49 Dubai)
1. "Breaking doesn't mean bad." The breaking profile may only save time: a faster encode (reel.PROFILES enc), no draft
   render, and the optional extras skipped (design pass frame and kit, the audio split, the animated card motion). It never
   lowers the look and never skips a check. Removed bypasses (the profile only; the T0 breaking card, kind "breaking", is its
   own template): render_job.shot_gate; frame_pick (now a 45 s budget instead of skipped); hook_pick and the track from the
   first shot; tries_ladder and content_ladder; the text step's story-block check; shotgate.problems; softgate's showcase
   fallback; reel.PROFILES "finish": the picture finish now runs. No story is barred from the
   profile (the 22:45 route rule is withdrawn). The cover rule, the fill rule, the header in its band, copy edit, text
   fit, Final file and final viewing run on every breaking Reel. Kept: qc's 12 s length floor does not apply (a short
   breaking Reel is not a weaker look).
2. The blurred backdrop (his 3 Dec decision, restored): on every Reel whose body shows footage in the 16:9 window, the
   area above and below the trailer is the same clip scaled to fill 9:16, blurred and dimmed, moving with it; the trailer
   keeps its place and size; the soft shade behind the headline and lines stays. `render_job.backdrop_dim` reads three
   frames of each shot before the encode and dims further when the brightest band would read above luma 70 (about half
   brightness, down to 0.25). The plain indigo ground with wave lines is only for our own graphics with no footage and the
   end card; the cover is not affected. Why it went: commit e3bd84a ("The fixed Reel layout", 7 Dec) hard-set
   showcase_bg "flat" in render_job.default_layout; that line now reads the switch, so no job default can bring it back.
   Final file and final viewing fail a footage Reel whose body shows plain ground above and below the trailer in two of
   three sampled body frames (`emptyground.body_ground`). Switch: ops/cadence.json "body_backdrop": "blur" ("ground"
   restores the 7 Dec flat band). Every profile, breaking included. The full-trailer mode (10 Dec) keeps its own ground
   until Mohammad says otherwise. Static ground only (Mohammad, 17 Dec 2026, card prod-20261217-plain-ground-check, "Fix the check"): a row counts as our ground only when its colour holds still between the sampled body frames (STILL_LEVELS 10); a dark blurred clip moves and no longer reads as plain ground. Replay of 32 recent Reels: 11 earlier false fails now pass (MELTY BLOOD v1 and v2, Kai no Kiseki II v1 and v2, Squadron 42, Guardians 1.3, Warframe v1 and v2, Pragmata v1 and v2, Tainted Grail v1; each checked by eye as a blurred backdrop), Onimusha v4 still fails, no pass turned into a fail.

## The server read no switches (found 15 Dec 2026, 20:25Z)
The live render job on the server (render-live.yml, job "live") checked out templates, jobs, newsroom/stories and arabic,
not ops: every switch read from ops/cadence.json fell back to off there (cover_one_pattern, the Block 1 stations, the
Final file step), while the GitHub runner, cover-only and replay workflows read it. Found when the TGA viewers v4 and
KOTOR v2 server renders recorded no cover rung and KOTOR's cover came out as key art in a box on its blurred copy.
Fixed: the live job checks out ops. While the one cover pattern is on, every cover path fills the frame, past 2.15x
the pick goes to the next picture, never a box or a band; a boxed or band cover is recorded (render-times "cover_whole")
and final viewing fails it.

## A story Mohammad names goes to the front (Mohammad, 16 Dec 2026, 13:00 Dubai)
Case: he asked early on 16 Dec for the Warframe Switch 2 story (40 Hz mode and docked VRR, first reported by GoNintendo
22:23 Dubai on 15 Dec); the 07:22 card listed it as Next and at 13:00 there was no quick post and no render (the copy
edit had sent it back twice and the run stopped to ask about a third read). From now on a story he asks for by name
goes to the front of the queue, ahead of everything else, and gets a story record (`storyrecords.py commission <id>
reel`) the moment he asks. Its quick post is handed to Production 2, or sent by Production 1 when Production 2's next
run is more than 20 minutes away; the Reel is built next and scheduled in Buffer. A send-back on such a story is fixed
and read again in the same run, never parked. Unchanged: the stages, the risk check, the four hard stops.
