# v1.3 audit | 16 December 2026

**Reference kit: passed locally. Unattended live deployment: not established.** This is an implementation self-audit, not a certificate or newsroom acceptance. The manifest lists the payload except SHA256SUMS itself. No live publication or configuration changes.

## Test evidence

| Linux stack | Geometry | Visual | Legacy release | v1.2 updated | v1.3 | Result |
|---|---:|---:|---:|---:|---:|---|
| CPython 3.13.16 / Node 22.24.0 | 30 | 14 | 16 | 24 | 10 | 94/94 |
| CPython 3.14.8 / Node 20.20.2 | 30 | 14 | 16 | 24 | 10 | 94/94 |

See reports/tests-py313-node22.txt and reports/tests-py314-node20.txt. The original test-cover.cjs, test_visual.py and test_release.py were not edited. Direct package pins remained unchanged. FFmpeg/ffprobe 8.0.1 were used. Target range Python 3.13–3.14 and Node 20–22; not all intermediate releases tested. The advisor's exact 3.13.18 and 22.23 stack and v1.1 timings are reported observations, not local measurements. A passing fixture here does not guarantee pixel equality on another host. Pin font bytes, wheel builds, FreeType, HarfBuzz, RAQM, FriBidi, OS and architecture; use the same image for composition and checking. Re-run all tests on deployment. No tolerance increase for pre-encode RGB mismatch.

## Measured results

The supplied headline_fit.csv contains 88 stories. Its 18 numerical successes, 65 non-fits and five input-limit errors are distinct outcomes. Noto remeasurement gives the same 18 geometric successes; two previously 112 px are now 108 px (rows 50 and 71). The 70 others include six single-line inputs, not 70 measured two-line overflows. All five old errors now have ink widths at 96 px.

28 hooks violate Arabic-first on at least one line. Only 11 pass opening and size checks unchanged. Four proposed rebreaks (rows 17, 50, 80, 87) preserve word order; 73 need copy work or another permitted solution. These are not factual approvals. No automated check proves a name, Arabic word, title boundary or attribution is correct. See reports/hook-audit.csv and reports/csv-summary.json. The figures are not Dubai results.

The 160 cover_detection.csv rows have 48 with ≥1 strong detection, 38 weak only and 74 none. Of 33 with multiple detections only 16 have ≥2 strong; 19 rows mix strong and weak. Counts predate the provisional 64 px minimum side filter. Enlarged finished 216 × 384 windows are not clean source art. No contact sheets, ground truth or raw plates were supplied for this sample. These are not recall, precision, layout selection or crop success rates.

The advisor reported 946 renders for 618 stories. The difference of 328 is not a count of failures or savings. Old reasons cannot be recovered here. No direct access to the render log, source worker, deployed switches or 60–90 days of analytics was used. Do not change cadence from this evidence.

- The three v1.1 stills and two v1.2 shading stills passed with zero unexpected pixels. The daylight pair needed 43% at the ink, with line p05 contrast 4.53 and 5.40. Full-resolution comparison inputs are examples/minimum.png and examples/local.png. Do not infer that 43% works for every picture.
- All 16 brand chips passed with the supplied Noto family; see reports/badge-metrics.json. The anniversary label is 313 px wide in the default style and 271 × 51 at 40 px using Noto's 800/62 axes. A distinct temporary static font was exercised through fit, compose and preflight. Changing back without recomposing blocked the job. No Dubai file was supplied or included.
- The non-face tests use high-contrast synthetic regions and ambiguity cases. reports/sample-replay.csv demonstrates a fit rejection, two technical passes and an ambiguous scene without the original approval. It is deliberately not a four-for-four pass. The full replay test separately exercises a trusted synthetic receipt, new output and an encoded probe. Peak memory is per-worker or largest child, not concurrent total. Timings in the CSV are local illustrative runs, not a production sizing study.
- The automated tests check separation of sessions, tampering, expiry, scope, owner-only review, 1,799 vs 1,800 seconds, exceptional hold, AI clearance, stale evidence, demo rejection, no fourth attempt, a real process exit and lease recovery. No test uses a live owner, real authority or production queue.
- FFmpeg encoded a released synthetic PNG at 30 fps and decoded all 30 held frames. A correct clip passed. A hidden badge and a corrupted last held frame failed. Offset 400 ms was rejected. These are thresholds for this reference pipeline, not a guarantee against small semantic edits or an emulation of Instagram recompression.

