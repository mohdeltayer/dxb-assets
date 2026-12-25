> From the switch to the rulebook (quick desk planned Monday 28 Dec 2026, Reel desk Tuesday 29 Dec), the rules in `rules/` win over this file, which stays as history. Until your task text names `rules/README.md`, nothing changes: keep following your task text and this file.

# Digital Lounge: the rules in force (24 Oct 2026)

One page of what applies today. docs/history.md is the full, dated history and wins
on detail; each line here names its section there. Anything listed under
"Not in force" is history, not a rule. Update this page in the same commit
as any change to a rule (Mohammad, 13 Oct 2026, review priority 1).

## Accounts

- **Live:** Digital Lounge on X, Instagram and Threads. Every story goes to all
  three at the same time with the same Reel (CLAUDE.md "Threads",
  "Instagram").
- **The Game Awards, 10 Dec:** a YouTube co-stream with Mohammad's voice, no
  face, OBS on a laptop; brand package as OBS scenes by 31 Oct, two unlisted
  dry runs in November, countdown Reels from 3 Dec, clip Reels from 06:30
  Friday; judged at the 16 Dec audit (CLAUDE.md "The Game Awards co-stream").
- **On hold:** DXB-KNIGHT, option B from 11 Oct. There is no routine
  production; a hero piece or a take is built only when Mohammad brings one
  ("Two accounts").

## Editorial

- **Skills (24 Oct):** load `games-news-editor` for every triage, ranking and
  scheduling decision and `reel-director` for every brief, build and review;
  the repo rules stay the authority on numbers and wording (CLAUDE.md
  "Editorial and director skills").
- **Mohammad's inbox (24 Oct):** anything that needs him (previews for his
  OK, debate and first-of-their-kind pieces, questions, deadlines, heads-ups)
  goes to his inbox page as an item in `items` (`prod-YYYYMMDD-name`, kind,
  title, body, options, deadline and default), with a push; answers are read
  at every hourly watch and before each deadline, acted on, and the item
  marked done with its outcome. Cards are complete (24 Oct): summary, body,
  the Reel or frames uploaded to the inbox and embedded, exact text in memo,
  options with their effect; a link only as an extra. Advisor memos he
  approves there are applied and recorded (CLAUDE.md "Mohammad's inbox").
  Publer is the review screen (21 Nov; replaces the approval cards for
  previews): every piece, special ones included, is scheduled in Publer as
  soon as it passes, special pieces at least 60 minutes ahead where timing
  allows; nothing waits for a tap. Feedback comes through the advisor, who
  edits text or time or moves a post to draft in Publer and asks for a
  re-render when the video must change. The inbox is information only:
  failures, corrections, and a one-line note that a special piece is
  scheduled and when. Hard stops still apply: fix and post, never post a
  known wrong fact, graphic content, unreadable text or a broken video.
  Status board (25 Oct): on starting a card set `picked_up_at` and a one-line
  `progress`, update it per step, and finish with status done, `outcome` and
  `updated_at` (or done with the reason when it is not done); a card over 30
  minutes old without `picked_up_at` shows red on the board.
- **Scope:** games only, the whole slate, regional stories when they are the
  story. Outlet voice, no first person ("Settled 26 Sep").
