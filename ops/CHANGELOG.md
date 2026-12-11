# System changelog

One dated line for every change to a rule, check, template or workflow (Mohammad, 10 Dec 2026). Each line says what
was added, what stays unchanged, and the off switch. Every order from the advisor or Mohammad that changes the system
gets its line here in the same commit as the change. Newest first. The full reasons stay in `docs/history.md`.

Format: `- YYYY-MM-DD · <change> · added: ... · unchanged: ... · off: ...`

- 2026-12-11 · Footage resolves the exact game (Mohammad; Ace Attorney reveal on Phoenix Wright footage) · added: `templates/exactgame.py`; a Steam app counts only when its name equals the game or an alias (render_job, watch finder, opener, slip lane, library entries); a new-game story never takes an app out before it, its ladder is the reveal trailer, the new game's official stills, then quick post only (slip state quick_only, job "quick_only"); stand-in footage needs its on-screen note and caption line or is dropped at the assets station; replay case in `ops/replay-cases.json` · unchanged: the four hard stops, DLC stories on their base game, every other footage route · off: `ops/cadence.json` "footage_exact_game": false.
- 2026-12-10 · Anniversaries are not ages (server fix, Production 1) · added: `buildgate.person_story` ignores an
  anniversary phrase («بمرور 30 عامًا على …», «منذ 20 سنة», «الذكرى 25») before reading an age as a person story ·
  unchanged: every real age («عمرها 103 أعوام») still makes a person story · off: remove the ANNIVERSARY pass in
  `templates/buildgate.py` person_story.
- 2026-12-10 · Nintendo store video files as slip footage (server fix, Production 1) · added: `templates/footage.py`
  accepts a direct assets.nintendo.com/video/upload/...mp4 file (the copy the Nintendo store page plays), like the IGN
  file of the same day · unchanged: every other footage host and check · off: remove 'assets.nintendo.com' from
  `footage.HOSTS`.
- 2026-12-10 · Platform change watch (Mohammad) · added: the Claude changelog (claude.com/changelog/rss.xml) as a
  system feed in `ops/backoffice/watch/sources.yaml` `system`, read only by the keeper
  (`ops/backoffice/keeper/platformwatch.py`, every keeper pass); a new entry about scheduled tasks, connectors,
  artifacts, Claude Code, models, usage or limits becomes one fyi card in the inbox (keeper/inbox.json) with its date,
  text and one line on what it could affect in our setup; first pass is a baseline (no cards) · unchanged: the news
  watch, digest and story list (the watch never reads `system`; no entry becomes a story) · off: `ops/cadence.json`
  "platform_watch": false.
- 2026-12-10 · This changelog (Mohammad) · added: `ops/CHANGELOG.md`, one line per system change in the same commit ·
  unchanged: `docs/history.md` keeps the full dated record · off: none (a record, not a check).
- 2026-12-10 · Slip footage credit (server fix, Production 1) · added: `slip.footage_credit` writes the footage owner in
  Latin alone when it is the story's game or platform (Xbox console story on Xbox Game Studios footage) · unchanged:
  the arabic_game_name stop; every other credit keeps «Arabic (Latin)» · off: revert the block in
  `templates/slip.py` footage_credit.
- 2026-12-10 · Full trailer, the 2x cap, the sound label from the render (Mohammad, after KOTOR leak v1) · added:
  job key "full_trailer" (`templates/fulltrailer.py`, first in `render_job.run`): the whole video in order, its own
  sound with a loudness pass only, band layout, at most 1.5x; footage past 2x takes the band layout (`opener.band_frame`,
  `render_job`); post labels from qc.json "sound" (`serverpost.py labels <job>`) · unchanged: the four hard stops, every
  other job's path · off: leave "full_trailer" out of a job; `opener.MAX_FOOTAGE_FILL`.
- 2026-12-10 · Quick-post image, watermark and strip (Mohammad) · added: `quick-image.yml` with `templates/quickmark.py`
  (official image, watermark on the picture, source strip below); label lane:quick, left out of the Reel duplicate
  gate and counted apart in cadence · unchanged: Reels, templates, the hourly Reel task; an unmarked image is never
  posted · off: `ops/cadence.json` "quick_watermark": false (text only).

