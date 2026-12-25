> From the switch to the rulebook (quick desk planned Monday 28 Dec 2026, Reel desk Tuesday 29 Dec), the rules in `rules/` win over this file, which stays as history. Until your task text names `rules/README.md`, nothing changes: keep following your task text and this file.

# READ FIRST (Production 2 and every fresh session)

Raw file, no clone: `https://raw.githubusercontent.com/mohdeltayer/dxb-assets/main/<path>`

## Roles (Mohammad, 10 Dec 2026)
- Server: the clock and all mechanics: checks, mechanical fixes, builds, scheduling, expiry, alarms.
- Production 2: writes slips from the hand-off. Nothing else.
- Production 1: the exceptions desk (anything the server did not resolve inside its limit), keeping two Reels scheduled
  ahead, events, narrated pieces, and every change to code and rules.
- Every step has a time limit. When it runs out, the server acts. Nothing waits for a chat to notice.
- Limits: a slip is building within 15 minutes of arriving; exceptions resolved within two hours (fixed, built simpler,
  or dropped with a reason); two render attempts per story, the second steps down (official stills, shorter text), never
  a third; a finished Reel scheduled within 10 minutes; two Reels always scheduled ahead; no gap over 60 minutes by day
  or 120 at night.

## Run checklist: every run, in this order (Mohammad, 7 Dec 2026; everything below it is reference)
1. Read dxb-queue `desk/board.md`; in the work order (its alarms copied to the board), clear section 1 alarms first.
2. Orders: do every open, unexpired line in the board's "Orders" section first; mark each done there (time, evidence).
3. Slip alarms: a slip named "not built" on the work order: fix the field it names and push it again, or add "dropped".
4. Unfinished from the last run (work order 1b), then the scout: fresh server digest (forced refspec), carried leads first.
5. Per story: verify in 10 minutes (5 breaking); no primary is a label (تقرير، تسريب، شائعة), never a hold.
6. Write the slip: the Arabic written with arabic-games-film-editor, the game, the footage handle, first_report in words
   (with the UTC time). Do not run the grammar-stamp step: the server stamps (Mohammad, 9 Dec 2026).
7. Person stories are slips too: "kind": "people" and "person": {"name", "role", "photo" if you have one}.
8. Push the slip to dxb-queue `desk/slips/<YYYY-MM-DD-slug>.json`. Write the slip only. The server stamps, gates and
   builds: it runs the grammar stage, fills first_report_at, runs the Publer gate, dispatches slip.yml, renders on the
   server lane and schedules (`templates/slipwatch.py`); the Reel carries the label "p2".
9. End with one board run line: slips pushed, stories dropped with one of the four reasons, orders done.

## The Reel layout: the template contract (Mohammad, 7 Dec 2026; locked)
Every news Reel built from a 16:9 trailer has this layout, set by the server (render_job.default_layout), on every lane:
1. Cover: official key art with the hook, held about one second (key art order of 7 Dec, section 4g).
2. Body: the trailer at full width in its own 16:9 shape (1080x608), never cropped to 9:16 and never smaller than full
   width. Nothing in the trailer is cut: no sliced text, no half logos, no cropped names.
3. Headline above the trailer, in its band, for the whole Reel.
4. Story lines below the trailer, in the one fixed text size, each on screen long enough to read.
5. Source and footage credit in its fixed place; platform chips under the header.
6. Above and below the trailer: the designed band in the template colours. Never a blur of the same picture, never empty.
7. Trailer furniture is skipped: logo slates (the Switch 2 slate), title cards, rating screens.
Exceptions, only these: a publisher's own vertical (9:16) cut runs full screen as it is (the server sees every footage
source is portrait); a full-screen crop only when the job sets "full_crop": true with "full_crop_reason" (four words or
more), and only on shots with no on-screen text.
Exemplar: `ops/exemplars/exemplar-layout-16x9-*` (job and strip). A change to this layout needs an order from Mohammad
that names the layout. A finding, an audit or a fix for something else never changes it (the 6 Dec finding A that made
the full-frame crop the default is withdrawn).

## 0. Never hold a story for a primary source (Mohammad, 6 Dec 2026; read this before anything else)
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

## 1. What a run reads (Mohammad, 24 Nov 2026: runs stopped "on context budget" with the board at 285 KB and CLAUDE.md at 315 KB)
Every Production 2 run reads these four, and only these, at the start:
- this file, `ops/READ-FIRST.md`
- `STYLE.md`
- `CLAUDE.md` (the slim rules in force, about 30 KB; the full dated history is `docs/history.md`: never read it whole,
  open one section by its heading only when a task needs it)
