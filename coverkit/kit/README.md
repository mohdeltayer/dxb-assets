# Arabic Reel Cover Production System v1.3

Start here for local use. See CLAUDE_HANDOFF.md for integration, APPROVAL.md for the independent trust contract, AUDIT.md for tested limits and CHANGES.md for the eleven decisions. Geometry stays at v1.0. No posting client is included.

## Install and verify

Linux baseline: Python 3.13–3.14, Node 20–22, Pillow with RAQM, the pinned requirements, and ffmpeg + ffprobe with H.264 decoding and libx264 encoding on PATH. Use the tested endpoint combinations in AUDIT.md. The replay memory counter assumes Linux. Run in the extracted handoff directory.

    sha256sum -c SHA256SUMS
    python -m venv .venv
    . .venv/bin/activate
    python -m pip install -r requirements.txt
    sh check.sh

No GPU, model download, API key or connected account is needed at runtime. Use a private, UTF-8, non-optimised Python worker (not python -O). Capture stdout JSON and process exit status. 0 = stage passed; 1 = BLOCK; 2 = ERROR; 3 = REVIEW. Missing JSON, exceptions and timeouts never advance a job. The batch command reports individual decisions inside its CSV.

## A. Fit before artwork

    python fit.py 'بطلة جديدة' 'تنضم إلى الفريق'
    python fit.py 'حفل The Game Awards' 'يسجّل 5.77 مليون مشاهد'
    python fit.py --badges channel-badges.json
    python fit.py --font /licensed/Dubai-Bold.ttf 'ريميك KOTOR' 'يعتمد القتال المباشر'
    python fit.py --font /licensed/Dubai-Bold.ttf --badges channel-badges.json

The second command intentionally exits 1. Run before image search, cropping, or full rendering. Measure visible joined ink, not a string length or advance width. Exact two lines; one shared size, first fit in 112/108/104/100/96. Each must fit 952 × 164. On failure fitSize is null, measuredAt is 96 and overflowX/overflowY give each line's excess pixels. Rewrite, check meaning and rerun. Never shrink below 96: the 130 px tile already scales it to about 11.6 px nominal. A third line violates the fixed boxes and approaches the counter. Never horizontally squash, remove an essential qualifier or truncate a title. Aim for 3–6 words; 7–9 are allowed if they fit. Other counts require review. Both lines must begin with an Arabic word, never a digit, bracket or Latin name. No opening question. The code tests the initial letter and common question forms, not grammar.

### Arabic copy desk

- Keep games, series, characters and platforms in exact publisher Latin spelling. Write companies and people in Arabic with Latin in parentheses at first mention. Never lead a line with the parenthesis. Preserve title boundaries and qualifiers; if it will not fit, seek another accurate construction or hold. Apply this to body copy too. The independent copy station verifies names and meaning.
- A short form such as KOTOR is allowed only if it is established for that exact title, unambiguous, approved in the desk glossary and used or supported by the source. Never invent initials. If two names still do not fit, rewrite around the verified relation or hold. Do not imply a release, a sequel or a collaboration from a rumour.
- Keep «5.77 مليون مشاهد» together, including decimal, multiplier and unit. Do not substitute views for viewers, remove a price currency or round for layout. Use balanced U+2066 / U+2069 around each mixed Latin run where needed, and measure the exact same strings used in the job. Check that digits, punctuation and Latin order appear correctly at thumbnail size.
- Treat the 40 layout patterns as drafting prompts. The certainty ladder is رسمي / تقرير / تسريب / شائعة. A single-outlet report is not official. If a single badge would hide uncertainty, choose the certainty badge over a topic chip, and keep necessary attribution in copy. These are editorial rules, not fact verification by software.

Hook audit: python audit_hooks.py headline_fit.csv cover_detection.csv new.csv [licensed-font-path]. Use a new filename. The CSV preserves original wording. REVIEW_BREAK is only a proposed word boundary; reject awkward or semantically unsafe breaks. Examples from the submitted hooks, not verified news: «شخصيات Shrek / تصل إلى Minecraft» and «ست ألعاب / في Game Pass يناير». No automatic replacement. Check numeric units, names, claims, line breaks and the small preview again.

## B. Compose and check

    node validate-cover.cjs arabic-reel-cover-layouts.json
    python compose.py examples/local.json new-proof.png
    python preflight.py examples/local.json --out qa-local

The explicit output of compose.py must be a fresh path. For a real job make it the path referenced in job.still. The example preflight reads the bundled local.png, not new-proof.png. Do not bind the expected text to OCR of the finished cover. Freeze the approved inputs before composition.