- **Sources:**
  - Verify every claim against its primary, and attribute a company's
    numbers to the company.
  - Outlets are leads, not proof. Ten articles citing one report are one
    source.
  - Excluded sources (Mohammad, 8 Nov 2026): Al Jazeera and its affiliated
    outlets, institutes, educational platforms and resources are never used,
    cited, linked or relied on, on any topic, and never through a
    republishing site. `newsroom/watch_feeds.py` reads no feed from them, and
    an item whose only source is one of them is not a lead.
  - People take their role at first mention, on screen and in text
    («المخرج سولفريم ليانغ»), never a bare name, above all when the name is
    also a game or studio. X and Threads name the source of every quote,
    report, rumour, leak or interview in a few words («لموقع PCGamesN»).
    Reader questions about a source get the primary: outlet, date and link
    (no link on Instagram) (17 Oct).
  - A story's age is its first report anywhere, not the relay's. Arabic
    outlets rewrite a day or two late: date from the origin, and drop a story
    over 24 hours old at its origin unless something new has landed (17 Oct).
  - Pre-publish gate on every post (18 Oct): primary, reporting outlets and a
    news search for a denial or new date, 10 minutes (5 on the breaking lane),
    recorded in the approval note. Confirmed by the primary: جديد or رسمي, with
    dates, prices and figures from the primary only (publisher over store, time
    zone stated). Not confirmed: publish now as تقرير / تسريب / شائعة with who
    reports it and «لم تؤكد [الشركة] الخبر بعد»; never wait. Read the whole
    primary (Update, Editor's note, chart against text). Queued over 6 h ahead:
    gate again in the last hour; built over 12 h before its slot: full recheck.
  - A change at the source after we publish is an update (تحديث, or رسمي
    confirming a تقرير), never "correction" wording; our own slips are deleted
    and reposted within the hour, then Mohammad decides. Each case is logged in
    corrections.md with cause and control.
  - (README §4; "Verify against primary sources")
- **Culturally sensitive details** (21 Oct): the game and its news always run;
  only the detail is left out or kept general, never skipped and never false.
  - LGBTQ content: the general word only («الزواج»، «العلاقات العاطفية»،
    «خيارات العلاقات»، «الشخصيات») in every text, hashtags included; footage
    that does not show it explicitly; a regional ban or refused rating quotes
    the authority's wording and adds nothing.
  - Evolution, religion, politics, real conflicts: neutral, attributed to the
    developer («حسب وصف الاستوديو»), no first person, no claim as fact; the
    headline leads with the news, not the theme; replies only say we report
    game news.
  - Every brief has a "sensitive" line; the grammar stage checks it as a house
    rule. Live posts stay unless Mohammad asks. ("Culturally sensitive details")
- **Legal, piracy, hacking and leak-enforcement stories** (26 Oct): neutral
  and factual, what the company and the law did, attributed, no side taken; no
  how-to, no tool links, never the leaked or extracted material (not even
  blurred); our channel bed by default; official footage only; the director
  checks all four. ("Legal, piracy, hacking and leak-enforcement stories")
- **Colour and label** (Mohammad, 25 Dec 2026): the colour of the hook block and
  chip says how sure the news is, the word says what kind it is.
  - Colour: confirmed azure, reported amber, unverified (rumour, leak)
    periwinkle, ours (guides, lists, weekly episodes) green, breaking crimson.
    Never pink. If it does not read on a picture, darken the shade behind it;
    never change the colour.
  - Word: the most specific kind (متوفر الآن، موعد الإصدار، تأجيل، السعر، تحديث،
    نظرة أولى، أرقام، حوار، التقييمات، فعالية، دليل، في مثل هذا اليوم، رأي، جديد);
    رسمي / تقرير / تسريب / شائعة only when no kind fits; عاجل rarely.
  - The same word and colour on every surface; the rest of the look keeps its
    theme. The wave lines and credit rule do not change.
- **Chip ladder** (now the colour, and the word when no kind fits):
  رسمي / تقرير / تسريب / شائعة.
  - The chip matches the weakest claim, and the headline is never louder
    than the source.
  - Rumours and leaks are welcome when labelled; harmful or explicit
    material is skipped ("Speculation for reach").
- **Re-check before queuing:** any تقرير, شائعة or تسريب is searched again just
  before it is queued, and the approval note records the result
  (newsroom/corrections.md).
- **Corrections:** Mohammad is told at once and decides; live posts change
  only on his word. Every case is listed in newsroom/corrections.md.
- **Monitoring (21 Oct):** the watch and the scout also read anime-licensed
  and anime-style publishers (Bandai Namco, Aniplex, Spike Chunsoft, Anime News
  Network, Crunchyroll Games, Manga Productions), HoYoverse (Genshin Impact,
  Honkai: Star Rail, Zenless Zone Zero), mobile (PUBG Mobile, Free Fire, Call of
  Duty: Mobile, Supercell, Roblox) and football (EA SPORTS FC, eFootball).
  No genre quotas: news value decides. Every story file has a "genre" field;
  the Tuesday audit lists stories per genre for information only. Routine
  mobile events or patches without real news are not stories (CLAUDE.md
  "Wider monitoring").
- **Stand-in footage is named on screen.** When the footage is not of the
  story's subject, credit it with
  `reel(..., credits=[(first, last, 'لقطات من Fortnite')])`.

## Arabic

- **Process, every batch:**
  1. Load both skills fresh and read the house glossary.
  2. Write with arabic-games-film-editor.
  3. Run the arabic-grammar-review stage.
  4. DeepL both ways: the back-check (meaning), and a forward pass of the
     whole story in one piece (never sentence by sentence), read against
     ours; stock phrases, retail terms, dates and prices also go phrased two
     to four ways in English to pick the term Arab readers expect;
     spell-check the pick and keep names to the house rules.
     Countable products take الكمية (حتى نفاد الكمية), bulk goods المخزون.
  - (CLAUDE.md "Arabic writing")
- **Names:**
  - Games, series and platforms stay in English.
  - Companies, studios, outlets and people are written in Arabic with the
    Latin in brackets at first mention, on screen too.
  - Say what an unfamiliar name is («استوديو…», «صانع المحتوى…»).
- **Writing rules, 5 Dec 2026** (Mohammad, from the news-writing-comparison doc; glossary rows in `arabic/house-glossary.md`):
  1. Verb first, or the subject followed at once by its verb («سينتهي اللعب أونلاين في Power Rangers»;
     «روكستار تهدي المكتبة...»); never the verb hanging at the end («اللعب أونلاين في Power Rangers ينتهي» is out).
     Not yet happened takes سـ and, where space allows, its date; now the present; done the past (صدرت، أُعلن).
     Read the hook aloud before committing the job.
  2. Household companies on screen (cover, header, lines) in Arabic only, no Latin bracket: سوني، نينتيندو،
     مايكروسوفت، روكستار، كابكوم، يوبيسوفت، سيغا، كونامي، بانداي نامكو، سكوير إنكس، إلكترونيك آرتس، أكتيفيجن، فالف،
     إيبك غيمز. Lesser-known studios, outlets and people keep the bracket at first mention; captions keep it for every
     name. This replaces the 4 Oct "Reels carry the Latin too" rule for these names.
  3. One attributed line of why when the fact alone confuses (two games at 99: the list orders by a more exact score the
     site does not display).
  4. Plain hedges when a fact can change: «حتى الآن»، «وقت كتابة الخبر»، «بحسب».
  5. A header may add a pull («روكستار تهدي أرشيف GTA VI لمكتبة فرنسا.. ماذا يضم؟») when the Reel answers it; never on
     the cover hook, never a promise the Reel does not keep, no exclamation marks.
  6. Keep: a report stays تقرير, a hook names one concrete thing, no hype words.
- **Big stories get up to three Reels in 48 hours** (Mohammad, 5 Dec 2026): 1. the news at once (Production 2);
  2. "everything we know" (platforms, date, studio, what the footage shows, what is not announced); 3. one notable
  detail or the reaction (a confirmed feature, a statement, a number). Each a different angle on different footage,
  never the same news twice. Production 1 builds 2 and 3 as special pieces and writes the angles taken on the desk board.
- **Release verbs [games]** (Mohammad, 28 Oct 2026; 5 Dec 2026): a release date still to come takes
  ستصدر (ستصدر اللعبة في 28 يناير 2027); out now is متوفرة الآن or صدرت اليوم;
  coming to a platform is ستصل إلى or قادمة إلى + the platform; announced with
  no date is أُعلن عن; an event or product launch is تُطلق. Never a bare
  تصل for a date (not «تصل اللعبة في 2027»). Glossary row in
  `arabic/house-glossary.md`.
- **Direction:** every post, paragraph and on-screen line opens on an Arabic
  word. reel.py now stops when a wrapped headline or story line opens on
  Latin, a digit or a bracket (13 Oct), and when an Arabic prefix is glued
  to a Latin name («لـSwitch», «وZelda»), which flips on screen (24 Oct).
- **Numbers and punctuation:**
  - Western digits.
  - The dirham symbol goes left of the price.
  - No em dashes anywhere.

## The Reel (templates/reel.py)

- **Lines are one spoken paragraph [newsroom]** (Mohammad, 29 Oct 2026, card
  adv-20261029-lines-as-one-paragraph, after the Rayman Legends Retold Reel): write the
  on-screen lines first as one paragraph, as you would tell a friend, then cut it into
  beats; never compose beats one fact at a time. Read every line in order aloud before the
  job is committed; if nobody would say it that way, rewrite. Name the subject before any
  pronoun points to it (the headline counts only if it names it). No line opens on «و»
  unless it continues the previous line's sentence within 3 s. In-game terms are
  explained in three words or replaced with plain ones («متجر الملابس في اللعبة», not
  «الخياط»). A comparison Reel labels its two halves on screen («كما نعرفه» / «بالزي
  الجديد»). Director QA and the text-level pre-render checks carry it.
- **Frame:**
  - 9:16, footage full frame; nothing graphic.
  - Faces (21 Oct): front and three-quarter preferred; autofocus measures each
    face's yaw and the shot sheet flags "profile". A profile shot that stays
    gets look room (face off centre, space on the side it looks towards), or
    is replaced; each flag is fixed or justified in the brief.
  - Shots whose subject fits a vertical crop.
  - Enlargement capped at 2x; the standard picture finish on footage.
  - Source order: the publisher's vertical cut, then 4K, then 1080p.
  - Our own graphics sit on the moving numgfx ground, whose style rotates
    (waves, glow, wash, grid, blurred still) so consecutive numbers Reels
    differ, with the text area checked for contrast (14 Oct).
  - Numbers wear their game (20 Oct): a one-game card sits on its blurred
    key art (`still` ground) with its plated logo above the figure
    (`numgfx.put_logo`), so the grid tile shows logo, figure and headline;
    the accent is the theme nearest the game's palette, gold only for
    multi-game charts and milestones. A game with footage takes `clipcard`,
    not `numbers` (`formats.pick(..., footage=True)`); multi-game charts
    keep the living ground with each game's art beside its row.
    Default from 9 Nov (build, release 2): a job's cards take `ground_footage`
    or `ground_still` (the game's key art); the plain ground needs `"ground":
    "rotate"` with `ground_reason` (several games, a company's figures). A
    cover that is a card on the plain ground or a logo plate alone is refused
    (buildgate, and render_job reads a still cover's pixels).
  - Look rotation on the live path (9 Nov): no theme and no style three Reels
    in a row. `templates/looks.py` reads `assets/look-ledger.json` (written by
    every render, committed by render-live and render): a third style in a row
    is swapped for the one rested longest, a third theme stops at check.
  - Game skins (20 Oct, pilot): one game, its look (franchise skin, else
    genre kit); several games or the industry, the house theme. Pilot kits:
    sci-fi, fantasy, house with footage behind; `skin` logged in the format
    ledger, compared after two weeks (kits built 20 Oct, `reel(..., skin=)`,
    waiting on his side-by-side verdict). Card-led templates sit on the game's
    dimmed, blurred, moving footage, never flat; nothing static in the first
    3 s. Dubai type, mark, chip position, safe zone, end card and crimson
    عاجل never change; no pixel copies of a game's UI or logo.
  - Text cut by the crop (20 Oct): the shot sheet flags `cut-text`; drop the
    shot, or rebuild text that matters as a vertical card in the game's style.
  - A framed window on the ground plays a clip when footage exists, not a
    still (14 Oct).
  - Damaged footage (21 Oct): every source is decoded in full on download
    (`ffmpeg -v error -i <file> -f null -`); an error means one fresh
    download, a second damaged copy means another copy or dropping the
    shots, never shots from a file that reports errors. Every shot's source
    stretch and every finished Reel are read for a blocky smear
    (`templates/decodecheck.py`); the finished mp4 is decoded once more; a
    4-frames-a-second strip covers the first second of every shot. The
    runner fails the job on any of these; a flagged stretch a person has
    looked at is waived with `block_ok` and a reason. "decode clean" goes
    in the draft notes per source.
  - Source quality (24 Oct): a source under 5 Mbps at 1080p (3 at 720p) is
    flagged `lowbit`; a shot enlarged past 2x whose source stretch reads
    blocky (8x8 block-edge peak over 1.5) stops unless `blocky_ok` waives it
    with a reason; `lowres_ok` names the copies searched, never a bare true.
- **Text:**
  - The chip and headline sit at the top for about 3.5 s; the first frame is
    the grid tile.
  - Grid tile (19 Oct): the chip row sits 60 px lower so Instagram's Reels
    icon never covers it, and nothing is drawn in the 140 px square at the
    top right of the 3:4 window (reel.py stops); the first frame carries no
    slate, title card or publisher text (`shotsheet` reads it and names the
    first clean frame) (CLAUDE.md "Grid tile").
  - Grid tile headlines (24 Oct, inbox): the first-frame headline is about
    1.5 times larger (`HEAD_SIZE` 100), two short lines at most, never under
    72 px (only for a full game name; otherwise cut words), on a stronger
    dark band; card-led and debate
    Reels open on a recognisable image with the question large; the director
    QA reads every first frame at grid size. Designed 3:4 covers (headline
    about twice today's size, 3 to 5 words) once Publer covers work
    (CLAUDE.md "Grid tile headlines").
  - Hook rule (24 Oct, inbox): every Reel opens on something recognisable
    (character, face, product, iconic shot), moving, with the most striking
    fact in a few news words; the game before the studio; never a question or
    a label first; a new image and fact every few seconds and a payoff in the
    second half; no length cap. Director QA: would a scroller stop here?
  - Beat sheets (24 Oct, inbox): every brief starts from its family's beat
    sheet (product, announcement, numbers, people, setback, leak, release,
    debate, oddity) and names it; WHERE AND HOW MUCH frame for product,
    announcement, release and deals stories (CLAUDE.md "Beat sheets").
  - Design pass (24 Oct, inbox, rolled out 19:21Z): chips 1.3x (type 50) and
    strip values up to 64 on every Reel; the WHERE AND HOW MUCH frame (`"frame"`
    in a job) and kit moments (`"kit": ["chip", "photobox"]`) are opt-in, at
    most two per Reel, skipped on breaking and عاجل, fall back to the plain
    Reel on failure; the first three live Reels with a frame or kit moment go to
    Mohammad as previews before scheduling.
  - Then 4 to 6 lines of the actual story: white Dubai Bold with an indigo
    outline, right-aligned, 1 to 3 visual lines each.
  - Each line stays up for its reading time (`read_secs`); the safe zone is
    x 96 to 910, y 285 to 1480.
  - Lines move to the top over a game's lower-third UI.
  - Hook first (14 Oct): the footage moves from frame one under the chip and
    headline, the credit line enters at 2 s, and the headline is a hook (a
    number, a question, the surprise), never a label.
  - The play mark, 48 px at 50%, sits top left in the safe zone for the whole
    Reel (14 Oct).
  - 12 to 20 s of story before the end card; four lines is normal, six only
    when needed; the brief states the total (14 Oct).
- **Sound:**
  - Trailer sound first (21 Oct, director review): the trailer's own sound,
    music-led or voiced, as one continuous stretch; our bed only for silent
    footage, stills, our graphics, or when no coherent stretch exists.
    Voiced stretches run whole sentences (start in a pause, end after a
    sentence), story lines land in the pauses, never on speech; speech that is
    the news gets an exact Arabic subtitle with no story line over it; the
    headline may sit over speech in the first 3.5 s.
  - The director (a separate agent, after the draft or runner render, before
    queuing) checks the 4 fps strip, the transcript with sentence boundaries,
    the face and crop-edge flags, and writes audio, lines, shots and a
    verdict; up to two send-backs, then pass with a note or a simpler
    template. It judges sound from transcripts and measurements and says so
    when unsure (CLAUDE.md "Director review, and voiced clips allowed").
  - Director QA format (23 Oct): per shot one frame as evidence (the middle,
    plus the first if a line enters there), checked for framing, text,
    picture, sound and reason; each shot PASS or FIX with the one change; the
    Reel PASS or the fix list; after fixes only the changed shots are looked
    at again. Reel-level once: cover as a grid tile, length against target,
    a change every 3 to 4 s, last 2 s a picture, sound per the trailer-sound
    rule. The table (shot, time, verdict, note) goes in the story file's
    draft notes; the committed strip or sheet is the evidence.
  - Trailer audio split (24 Oct, inbox 16:26Z): on a runner job with a trailer
    track the trailer's music stem runs under the whole Reel and each shot gets
    back only its own effects (Cocktail Fork, `templates/tracksplit.py`); no
    dialogue, except speech kept by `speech_ok` or `"speech_keep": true`; our
    bed, breaking and skins with a sting are not split; a failure, over 300 s,
    leftover above 5% or music under 40% keeps today's audio (`audio_split` in
    render-times.json). Director QA: every sound heard matches what is on
    screen, the music track is clean (CLAUDE.md "Trailer audio split, live").
  - Sound effects match the picture (30 Oct, adv-20261030-sfx-mismatch): under
    footage only the trailer sound from the picture's own moment, the music
    stem with each shot's own effects, or our bed; our effects only on our
    graphics, on the event's frame, one family (kit blips); no whoosh or
    impact on footage cuts. `templates/sfxplan.py` in `render_job.check` lists
    the cues and fails a cue over footage or a trailer track under shots from
    other moments when no split will run; the runner fails if the split falls
    back on such a track; `sfx_ok` with a measured reason waives it (CLAUDE.md
    "Sound effects match the picture").
  - Trailer sound is the default (23 Oct). Our bed only for: sales charts
    (Famitsu), numbers Reels and our graphics; stills and silent footage;
    retro and on-this-day (retro flavour), tribute (calm bed); breaking news
    only when its footage is silent or unusable. Narration is no reason to
    drop the trailer sound: whole sentences, subtitled when the speech is the
    news, lines in the pauses. Clean effects-led gameplay audio is fine; only
    harsh effects (constant explosions, engines, screams) rule a stretch out.
    Try the game's other trailers before our bed. Our bed on a footage Reel
    needs a reason in the story file (trailers checked, why each failed), the
    director's sign-off, and "our bed" in the preview's first line. Never mute
    footage to add a bed.
  - Beds evolve (14 Oct): one motif, tempo and level, the arrangement
    changing every 8 bars with a one-bar crossfade (`sonic.ARRANGE`), so a
    long Reel's music moves without getting louder or busier; the cycle
    follows the news type (everyday, stats, launch, digest, breaking,
    hijaz; retro stays chip).
  - The jingle and end card always close the Reel; the card is 2 s (14 Oct).
- **Trailer news shows the trailer (26 Oct):** when the news is a trailer or
  teaser, the Reel shows that trailer, never stand-ins (only key art: the
  official art with motion); an on-screen credit while it plays («المصدر:
  الحساب الرسمي لـ ...»); the official file (publisher YouTube, press site,
  Steam, or the official X post's video; no reposts); the trailer-showcase
  layout (trailer at its own width, headline above, credit and facts below,
  over a dimmed blurred moving copy) when 9:16 does not fit; its own sound.
  Director check: trailer news, is it the actual trailer? (CLAUDE.md "Trailer
  news shows the trailer").
- **Every beat says what must be seen (30 Oct):** each beat states what the viewer learns, the fact
  behind it, what must be visible, what the footage cannot prove, and whether the full frame stays;
  shot, excerpt and crop checked separately; footage is illustration unless it demonstrates the claim
  (`evidence_role`); five questions before upload (every beat adds, picture supports sentence, Arabic
  natural aloud, action kept whole, ending pays off the hook). (CLAUDE.md "Every beat says what must be seen")
- **Credit on every clip (30 Oct):** every clip that is not ours carries an
  on-screen credit for as long as it is shown: publisher or platform, and the
  studio where it differs («المصدر: ديزني بلس وكوجيما بروداكشنز (Kojima
  Productions)»). Trailers, gameplay captures, press assets and event feeds
  alike; the pinned comment keeps the source link. Text check before render:
  `credits` cover every footage shot. (CLAUDE.md "Credit on every clip")
- **Credit ladder (21 Nov):** a credit is never dropped, never off the frame, never over other text.
  Not fitting one line in the safe zone, the server shortens it, stopping at the first step that fits: 1. full
  form (Arabic then Latin in brackets); 2. Latin names only, «المصدر: Metacritic, Notebookcheck · اللقطات:
  Rockstar Games»; 3. short official names (names-ar section 4); 4. primary source and footage owner only (other
  outlets in their own line); 5. smaller type, down to 30 px; 6. two lines. Opening word Arabic (المصدر،
  اللقطات). Off the safe zone or on the headline is unreadable text. Credits only: lines, headlines and
  captions keep Arabic then brackets. (CLAUDE.md "Credit ladder")
- **People stories show the person (23 Oct):** when a person is the news
  (honours, appointments, departures, interviews, quotes, retirements,
  tributes, a creator's new project), their official photo appears in a
  framed window over the running footage with a name plate and role in the
  first 3 to 4 s, with the line that names them (`person=` in reel and job
  files); optional again at the close; the cover shows person and game; the
  quote template keeps its speaker card. Photo order: press site or kit, the
  awarding body's photo, a licensed image credited on screen; never social
  crops, fan edits or AI likenesses; none usable: say so in the brief and use
  their best-known work with the name plate. The brief lists each person and
  photo source; the director checks the face (CLAUDE.md "People stories show
  the person").
- **Templates (14 Oct):** the template is chosen per story from
  templates/formats.py (`NEWS_MAP`): `trailer` (footage all the way, lines
  on the picture, no card), `split` (footage all the way plus a slim pinned
  fact strip), `clipcard` (footage, one card at the key beat, footage),
  `numbers` (our graphics only, when no footage shows the news; a game
  with footage takes `clipcard`, 20 Oct), and
  `comparison`, `quote`, `explainer`, `handson`, `retro`.
  - Footage first: a story with a trailer takes `trailer` or `split` before
    any card template.
  - One fact, one place: a fact is on a card or in a line, never both; over
    a card the line is at most one visual line of framing, or absent.
  - Every shot has a reason, written per line in the brief: what the viewer
    sees and why it shows that line.
  - Two families: footage-led (`trailer`, `split`, `clipcard`, `handson`,
    `comparison`) and card-led (`numbers`, `explainer`, `quote`, `retro`).
    No third in a row, and card-led at most one in three over the last six
    (`formats.py check`). Over a split strip a line is two visual lines at
    most.
- **Variety:**
  - Themes per story; band styles rotate through the ledger.
  - No more than two Reels in a row share a template.
  - The opening beat follows the template (`formats.OPENERS`, 14 Oct): quote
    on the quote, numbers on the number alone, edition on the hero item.
  - No template more than four times a day; a price story with more than
    three facts is never split; handson and edition are the only templates
    outside the 12 to 20 s target (advisor memos, 14 Oct evening).
  - New templates `stills` (footage-led, the last resort after every motion
    source: cut not panned, 3 s an image, 12 to 14 s) and `list` (card-led:
    N items on their own art, n/N cue, mosaic cover); `tribute` is a stills
    variant (no chip, no waves, grey lines, quiet end card); عاجل is a skin
    (crimson, breaking bed) on any template. NEWS_MAP carries about fifty
    kinds now (CLAUDE.md "Advisor memos, 14 Oct 2026 evening session");
    the brief starts from the advisor canvas scenario for the kind.
  - Something changes on screen every 3 to 4 s (reel.py stops on a pace
    warning unless the brief gives a reason), lines enter on cuts, the
    word-by-word reveal is for the key line only, and the last two seconds
    before the end card are a picture, never a card.
  - A still is never ten seconds alone: a second angle at 3.5 s, the one the
    line names; a store-page line gets the page as its shot (pageshot.py).
  - Stills push and pan at 4x the frame and scale down last, the finish after
    the downscale, so the motion is sub-pixel and does not judder (18 Oct;
    CLAUDE.md "Stills move smoothly").
  - On a split Reel the strip hides under a card; card type is 40 px or
    more; the ledger logs a split with a card as clipcard (14 Oct review).
  - A closing question only on stories readers argue about, never on a
    launch or a price.
  - Weekly Instagram views are recorded next to each Reel's template
    (`formats.py views`, Tuesday morning from Mohammad's numbers, 14 Oct).
  - Landing (14 Oct, first draft to Mohammad before use): `edition` (editions,
    bundles, limited consoles: press-render cut-outs drifting onto the living
    ground, then one composition frame with the price strip; card-led) and a
    subject-detecting `autofocus` (YOLOv8n, two keyframes per scene, crop
    window drawn on the shot sheet).
  - The retro sound is for on-this-day pieces only.
- **«الطريق إلى Ocarina» (19 Oct):** a mini documentary. The series intro
  opens and the same outro closes every episode; between them, material and
  sound built for the episode's subject (a character's reveal footage and
  art, the music piece itself, the mechanic N64 beside Switch 2, archive and
  figures for history, the official map for places). No shot and no audio
  stretch in two episodes: `notes/ocarina-series.md` keeps the ledger
  (CLAUDE.md "Mini documentary").
  From episode 7 (31 Oct): the bed changes with each episode's scenes (our
  palettes, crossfaded at the turns; the medley stays on the intro), named
  with its reason on the episode's card and checked in the final file; every
  storybook page shows its picture first, then the line, never under 2.5 s
  (CLAUDE.md "Music by scene, pages that breathe").
- **Web-style motion (pilot, 19 Oct):** HTML/CSS/JS pieces rendered frame by
  frame in headless Chromium, palette and Dubai: the outro first (two or
  three rotating variants) side by side with the current one for Mohammad's
  verdict, then an Ocarina map piece. Readable at phone size first; safe
  zone and reading pace apply; renders on the Mac once live; nothing
  replaces a current piece until he approves (CLAUDE.md "Web-style motion
  graphics").
- **HyperFrames inserts (24 Oct; pilot passed):** only numbers cards
  (count-ups, splits, rankings on the game's own footage) and rebuilt
  character, fact or UI cards in the game's style; footage, lines, sound,
  transitions and the end card stay in reel.py. A job's `"insert": [{"piece":
  "numbers"|"charcard", "shot": <a -gfx- shot>, "data": {...}}]` lays the piece
  over that shot of the finished Reel (templates/hfinsert.py, pinned 0.8.143,
  runner only, Dubai from the private repo); the shot's numgfx card is the
  fallback when the insert fails or passes 5 minutes, and the story is never
  held. Hard cuts at both ends (the piece clears its own type first), never a
  fade over the fallback card. Never on the breaking profile. Director QA on every
  insert (phone size, safe zone, first frame, Arabic order, contrast over the
  footage); two cards never half-faded together. The first three go to Mohammad as previews before
  Publer; then the normal rolling queue. Ledger note "hf insert"; render-times
  carries `hf_insert` (CLAUDE.md "HyperFrames inserts in live Reels").
- **Motion kit pilot (24 Oct):** isolated on `pilot/motion-kit`, idle time
  only, nothing posted, no change to the live render path. Elements: photo box
  (play-triangle wipe, frame, name plate), number count with a small settle pop,
  XP-style bar with one glint, chip press, record banner (real records only),
  play-triangle card wipe, motif blips under the sound. Each under 0.5 s, only
  where it helps reading, one or two per Reel, no flashing, shaking or loops;
  skins change colours and plates, never the motion. Side by side with and
  without, notes/motion-kit.md. Approved, all seven (24 Oct, inbox): they
  join the HyperFrames inserts; photo box opens on frame 0 on the cover; first
  three live uses previewed (CLAUDE.md "Digital Lounge motion kit").
- **People on the cover (24 Oct, inbox):** people stories open with the photo
  box and name plate beside the headline on frame 0; the box steps aside at
  3.5 s, then the lines (recipe 3 as amended).
- **Process:**
  1. A six-line brief (angle and hook kind, template and opening beat, cover,
     sound, key shot, total seconds), started from the matching recipe on the
     advisor's "Scenario recipes, second by second" board, with the focus
     written second by second; one focus at a time on screen (24 Oct;
     `notes/scenario-recipes.md`).
  2. `shotsheet`.
  3. `draft`, then `strip`, looked at frame by frame.
  4. `final`, then `strip` again; the final strip and the shot sheet are
     committed to `cards/YYYY-MM/` as `<name>-strip.jpg` and
     `<name>-sheet.jpg` with the mp4 (14 Oct).
  - Render time (14 Oct): one real encode per Reel at medium/18, lossless
    intermediates, the picture pass cached per shot under uploads/cache,
    end-card masters joined by concat; the breaking lane renders on the
    `breaking` profile (no finish, veryfast/20, no draft); dated stories
    have their footage cached the evening before; seconds per stage go to
    `templates/assets/render-times.json`.
  - Render runner (20 Oct): routine renders go to GitHub Actions
    (`render.yml`, one job per `jobs/render/<name>.json`, run by
    `templates/render_job.py`; fonts from dxb-fonts through `FONTS_TOKEN`,
    never committed or logged). The job carries the focus judged on the
    sheet (`render_job.py focus` before the sheet). Tested on the Cyberpunk
    re-render (same length and text, 4 cores, 214 s a job) and reported to
    Mohammad; the container is the fallback. Advisor memo of 20 Oct: a
    runner Reel is held for his OK before it is scheduled; the container
    renders the next story at the same time and takes over a runner job that
    fails or passes 15 minutes; breaking stays on the container; both lanes
    log story, lane, queued, finished, render and setup minutes.
    Runner hold lifted (Mohammad, 20 Oct, about 17:17Z): runner Reels
    follow the normal rolling-queue rules.
  - Media toolbox (advisor, 25 Oct 2026, approved 01:08Z): ARMS is dropped (no third post).
    Tools are automatic steps in render.yml or existing connectors, free first, licences recorded
    for code and weights, each with a fallback to today's build, live only after his side-by-side
    OK, inside the 45-minute fresh-reveal target. Test 1 (deblock, Real-ESRGAN, both, RAISR, framed
    layout) on the ARMS footage, then tests E1 to E5 one card each (CLAUDE.md "Media toolbox").
  - (CLAUDE.md "Full-screen format", "Creative brief and formats")

## Platforms

- **X:** one or two lines that hook, with no hashtags; the Reel carries the
  story ("Short X posts").
- **Arabic-support stories:** kind `arabic`, split strip (الواجهة · الترجمة ·
  الدبلجة as they apply) and the chip «بالعربية» beside the news chip (14 Oct).
- **Instagram:**
  - Reels only; the same full-quality file as X.
  - Caption: a hook that differs from the headline, with the game's name and
    the news word in the first five words (14 Oct), then the full story,
    then exactly #ألعاب #أخبار_الألعاب plus two story tags.
  - Under 2200 characters, no links.
  - On an upload error, retry the same file once.
- **Threads:** the short X text, no hashtags, 500 characters at most.

## Publishing through Publer (22 to 23 Oct 2026; CLAUDE.md "Publishing through Publer")

- Postiz stays off (shut down 22 Oct after the Railway breach; publish.yml
  `if: false`, no Postiz connector or API). The Business Suite batches ended
  when Publer took over on 22 Oct.
- Publer (Business plan, workspace The Digi-Lounge, Dubai time) posts every
  Reel to Instagram (as a Reel), X and Threads at the same minute, each with
  its own text; one submit call per account. Upload from the public
  dxb-assets URL. Gate first, constant-coverage spacing and variety rules as
  before. After each slot, confirm all three read Published; a failed post is
  rescheduled once, then reported with Publer's reason.
- Every post carries labels: template, skin, sound (trailer,
  voiced-subtitled, our bed) and genre, spelled as before.
- Source as a follow-up: on X a reply with the source link; on Instagram a
  comment «المصدر: ...» with no link; on Threads the source stays in the text.
- Weekend windows: the day's strongest non-urgent Reels go Thursday 17:00 to
  21:00 and Friday 19:00 to 22:00 Dubai (Publer best times, last 30 days:
  Thursday 18:00 and Friday 20:00). Breaking news and fresh reveals still go
  at once.
- Instagram Reels carry the location "Dubai, United Arab Emirates" (two-week
  test). Trial Reels only for pilots (skins, mood music, new templates), mode
  MANUAL; never news.
- Not used: RSS automation, AI captions, recycling, recurring news posts,
  spintax, AutoShare.
- Morning digest lists every post published overnight with its strip.

## Timing and approval

- **When:**
  - Round the clock, earliest times first; the strongest pieces go in peak
    hours, 08:00 to 21:00 Dubai.
  - Review slots at 06:30, 10:00, 14:00 and 17:30. Famitsu goes out the
    moment it is published.
  - Famitsu weekly on the server (19 Nov): famitsu-weekly.yml preps art from
    16:15 Dubai Thursday, watches Famitsu and renders the full chart Reel; a
    session check-in at 18:10 schedules it.
  - The weekly Famitsu Reel is exempt from the cadence (26 Nov and 3 Dec): it
    goes out at the next 5 minutes once it passes, on Instagram, X and Threads;
    any Reel within 15 minutes of it moves to 15 minutes after it.
- **Approval:**
  - Nothing is queued without his go.
  - Rolling queue (13 Oct): his pick is priority, not permission. Every
    verified story is built in rank order and queued for the next quarter
    hour at least 15 minutes out, preview sent at the same time; "hold" or
    "fix" in that window stops it; "skip N" drops a story.
  - Constant coverage (16 Oct; replaces the 13 Oct cadence and the daily
    cap): no daily cap. Spacing at least 30 minutes 08:00 to 24:00 Dubai, 60
    minutes 00:00 to 08:00 (breaking news may break it); never more than 60
    minutes without a post 08:00 to 24:00, 2 hours 00:00 to 08:00. A
    finished Reel takes the earliest free slot unless the approval note
    gives a reason (embargo, dated launch, his hold). Gaps are filled from
    the build queue first, then the bank of evergreen Reels (at least 6
    ready at all times). The hourly watch runs `formats.py gaps 2` and says
    so in its commit. Variety unchanged: no two in a row on one game or
    publisher, no third on one template, card-led one in three over six,
    four per template per Dubai day; reports and rumours at most one in
    three and re-checked before queuing. When the caps would leave a gap,
    he has ruled for the gap rule night by night (16, 17 and 23 Oct: the
    per-template and card-led caps give way; no third in a row, no two in a
    row on one game or publisher and reports one in three still hold); ask
    each time. CLAUDE.md, "Constant coverage".
  - Never ask him for a time (29 Nov 2026): the cadence decides. A
    finished Reel takes the next free slot; when the slots ahead are taken
    it goes in between two posts, at least 15 minutes from each. A cut-off
    submit is retried on the next run at the next free slot, never parked.
    No card or digest says "needs a time from you". CLAUDE.md, Cadence.
  - Silence rule (batches he asks for outside a slot): no reply 30 minutes
    before the first time counts as a go.
- **Breaking lane:**
  - Verified official news only; never rumours, leaks or single-outlet
    reports, at any hour.
  - 15-minute auto-go round the clock (16 Oct; was 08:00 to 23:00), at most
    three in any 24 hours.
- **Overnight (advisor, 16 Oct, agreed with Mohammad 02:50 Dubai; he now
  reads the feed as a viewer and deletes what he does not like):**
  - Every verified story landing overnight is queued at the overnight
    spacing (60 minutes, 00:00 to 08:00, since 16 Oct), real news and not
    only evergreen. The strongest pieces
    still go 08:00 to 21:00.
  - Mornings are spread out: at most one post per 30 minutes, none bunched
    before 08:00.
  - Quiet hours, when nothing is being built: warm footage and cache for the
    next day's dated stories, pre-build shell Reels for anything due at a
    known time, then bank evergreen pieces (idle card, `delegation.md`).
  - Morning digest by 07:30: every post since 23:00, one line each (time,
    title, template, chip, strip path).
  - He may delete any post. A wrong fact found more than an hour after
    publishing gets a correction Reel, not a silent deletion
    (`newsroom/corrections.md`).
  CLAUDE.md, "Overnight cadence", after the breaking lane.
- **Expansion passes and DLC (15 Oct):** an official add-on announcement with
  official footage is built at once and queued at the next quarter hour (15
  minutes out, preview sent), any hour; his 15 Oct message is the go.
  Constant-coverage spacing applies. CLAUDE.md, after the breaking lane.
- **Before every push:**
  - Preflight and `DRY_RUN=1`; no push while a publish run is in progress.
  - Never re-run a failed publish.
  - Check PUBLISHED after the slot, then strip posted media.

## Full frame (adv-20261030-one-piece-fortnite-hold, 30 Oct 2026)
- No blurred fill or pillarbox box for footage. A source that cannot fill 9:16 within the 2x cap takes the full-frame treatment: footage as large as the cap allows between designed bands in the template colour.
- Main footage under 60% of the frame height, or over 5% blur, fails `fillcheck.py` in render_job.check (storybeat page exempt from the 60% part only).
- (Superseded by the 1 and 7 Dec layout, 12 Dec 2026.) Band layout only for a weak source (7 Nov 2026): a 16:9 source fills 9:16 cropped to the subject; a band after the headline fails unless `lowres_ok` names the sources tried (two or more, or "A, B: result"); the headline stays in the band; a credit line alone in a band is empty space.
- Trailer layout (Mohammad, 8 Nov 2026, corrected twice, from the next Reel): the normal Reel is the 16:9 trailer cropped to the subject, filling 9:16. The showcase layout (trailer at its own width in the middle; chip and headline in the top band for the whole Reel; story lines, key facts and credit as text in the bottom band; no empty band, no blur) only when the trailer itself is the news, or the source fails the quality gate enlarged (under 1080p, over the 2x cap, lowbit, blocky) and no better official copy exists (publisher's site and the game's other trailers checked). Low quality is the trigger, not aspect ratio. Not to repeat: the Fortnite Pirate Shop Reel of 8 Nov. Built into reel.py 9 Nov: `"layout": "showcase"` with `"showcase_reason"` naming the case (a bare true stops); the lines run back to back from frame 0, the strip becomes the key facts row, credits sit in the bottom band; fillcheck refuses an empty band whatever lowres_ok says, and reads the finished Reel (no run of empty rows over 160 px in the safe zone).
- Headline in the safe band, never over a face or the shot's subject. Collaboration stories use the game's official trailer.

## Promises (adv-20261030-promise-keeper, 30 Oct 2026)
- Every scheduling action writes its row in newsroom/commitments.json (slot, platforms, job or card, fallback, held_by_mohammad).
- A build dependency never cancels a slot: unreleased fix at slot time means the current template, unless held_by_mohammad.
- Scheduled sessions start with 'overdue commitments: N, at risk: M' (newsroom/keeper-status.json); keeper alarms first.

## The work order (adv-20261109-coordination-in-code, 9 Nov 2026; release 2026-11-10)
- The server coordinates, sessions execute. Hourly from :25 Dubai the keeper writes keeper-status `keeper/work-order.md`
  (alarms, Mohammad's orders T0 first, open handoffs to Production 2 with due, digest head and carried leads, next slot,
  caps); the mirror copies it to dxb-queue desk/ with desk/board_recent.md.
- Production 2 runs it top to bottom and reports each item on the board: `wo <generated_at> item <n>: <outcome> (<evidence>)`.
- Hop alarms (ntfy, top of the next order, `hop` in keeper-status): handoff unacked 20 min; no Production 2 line by :50;
  'scheduled:' without the Publer ids; a post outside the caps; mirror over 2 h; digest below the head; no server Publer
  read in 15 min.
- Pipeline: desk/pipeline.json by Production 2's record keeper (pipeline.py set) on each state change; mirror every 15 minutes.

## Showcase redesign (Mohammad, 9 Nov 2026 evening)
- Showcase layout: the trailer at full width (1080x608) on the same footage enlarged, blurred and dimmed behind it;
  one-line headline (a two-line one falls back to the fitted box). Replaces the flat ground for the showcase only.

## Rules into the gate (release 2026-11-10)
- Every card on footage or art; "ground": "rotate" refused; card-led jobs carry ground_footage or ground_still.
- Evergreen: chip دليل, no «ليست خبرًا جديدًا» family (newsroom/names-ar.md §3); intent refuses two in a row and under 3 h by day.
- Intent labels kind:<news|evergreen|series|breaking>,tpl:<template> (tpl:showcase); director PASS --by someone other than built_by.
- Board scheduled line from `presubmit.py line` (job status read back, id suffixes ig:/x:/th: last six only).
- Rejection reasons: no_source, denied, harmful_or_out_of_scope, duplicate. Bank floor counts undated ready pieces.

## Desk board (adv-20261102-desk-board, 2 Nov 2026)

- The two production accounts align through dxb-queue branch desk, `desk/board.md` and `desk/board.json` (same content, one commit): roles (one owner per duty; changed only by an advisor card Mohammad approved), the digest lock, handoffs (id, from, to, done, next, evidence, must_not_repeat) and questions for Mohammad (each with its card id).
- Every scheduled task reads the board first and writes its handoff last. Review prep writes 'shortlist card posted: <id>'; Production 2 writes 'built and scheduled: <Publer id>, <slot>'.
- Digest lock: before dispatching watch-digest.yml write {dispatching_by, seq_expected, at} and clear it after reading; the other account waits up to 3 minutes instead of dispatching.

## Story brief (adv-20261102-story-brief, 2 Nov 2026)

- Angle before lines: hook, why now, what it means for players here, payoff, plus the story type's required items
  with sources, written into the job file before any line.
- Every hold, correction or praise from Mohammad goes into `newsroom/editorial-memory.md` the same day; a brief
  reads the entries of its story type first.
- An interview Reel carries the two or three tidbits that are news as short attributed quotes, never only "an
  interview was published" and never the whole interview.

## Review scores (adv-20261104-review-scores-template, 4 Nov 2026)

- Template `reviewscores`, chip «التقييمات»: hook number, spread card, high and low verdict cards, totals card, footage payoff.
- Every score on the outlet's own scale as printed; a word stays a word. Outlets in Arabic then Latin.
- Quotes: faithful excerpts, 15 words at most, outlet and reviewer named («بقلم»).
- Metacritic and OpenCritic only from `reviewscores.py`, read within 180 minutes of the render, read time on the card.
- No % sign after a number on screen: «100 بالمئة». No user scores unless they are the story.
- Spec: `notes/review-scores-template.md`.
- Slip lane (2 Dec 2026): «التقييمات» + `review_scores` {mc, oc, spread 4 to 6, high, low}; the build reads the totals itself.

## YouTube lane (trial from 17 Oct 2026)

- Original material only: Famitsu weekly, numbers, list, Gulf prices, retro,
  his handson. Never trailer Reels.
- A YouTube cut under 35 s (Famitsu: top five plus hardware). Title opens on an
  Arabic word, game or news word in the first five words, grammar-checked.
- The next two originals go through Postiz; hundreds of views in 48 hours keeps
  the lane on Postiz at one or two a day, near zero makes it manual (he uploads
  from his phone). Judged after two weeks against 140 views.
- job.json: `"original": "<kind>"`, `"type": "public"`, `"selfDeclaredMadeForKids":
  "no"`; preflight checks all of it.

## Not in force (history only)

- "Voices are fine" (6 Oct): replaced on 21 Oct by no speech under story lines,
  itself replaced the same evening by the director review (voiced clips allowed
  when coherent).
- Cadence of 13 Oct (30 minutes by day, 90 overnight, about 12 posts a day)
  and the daily cap: replaced by constant coverage, 16 Oct.
- **Dropped or paused platforms:**
  - TikTok: dropped 1 Oct, along with every rule sending Reels or Shorts
    there. YouTube was dropped the same day and came back on 17 Oct for
    original material only (see the YouTube lane above).
  - Snapchat: paused 9 Oct.
  - DXB-KNIGHT routine production: on hold from 11 Oct.
- **Retired formats:**
  - Still cards and `ig_ar` cards on Instagram, replaced by Reels on 30 Sep.
  - `short.py` Shorts, and `sales_reel` / `short.chart`, replaced by
    `sales_full.py`.
  - 16:9 cuts for X.
- **Superseded settings:**
  - The azure-only chip, replaced by the vivid themes on 2 Oct.
  - The fixed 46/33 Reel text sizes.

- 9 Nov 2026 (Mohammad): no Reel on the plain indigo ground: card-led Reels sit on moving footage or art, dimmed and credited, else they are not card-led. News before evergreen: evergreen overnight (00:00 to 07:00) or in a daytime gap only when no verified news is buildable, never two evergreen in a row by day. Full text in CLAUDE.md.

## Evergreen spacing and the news search (Mohammad, 9 Nov 2026, about 15:05 Dubai, effective at once)

1. After an evergreen post, no evergreen for at least 3 hours between 08:00 and 24:00 Dubai, and never two
   evergreen posts in a row at any hour. If no news is buildable at a slot, the slot stays empty: the gap rule
   and the bank floor do not override this.
2. Before any evergreen, the board handoff shows that news was searched beyond the digest (publisher newsrooms,
   PlayStation Blog, Xbox Wire, Nintendo, Steam news) and names each lead rejected and why.
3. A story the Arabic press has not carried is still news at 24 to 48 hours (this loosens the 24-hour drop of
   17 Oct for stories with no Arabic coverage; the first report still dates it, and the text says when it broke).
4. Applied 9 Nov: the AC Mirage 00:30 Tue piece is pulled if another evergreen ran within 3 hours before it;
   the overnight bank pieces (Hogwarts Legacy, Resident Evil Village) run only with a news post between them.

## News scout at the start of every run (Mohammad, 9 Nov 2026, effective at once)

1. Every Production 2 run starts with a scout helper on Haiku, before anything else. Its only job: read the server digest
   (fresh fetch, print seq), the latest Grok email digests, and the official sources directly (publisher newsrooms,
   PlayStation Blog, Xbox Wire, Nintendo news, Steam news). It returns at most five ranked news leads, each with the
   primary source URL, the first-report time, whether Arabic outlets have carried it, the footage route found (trailer,
   press clip, Steam movie) and a one-line angle. It builds nothing.
2. Production builds from the scout's list first. A lead is rejected only with the rule cited. A story the Arabic press
   has not carried is still news at 24 to 48 hours.
3. Evergreen only if the scout's list is empty or every lead failed verification, written on the board with the leads and
   reasons; after an evergreen, none for 3 hours by day, never two in a row.
4. The editor session stays on Opus for judgement; scout and build helpers on Haiku. The board line of every run reports
   the scout's list.

## When in doubt, publish with the honest label (Mohammad, 9 Nov 2026, effective at once)

1. When in doubt, publish with the honest label (تقرير / شائعة / تسريب, source named). What the text states stays verified:
   only what the source actually says, attributed.
2. A lead is rejected only for a listed reason: no source found; denied by the primary; harmful or out of scope; or a
   duplicate with nothing new. The board line cites the reason.
3. Not reasons on their own: age (date it from the first report), relay (trace it to the first report), no trailer
   (build it on stills or the showcase layout). Variety rules decide the order of posts, not whether a story runs.

## Coverage over caution: what counts as a source (Mohammad, 9 Nov 2026 evening; release 2026-11-10 r4)

Case: A Little to the Left's Switch 2 Edition, a shadow drop on 9 Nov, carried by the publisher's press release on
GamesPress and by Nintendo Everything, and handed to Production 2 as T0. Production 2's Haiku scout dropped it at 15:35
Dubai as "single outlet" and at 16:35 as "no source found", without reading the handoff: its sweep reads only the newest
posts on a few newsroom front pages (several answered 403 or 503) and never searched for the story. The same reading
held Sea of Remnants ("the date is only in the YouTube video"), Skydance and Bit Reactor ("held for a statement").
Mohammad: "I want to fix the strict rules in production 2 because it's limiting the coverage... It could've checked
Nintendo Everything to verify."
1. Orders and handoffs come before the scout and are never its leads to judge: built from the source they name; only
   Mohammad drops one.
2. The scout searches for each story itself (a web search for the game and the claim, the outlet the lead came from,
   the press wires, the publisher's channels). A newsroom front page that does not show it proves nothing.
3. A primary is the company's site or store page, its official YouTube or X post (an official video is a primary for
   what it shows and says), a press wire or a filing. One credible outlet is a source: the story runs as تقرير naming
   the outlet. Lists in `newsroom/sources.md`.
4. no_source only when that search found neither; the scout proposes it with what it searched, the editor confirms
   after its own search. No silent holds: a carried lead names what it waits for and is decided by the next run.
5. Not reasons: single outlet, no primary read, no written primary, the date only in a video, a traced Arabic relay,
   waiting for a statement, under 48 hours with no Arabic coverage, no trailer, variety. Code: `newsroom/scout_file.py`
   refuses a rejected handoff, a no_source with a primary or credible link in hand, without `searched` or without the
   editor's confirmation, and a carried lead without `waiting_for`; the desk audit and the work order flag the phrases
   above (Production 2 line 9 in `ops/production-setup.md`).

## One render per Reel (adv-20261110-one-render-per-reel, Mohammad 10 Nov 2026; release 2026-11-10 r5)

Case: Warhammer Survivors took seven dispatches (10 Nov, 15:40 to 16:35 Dubai): a job path refused, three text errors
found one per server run (headline too long, «وPS5», «10%»), shots on the trailer's burnt-in text, a smear flag on our own
card, pixel-art splats cut as blood after a director PASS, and an older job version restored by hand.
A. Every text error in one pass: `templates/textrules.py <job>` (no font; runs in the session in under a second: glued
   prefix, flipping %/+ sign, Latin-first line, line count, reading time, headline length as an estimate) and
   `render_job.py text <job> [--json out]` (the same rules, then every drawn piece with the Dubai font, all failures
   listed, `TEXTCHECK_JSON:` in the log). `prerender.yml` with `mode: text` runs it on the server in 10 to 20 s with no
   footage; the render runs the same function, so it refuses nothing the prerender passed.
B. Every render and prerender dispatch takes a bare job name or a path (`templates/jobpath.py`).
C. `prerender.yml` with `mode: shots` (`templates/shotpick.py`): the clean stretches of every footage file (no black,
   frozen, smear, end card, text in the 9:16 window or cut text, no unframeable profile face), in source order, with
   focus, as shots.json in the summary and `SHOTS_JSON:` in the log. Shots come from it, not from frames viewed by eye.
D. `templates/t0make.py <kind> <name> --story --source --trailer [--shots shots.json]`: a job valid in shape for the
   template formats.pick returns, card shot, ground and credits included; the session fills only the TODO texts.
E. Our own -gfx- cards and 1 s either side are exempt from the smear flag on the finished Reel (decode errors never).
F. Director: pixel-art and stylised hit effects are not blood or gore; a director PASS is final (newsroom/delegation.md).
G. Every server render records the job's blob sha (`job_sha`) and `dispatches` in render-times.json and in its commit
   message; a job that is an older version than the last one rendered is refused (`templates/jobsha.py`).
Measure: `dispatches` per Reel, target 1; the work order raises a `dispatches` alarm at 3 (keeper reads
render-times.json). H (server QC verdict) and I (parallel runners) follow as their own release and report.

## Server QC verdict and picture quality (release 2026-11-10 r6; adv-20261110-one-render-per-reel H and I, adv-20261110-picture-quality-on-server 1, 3, 2; Mohammad 10 Nov 2026)

1. One verdict per Reel (H): every server render writes `<name>-qc.json` beside the Reel (pass, the notes the render
   printed, anything the server fixed, job_sha, dispatches, source summary). Mechanical text faults are fixed by the
   server once, before the render (`textrules.py fix`: a space after a glued prefix, % spelt out «بالمئة», + dropped);
   a Latin-first line, length or reading time is never changed by the server. A render that stops writes its fail
   verdict and every finding to the run summary. The session opens a Reel only on fail.
2. Source record (picture 1): every render-times entry carries `sources` per shot (file, start, width, height, fps,
   Mbps, rows after the letterbox crop, enlargement, lowbit) and `source_summary` (lowest height, largest enlargement,
   lowbit shots), plus `final_enc` and `quality`.
3. "quality": "hq" in a job (picture 3 and 2): final encode at slow/16 and the weak-source path (deblock before the
   denoise on a lowbit shot or one enlarged past 1.5x; RAISR in place of lanczos once the server's ffmpeg has the raisr
   filter; 60 s per Reel at most; any failure falls back to today's chain). The breaking profile and عاجل keep base.
   Proof on 10 Nov (cards/gallery.json, `quality`): on the 4-core GitHub runner the hq encode added 11 to 40 s and doubled
   the file (about 20 Mbps against 10), and the deblock pass took 14 to 17 s per Reel (about 4 s a shot); on one Dune shot
   at 2x from a clean 5.7 Mbps source the deblock is barely visible. Base stays the default until Mohammad picks; RAISR
   needs the raisr filter built into the server's ffmpeg (root, cutover night).
4. Parallel renders (I): the picture-pass cache and the end-card master now write per-process temp files, so two server
   jobs never collide; uploads and temp folders are per job already. A second runner instance on dxb-render-1 needs a
   runner registration as root (lines in the release note).

## «الطريق إلى GTA VI» batch (Mohammad, 11 Nov 2026)
1. Episodes 12 to 18 Nov and launch day 19 Nov at 20:00 Dubai, scheduled by the studio for this batch only; board lines
   carry the Publer id suffixes. Countdown from Rockstar's page (19 Nov; midnight local per Rockstar Support).
2. One subject, its own official footage and sound per episode; no shot or audio stretch repeated (notes/gta-series.md);
   at most one numbers card in the batch; facts from Rockstar or Take-Two only, Gulf prices from the stores.
3. Theme `gtavi`: teal into blue violet lines, sunset amber chip, no pink; series only, outside the look rotation
   (render_job.series). Each episode re-gated on its day before 20:00 Dubai.

## What the server measures fails the Reel (adv-20261112-qc-notes-become-failures, 12 Nov 2026)
1. Over one of our cards a story line is one visual line, clear of the card's text, or dropped (text check `card_line`).
2. qc verdict fail on: lifeless over (storybeat, tribute exempt), the last 2 s a card, under 12 s before the end card
   (LENGTH_EXEMPT and breaking exempt). A failed Reel is committed as evidence, never uploaded; the director PASS refuses it.
3. Numbers and list cards move by default: the figure counts up, ranking rows come in one by one; no empty placeholder
   rows. `"animate": false` to turn off.
4. Still-ground art 720 px or more on its short side; a logofact logo is a transparent cut-out, never a game tile.
5. Card-led templates: three look frames beside qc.json; the director PASS carries `--looked`.

## People stories (adv-20261111-person-stories-gate, 12 Nov 2026)
1. Story files carry "subject_person": null or {name, role, photo_source}.
2. A person subject (or kind quote, people, cast): "person" window from 0.0 s, never kind report; no photo: person_photo
   none with searched, the plate over their best-known work.
3. report is the تقرير label, not a kind, for one-game stories. qc.json lists person_shown.

## Sound by code (adv-20261112-sound-by-code, 12 Nov 2026)
1. Footage Reels carry the trailer track (t0make sets it); no track needs bed_reason naming the trailers checked, or a
   bed template or kind (numbers, stills, retro, storybeat, sales, results, tribute, legal).
2. The server picks the bed from the ledger and commits it; jobs do not name an everyday bed.
3. qc.json "sound"; three footage Reels in a row on a bed is a work-order alarm.

## Scout verdicts (adv-20261111-scout-verdicts-on-work-order, 12 Nov 2026)
1. The work order lists the scout's leads checked on the server: source_confirmed (build, no search), source_unreadable
   (open it or build as تقرير), mismatch (fix or تقرير), denied (never).
2. Label never stronger than the scout's; رسمي only when confirmed on a company page.

## One render per Reel: server checks (adv-20261115-one-render-server-checks, 15 Nov 2026)
1. "spoken": the story as one paragraph of 2 to 3 Arabic sentences; the lines, in order, are that paragraph.
2. No story line enters before 3.30 s (the headline fades out from there; showcase and persist exempt).
3. Shots are timed on the server's copy: none over 0.25 s before the picture, none across a scene cut, none letterboxed
   (over 1.5% of the height); the framed subject stays inside the 9:16 window and is not cut by its edge (people,
   vehicles, animals; stylised art is the director's look). Waivers after looking: cut_ok, letterbox_ok, drift_ok.
4. A card on footage takes the calmest stretch of its ground_footage ("ground_seek": "fixed" to keep the seek).
5. Director: with qc pass, one look at the look frames; PASS, or one send-back for wrong_subject (on stylised art also
   a subject cut out of or drifting out of the crop), graphic, unreadable_text or factual_error. No third render unless the job names "rerender". Weekly count, card at three.


## The gates fix, not refuse (adv-20261117-gates-fix-not-refuse, 17 Nov 2026)
1. The server fixes before it refuses (on by default; "autofix": false turns it off): shots trimmed at a scene cut or
   to their safe length, refocused or moved within 5 s when the subject is cut; a line under the headline moved to the
   earliest allowed start; a wide credit one size down, then two lines (never under 30 px). Every fix is listed
   (qc.json autofixed) and the fixed job is written back to main: pull before editing.
2. One pass lists every refusal with the value that passes (prerender text and full, the render's text step).
3. "shots": "auto", or [file, "auto", secs, focus]: the server picks shot times from the clean stretches.
4. presubmit.py intent needs --slot <ISO time of the post> on every post (the keeper counts coverage from it).


## Server speed (adv-20261117-server-speed-for-p2, 17 Nov 2026)
1. "shots": "auto" reads its footage in under a minute a trailer, three trailers in 3 minutes at most; seconds in qc.json
   shot_read. A trailer with too few clean stretches fails by name in seconds: add footage or write the times.
2. Footage addresses come from prerender mode footage (source = steam:<appid> or the official page), never from reading
   pages by hand; Nintendo gives only the product's own nsuid.

3. After a render the job is in jobs/done/<name>.json (as rendered, named in the commit and in qc.json job_path); the
   director needs no path. Minutes per stage are in the commit, qc.json stage_minutes and work order section 7.
4. A run that ends INCOMPLETE also writes desk/incomplete.json (incomplete.py open: story, next step, job, run); the next
   run picks it up first (work order section 1b) and closes it; open 2 hours is an alarm.

## Story slips (adv-20261117-server-news-line-editor-model Phase 1, 17 Nov 2026)
1. One slip per story in dxb-queue desk/slips; slip.yml builds the trailer Reel with no model step (footage resolver,
   server shots, lines cut from the spoken paragraph, one credit). A slip it cannot build is committed as failed with why.
2. No + or % sign in headline or spoken text; unknown bracketed names are flagged; people stories go to Production 1.
3. A refused trailer mix on a slip ships on our bed with the reason in qc's sound (split_fallback bed); not yet for live
   news until shots follow the trailer track (release note r5, open item 1).

## Physical copy (18 Nov 2026)
A physical copy of a game is «نسخة مطبوعة», never «ورقية» or «ورقيًا»; the text check refuses both (waiver "paper_ok").


## Templates never refuse; templates closed (18 Nov 2026, release 2026-11-18 r1)
1. Only four things stop a Reel: a wrong fact flagged in the brief, graphic content, unreadable text (safe zone, bidi),
   a video that does not decode. Everything else is a warning in qc.json and the Reel ships, falling down its ladder:
   picture crop > showcase > stills > card; sound trailer > music stem > our bed; text: the Reel grows.
2. The review after render is two questions: is it readable, and does it make sense. Nothing else.
3. Footage library first (footlib.py, footage-library.json). Board: open handoffs and the last 24 hours only, the rest
   in desk/archive. Keeper: one alarm, no post in 90 minutes by day.
4. Templates are frozen: no template or check changes without a card Mohammad approved; no new checks until 2 Dec.

## Names and plain words (Burning Sword case, 19 Nov 2026, release 2026-11-19 r1)
1. A story about one game: the headline names it exactly as the story's "game" field (or its declared "game_short").
2. Game names never in Arabic letters, on screen or in texts. A «Arabic (Latin)» pair not in names-ar stops the render.
3. Slips carry a grammar_review of exactly their current texts, or they stop.
4. Director: any genre word a casual Arab reader would not know fails "does it make sense".

## Server lanes (19 Nov 2026)
- Two renders at once on dxb-render-1 (test: 1.21x and 1.32x solo time, 4.8 of 16 GB); a third normal job overflows
  to render.yml at once; T0 and breaking take a reserved slot or GitHub, never a queue. Slots open as runner instances
  register (scripts/runner-add.sh); `templates/assets/server-lanes.json`.

## The 16:9 fallback (Mohammad, 20 Nov 2026)

When what is in the footage clashes with our text in a 9:16 crop, the Reel goes to the showcase layout (the trailer at its own
width, our headline, lines and facts in the empty bands above and below) instead of another render or send-back. This
adds a third case to the showcase rule of 8 Nov, after "the trailer is the news" and "a weak source". The server does it
on its own (picture ladder step b, logged in qc.json `ladder`):
1. Letterboxed footage, as before, and now also a subject the 9:16 window loses or cuts (shot gate leftovers).
2. Burnt-in text: two cropped frames of every footage shot are read; two readable words in the first shot (the grid
   tile), or in two frames anywhere, move the job (`render_job.content_ladder`; one logo frame alone does not).
3. A director send-back for wrong_subject or unreadable_text writes the showcase into the job (`presubmit.py director ...
   FIX`); the next render is the last.
4. Three tries (Mohammad, 20 Nov 2026: "Eight is a lot... If it does it 3 times and doesn't work, it activates the
   fallback"): after three renders of the same story in 24 hours (render-times.json, as `jobsha.py count` counts them),
   the next render takes the showcase layout on its own (`render_job.tries_ladder`, `FALLBACK_AFTER` 3). A builder never
   needs an eighth dispatch: at the fourth the Reel is 16:9.
Not for card-led templates, person windows, products, the storybook page, series episodes with an intro, breaking, or a
job with `"showcase_fallback": false`. Ordered by Mohammad during the 18 Nov freeze, so it ships live; the first
renders' `content:` log lines are read to see how often it fires.
Reverted (Mohammad, 20 Nov 2026, afternoon): every live render failed after these two commits (80b5083c, f7f1ad36):
the shot read returned 0 clean stretches, explicit shot starts were overwritten by autoshots, renders hit the 15-minute
timeout. The code in reel.py, render_job.py, softgate.py and presubmit.py is back to this morning's state; the rule above
waits for the rebuild. Replay rule from now on: no change to reel.py, render_job.py or softgate.py goes live before it is
run on the last 10 jobs in jobs/done, and none of them may fail that passed before.

## The shot scan cannot hang the job (Mohammad, 20 Nov 2026, 17:00 Dubai)

Case: every live render on 20 Nov ran about 15.5 minutes and failed, before and after the revert, on the Render step
timeout. The run that started 12:12Z spent 12:14 to 12:28 in the shot gate and autofix scan after "track from the first
shot"; the 13:05Z run showed the scan alone takes 11.5 minutes even on a 1080p copy. The revert was not the cause.
1. The auto shots, the shot gate and the autofix rounds run as one capped step (`templates/scanproxy.py`, called by
   `render_job.scan`): 3 minutes per source, 9 at most for the whole job, in a separate process group that is killed at
   the cap. It reads a 720p proxy of any source taller than 1080 or over 25 Mbps, never the 4K master; the render still
   uses the master.
2. A scan that does not finish is a warning, never a failure: the job takes the footage library stretch or evenly spaced
   shots (release 2026-11-18 r1), logged in qc.json `ladder`. `"strict": true` jobs scan uncapped as before.
3. Stale `shots_auto` lists no longer overwrite explicit shot starts (`autoshots.expand`).
Replay before merge (render-replay.yml, run 44742121123): the last 10 jobs in jobs/done on the branch, 10 of 10 passed.

## A long headline never kills a render (Mohammad, 20 Nov 2026, evening)

Case: from 07:00Z every slip-built trailer Reel failed. Ace Combat 8 (render-live run 1307) and GTA VI CDPR co-CEO (render run
1282) both died in reel.head_layer with "headline needs more than 2 lines at 72 px", after 12 and 4 minutes of render: the
text step had already seen it and logged it as a warning only. Mohammad: fix the cause, do not hand-edit the jobs.
1. On the live path (reel.SOFT) a headline that does not fit two lines at HEAD_MIN 72 steps down: two lines down to
   HEAD_FLOOR 60 px, then three lines from 72 down to 60, every visual line still opening on an Arabic word, logged as a
   softgate `headline` warning. Only a headline that fits none of these stops. `"strict": true` jobs raise as before.
2. The whole-job shot scan cap is 300 s (was 540): Ace Combat's scan used all 540 s and left too little of the 15 minutes.
3. Replay before merge (render-replay runs 44776580907, 44776587415, 44776593761, ref the branch): the last 10 jobs/done,
   8 of 8 that reach the render pass (Volvy's Adventure Reslimed and Witch the Showdown stop at the text check on the 19 Nov
   game-name rule, on main too, unchanged by this); both slip jobs pass as the slip lane wrote them (GTA VI CDPR at 72 px on
   three lines, 632 s; Ace Combat 8 at 60 px on two lines, 776 s).

## No rejection when the template is followed (Mohammad, 20 Nov 2026, 22:20 Dubai)

Case: nothing posted after 19:05 Dubai. The Director refused Ace Combat 8 and GTA VI CDPR for real faults: GTA VI ran the
PS5 Pro PSSR clip the playstation.com resolver gave, Ace Combat 8 ran one shot twelve times (a capped scan's half-done
server fixes, every slot on the picture start, were written back to main) and its credit named the Steam page.
1. The 16:9 fallback (80b5083c, f7f1ad36, reverted at 15:41; not the cause of the outage) is back: the clip at its own
   width, headline, lines and credit in the bands, nothing over the picture. The server takes it on its own when the shot
   scan finds no clean stretch (or stops at its cap with automatic slots), when burnt-in text sits under our text in the
   9:16 crop (content_ladder), after three renders of a story in 24 hours, and on a Director picture fault.
2. The Director checks two things: the text is true (`--reason factual_error`) and it makes sense to an Arab reader
   (`--reason unclear_text`); graphic content stays a stop. A picture fault (wrong_subject, framing, overlap,
   unreadable_text) is never a send-back: presubmit writes the showcase layout into the job, the server renders it once,
   and that version is posted; on a showcase Reel a picture reason is refused (newsroom/delegation.md, Director card).
3. Footage: footage.resolve(..., game=) puts the footage library's entries for the story's game ahead of any page lookup
   (GTA VI: the Rockstar launch trailer, 1080p copy); a slip's footage_pick is ignored when the library has the game;
   playstation.com hardware and platform clips are never a game's footage; the library keeps one stretch per moment.
4. Shots never repeat: render_job.respread moves a footage shot that repeats or overlaps another on the same file to the
   free evenly spaced moment furthest from the others (then to the job's other videos); a killed scan's AUTOFIX_JOB and
   AUTOFIX_JSON stay in its own files and reach the workflow only when the scan finished.
5. The on-screen credit is written from the footage used (slip.footage_credit): the Steam app's publisher, the official
   host, or the slip's company, «المصدر: <outlet>،\nولقطات من <owner>» or «المصدر: <owner>». The showcase source row
   carries the outlet only; on the live path an over-long credit shrinks to 24 px, then drops trailing words, never stops.
6. Replay before merge (render-replay run 44795255069, ref the branch): the last 10 jobs/done, 8 of 8 that reach the render
   pass (Volvy's Adventure Reslimed and Witch the Showdown stop at the 19 Nov game-name text rule, on main too); the
   fallback fired on GTA VI CDPR, Death Stranding and Witch on the Holy Night.

## Template by kind, sound by game, skin by genre (audit of 21 Nov 2026)

- The slip's kind picks the template; with no kind, the text decides; never a failed job. numbers (sales, scores,
  charts, players, results): a figure card on the game's moving footage. person (interview, quote, hire, departure): the
  people template, photo window and name plate on frame 0. debate: hook and fact, one view per beat, the question last.
  reveal, date, delay, update, deal, free release, launch: trailer. Trailer is the default only for a plain announcement.
- Sound ladder: (a) the trailer's own audio, split, speech dropped; (b) its music stem alone; (c) the franchise theme
  from the library (publisher's own official trailers only, rights register in templates/assets/franchise-sound.json);
  (d) our bed. Our bed first only when there is no game (Famitsu chart). Label sound:franchise when (c) is used.
- Skin by genre on single-game stories: sci-fi kit for sci-fi, cyberpunk, space, mecha; fantasy kit for RPG, fantasy,
  soulslike, MMORPG, metroidvania; house for everything else. No sting at the first line.
- Publer is the single schedule for both productions: before a special piece, read Publer; a routine Reel of Production
  2 on the same story goes to draft (never deleted) and the board says so; if it already published, the special piece
  is a follow-up with a different angle and cover at least 2 hours later.
- Names rule correction (21 Nov): a name missing from names-ar never refuses. On screen it is written in Latin letters as
  given and goes to the "names to review" list (work order section 8); a headline that does not name its one game gets
  «لعبة <short form>» as its first line and steps the type down. The game in Arabic letters is still a stop.
- People Reels (22 Nov): the person's photo comes from the people library (`templates/assets/people.json`, credit on the
  plate); with no photo the box is a name card, never game footage. The plate always names the person (Latin as given
  when names-ar lacks them). A headline never opens on the chip's word («تقرير:» under تقرير).
- People Reels (23 Nov): a person not in the library is looked up at build time (Wikimedia Commons with its licence, head
  and shoulders, credited, added to the library). No photo: no box, a lower-third name plate over the footage.
- Source line (23 Nov): source and date only, «لقطات من ...» in its own credit lower down; if it does not fit: Latin names,
  short names, primary only, no date, then smaller type, measured on the rendered pixels (x 96 to 910).
- Cover variety (23 Nov): a hook that repeats a recent opener goes to another stretch of the same file, another official
  trailer of the game, key art with motion, then the 16:9 boxed layout; one key per game (GTA VI = GTA 6).
- Director verdict is a file (23 Nov 2026): the Director writes jobs/director/<job>.json (pass, or the one fix with its reason); the server step (server-post.yml) schedules on pass, renders once more on a fix then schedules, and schedules anyway 20 minutes after the render with no file ("no director verdict"). A content fix without job_patch is held, never posted. Production 2 schedules through the server step, not presubmit; until PUBLER_POST_KEY is in, it submits the work order's serverpost-ready Reels through the connector and records them with serverpost.py scheduled.
- Publer is the source of truth (23 Nov 2026): before preparing a story, read Publer's scheduled posts and the last 48 hours of published posts for the same game and news (publercheck.py); already there, skip it and note it on the board. The server checks again before every submit; every post carries the label story:<job>. A v2 replaces v1 only while v1 has not posted; once v1 posted, v2 is not posted. Production 1 never schedules a Production 2 story; it hands it over on the board.
- Physical edition: «النسخة المطبوعة» only; «النسخة المادية» and «ورقية» are refused by the text check (23 Nov 2026).
- Story lines (23 Nov 2026): each line is a full sentence or clause, up to two visual lines, cut only at a full stop or a comma, never inside a name, a number with its unit or a phrase; one line stays up across several shots; 3 to 6 lines a Reel; a line under 5 words (not the last) merges with a neighbour; word-by-word reveal only on the one key line a job asks for. templates/linecut.py, in the slip lane and the render.
- Publer is the main storyboard (23 Nov 2026): the only record of what is scheduled and posted; the board and the repo are notes. Check Publer before preparing a story and again before every submit (same story or same game and news: skip, note it on the board); v2 replaces v1 only while v1 has not posted; Production 1 never schedules a Production 2 story. Cadence in ops/cadence.json (30 min by day, 60 at night 00:00 to 08:00 Dubai, buffer 6, alert under 2 ahead); nothing hard-codes spacing. «النسخة المطبوعة» only.

## Context overload (Mohammad, 24 Nov 2026; docs/history.md "Context overload")

- CLAUDE.md is the slim rules in force (about 34 KB); the full dated history is docs/history.md, opened by section only.
- Production 2 reads only ops/READ-FIRST.md, STYLE.md, CLAUDE.md and the trimmed desk/board.md at the start of a run.
- The board is trimmed every day at 04:00 Dubai (dxb-queue boardtrim.yml): the last 24 hours, under 30 KB; older lines in
  desk/archive/.
- Overflow to the GitHub runner stays on until server lanes 2 and 3; the runner caches its Python packages, retries a hung
  install once, and a failed runner render falls back to the server queue (render-live lane=server).

## Context overload (Mohammad, 24 Nov 2026; docs/history.md "Context overload")

- CLAUDE.md is the slim rules in force (about 34 KB); the full dated history is docs/history.md, opened by section only.
- Production 2 reads only ops/READ-FIRST.md, STYLE.md, CLAUDE.md and the trimmed desk/board.md at the start of a run.
- The board is trimmed every day at 04:00 Dubai (dxb-queue boardtrim.yml): the last 24 hours, under 30 KB; older lines in
  desk/archive/.
- Overflow to the GitHub runner stays on until server lanes 2 and 3; the runner caches its Python packages, retries a hung
  install once, and a failed runner render falls back to the server queue (render-live lane=server).

## Split by platform (Mohammad, 24 Nov 2026; docs/history.md "Split by platform")

- X and Threads: a quick post for every verified news story, an image card (templates/quickpost.py, fast_ar: official art,
  our chip and footer, no other outlet's logo) with one or two lines of Arabic naming the source; no hashtags on X, the
  source line on Threads. Spaced 10 minutes apart among themselves (ops/cadence.json quick_spacing_min); not counted in
  the Reel buffer. T0: the quick post first, within 10 minutes.
- Instagram: the Reel, as before. The Reel also goes to X and Threads as its own post at least 2 hours after the quick
  post, with its own first line on what the video shows (story texts reel_x, reel_threads); not when the quick post is
  over 24 hours old.

## Text is fixed, never refused (Mohammad, 25 Nov 2026; docs/history.md "Text is fixed, never refused")

- Only the four hard stops refuse (wrong fact, graphic content, unreadable text, broken video).
- Sentences never split inside a name or abbreviation (Mario Bros. Circuit, Dr., St., No., Vol., 1.9.0).
- A line or paragraph that opens on a Latin word is rewrapped or gets its Arabic word first; a headline too long for
  three lines at 60 px is shortened (platform and source words first, then the news word and the game name). Em dashes,
  Arabic-Indic digits, flipping signs and hashtags on X and Threads are fixed by the server.

## New default Reel layout (Mohammad, 1 Dec 2026; default on every lane from 2 Dec 2026)

- Every footage-led job takes it automatically (`render_job.default_layout`); numbers, people, list, debate, card-led,
  breaking, Famitsu and series episodes keep their own; `"new_layout": false` opts out. The first three live Reels are
  Mohammad's samples, reviewed in Publer.

- Trailer and footage Reels open on a 2 s card: a frame of the news itself fills the screen edge to edge (no band over it);
  on it, in our colours, the news kind large in the theme accent, «للعبة …» or «من …» and the key fact in white, the azure
  chip, the play mark and a short source line, with only a soft shadow behind the text. Inside the 3:4 grid window, clear
  of the Reels icon corner; a frame too bright or busy behind the text gets a stronger shadow or another frame. It is the
  grid cover.
- Then the trailer at 16:9, full width, uncropped, its own sound. Chip and headline above for the whole Reel; below it the
  story as whole sentences, two to three lines a block, each up long enough to read; source and credit under it.
- Bands are designed (house indigo or the game's skin colours with the wave lines), never a blurred copy of the clip.
- Crop checks apply to the opening card only. Numbers, people and list templates keep their layouts.

## Stills: no pan, one push-in, cut to change (Mohammad, 1 Dec 2026)

- A still never pans and never reverses: no motion, or one slow push-in of 2 to 4% over the shot.
- The picture changes by cutting to the next still (3 s each), never by moving across one; no still repeats over a Reel.
- Before stills, motion: the new trailer, a video on the story's official pages, the game's other official trailers, the
  publisher's clips, the store page video. Trailer news with only stills of the new content uses each once, then the
  game's own trailers credited as the base game.

## People plate: a name or no plate (Mohammad, 1 Dec 2026)

- A people plate always names the person: photo + name + role, or name + role as a text plate. Never a role alone,
  never an empty photo box.
- An empty or role-only name is filled from the person the story quotes, «Arabic (Latin)»; no name in the story means no
  plate, and the line carries the role. Autofix only (`templates/personfix.py`), printed as `personfix: case ...`.
- New people go into `templates/assets/people.json` with an official photo from the company's press page when one exists.

## Trailer news shows the new trailer (Mohammad, 28 Nov 2026; docs/history.md "Trailer news")

Case: the Hollow Knight: Silksong Sea of Sorrow Reel ran the base game's old Steam trailers; viewers wrote "you showed
the game trailer, not the DLC trailer". Autofix only, never a refusal; the Reel ships.
1. When a story is about a new trailer, DLC, expansion, update or reveal, `render_job.check` compares each footage video's
   publish date with the story's date (`templates/newfootage.py`: a Steam trailer's upload stamp in its path, a dated URL,
   the item's `"published"`, or the file's Last-Modified). Footage more than 3 days older than the announcement cannot
   carry the Reel: get the new trailer from the official source (publisher YouTube, press site, the official X post's
   video, the store page; the 26 Oct rule). A builder who has the new trailer's file sets `"published"` on its item.
2. If the new trailer is not reachable: official key art or screenshots of the new content with a slow pan, and the
   on-screen credit says what it is («اللقطات: صورة رسمية للمحتوى الجديد»). Never old footage presented as the new trailer.
3. The server's order: the new trailer from the same official source (`footage_source` read again for a video dated on
   or after the news); then official stills of the new content (the og:image of the story's official pages, then of the
   outlets that carried it, 1000 px wide or more), our bed under them; then, with neither, the old footage stays
   credited as the base game («اللقطات: من اللعبة الأساسية لا من العرض الجديد»). Each step is on the picture ladder.
4. Director QA asks: trailer news, is it the actual new trailer? Old footage carrying trailer news is a `wrong_subject`
   fix naming the new trailer's official source.
5. `"own_trailer": true` on a footage item: the official trailer of the exact content the story is about, released
   before the story (8 Dec 2026, Teardown Rally); the age check skips it. Never a false `"published"` date.
[Trailer news, 28 Nov 2026]

## Shot rules: nothing intimate, shot matches line, fill not band (Mohammad, 27 Nov 2026; docs/history.md "Shot rules")

Autofixes only:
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

## Crop fix: every shot framed, never refused (Mohammad, 26 Nov 2026; docs/history.md "Crop fix")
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

## Opening jingle by news kind (Mohammad, 2 Dec 2026)

- The opening card's sound is a jingle in the story's flavour, cut to 2 s: عاجل breaking; out now, release date, new
  trailer, reveal launch; رسمي and updates neon; numbers, sales, Famitsu, records stats; تقرير, شائعة, تسريب the calm
  neon_c (slower); retro and on-this-day retro; regional and Arabic-support guides hijaz; recaps and lists digest; else neon.
- One flavour per Reel: the end card (and a body bed, when there is no trailer sound) uses the same flavour.

## New layout on every template (Mohammad, 2 Dec 2026)

- Every Reel opens on the opening card (the cover): a still frame of the news, the news kind large with the game
  («التقييمات»، «أرقام»، «مقابلة»، «قائمة»), chip, source, the jingle for its kind.
- Body: the 16:9 window, headline above, 2 to 3 full lines below. Numbers, reviews, list, explainer and quote cards sit in
  the window over the game's trailer; a person's photo and name plate sit in the window.
- Designed full-screen pieces keep their body, with the opening card: Famitsu weekly, series and spotlights (Ocarina, GTA
  VI, storybook), retro and on this day, editions, tribute, the T0 breaking card.
- The chip matches the kind of piece, whatever template builds it: review roundups and reviews carry «التقييمات», never
  «تقرير», on the chip, the opening card and the caption's first word.
- Interview pieces carry the chip «حوار»; the opening card reads «مقابلة». A story that only names a person takes «حوار» only when the person spoke to an outlet or in an interview («لموقع»، «في مقابلة»); a statement in a post or press release stays «تقرير» or «رسمي» (14 Dec 2026).

## Blurred backdrop behind the window (Mohammad, 3 Dec 2026)

- The bands above and below the 16:9 window are a blurred copy of the same clip: enlarged to fill 9:16, heavily blurred
  (nothing readable), about half brightness, moving with the clip.
- The sharp 16:9 picture keeps its place with a soft feathered edge, no hard line.
- Headline above and 2 to 3 lines below on a soft dark shade behind the text.
- Reverses the 30 Oct "no blurred fill" rule for this layout only.

## Sourcing, cover quality, fixed text size, platform chips (Mohammad, 4 Dec 2026)

- Watch: EA, Marvel Entertainment, Konami and Activision YouTube feeds and IGN's video listing; detection only, no downloads.
- Every digest item carries `big` (and `big_reason`); big items first. Watch list: `newsroom/big-names.txt`.
- Big items and trailer stories get `footage`: the official copy (publisher, IGN largest, Steam, Nintendo, PlayStation),
  link, resolution, length and source, decode and logo checked; a third-party logo is never used, a bumper is cut around;
  nothing found is `"none"`.
- The cover frame is chosen by score (subject, sharp, well lit, centred, no text, slate or black); none qualifies: key art.
- Fixed sizes, locked: lines 56 px (3 lines, about 32 characters each), header 76 px (2 lines, about 24 characters each),
  cover hook 84 px (2 lines, about 22 characters each). Never shrink to fit; write to fit.
- Platform chips from the job's `platforms` list only, in console colours, on the cover and the first seconds.
- Cover text is a hook, never the news sentence: two lines, about six words. The news goes in the lines under the trailer.
- No band or dimmed strip behind the cover text: our colours with a soft shadow on the letters only; a frame the text
  does not read on is replaced, never darkened.
- A publisher slate, a title card or text cut by the frame's edge is never the cover.
- Every check is an autofix: it repairs and continues, never refuses a Reel.

## Strip findings: cover, furniture, games named, one look (Mohammad, 4 Dec 2026, evening)

- The cover is searched across the whole trailer; a creature, character or face first.
- The body never starts or ends on a fade, black, a logo or title card, an age rating or a pre-order slate; the same
  for burnt-in subtitles and title cards inside a stretch: the shot moves to a clean stretch.
- Footage matches the story: each game the story names is shown from its own official footage. A hook that names
  something specific is shown as the line says it; if no footage or official image shows it, the hook does not promise it.
- One look: the header drawn the same on every Reel, one chip colour from cover to body.
- Lines break at sentence or phrase ends.
- All autofixes; nothing is refused.

## Cover corrections (Mohammad, 4 Dec 2026, 20:30 Dubai)

- Hook in the upper half, straight under the news chip; never on the subject of the picture.
- Platform chips directly under the hook, with at least half a line of the hook's height clear of its letter tails.
- At most four chips on the cover, one row; more go inside the Reel, the cover keeps the four main current platforms.
- No source line on the cover; it stays inside the Reel during the clip.
- A frame with a known character first; never a sign or text cut by the frame's edge.

## Picture size, quality, opening (Mohammad, 5 Dec 2026)

- The trailer runs edge to edge, the full frame width, taller than 16:9 where the bands allow (up to 5:4), cropped
  around its subject; a shot the crop would cut stays full-width 16:9. Never the old 9:16 crop, never a window.
- Header above, news lines below, one or two lines at a time; the text size stays fixed.
- Nothing softens the picture: no blur, feather or dimming on it; the blur is only the backdrop. Largest official file.
- The cover and the first second of the body show the hero shot, sharp; a blurred frame is never the cover.
- The opening is alive: the cover still continues as one calm silent shot under the jingle, text fixed over it; with
  no calm motion or for key art, one slow push-in.
- Cover frame: a known character's face or whole figure toward the camera; whole, the hook off it; no readable text;
  bars cropped; two games, a split cover; nothing passes, the official key art (never a weak frame).
- The intake's prepared catalogue (scenes, faces, subjects, text) puts its clean face scenes first for the cover and
  opening, and gives the crop its subject; framepick still judges every frame.

## Image and scene selection, every picture (Mohammad, 3 Dec 2026)

- Applies to every picture: opening cards, stills, list and chart rows, each trailer shot, judged as cropped.
- A clear subject: a face, a character, a creature, a vehicle, the product or a recognisable scene. Never mostly wall,
  sky, ground, fog, a loading screen or black.
- No source text in our frame: dialogue boxes, subtitles, menus, HUD, title cards, ratings slates, other outlets' logos.
- The face or main figure whole, never cut by an edge, and clear of our headline, lines and figures.
- Choice order: official key art, a clean trailer frame (ranked, not fixed times), a clean screenshot, box art on a
  blurred copy of itself.
- Every render commits a sheet of all chosen frames as cropped (`<name>-frames.jpg`); good picks are remembered per game.
- Autofix, never a refusal: the Reel ships on the best clean frames available.

## Opening card hook (Mohammad, 3 Dec 2026)

- The large line is a free hook sentence from the story (slip field `hook`, up to two short lines), not "news kind: game";
  with no hook, the headline. Autofit like headlines; every line opens on an Arabic word.
- The news kind shows only in the chip. The card shows the hook exactly as supplied, nothing joined to it; the hook names
  the game. The headline and the cover line go through the grammar review.

## The cover hook is never cut (Mohammad, 5 Dec 2026)

Case: the Crusader Kings 3 director cover went out reading «اعترف مدير Crusader Kings 3 باستخدام», cut mid-sentence, and
the king's face was cut by the left edge.
1. The renderer never drops words. A cover hook, a header or a line that does not fit its space at the fixed size is never
   drawn cut: the header re-flows the same words (it no longer drops a line or part of a title).
2. The job carries "hook" (the slip's hook, as job "opener_hook") and a shorter "hook_short". The cover draws "hook" whole
   on two lines at 84 px; if it does not fit, "hook_short" whole; if that does not fit either, the Reel stops as
   unreadable text and goes back for a rewrite. A job written before hook_short existed offers its headline as the
   short form. A set break («\n») in either is kept.
3. Before render the text step checks the hook drawn ends on the same last word and holds every word of the job's text.
   Two-line limit at 84 px, measured with the Dubai font (5 Dec 2026): about 23 characters a line, spaces included, with
   a long English game name in it; about 24 in Arabic only. So about 45 characters in all, and an English name stays on
   one line with the Arabic word before it (a line never opens on Latin). Write the hook to that, and give hook_short
   (about 30 characters) whenever the hook runs past 40.
4. Cover frame: a face or head the crop cuts, however little of it is left inside, fails the cover scoring; painted or
   stylised heads count from the top of a person box. The opening shot must stay clean to its end (no logo card, slate,
   burnt-in text or black at its middle or end).

## Voiced Reels: the voice is master (Mohammad, 6 Dec 2026)

Standard for every Reel with a narration track (ElevenLabs or Mohammad's own voice), so the next one passes first time.
1. The voice is the master. The audio is one unbroken take, never cut, paused, stretched or re-ordered (the spliced Game
   Awards version of 5 Dec is the case: it was dropped). The picture and the text are timed to the voice, never the other
   way round. A new generation spends credits: reuse the original take; if only an edited copy is left, stop and ask.
2. Length: the body is the take plus about 0.5 s before the first word and 1 s after the last, then the normal end card.
   No opening card: the first shot is the cover.
3. Captions are the narration itself in full phrases, each up as its first word is spoken and down when the next begins.
   Times come from the take's own word times (the generator's alignment or faster-whisper word timings, matched to the
   known script); the wording and spelling are the script's, never the tool's transcription. Break at natural pauses, two
   lines at most, every line opening on an Arabic word.
4. One fact card at most (the date, the hour, the price), shown from the moment the voice says it until that sentence
   ends. An hour only when the official source confirms it.
5. Every image fits the story, and the cover names the subject: a story about an event opens on the event's own
   material (its logo, stage, trophy or trailer), never a single game; after that, footage that fits each sentence (for
   an awards show: the nominees from the official list, each named small on screen with its source). Cuts fall on the
   voice's pauses. Nothing graphic.
6. Sound: the music goes down once before the first word and holds one steady level through every pause (no swelling
   back between sentences), and comes back after the last word.
7. Three checks before scheduling (templates/voicecheck.py; results on the desk board): a. the take is in the final file
   whole, at its lead, the same length within 0.05 s, every half-second window aligned, no silence that is not in the
   take; b. each caption appears within 0.3 s of its first word; c. the last word ends before the end card. A failure is
   fixed in the picture or the captions, never in the audio.
In the job: "voice_master": {"lead", "tail", "fact_at"} with "captions": [[t0, t1, text]] in take seconds, "voice_open":
{"file", "offset": lead, "mode": "span"}, "strip" for the fact row, "cut": true. With voice_master the server moves no shot
(no hero swap, respread, frame pick, story blocks or reading stretch) and draws the captions and the fact row as written.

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
1. (Withdrawn 7 Dec 2026, see "The Reel layout, locked".) The body was full frame: the trailer fills 9:16, cropped around its subject, with the header and lines on the soft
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
Case: the Galactic Racer Reel of 7 Dec went out with its key art doubled at the seam (a split cover for one game, Speed
Legends being the same game) and the hook over the alien's face. Autofixes, never refusals.
1. The key art is placed once. A split cover is for two different games only (`opener.same_game`); a cover that repeats
   or shows a seam is refused as a cover and the next candidate is used (`opener.cover_defects`).
2. Every place tried for the hook is confirmed by the cover judge itself (`hook_shift(..., verify=...)`): a face or a
   figure under the hook refuses that place. A face box counts as the whole head around it.
3. The art's own logo and printed words are read on the original art, mapped into the crop, and block the hook with
   their whole block (`opener.art_logos`); the crop keeps the logo whole or out (`opener.logo_safe_focus`).
4. When no place on a key art is clear, the next key art is tried (Steam portrait, store hero), cropped on the story's
   subject. Replay of the last 10 jobs on 8 Dec: 9 passed, Rayman failed as on main (a still with no url).

## Two fast steps on every Reel: freshness and quality (Mohammad, 8 Dec 2026)
Neither may stop, skip or delay a story beyond its time limit.
1. Freshness, before building (templates/freshness.py, 2 minutes at most; measured 0.0 to 0.9 s on the 8 Dec replay).
   Every asset is dated (Steam upload stamp, a dated URL, "published", Last-Modified) into job["freshness"]. A video older
   than the game's latest release gives way to a newer official trailer of the same app when one exists. A DLC, update,
   edition or event story takes that item's own art first, from the story's official pages only (never an outlet's
   image); without it, the game's newest general key art and the Instagram caption says so («الصورة: صورة رسمية عامة
   للعبة، لا من المحتوى الجديد.»); the last rung is the game's logo over its own blurred art. A Reel always goes out.
2. Quality, after render and before scheduling (templates/quality.py, 30 s at most, target 15; measured 1.2 to 2.2 s).
   Numbers: picture enlargement (ideal none, accepted up to 1.5x; above it the key art is shown whole and smaller in its
   own frame on its blurred copy, opener.whole_art; wide art takes a 4:5 section, never enlarged), cover sharpness,
   text size on screen (56 to 84 px, ideal 64, never below 56), lines per card (2, at most 3). The look: a small model
   (Haiku) reads the cover and two body frames at phone size when ANTHROPIC_API_KEY is set on the runner; until then it
   reads "not configured". Output only: a Publer label qc:ok, qc:check or qc:skipped (serverpost adds it from
   <base>-quality.json), newsroom/quality-flags.jsonl, one board line per flagged Reel, the morning digest's flag list.
   Past 30 seconds or on any error: qc:skipped, and the Reel goes ahead.

## Covers: the story's own picture first, never the same art twice in a row (Mohammad, 9 Dec 2026)
Case: the Instagram grid of 9 Dec: three GTA VI covers in a row on the same Ultimate Edition box art (Samsung TVs,
the mission fix, the BAFTA longlist); the PlayStation Wrap-Up cover, its own official card, was the one he pointed
to as right. Autofixes, never refusals; the order of 7 Dec stays otherwise.
1. Story picture first (`opener.story_images`): the job's "story_image" (a url or a list), then the og:image of the
   story file's primary sources when the page is official (`framepick.OFFICIAL_PAGES`, blog.playstation.com,
   news.xbox.com, nintendo.com, the stores), 1000 px wide or more (`STORY_IMAGE_MIN_W`). Another outlet's picture is
   never used. It sits after a DLC, update, edition or event's own art and before kept and store key art, and
   `art_rank` puts a passing story picture above key art with a face.
2. No repeated cover art (`opener.fresh_only`): every cover's art is remembered for its game (`framepick.remember`,
   kind "cover" with url, `framepick.dhash` and the job name; eight kept per game). A candidate whose url matches,
   or whose picture is within 10 bits of 64 of a cover the game used in the last 14 days, is left out; with every
   candidate left out the cover comes from a clean trailer frame under the cover rules (the key-art and logo
   fallbacks after that are unchanged). The log names what was skipped (`cover_repeat_skipped` in the job).
   Key art is often one collage in several crops (the replay of 9 Dec gave two GTA VI covers on two crops of the same
   art): after a cover on any key art (`kind_used`), the game's covers for the next 3 days skip key art altogether
   and take the story's own picture, then a clean trailer frame.
   `"cover_repeat_ok": true` lets one job reuse art on purpose.
3. Seeded on 9 Dec with the GTA VI box art the BAFTA and Samsung covers used.

## Tashkeel for narration (Mohammad, 9 Dec 2026)

Two texts per narrated job, same wording and order: `voice_script` (to the voice) and the captions (`narration.phrases`,
on screen, plain). In the voice script: numbers as vocalised words, passive verbs vocalised, words with two readings
vocalised, the glossary's "Pronunciation (voice script)" rows applied (`narrate.py vocalise`); Latin names untouched,
digits inside a Latin title allowed. Captions may show digits; `narrate.phrase_times` aligns captions to the voice script
(diacritics stripped, a digit run standing for its words) and the voice script to the take. Before generating:
`narrate.py pair <job>`. After: `narrate.py verify <job> <take>`; a wrong word gets a corrected vocalisation and one more
generation (never the same text); still wrong, a Publer draft with a note. It catches wrong words, not every vowel, so a
word voiced for the first time still needs Mohammad's ear.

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

## Build desk paused (Mohammad via advisor, 9 Dec 2026, order Part 4)

The nightly build desk had failed every fresh fire since 6 Nov (no access to dxb-ops or dxb-queue, dxb-assets read-only)
and wrote a failure card each night. Paused: the scheduled tasks "Build desk nightly (fresh)" and the bound "Build desk
nightly (01:07 Dubai)" are disabled; ops/cadence.json "build_desk": "paused" stops the keeper's started-line and
release-note alarms (keeper.desk_checks); ops/desks.json marks both tasks PAUSED so the desk audit prints no MISSING or
FAILING line for them. It comes back only after its missing repos are added, on Mohammad's word: enable both tasks,
set build_desk to "on" (or remove it), and restore the two statuses.

## Six render guards (Mohammad via advisor, 9 Dec 2026, order Part 3)
Cases: GTA VI on Samsung TVs (the trailer inset with margins, a 27 px source line) and Arkheron (a «و» line opening on a
Latin name, the body opening on a logo slate). Every guard fixes the Reel and never blocks it.
1. Full width: in the 'full' fit the 16:9 trailer is 1080 wide. When the header, lines and chips do not leave room, the
   body chips go, the facts go and the story drops to one row before the picture shrinks; as a last resort the window
   sits straight under the header at full width, with a warning (`reel.py`, the 'full' branch, `HERO_GAP`).
2. Stills: `render_job.still_fill` crops a non-16:9 still to 16:9 around the faces and figures the detector finds,
   keeping heads whole and a face in the upper part, when the crop is enlarged 1.5x at most; otherwise it stays whole.
   Kept whole: kinds card, stats, page, screenshot, chart, logo, document; "whole": true; our cards (numbers/, showcards/,
   cards/). The crop goes to reel as `STILL_FILL`.
3. Cover reuse: `framepick.recent_covers_all(days=1)` reads every game's cover entries; `opener.fresh_only` drops a
   candidate whose url or picture hash (10 bits of 64) another Reel's cover used in the last 24 hours, only when another
   candidate remains. Never a text-only cover.
4. Lines and header: `reel.wa_latin_rebreak` moves a break so no visual line opens on «و» followed by a Latin word (the
   «و» joins the line before, or the two lines join when they fit). The header never leaves one word alone on a line;
   above two lines `reel.headline_cuts` drops a trailing source clause, then trailing words down to four, never ending on
   a connector or inside a Latin name, and writes a warning.
5. Clean opening: `render_job.clean_open` steps shot 0 forward 0.4 s at a time (up to 4 s, keeping 1.5 s of the shot)
   past frames judged a publisher slate, title card, source text, fade or black; the track moves with it when it starts
   on the same file at the old start. Not on breaking or voiced Reels (the voice fixes the shots).
6. Source line: `reel.SHOW_FACT` and `SHOW_CREDIT` 40 px, the credit ladder's floor 40 px on the show layout; when source
   and credit do not fit one line, `reel.show_credit_rows` sets two rows (source, then footage credit) and the box gives
   up the strip's height.
Undo: revert the Part 3 merge commit on main (one commit); every guard is local to its function.

## Production 2 writes the slip only; the server stamps, gates and builds (Mohammad via advisor, 9 Dec 2026)
A fix under the freeze (it stopped posts). Production 2's line on the desk board: "Write the slip only. The server
stamps, gates and builds. Do not run the grammar-stamp step." The server's grammar stage without a model key is the
mechanical house pass only (Latin-first lines rewrapped, digits, dashes, hashtags, the rest of slip.autofix); the stamp
says so ("server-mechanical", note "model review not run"), and the board line of the build carries it. With the key
(GRAMMAR_MODEL, default the current Sonnet) the required edits are applied field by field, and a correction that would
change a number, a Latin name or a link is not applied (the field stays as written, noted). The server gate reads the
last 48 hours of newsroom/submissions.jsonl and published.jsonl plus the last session snapshot; a story already
scheduled or live by either lane stops there as before. Labels: "p2" joins the Reel's and the quick card's labels when
the story file says made_by p2.

## A cover never shows another game's logo (Mohammad, 9 Dec 2026)
`opener.stand_in(job)` reads the other game's name from the job's credits and spoken text («اللقطات من لعبة X»، «الصور:
لعبة X»; a publisher credit such as «اللقطات: Rockstar Games» does not count) or "stand_in". With it the cover sources
skip the kept key art and the store hero art and take Steam's library hero (no logo) instead of the portrait capsule;
the log prints "opener: stand-in art (X)". Prefer the show's or the item's own official art when it exists (1000 px or
wider, no burnt-in text); the Fallout show's only official image was a 780 px trailer thumbnail with «OFFICIAL TRAILER»
on it, so the series art went on the cover and the caption says so. Publer uploads: one per Reel, reused on all three.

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
1. The picture full: not cropped, not recoloured, only scaled down to a long side of 2048 px. No headline, chip or frame.
2. Watermark on the picture: the play mark, «ديجيتال لاونج» (Bold) and @the_digilounge (Medium), mark at 4% of the width
   (44 px at least), about 70% opacity on a soft dark fade (darker over bright ground), inset 5% from the edges. Places in
   order: bottom right, bottom left, top left; a place with a face or dense edges (printed text, a logo, a HUD) is
   skipped; with every corner busy, the cleanest stretch of the bottom or top edge without a face.
3. Strip below the picture as extra height, never over it: about 6% of the picture height (56 to 160 px), ground #141332,
   a thin azure rule on top; right to left: mark and name, «المصدر: <source>» in the centre (Arabic first; the Latin
   bracket drops before the text shrinks too far), the date on the left in Western digits («10 ديسمبر 2026»). No pink.
4. Both always present: a crop that loses the strip still shows the watermark.
5. Landscape, square and portrait alike; JPEG under 5 MB.
6. Failure or 2 minutes: no image, the post goes as text. Switch: ops/cadence.json quick_watermark.

## Full trailer, the 2x cap, the sound label from the render (Mohammad, 10 Dec 2026, after KOTOR leak v1)
1. Full-trailer mode ("full_trailer" in the job; when Mohammad supplies a video and says full trailer or post it as it
   is): the whole video start to end in its own order; no shots, cuts or reordering; trim only a black lead-in or an end
   slate. Its own sound untouched: no audio split, no bed, no effects; the loudness pass (to -14 LUFS, two-pass, linear
   gain) and the end card jingle after it only. Picture: the trailer at full width in its own shape in the band layout
   (template ground with the theme's wave lines above and below; never a blur of itself), enlargement at most 1.5x, only
   the video's own black bars cropped and only when they hold for the whole video (a scope trailer with full-frame shots
   keeps its frame whole). Text: the chip and the headline (76 px, two lines) in the top band for the whole Reel; the
   source line and the footage credit (40 px, two rows) and two or three story lines (56 px) in the lower band, never
   over the picture; all inside the safe zone. Cover: the clearest frame of the trailer ("cover_at") in the same layout,
   about 0.7 s, silent. Labels tpl:showcase and the sound read from the render. The softgate ladders never change its
   picture order or its sound; the four hard stops still apply.
2. The 2x cap everywhere: footage that would be enlarged past 2x to fill 9:16 is never cropped. A cover frame is shown
   whole at full width on the template ground in the band layout; a body source makes the Reel take the band layout.
3. The sound label is written from what was rendered: qc.json "sound" (the render log's last "render_job: sound:"
   line), first word (trailer, bed, voiced). Hand submits take their labels from `serverpost.py labels <job>`.

## System changelog and the platform change watch (Mohammad, 10 Dec 2026)

1. `ops/CHANGELOG.md`: one dated line per change to a rule, check, template or workflow (`- YYYY-MM-DD · change ·
   added: ... · unchanged: ... · off: ...`), newest first, written in the same commit as the change.
2. The keeper reads the Claude changelog on every pass (`platformwatch.py`; the first pass records a baseline). A new
   entry on scheduled tasks, connectors, artifacts, Claude Code, models, usage or limits gives one fyi card (id
   `platform-<slug>`, kept 3 days in keeper/inbox.json); other entries give none. The news watch never reads the
   `system` key. Off: ops/cadence.json "platform_watch": false.

## Same game, different fact (Mohammad, 11 Dec 2026)
The Publer gate (templates/publercheck.py) holds a Reel only when the game and the news fact are the same; the game's own names and company or outlet names never count as the fact; same game, another fact passes as a follow-up (label followup). Replay: GOTY GTA VI, Iraq ban, GTA VI Online summer 2027, Cyberpunk Night City Stories pass; Stranger Than Heaven final trailer stays held. Off switch: restore similarity/topic_terms in publercheck.py from the commit before this one.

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

## Footage resolves the exact game (Mohammad, 11 Dec 2026)

Case: the new Ace Attorney game revealed at The Game Awards ran on Steam app 787480 (Phoenix Wright: Ace Attorney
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

## The continuous line (Mohammad, 12 Dec 2026)
Nothing a viewer sees changes: the stations run the same rules in the same results (replay 20 of 20 identical); only
when they run moves. Every station works on its own queue (templates/line.py, switch ops/cadence.json "line", off by
default), assets and text fit side by side before the render, sound's plan before it, F2, F3 and qc inside it. The
render skips a station the line stamped for that exact job version. Detail: CLAUDE.md and docs/history.md under the
same heading.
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

## A Reel never goes out without a cover (Mohammad, 13 Dec 2026)
The cover step never leaves a Reel without its opening card. If the normal cover cannot be built, the story's own
official picture is shown whole on our ground with the hook and the jingle (opener.safe_cover). A rebuild of a story
keeps its own cover art. Detail: CLAUDE.md under the same heading.

## No drop without a hard stop (Mohammad, 13 Dec 2026)
Only the four hard stops end a story. A short cover hook that loses a number, a refused footage source, another game's
shots, a spent render budget: each takes its station's fallback (full hook or headline; official stills; quick post).
Small stories without footage go to the roundup tray. Every hand-off story is recorded as Reel, quick post, tray or a
hard stop by name. Detail: CLAUDE.md under the same heading.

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

## The waiting clock (14 Dec 2026)
No story waits more than 20 minutes at a station: the server passes it forward, chat-run stations on defaults (Small, the standard template, the plain headline as the hook, the first verified official picture); Facts stays strict. Detail: CLAUDE.md under the same heading.

## "Ready" is not a finished state (14 Dec 2026)
Every run submits every ready Reel first (`keysless.py ready`); ready over 20 minutes and not in Publer turns Schedule red. Detail: CLAUDE.md under the same heading.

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

## Article text only; failures after the encode (15 Dec 2026)

**Article text only** (Mohammad, 15 Dec 2026). Every source page is read as its headline, publication date and article body only (`sourcetext.article`: reader comments, related links, adverts, navigation, share blocks and review widgets removed by page structure, never cut to a length). Reader comments are never a source, for facts or for the risk level, on any site. The copy edit, the final viewing and the risk check read the same clean text. Test: templates/test_article_text.py (the Push Square Until Dawn 2 page; an injected comment must not change the risk). A failure after the encode is not a failed render: the failed step is run again on the same file (up to three times) and re-encoded only when the file itself is broken or gone; it never counts against the two-render limit.

## Quick first, Reel after; Stories fed from the quick lane (15 Dec 2026)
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

## Story records close themselves (15 Dec 2026)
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

## A quick post never replaces the Reel (15 Dec 2026)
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

## Lane split: Buffer for quick posts, Publer for Reels and Stories (15 Dec 2026, one-week test)
Quick posts (X and Threads): Production 2 through Buffer. Reels and Instagram Stories: Production 1 through Publer,
unchanged. A quick post Production 2 hands back on the desk board after a Buffer failure is sent by Production 1
through Publer after a board check. Audit: two lines in `outcomes.py 1`. Detail: CLAUDE.md under the same heading.

## Buffer is the only scheduler (15 Dec 2026, 22:29 Dubai)
Publer is cancelled: every Publer step means Buffer. Reels on Instagram (type reel, shared to feed), X and Threads at the
same minute; Instagram Stories (type story); one asset upload reused; source in the Instagram first comment, the X
second thread item, the Threads text; tags tpl:, skin:, sound:, genre:. Detail: CLAUDE.md under the same heading.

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


## Console and feature updates are filed; every unfiled item has a reason (Mohammad, 16 Dec 2026)

(Mohammad, 16 Dec 2026; case: Warframe on Switch 2 adding a 40 Hz mode and docked VRR, GoNintendo 22:23 Dubai on 15 Dec, listed under Not filed with no reason). 1. Performance and feature updates for a known game on a current console are stories, filed as minor: new frame-rate or display modes (40 Hz, 60 or 120 fps, VRR, HDR), resolution upgrades, native Switch 2, PS5 Pro or Xbox versions, cross-play or cross-save added, Arabic language added; the primary is the developer's patch notes or post when it can be found. 2. Every item under Not filed carries its own reason in three or four words ("already filed <date>", "no new fact", "not gaming", "opinion only", "spoilers", "list only"); an item with no reason is not allowed, and when the only reason would be "minor" it is filed as minor (production decides what is too small). 3. A console or platform update is never skipped only because it is small; when unsure, file it as minor. 4. Overnight, never more than 3 hours between digests while new items exist.

## A story Mohammad names goes to the front (Mohammad, 16 Dec 2026, 13:00 Dubai)
Case: he asked early on 16 Dec for the Warframe Switch 2 story (40 Hz mode and docked VRR, first reported by GoNintendo
22:23 Dubai on 15 Dec); the 07:22 card listed it as Next and at 13:00 there was no quick post and no render (the copy
edit had sent it back twice and the run stopped to ask about a third read). From now on a story he asks for by name
goes to the front of the queue, ahead of everything else, and gets a story record (`storyrecords.py commission <id>
reel`) the moment he asks. Its quick post is handed to Production 2, or sent by Production 1 when Production 2's next
run is more than 20 minutes away; the Reel is built next and scheduled in Buffer. A send-back on such a story is fixed
and read again in the same run, never parked. Unchanged: the stages, the risk check, the four hard stops.
