"""Reference run of the hold and delivery checks on real published Reels (cover kit v1.3, step 7). Shadow only.

For a published Reel: rebuild its plate from the story's official art, compose the kit cover (real play mark), run
preflight, release it through the server-style authority (distinct generator, copy and cover-view sessions), then
REPLACE frames 0 to 29 of the real MP4 with the released cover in place (no extra second is added; frame 30 onward,
the audio and the timeline stay as published), encode H.264 High yuv420p CRF 18 medium at CFR 30 with the audio
copied, and run kit delivery.py on the result. The Buffer payload is built for a mock transport only.
Nothing is uploaded or scheduled.

  python deliver_real.py prepare <story-job> <reel.mp4> <workdir>     # plate, job, compose, preflight
  python deliver_real.py finish  <workdir> <receipt-decision.json>    # authority, release, hold, delivery
"""
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
KIT = REPO / 'coverkit/kit'
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(KIT))
sys.path.insert(0, str(REPO / 'templates'))
import coverhook  # noqa: E402
import replay_build as RB  # noqa: E402
import authority as A  # noqa: E402
import gate as G  # noqa: E402


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def prepare(jobfile, mp4, work):
    import cv2 as cv
    from compose import compose
    from preflight import evaluate
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    j = json.loads(Path(jobfile).read_text())
    keep = json.loads((REPO / 'templates/assets/game-art.json').read_text())
    url, focus = RB.art_urls(j['game'], keep, j)[0]
    RB.plate(url, focus, work / 'plate.png')
    net = cv.FaceDetectorYN.create(str(KIT / 'yunet.onnx'), '', (900, 1600), 0.6)
    n = RB.faces(work / 'plate.png', net)
    hook = coverhook.run(j)
    if hook['status'] != 'PASS':
        raise SystemExit(f'cover_hook blocks: {hook}')
    chip = j.get('chip') or j.get('label')
    badge = chip if chip in RB.BADGES else RB.CHIP.get(chip, 'جديد')
    a, b = RB.BADGES[badge]
    (work / 'mark.jpg').write_bytes((REPO / 'templates/digi-mark.jpg').read_bytes())
    story = j.get('story') or Path(jobfile).stem
    job = {'storyId': story, 'generatorSession': 'p1-generator-session', 'risk': 'routine',
           'layout': 'scene' if n == 0 else 'solo' if n == 1 else 'duo',
           'layoutFile': str(KIT / 'arabic-reel-cover-layouts.json'), 'lines': hook['lines'], 'fontPx': hook['fitSize'],
           'plate': 'plate.png', 'logo': 'mark.jpg', 'still': 'cover.png', 'badgeTable': str(KIT / 'channel-badges.json'),
           'badge': {'text': badge, 'background': a, 'foreground': b}, 'shading': {'band': 'minimum', 'local': 'local'}.get(os.environ.get('COVER_SHADE', 'glow'), 'glow')}
    (work / 'job.json').write_text(json.dumps(job, ensure_ascii=False, sort_keys=True))
    compose(work / 'job.json').save(work / 'cover.png')
    r = evaluate(work / 'job.json')
    (work / 'preflight.json').write_text(json.dumps(r, ensure_ascii=False))
    (work / 'source.json').write_text(json.dumps({'mp4': str(Path(mp4).resolve()), 'art': url, 'story': story}))
    print(json.dumps({'status': r['status'], 'issues': [p['code'] for p in r['issues']], 'layout': job['layout'],
                      'lines': job['lines'], 'fontPx': job['fontPx']}, ensure_ascii=False))


def hold(mp4, cover, out):
    """Frames 0-29 become the released PNG; frame 30 onward stays the published body; audio copied."""
    cmd = ['ffmpeg', '-v', 'error', '-y', '-i', str(mp4), '-loop', '1', '-framerate', '30', '-i', str(cover),
           '-filter_complex', "[0:v]fps=30,format=yuv420p[b];[1:v]format=yuv420p[c];[b][c]overlay=0:0:enable='lt(n,30)':shortest=1[v]",
           '-map', '[v]', '-map', '0:a?', '-c:v', 'libx264', '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-crf', '18',
           '-preset', 'medium', '-r', '30', '-fps_mode', 'cfr', '-c:a', 'copy', '-movflags', '+faststart', str(out)]
    subprocess.run(cmd, check=True, timeout=900)