- dxb-queue branch `desk`, `desk/board.md` (trimmed every day at 04:00 Dubai to the last 24 hours, under 30 KB; first and
  last thing every run; older lines in `desk/archive/`, read only when a handoff points there)
Open anything else only at the step that needs it, and only the part it needs: the story type's entries in
`newsroom/editorial-memory.md` and its items in `newsroom/reel-check.md` when writing the brief; `arabic/house-glossary.md`
and `newsroom/names-ar.md` when writing Arabic; the Director card in `newsroom/delegation.md` when acting as Director; an
exemplar in `ops/exemplars/` when unsure of a template. Do not read whole digests, release notes, render logs or
render-times.json; use `grep` or the work order's summary.

## 2. Files without a full clone
```
git clone --depth 1 --filter=blob:none --sparse https://github.com/mohdeltayer/dxb-assets.git
cd dxb-assets && git sparse-checkout set templates jobs newsroom ops arabic
```
Add `notes` or `.claude` only when needed. One old file: `git show <rev>:<path>`.

## 3. Exemplar job files (accepted by Mohammad, last two weeks): `ops/exemplars/`
- `silver-palace-december-14.json` (split, the default layout): a 16:9 official gameplay trailer filling 9:16, cropped to
  the subject (enlargement under 2x), headline and lines on the soft band over the picture, the fact strip low, a credit
  on every shot, the trailer's own sound. Every 16:9 trailer or gameplay Reel looks like this.
- `fortnite-treasure-hunters-one-piece-november-1.json` (trailer): the WEAK-SOURCE EXCEPTION, not the default. The only
  official copy was 1280x720, so it cannot fill 9:16 inside the 2x cap: full frame at the cap between solid bands, the
  headline in the band, the sources tried named in `lowres_ok`. Credit on every shot, our bed with the reason written
  down (narration under every line). The band layout without a named weak source is refused after the headline
  (templates/fillcheck.py, adv-20261107-band-layout-drift); a band holding only a credit line is empty space.
- `suda51-travis-touchdown-will-return-famitsu.json` (interview, people): the news tidbit as a short attributed quote,
  role words and names per the list, a licensed photo box with its credit in the first 3.4 s, and known background
  kept to one line.
- `oot-road-ep7-princess-and-the-desert-man.json` (series episode, «الطريق إلى Ocarina»): the series intro, one
  spoken story cut into beats, each page shown alone before its line, scene music named in the note, and every
  waiver explained after a look at the frames.

## 4. A build, step by step (each step is checked: render_job refuses a job that skipped one)
First line of every run (adv-20261107-keeper-blind-and-lost-submit, 7 Nov 2026): the keeper's line and its coverage
line, `git fetch -q --depth 1 origin +keeper-status:refs/remotes/origin/keeper-status && git show
origin/keeper-status:keeper/status.txt | head -2`. When it reads `coverage: GAP`, the run ends with a scheduled submit
or a banked piece queued: no-build is not an allowed outcome. A run that ends empty writes `FAILED RUN` on the board
with each lead it rejected and why. Slots: the :30 session owns even-hour slots, the :35 session odd-hour slots; a
claimed slot that will not be delivered is released by a board line within 20 minutes (the keeper alarms on a claimed
slot with no post 20 minutes before it).
0. Digest, always fresh from GitHub, never from a file on disk:
   `git fetch -q --depth 1 origin +watch-digest:refs/remotes/origin/watch-digest && git show origin/watch-digest:watch/digest.json`
   (or https://raw.githubusercontent.com/mohdeltayer/dxb-assets/watch-digest/watch/digest.json); check `generated_at`.
1. Story file `newsroom/stories/<date>-<slug>.json` with `sources` (url), `first_report`, `source_type` (primary or
   secondary), `footage` (stills: why, and the footage sources tried), `lane`, `beat`; then
   `python3 newsroom/ledger.py find <words> --record <story id>` and the Publer list for the last 7 days.
   Read the backstory pages it touches: `python3 newsroom/context.py match <story id>` (newsroom/context/).
   What is new: `python3 newsroom/whatsnew.py packet <story id>` (primary text kept local, summary into the story file;
   needs `python3 -m pip install trafilatura==2.3.1 dateparser==1.5.0`). Write the angle from its "new" sentences.
2. Gate: the primary read when one exists within the time box; when none is found, the outlet's report goes out labelled
   on the ladder (section 0, never a hold); chip on the ladder, `gate HH:MMZ` in the story file.
3. Job file with `"story"`, `"render_lane": "server"` (default), `"reel_check"` filled from reel-check.md and a
   `"decision_log"` (per beat: shot and alternatives, crop, music and why); a stills Reel also needs `"stills_reason":
   {"why": sales|business|people|delay|outage|no_footage, "tried": [sources]}`. Keep a local copy of the job.
   Every footage shot (anything that is not our "-gfx-" card) sits inside a "credits" range, «المصدر: ...».
   `python3 templates/buildgate.py <job>` then `python3 templates/render_job.py check <job>`.
4. Render on the server: the job in `jobs/live/<name>.json`, then workflow_dispatch `render-live.yml` with input `job`.
   GitHub's runner only with `"render_lane": "hosted"` and a `"lane_reason"`: the job in `jobs/render/` (render.yml,
   input `job`; a run with no job named is refused). Breaking: `render-breaking.yml` with `job` and `lane`.
   Done when `cards/YYYY-MM/<name>-reel-vN-publer.json` lands on main with the mp4, strip, sheet and dense.