New job template (paths relative to job file; change the IDs, copy and files):

    {
      "storyId":"news-001", "generatorSession":"actual-scheduler-session-id",
      "risk":"routine", "layout":"solo", "layoutFile":"../arabic-reel-cover-layouts.json",
      "lines":["بطلة جديدة","تنضم إلى الفريق"], "fontPx":112,
      "plate":"raw.png", "logo":"mark.png", "still":"cover.png",
      "badgeTable":"../channel-badges.json",
      "badge":{"text":"جديد","background":"#28B6F6","foreground":"#141332"},
      "shading":"local"
    }

Use solo, duo (right first) or scene. Validate coordinates in locked mode. Grid is x=[0,1080), y=[240,1680), boxes are x,y,width,height, logo anchor (64,480), right ink boundary 1016 exclusive. All exclusions unchanged. Supply raw cropped RGB static 1080 × 1920 PNG without text or overlays, orientation normal, no alpha. Do not darken twice. Local is the default for storyId jobs. The old three fixtures have pre-shaded plates, legacy mode and the old badges.json, solely for backward compatibility. Never treat example IDs, assets or approvals as production inputs.

- Font: set fontPath in the job and --font at fit time. Omit for Noto Sans Arabic 900. Use a licensed static Dubai Bold file on the host, never distribute it. Compose and preflight load actual bytes, check cmap, shape, measure badge and lines, reconstruct pixels and bind the font digest. A replacement font invalidates prior approval. Do not edit the locked Noto fallback metadata in the layout. Arbitrary variable fonts use their default instance; export an authorised static Bold face or use the bundled Noto instance.
- Badge table: channel-badges.json maps the 16 labels including دليل to [background,foreground]. Validate the whole selected table with the active font at startup. All labels must fit 280 × 64 at 40 px, opaque colours ≥4.5:1. No pink/magenta; a saturated hue exclusion complements manual brand review. The long anniversary label uses a native Noto 800/62 width instance at 40 px when necessary, not a stretched bitmap. A different static font that fails must use an approved revised table or another authorised face. Never silently shrink or substitute. badges.json retains the v1.1 compatibility table.
- Logo: a 400 × 400 upright RGB JPEG (preserve its full square, no invented transparency) or a square RGBA mark of 64–4096 px is reduced to 64 × 64, left-aligned at x=64, y=480, ending before x=128. The remaining 48 px stay transparent. Existing 112 × 64 canvases also work. The alpha ≥192 threshold on at least 128 pixels after resize is a near-empty guard (3.125% of a square), not proof of legibility. Check the real circular mark manually at phone size.
- Shading: minimum uses a 944–1080 ramp, then the smallest whole-percent uniform darkening that passes both lines. Local uses that same minimum behind the ink rectangles only with a soft 90 px horizontal and 58 px vertical fade. Both can be zero. Search checks p05 ≥4.5:1 for white text over pixels with mask alpha ≥230. Recompute and compare actual RGB pixels exactly before encoding. See examples/minimum.png and examples/local.png from the same daylight.png, plus reports/Minimum-vs-Local.png, minimum on the left.
- Subjects: YuNet on CPU at 900 × 1600, only scores ≥.80 and boxes ≥64 px on both master dimensions are usable. Lower scores down to .60 are diagnostics only, never anchors. The size filter is provisional. If zero usable faces, art.py uses colour distance from the border and local Lab contrast, scores connected regions by contrast, fill and separation from competitors and returns box coordinates in the master canvas. Require ≥.78 for every expected region and full containment in the locked zone, right first. The score is a heuristic, not probability or game recognition. On weak, multiple conflicting or absent results, do not silently centre or switch layout. An independent viewer may supply verified boxes as specified in APPROVAL.md. A pre-existing scene approvedDetail remains binding and must match the raw plate hash. Unexpected faces, wrong counts and uncertainty are not permission to ignore hard collisions.
- Output: the diagnostic directory includes regions.png, mismatch.png and 120/130/150 px grid crops. Review logo, text, subject identity and semantic relevance independently. A static pixel match alone cannot validate those.

## C. Cover release and Buffer delivery

    python release.py job.json receipt.json REVISION unused-cover.png --authority trusted-record.json > release.json
    # Only after validating release.json and current authority may the video worker render.
    python delivery.py release.json final.mp4 --offset 0 > delivery.json