## Explicit limits and owner decisions

1. YuNet and saliency are not semantic recognisers. Saliency measures separated contrast, not target identity. A HUD or logo can dominate; crowded art may go to review. No claim is made that a specified share of masked, pixel-art or non-human covers will pass. Collect labelled outcomes over the actual archive, including false accepts. No 300-story run was performed.
2. Exact rendered pixels do not prove Arabic grammar, fact accuracy, certainty, direction, subject identity, art rights or readability. The two compositors share typed ink and shading helpers. Independent final viewing remains mandatory. The selected brand font and real mark must be tested locally. The 128-pixel logo check is not a contrast guarantee.
3. The receipt checker relies on a real independent, authenticated and current scheduler ledger. It does not sign records, authenticate callers, start an AI session, notify the owner, revoke leases, or prevent a privileged caller from manufacturing both files. A writable self-supplied ledger is not acceptable. Legacy library-only calls cannot authorise a production render. Silence only permits the verified report route in APPROVAL.md.
4. The reference driver reserves and counts corrections. It cannot source licensed alternative art, rewrite factual copy, supervise worker leases, or implement a distributed transaction with the live queue. Replay uses supplied variants only. Connect existing edits, lease recovery and per-story quarantine before relying on it.
5. Delivery is a file gate, not an encoder for the newsroom timeline or a Buffer client. Test actual MP4 output, voice timing, final-frame selection, offset fidelity, API parameter mapping, uploader recompression and native devices. The brief intro deliberately tolerates partial UI obstruction; the first normal shot must repeat key information within the measured safe rectangle. Check audio and the remainder of the video separately.
6. Test deployment host dependencies, two-core workload, concurrent memory, timeout handling, immutable inputs, idempotency, data retention, staging rollback and owner escalation. Never equate passing fixtures with authorisation to publish. No posting frequency, campaign rules or unrelated stations changed.

7. The ledger is an adapter, not proof of complete recording. Its checks trust actor IDs, worker readback and current revision from the caller. An uninstrumented scheduler can bypass it. Claims protect one database and canonical destination, not different story IDs for the same news, distributed sending or remote exactly-once delivery. There is no atomic handoff to Buffer. Never release an uncertain reservation automatically.
8. Synthetic 400 × 400 RGB JPEG composition passed with zero pixel mismatch; actual brand colours, corners and readability are unverified. Lock approved brand colours; do not apply the brand ban to official game art. The badge hue filter is not a comprehensive brand audit. Body composition, audio, other post formats and platform rendering remain outside the cover gate.

## Evidence and provenance

Operational inputs including the playback safe zone, Buffer limitations, permitted use of locally supplied Dubai Bold and the newsroom risk tiers come from the technical advisor's message of 16 December 2026, not independent vendor tests. The 3:4 simulation is retained from v1.1. The numerical fit thresholds, saliency score and delivery tolerances are house settings.

- Instagram cover guidance: https://www.facebook.com/help/instagram/1038071743007909
- Web grid measurement, November 2026; not a native app guarantee: https://thumbnailpeak.com/blog/instagram-reel-cover
- YuNet and terms: https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet
- Noto Sans Arabic: https://github.com/google/fonts/tree/main/ofl/notosansarabic
- New saliency code: SUBJECT-LICENSE.txt. MIT permits commercial use, with the notice retained. No new model or weights are used. Dependencies: https://opencv.org/license/ and https://numpy.org/doc/stable/license.html