def finish(work, decision):
    """decision: the independent viewer's JSON {decision, reviewer, cleared, subjectBoxes?, session}."""
    from release import release
    from delivery import verify
    work = Path(work)
    dec = json.loads(Path(decision).read_text())
    job = json.loads((work / 'job.json').read_text())
    pre = json.loads((work / 'preflight.json').read_text())
    src = json.loads((work / 'source.json').read_text())
    story, rev = job['storyId'], 'shadow-r1'
    auth = work / 'authority-home'   # a server-style ledger for this reference run (its own secret, outside the checkout)
    A.init(auth)
    os.environ['DXB_COVERAUTH_ALLOW_UNPROVEN'] = '1'   # reference probe only: asserted names, its own ledger
    t = time.time()
    A.sign(story, rev, 'write', job['generatorSession'], 'PASS', d=auth, now=t - 40)
    A.sign(story, rev, 'copy_fact', 'p2-copy-session', 'PASS', d=auth, now=t - 30)
    A.sign(story, rev, 'build', job['generatorSession'], 'PASS', d=auth, now=t - 20)
    A.sign(story, rev, 'cover_view', dec['session'], dec['decision'] == 'APPROVED' and 'PASS' or 'BLOCK', d=auth, now=t - 10)
    receipt = {k: None for k in ()}
    receipt = {'kind': 'independent-ai', 'decision': dec['decision'], 'reviewer': dec['session'], 'hashes': pre['hashes'],
               'viewedStill': pre['hashes']['still'], 'cleared': dec.get('cleared', {})}
    if dec.get('subjectBoxes'):
        receipt['subjectBoxes'] = dec['subjectBoxes']
    try:
        live_preview = A.record_for_release(story, rev, 'routine', dec['session'], 'x' * 64, d=auth, now=t)
    except PermissionError as e:   # the independent viewer refused: no release, no render, no delivery
        print(json.dumps({'release': 'HELD', 'why': str(e), 'viewer': dec.get('notes', '')[:300]}, ensure_ascii=False))
        return
    for k in ('storyId', 'revision', 'generatorSession', 'judgeSession', 'copySession', 'copyEvent', 'buildEvent',
              'viewEvent', 'judgePrincipal', 'risk'):
        receipt[k] = live_preview[k]
    (work / 'receipt.json').write_text(json.dumps(receipt, ensure_ascii=False))
    live = A.record_for_release(story, rev, 'routine', dec['session'], sha(work / 'receipt.json'), d=auth)
    (work / 'authority.json').write_text(json.dumps(live))
    dest = work / f'released-{int(time.time())}.png'
    rel = release(work / 'job.json', work / 'receipt.json', rev, dest, work / 'authority.json')
    (work / 'release.json').write_text(json.dumps(rel, ensure_ascii=False))
    out = {'release': {k: rel.get(k) for k in ('status', 'released', 'renderEligible')},
           'release_issues': [p['code'] for p in rel.get('issues', [])]}
    if rel.get('released') and rel.get('renderEligible'):
        final = work / 'final.mp4'
        hold(src['mp4'], rel['cover'], final)
        d = verify(rel, final, 0)
        (work / 'delivery.json').write_text(json.dumps(d))
        payload = {p: G.buffer_payload(p, 'mock-asset', 'mock text') for p in ('instagram', 'x', 'threads')}
        (work / 'buffer-payload.json').write_text(json.dumps(payload, ensure_ascii=False))
        out.update(delivery=d['status'], issues=d['issues'][:3], worst=d.get('worstMetrics'),
                   thumbnailOffset_ig=payload['instagram']['assets'][0]['video']['metadata']['thumbnailOffset'],
                   offset_on_x='thumbnailOffset' in json.dumps(payload['x']),
                   offset_on_threads='thumbnailOffset' in json.dumps(payload['threads']))
    print(json.dumps(out, ensure_ascii=False))


if __name__ == '__main__':
    if sys.argv[1] == 'prepare':
        prepare(*sys.argv[2:5])
    else:
        finish(*sys.argv[2:4])