5. Director check on the strip, dense and sheet (Director card, delegation.md). The verdict is a plain file, never a
   command (Mohammad, 23 and 24 Nov 2026: `presubmit.py director` was refused by the safety filter in the 23 Nov runs and
   again at 21:26Z, so finished Reels sat unscheduled): the Director agent writes `jobs/director/<job name>.json`
   (story, out, verdict pass or fix, reason and the one fix, reasons, job_patch for factual_error, unclear_text or
   graphic, at, by; format and example in jobs/director/README.md) and commits and pushes it. NEVER run
   `presubmit.py director`, `intent`, `result`, `line` or `published`: they are retired from Production 2's flow.
6. Scheduling goes through the server step (server-post.yml reads the director file on every keeper tick: pass
   schedules, fix renders once more, no file 20 minutes after the render schedules anyway). Until the server has its
   Publer posting key it writes the Reel "ready" and the work order shows it as alarm serverpost-ready with the slot. For
   each one: read Publer (scheduled, and published for 48 hours) and run `python3 templates/publercheck.py posts <file>
   --story <story id>` (exit 1: skip it, note it on the board); then submit_publer_posts on Instagram (Reel), X and
   Threads at that minute with the story file's texts and the labels in the alarm (story:<job name> included), then
   get_publer_job_status until complete, then `python3 templates/serverpost.py scheduled <story> --slot <ISO>` (a record
   of what was done, not an approval). Publer is the only record of what is scheduled and posted (23 Nov 2026).
   A failed or timed-out submit: read the job status, then look the post up in Publer twice 10 minutes apart before
   anything else; never submit again on one empty list. No Publer ids in any file.
6b. Quick posts (split by platform, 24 Nov 2026): X and Threads get an image card for every verified story, Instagram
   gets the Reel. For a T0 story dispatch `quick-post.yml` (input story = the story id) the moment the story file is
   committed, before the Reel. Each quickpost-ready alarm on the work order: Publer check as above, then
   submit_publer_posts on X and on Threads (post_type photo, media_url the card's raw dxb-assets URL, the slot and the
   labels in the alarm, texts quick_x or x on X and quick_threads or threads on Threads), job status, then `python3
   templates/quickpost.py scheduled <story> --slot <ISO>`. A serverpost-ready alarm lists each network's own time: the
   Reel's X and Threads post uses the story's reel_x and reel_threads. Write reel_x and reel_threads in every story or
   slip (a first line about what the video shows, different from the quick post), or the Reel goes to Instagram only.