## Same game, different fact (Mohammad, 11 Dec 2026)
The Publer gate (templates/publercheck.py) holds a Reel only when the game and the news fact are the same; the game's own names and company or outlet names never count as the fact; same game, another fact passes as a follow-up (label followup). Replay: GOTY GTA VI, Iraq ban, GTA VI Online summer 2027, Cyberpunk Night City Stories pass; Stranger Than Heaven final trailer stays held. Off switch: restore similarity/topic_terms in publercheck.py from the commit before this one.
- 2026-12-11: render_job.game_footage skips a job with "game_footage": false (a list built on stills checked by eye; the Game Awards winners and announcements Reels failed when added trailers overran the credit). Unchanged: every job without the key. Off: remove the key.
- 2026-12-11: Weekend rollout Block 1, A (foundation). Added: templates/stations.py (the per-story station record: "stations" and "stations_log" in the story file, `line()` for the dashboard field "stations"; the daily count by cause against the 10 Dec baseline, newsroom/stopcount/<date>.json); ops/replay-set.json built by ops/replay/build_set.py (16 stopped stories of 10 Dec found in the records, the last 60 published Reels, 10 named cases pinned to their render commits; the 11 word-list sentences are not in the repository); ops/replay/run.py (replays one station offline, report in ops/replay/results/<station>.json); ops/cadence.json "stations" (all five off) and "station_budget_min". Unchanged: every existing check and refusal, the four hard stops, labels written from the render (serverpost.labels_for, already live since 10 Dec). Switch: ops/cadence.json "stations".
- 2026-12-11: Weekend rollout Block 1, D (duplicate station). Confirmed live since 11 Dec: strict match on game AND news fact (publercheck.verdict), a new fact passes as a follow-up with the earlier post named (D2), lane:quick posts never block a Reel (reels_only, D3). Added: templates/station_duplicate.py (replays each case against the posts the records held at its first sighting, or a published Reel just before its own slot) and publercheck.station_record (the station line in the story's record; it never changes a verdict). Replay: Iraq ban, GTA VI Online summer 2027, Cyberpunk Night City Stories and GOTY pass; the Stranger Than Heaven control stays held; a Reel after its own quick post passes; none of the last 60 published Reels comes back; EA Savvy merger is not on file. Unchanged: every verdict. Switch: ops/cadence.json stations.duplicate (record only; off until assets and text fit are on).
- 2026-12-11 · Station B, assets (Mohammad, Weekend rollout Block 1, B1 to B8) · added: `templates/station_assets.py` (primary page images, exact game folded under the station, hero names are not games, kept art of another game skipped, clean workspace `.src` stamp, no image twice, list beats paired, the news on the cover and first shot, 2x cap in the band and on split covers, stand-in note and caption line; `replay_case` for ops/replay/run.py), `exactgame.new_game_pick`, test_station_assets.py · unchanged: every existing check, the four hard stops, rule 10, main's behaviour with the switch off (render_job check on the last 10 jobs identical) · switch: ops/cadence.json "stations": {"assets": false} (off); "footage_exact_game" now acts only with it; "assets_b5_wait": true makes a new character or DLC without its own picture wait as a Reel
- 2026-12-11: Weekend rollout Block 1, C (text fit station). Added: templates/textfit.py (C1 re-break, shorten by rule, smaller block; C2 no line on a Latin word; C3 whole clauses, no fragment, no cut inside a name or Latin run; C4 never empties or refuses, fallback recorded), run first in autofix.text and in slip.autofix and slip.build, stamped with stations.stamp; linecut.merge_job skips lines the station marked fitted while the switch is on; ops/replay/run.py group "fixture" (ops/replay/textfit-fixture.json) and a jobs/live fallback for a case's job; templates/test_textfit.py. Unchanged: every existing check and refusal, the four hard stops, main's behaviour with the switch off. Switch: ops/cadence.json "stations" "text_fit" (off).
- 2026-12-11: assets station switched ON (ops/cadence.json stations.assets true, assets_b5_wait true as ordered: a new character, collaboration or DLC with no official picture of its own goes out as a quick post and waits as a Reel). Replay: named 8 of 8, published 60 no regressions; render replay of the last 10 jobs with it on: 10 of 10 (the announcements roundup timed out once at 15 min on a GitHub runner, then rendered in 535 s with it on and 664 s with it off). Off: stations.assets false.
- 2026-12-11: buildgate.person_story returns False when a story or job sets "subject_person": false (a game's characters named in the spoken text, Ghost Haunting: «الطفلة جيجي ... جدّها», read as a person story and stopped the slip). Unchanged: every story without that key. Off: remove the key.
- 2026-12-11: slip.job_from and the story file carry "subject_person": false from the slip (the render's own person check had stopped Ghost Haunting after the buildgate opt-out). Unchanged: slips without the key. Off: remove the two lines in slip.py.
