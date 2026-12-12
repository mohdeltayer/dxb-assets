# Work order, Sat 12 Dec 23:27 Dubai

Production 2: execute this work order top to bottom. Clear the alarms first, then pick up what the last run left unfinished, then the orders (T0 first), then the handoffs oldest first, then the scout (fresh digest with the forced refspec; carried leads first), then fill the next slot under the caps. Report each item on the board with evidence: "wo <generated_at> item <n>: <outcome> (evidence)".

Posts read from: commitments, format ledger, submissions and published logs (no server Publer read).

## 1. Alarms to clear first
1. ALARM slip: 2026-12-10-wow-forever-raid-harder-than-expected-pc-gamer on the desk 2715 min, not built: dispatched, waiting for slip.yml. Clears with: the writer fixes the slip and pushes it (the server picks it up), or adds "dropped": "<reason>".
2. ALARM slip: 2026-12-11-hollow-knight-silksong-sea-of-sorrow-out-now-steam on the desk 1455 min, not built: in the continuous line (newsroom/line/stories). Clears with: the writer fixes the slip and pushes it (the server picks it up), or adds "dropped": "<reason>".
3. ALARM slip: 2026-12-12-ff7-revelation-battle-for-the-planet-trailer on the desk 975 min, not built: trailer news: the footage found is «1st_Trailer_16x9_Steam_Storefront_USA_ESRB-RP_v2», not the trailer the story is about (ff7). Trailer news shows that trailer. Clears with: the writer fixes the slip and pushes it (the server picks it up), or adds "dropped": "<reason>".
4. ALARM cover-fallback: mega-man-dual-override-release-date-dec-16-broadcast-capcom (2026-12-11T19:34Z): cover from key art; why: frames:. Clears with: look at the cover; the alarm drops after 24 hours.
5. ALARM cover-fallback: until-dawn-2-music-blanck-mass-ella-boh-playstation-blog (2026-12-12T09:12Z): cover from key art; why: frames:. Clears with: look at the cover; the alarm drops after 24 hours.
6. ALARM cover-fallback: witcher-4-lady-gaga-mocap-video-ign-me (2026-12-12T13:00Z): cover from best frame; why: frames: face under our text; figure cut by the edge; figure under our text | key art: 4 found, none sharp with the hook off faces | logo: none found. Clears with: look at the cover; the alarm drops after 24 hours.
7. ALARM serverpost-ready: schedule marathon-march-2027-6v6-deathmatch-skill-trees-bungie at Sat 12 Dec 23:15 Dubai through the Publer connector: instagram Sat 12 Dec 23:15 Dubai; x Sat 12 Dec 23:15 Dubai; threads Sat 12 Dec 23:15 Dubai (texts and labels in the story file; no director verdict 24 min after the render; the server checks passed; slot from the records (no Publer read on the server); check Publer first (scheduled and the last 48 hours published, publercheck.py), schedule through the Publer connector at the slot with the labels (each network at its time in "networks"; X and Threads with the story's reel_x and reel_threads when a quick post went out), then serverpost.py scheduled); first run publercheck.py gate <story> --stage schedule on a fresh read of the scheduled posts and 2 days of published ones: a stop or offer means it is already there. Clears with: serverpost.py scheduled <story> --slot <ISO> after the submit reads complete.

## 1a. Notes (not alarms; act when the story allows)
- caps: post Sat 12 Dec 20:30 Dubai (scheduled, showcase, news) is outside the caps: third showcase in a row. Clears with: move or replace the post if it is still scheduled; if it went out, say why on the board.
- caps: post Sat 12 Dec 20:30 Dubai (scheduled, showcase, news) is outside the caps: showcase 12 times on Dubai day 2026-12-12 (at most 4). Clears with: move or replace the post if it is still scheduled; if it went out, say why on the board.
- caps: post Sat 12 Dec 22:30 Dubai (scheduled, showcase, news) is outside the caps: third showcase in a row. Clears with: move or replace the post if it is still scheduled; if it went out, say why on the board.
- caps: post Sat 12 Dec 22:30 Dubai (scheduled, showcase, news) is outside the caps: showcase 13 times on Dubai day 2026-12-12 (at most 4). Clears with: move or replace the post if it is still scheduled; if it went out, say why on the board.
- mirror: inbox mirror export is 278 min old (desk/mirror.json Sat 12 Dec 18:48 Dubai). Clears with: Production 1: run the inbox mirror task.
- publer: keeper coverage stale: no Publer read in 15 min (the server sent no Publer read; server pass Sat 12 Dec 23:27 Dubai). Clears with: Production 1: check dxb-keeper.timer and /etc/dxb-keeper/publer.key on dxb-render-1 (backoffice-install keeper).

## 1b. Unfinished from the last run (pick up first)
none

## 2. Mohammad's orders (T0 first)
none

## 3. Open handoffs to Production 2 (oldest first)
none

## 4. Digest and the scout
8. Digest head: seq 1661 at Sat 12 Dec 22:52 Dubai, 35 min old. Read it with git fetch -q origin +watch-digest:refs/remotes/origin/watch-digest and print "digest seq read: N (branch head N)".
9. Scout first (Haiku, at most five leads, rejection reasons: no_source, denied, harmful_or_out_of_scope, duplicate). The orders and handoffs above are not scout leads to judge: build them from the source they name. Coverage over caution (r4): search for each story itself (a web search, the outlet it came from, the press wires); a credible outlet is a source (تقرير), an official video or press release a primary; no_source only after that search, confirmed by the editor. Carried from no recent run: no leads carried
   - scout verdict lines: not read on the server (no server read)

## 5. Next slot
10. next slot: due by Sat 12 Dec 23:30 Dubai (covered until 22:30); earliest 23:27 under the spacing

## 6. Caps
11. Evergreen: allowed; by day evergreen only fills a gap no news can fill, after a logged news search beyond the digest.
12. Numbers: allowed.
13. Card-led window: 0 of the last 5 card-led (at most 2 in 6); last templates showcase, showcase, showcase.

## 7. Last five renders, minutes per stage (for information)
none read

## 7b. Fallback covers, last 24 hours: 3 (key art 2, designed 0)
- Fri 11 Dec 23:34 Dubai mega-man-dual-override-release-date-dec-16-broadcast-capcom: key art
- Sat 12 Dec 13:12 Dubai until-dawn-2-music-blanck-mass-ella-boh-playstation-blog: key art
- Sat 12 Dec 17:00 Dubai witcher-4-lady-gaga-mocap-video-ign-me: best frame

## 8. Names to review (written in Latin on screen; add an Arabic form to newsroom/names-ar.md)
- Techland (2026-12-10-call-of-juarez-gunslinger-free-steam-until-dec-11)
- Cygames (2026-12-10-cygames-aws-migration-data-leak-denfaminicogamer)
- LEVEL-5 (2026-12-10-professor-layton-new-world-of-steam-500k-level5)
- Hazelight Studios (2026-12-11-it-takes-another-two-announced-2028-hazelight-games-press)
- Denfaminico Gamer (2026-12-12-warframe-tau-189k-steam-peak-denfaminico)