7. Records: `python3 templates/formats.py add`; nothing else is needed after publishing (Publer is the record).
8. Board: one handoff on `desk/board.md` and `desk/board.json`: "scheduled: <story>, <slot Dubai>, job status complete
   HH:MMZ on <platforms>" (no id suffixes needed).
   The Arabic player's guide («دليل اللاعب العربي») is never a gap filler: once a week at most, Saturday 19:30 Dubai (CLAUDE.md, 12 Dec 2026); gaps take the next news story, then another evergreen kind (once a day each), else stay empty.
   Keep at least 6 finished undated Reels (ops/cadence.json buffer_target) as Publer drafts labelled kind:evergreen, listed in `newsroom/evergreen.md` (Status "ready"); fewer is a keeper alarm, and a
   run that builds no news builds a bank piece (the idle card's bank step is mandatory then).

## 4b. Writing rules and big stories (Mohammad, 5 Dec 2026; details in STYLE.md "Writing rules, 5 Dec 2026")
- Hooks, headers, lines: verb first, or the subject at once followed by its verb; never the verb at the end. A future
  event takes سـ and its date where space allows. Read the hook aloud before committing the job.
- On screen, household companies in Arabic only, no bracket (the glossary's list: سوني، نينتيندو، مايكروسوفت، روكستار،
  كابكوم، يوبيسوفت، سيغا، كونامي، بانداي نامكو، سكوير إنكس، إلكترونيك آرتس، أكتيفيجن، فالف، إيبك غيمز); others keep the
  bracket at first mention; captions keep it for every name.
- One attributed line of why when the fact alone confuses; plain hedges («حتى الآن»، «وقت كتابة الخبر»، «بحسب»); a header
  may add a pull («.. ماذا يضم؟») only when the Reel answers it, never on the cover hook, no exclamation marks; a report
  stays تقرير; no hype words.
- Big stories: up to three Reels in 48 hours, each a different angle and footage. Production 2 posts the news at once;
  Production 1 builds "everything we know" and "the detail or reaction" as special pieces and writes the angles taken
  on the desk board. Check the board before building a second piece on a big story.

## 4c. Cover hook (Mohammad, 5 Dec 2026)
Every job with an opening card: "hook" (slip "hook") of two lines at most, about 23 characters a line with an English game
name, 24 in Arabic only; give "hook_short" (about 30 characters, a set break allowed) whenever the hook runs past 40. The
server never cuts a hook: neither fitting stops the Reel as unreadable text in the text step.

## 4d. Voiced Reels (Mohammad, 6 Dec 2026)
The voice is master: the take is never cut, paused or stretched; the picture and the captions follow it. Use
"voice_master" + "captions" (take seconds, script wording, the take's word times) + "voice_open" with "offset"; run
templates/voicecheck.py on the final file and write its three results on the board before scheduling. Every image fits the
story; the cover names the subject. Detail: STYLE.md "Voiced Reels: the voice is master".

## 4e. Narrated news Reels, standing format (Mohammad, 6 Dec 2026)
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

## 4e2. Narrated Reels: captions on the voice, music under it, the item's own art (Mohammad, 7 Dec 2026)
Captions within 0.3 s of their first spoken word and held to the next, timed from the take's audio; the music at least
18 dB under the voice while he speaks, up only in pauses over 1 s and after the last word; voicecheck a to d run in the
render and a failure fails qc; a DLC, update, edition or event story uses the item's own official art first (footage
items "kind": "keyart", "subject": true), base game art only when none exists and the board line says so. Detail:
STYLE.md "Narrated Reels: captions on the voice, music under it, the item's own art".

## 4f. One story, one post: the Publer gate (Mohammad, 6 Dec 2026, after Overwatch Hudson went out twice)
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

## 4g. Full frame, and covers that pass (Mohammad, 6 Dec 2026)
1. (Withdrawn 7 Dec 2026: the body is the fixed layout at the top of this file, "The Reel layout".)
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

## 4h. People stories show the person (Mohammad, 6 Dec 2026, the 103-year-old Tekken 8 entrant)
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

## 4i. Dated from the first report anywhere (Mohammad, 6 Dec 2026)
1. "first_report_at" is the earliest report found anywhere, the original-language press included, never the outlet that
   relayed it; "first_report_search" lists at least two places looked (the publisher or organiser, the Japanese,
   Korean or Chinese press, the event's own account). The slip lane and t0make refuse a story without them.
2. Older than 24 hours at its first report with nothing new is dropped; "update": {"new": "<what is new>"} lets a real
   follow-up through. (This replaces the 9 Nov "24 to 48 hours with no Arabic coverage" allowance.)
3. The watch reads more Japanese outlets from 6 Dec (ASCII, Game Watch, Inside Games, Game*Spark, KAI-YOU and Famitsu
   through Google News), so a story first reported in Japan reaches the list the day it breaks.

## 4j. Key art placed once, the hook off faces and logos (Mohammad, 7 Dec 2026; adopted 8 Dec 2026)
Cover autofixes, never refusals: the key art placed once (split covers for two different games only); the hook only
where the cover judge finds no face, head or figure under it; the art's own logo blocks the hook. STYLE.md has the detail.

## 4k. Two fast steps on every Reel (Mohammad, 8 Dec 2026)
Freshness (templates/freshness.py) runs in render_job before footage is fetched, quality (templates/quality.py) after the
render; both are time-boxed and never stop a Reel. When you schedule by hand, add the Reel's quality label
(cards/YYYY-MM/<name>-quality.json "label") to the Publer labels and look at the cover; when freshness wrote a
caption_note, put it in the Instagram caption before the source line. STYLE.md has the detail.

## 4l. Quick-post image (Mohammad, 10 Dec 2026; for X and Threads quick posts)
One official image in, one branded image out: the picture whole (not cropped, not recoloured), our watermark on it (play
mark, «ديجيتال لاونج», @the_digilounge; bottom right, else bottom left, else top left, else the cleanest stretch of the
bottom or top edge; never on a face, logo or printed text) and a strip BELOW it as extra height (mark and name right,
«المصدر: ...» centre, date left). Code: templates/quickmark.py; workflow: .github/workflows/quick-image.yml. Measured
10 Dec: 18 s from dispatch to ready.
1. Pick the image: an official URL only (publisher or studio site, platform blog, store page such as Steam, PlayStation,
   Nintendo or Xbox, the press kit). Never a fan upload, a social repost (x.com, twimg, reddit, imgur, discord, fandom
   and the like are refused by the script), leaked or datamined material, or another outlet's own photo.
2. Dispatch (one call; name = the story id, lower case):
   gh api -X POST repos/mohdeltayer/dxb-assets/actions/workflows/quick-image.yml/dispatches -f ref=main \
     -f "inputs[url]=<official image url>" -f "inputs[source]=<source, Arabic first, e.g. نينتيندو (Nintendo)>" \
     -f "inputs[date]=<10 Dec 2026>" -f "inputs[name]=<story id>"
   Add -f "inputs[certainty]=<confirmed|reported|unverified|ours|breaking>": the thin line above the strip takes the colour
   of how sure the news is (25 Dec 2026, templates/certainty.py); without it the line stays azure.
3. Poll the json through the contents API every 4 s, for at most 120 s from the dispatch (never poll the raw image URL:
   a cached 404 can stick):
   gh api "repos/mohdeltayer/dxb-assets/contents/cards/quick/<YYYY-MM>/<story id>.json?ref=main" -H "Accept: application/vnd.github.raw"
   The json appears only when the image is good. Its "image" field is the public URL to attach (media_url).
4. Nothing after 120 s, a failed run, or the switch off (ops/cadence.json "quick_watermark": false): post the X and
   Threads quick post as text only. Never attach the original unmarked picture, and never a picture made any other way.
5. Submit on X and Threads with the labels kind:quick, lane:quick, tpl:quick and story:<story id>. The Reel duplicate
   check (publercheck.py gate) ignores lane:quick posts, and the cadence counts quick posts apart from Reels (their own
   quick_spacing_min; they never fill a Reel gap or the two-ahead count).

## 5. Never
- Clone dxb-assets in full (33 GB), or run `git log --stat`, `-p` or blame (each pulls media blobs).
- Post without the ledger and Publer check, or past a hold, a deadline answer, or the gate.
- Add our effects over footage, or put trailer sound from another moment under a shot.
- Use stills for a trailer, reveal, update or gameplay story when official footage exists.
- Use a blurred fill, put a headline over a face, or print tokens or IDs in any file, card or log.

## 4m. Lane split, one-week test (Mohammad via the advisor, 15 Dec 2026, to 22 Dec)
Production 2 posts the X and Threads quick posts through Buffer (same texts, image, labels and gates as 4l), and
logs each one: `python3 templates/lanes.py log buffer quick <story id> <x|threads> sent|failed "<reason>" --by p2`.
On a Buffer failure Production 2 writes one desk-board line "- HH:MMZ p2 handoff quick <story id> <network>: Buffer
failed (<reason>)"; Production 1 checks the board and Publer, sends it through Publer once and logs it. Production 1
posts Reels and Instagram Stories through Publer only, and no quick posts otherwise. Switch: ops/cadence.json "quick_lane".

## 4n. Buffer is the only scheduler (Mohammad via the advisor, 15 Dec 2026, 22:29 Dubai)
Publer is cancelled; every Publer step in this file means Buffer (CLAUDE.md "Buffer is the only scheduler"). Production 2:
X and Threads quick posts through Buffer (one create_post per channel, customScheduled, dueAt +04:00), logged with
lanes.py as before. Production 1: Reels and Instagram Stories through Buffer. Duplicate checks read Buffer (list_posts)
instead of Publer. Never post to the youtube channel; never write channel ids in a file.
