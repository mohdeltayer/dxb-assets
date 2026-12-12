# Roundup cards: sample Reel (12 Dec 2026)

Sample only: not live, not scheduled, never uploaded to Publer. No live template, workflow or `ops/cadence.json` is
changed; the builder only imports the live pieces.

What it is: «حصاد اليوم», six stories on one Reel, 1080x1920 at 30 fps, rendered on the HTML motion route
(HyperFrames 0.8.143 pinned as in `templates/hfinsert.py`, GSAP 3.14.2).

- Opening (2.5 s): the header (play mark, «حصاد اليوم», «السبت 12 ديسمبر 2026», the chip «رسمي») and a mosaic of the six cards.
- Six stories, 4.4 s each: the card (the official Steam screenshot whole, `object-fit: contain`, rounded, light
  shadow) with «الصورة: Steam» under it and one bold bar with the story line, one span in the house azure. The card,
  credit and bar slide in together (0.5 s), hold about 3.45 s, slide out (0.45 s). The progress line steps one place
  per story, with «القصة n من 6» under it (a visual line never opens on a digit, so the count carries «القصة»).
- Closing (2 s): the six cards small, then the end card from `templates/outro.py` (`outro.append`, flavour digest),
  exactly as live Reels add it.
- Ground: house indigo #141332, faint wave lines (indigo to azure, 16% opacity), a soft glow; no footage, no blur.
- Sound: the digest bed (`outro.evolving_bed('digest', ...)`), a soft tick from the motion kit
  (`templates/hyperframes/kit/blips.py`, kind tick) as each card lands, the body evened to -14 LUFS with a limiter;
  the end card and its jingle untouched.
- Text: every line opens on an Arabic word; Latin runs held together in `<bdi class="nb">` (`hfinsert.text`); each
  story line has its own row (breaks chosen by hand in `stories.json`), set smaller from 58 px down to 46 px only if
  it would not fit.

Files: `build.py` (builder), `stories.json` (the six lines, highlights and pictures), `out/` (the rendered Reel,
its strip, `render.json` with the wall times, and the generated composition for reference).

Run on GitHub (fonts from the private repo, commits `out/` back to the branch):

    gh api -X POST repos/mohdeltayer/dxb-assets/actions/workflows/sample-roundup-cards.yml/dispatches -f ref=sample-roundup-cards

Run locally (HF_CLI pointing at an installed `hyperframes@0.8.143`; DUBAI_FONTS holding Dubai-*.ttf; without the font
set PREVIEW_NO_OUTRO=1 to skip the end card, which needs the font):

    python3 samples/roundup-cards/build.py /tmp/roundup-out

Comparison: the same six stories in the current list template, `jobs/live/sample-roundup-list-12dec.json` (on this
branch only), rendered by `render-replay.yml` (renders without posting).