See APPROVAL.md. The caller must verify current job/receipt, revision, authority, cover path and digest. Replace the existing first second with the released PNG (frames 0–29 at CFR 30); never prepend an extra second. Normal content starts at frame 30. Preserve the established voice, music and caption timeline. No fades over the hold. Keep 1080 × 1920 H.264 High, yuv420p, CRF 18 medium, AAC-LC stereo 48 kHz. Retain the full-width 16:9 trailer with headline above, lines below and the same clip blurred and dimmed behind. Do not stretch or centre-crop the body. Set Instagram assets[].video.metadata.thumbnailOffset to integer 0 ms; omit for X and Threads. A missing field is not zero. Do not publish to test.

The released PNG remains exact before encoding. delivery.py checks presentation timestamps to 0.1 ms, decodes all 30 held frames including the one at the selected offset (frame 0 at 0 ms), and checks the decoded RGB values. Whole frame mean absolute channel difference ≤6/255 and ≤1.5% of pixels with mean channel difference >40. Each of logo, badge, subjects and both lines must separately have mean ≤10 and fraction ≤4%. Both thresholds must pass on every held frame. Thresholds are initial desk settings, not perceptual guarantees. Bind delivery.json to the exact final MP4 digest, revision, cover digest and offset at enqueue. Never permit a changed or failed MP4 to reach Buffer. Check audio, duration, caption sync, final independent viewing and rights separately.

Playback exception: the newsroom measured x=96–910 and y=285–1480. The profile-first still deliberately keeps the original layout. Up to 32 px of logo and 106 px of headline/badge may be outside that playback area for 1.0 s. Do not rely on the intro for the only occurrence of a claim, attribution, warning or brand. Repeat key information in the first normal shot within the playback bounds, including subtitles. Do not extend this exception into the body; if even brief obstruction is unacceptable, hold for a separately approved template rather than shifting coordinates here.

## D. Corrections and historical replay

In corrections.run(db, storyId, jobDirectory, callback), use a persistent SQLite file outside every disposable job directory. Supply one stable newsroom ID across all revisions, retries and workers. The initial build does not count. Callback(step,n) executes the actual approved edit, rechecks it and returns PASS, RETRY, REVIEW or ERROR. Steps: 1 reposition, 2 approved alternate, 3 approved alternate layout or shorter verified lines. An atomic reservation consumes the slot before work. PASS means corrected, not released. REVIEW/ERROR stop. RETRY after the third quarantines only that story. For a crashed worker revoke its lease and call recover(db,storyId,n); it never refunds the attempt. A live concurrent caller sees inflight. Do not delete the DB on restart. Use a transactional shared store for multi-host deployments.

    python shadow.py sample-replay run.csv
    python shadow.py /archive/input first.csv --work /archive/checks
    python shadow.py /archive/input verified.csv --work /archive/checks --authority-dir /trusted/replay

Each top-level JSON sidecar pairs with stem.png or its own plate path. Example: {"layout":"solo","lines":["بطلة جديدة","تنضم إلى الفريق"],"badge":"جديد"}. Use only story sidecars in this directory. Add logo, fontPath, badgeTable, shading or approvedDetail if appropriate. For up to three pre-approved replay variants, supply corrections as an ordered array of overrides: [{"plate":"reframed.png"},{"plate":"alternative.png"},{"layout":"scene","plate":"scene.png","lines":["...","..."]}]. Each override is relative to the original. No synthetic alternatives are invented. Counts exclude the initial attempt. Skip creating output within the input folder.

Default run uses temporary storage and a placeholder mark if omitted. It reports TECHNICAL_PASS, not editorial approval. --work retains staged jobs and reports. For a complete chain supply real logo, storyId, generatorSession and risk; prepare trusted current records in /trusted/replay/STEM/{authority.json,receipt.json,revision.txt}. Optional final.mp4 in that directory is checked after release; otherwise only a 33-frame H.264 test probe is encoded after release. No signed-off evidence means no release or encode. Use immutable paths for both runs, and stage the final corrected candidate as its own fixed sidecar before requesting approval; replay never resets an exhausted retry budget. No post is scheduled.

Rows include item, layout, faces_found, verdict, attempts, fit_size, seconds, peak_mib, stage and reason. Blank fields mean not reached. Seconds include process startup. Peak MiB is max Linux high-water RSS of worker or largest child, not aggregate simultaneous memory. Each row is isolated, errors do not stop the batch. Inspect all rows, not just the batch exit code. The CSV uses UTF-8 BOM. Use a new output file per run.

## Licensing

YuNet March 2023 (MIT): https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet . Noto Sans Arabic (OFL): https://github.com/google/fonts/tree/main/ofl/notosansarabic . See bundled notices. The new subject heuristic is MIT (SUBJECT-LICENSE.txt) and has no trained weights. It uses the already installed NumPy and OpenCV CPU primitives. Dubai is not bundled. Preserve dependency notices and follow the newsroom's own font and artwork licences.
