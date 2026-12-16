"""Build the shadow replay input (cover kit v1.3, step 9): one sidecar and one clean full-size plate per historical story.

Plates are rebuilt from each story's official art, never from a finished Reel: the game's kept key art
(templates/assets/game-art.json), else its Steam library art (portrait capsule, then hero), cropped to 1080 x 1920 with
the existing cropper (templates/opener.fill_crop) at the kept focus. The cover lines are the story's own approved cover
text through the cover_hook step (coverhook.py, first try). The layout comes from the kit's own detector on the plate:
YuNet faces scored >= .80 and >= 64 px: none -> scene, one -> solo, two or more -> duo. Corrections, in the kit's order,
are only pre-approved variants: 1 the same art re-aimed, 2 the game's other official art, 3 the story's approved
shorter hook (hook_short) or, without one, the scene layout. The real play mark (templates/digi-mark.jpg) is the logo.
No post is made and nothing is scheduled.
"""
import io
import json
import shutil
import sys
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / 'templates'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import coverhook  # noqa: E402
from fit import Type  # noqa: E402

BADGES = json.loads((REPO / 'coverkit/kit/channel-badges.json').read_text())
CHIP = {'موعد الإصدار': 'جديد', 'فعالية': 'جديد', 'رأي': 'تقرير', None: 'جديد'}


def fetch(url, timeout=20):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    return urllib.request.urlopen(req, timeout=timeout).read()


IMG = ('.jpg', '.jpeg', '.png', '.webp')


def job_images(j):
    """Official stills already in the job (footage items and story_image), in the job's own order."""
    out = []
    for it in (j.get('footage') or []):
        u = it.get('url') if isinstance(it, dict) else None
        if isinstance(u, str) and u.lower().split('?')[0].endswith(IMG) and 'steamstatic' not in u:
            out.append((u, 0.5))
    if isinstance(j.get('story_image'), str):
        out.insert(0, (j['story_image'], 0.5))
    return out


def art_urls(game, keep, j=None):
    out = []
    for e in keep.get(game.strip().lower(), []):
        if e.get('kind') in ('keyart', 'cover', 'story') and e.get('url', '').lower().split('?')[0].endswith(('.jpg', '.jpeg', '.png', '.webp')):
            out.append((e['url'], e.get('focus') if isinstance(e.get('focus'), (int, float)) else 0.5))
    for u in job_images(j or {}):
        if len(out) >= 2:
            break
        if u[0] not in [x for x, _ in out]:
            out.append(u)
    if len(out) < 2:
        import opener
        app = opener.steam_app(game)
        if app:
            a = opener.steam_art(app)
            for k in ('portrait', 'hero'):
                if a.get(k) and a[k] not in [u for u, _ in out]:
                    out.append((a[k], 0.5))
    return out


def plate(url, focus, out):
    from PIL import Image, ImageOps
    import opener
    im = ImageOps.exif_transpose(Image.open(io.BytesIO(fetch(url)))).convert('RGB')
    if im.width < 300 or im.height < 300:
        raise ValueError('art too small')
    crop, k = opener.fill_crop(im, min(max(float(focus), 0.0), 1.0), 1080, 1920)
    crop.save(out)
    return {'src_w': im.width, 'src_h': im.height, 'scale': round(k, 3)}


def faces(png, net):
    import cv2 as cv
    img = cv.resize(cv.imread(str(png)), (900, 1600))
    net.setInputSize((900, 1600))
    _, f = net.detect(img)
    n = 0
    for r in (f if f is not None else []):
        if r[-1] >= 0.80 and r[2] * 1080 / 900 >= 64 and r[3] * 1920 / 1600 >= 64:
            n += 1
    return n


def build(outdir, limit=300):
    import cv2 as cv
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    shutil.copy(REPO / 'templates/digi-mark.jpg', outdir / 'mark.jpg')
    keep = json.loads((REPO / 'templates/assets/game-art.json').read_text())
    net = cv.FaceDetectorYN.create(str(REPO / 'coverkit/kit/yunet.onnx'), '', (900, 1600), 0.6)
    import os
    cover_font = os.environ.get('COVER_FONT')   # the licensed face on the runner (read-only temp file), else bundled Noto
    font = Type(cover_font) if cover_font else Type()
    jobs = []
    for p in (REPO / 'jobs/done').glob('*.json'):
        try:
            j = json.loads(p.read_text())
        except ValueError:
            continue
        if isinstance(j, dict) and (j.get('game') or '').strip():
            jobs.append((p.stat().st_mtime, p, j))
    jobs.sort(key=lambda t: t[0], reverse=True)
    seen, made, skipped = set(), [], []
    for _, p, j in jobs:
        if len(made) >= limit:
            break
        story = (j.get('story') or p.stem).split('/')[-1]
        base = p.stem.rsplit('-v', 1)[0] if p.stem.rsplit('-v', 1)[-1].isdigit() else p.stem
        if base in seen:
            continue
        seen.add(base)
        game = j['game'].strip()
        try:
            urls = art_urls(game, keep, j)
            if not urls:
                raise ValueError('no official art found')
            meta = plate(urls[0][0], urls[0][1], outdir / f'{base}.png')
        except Exception as e:   # noqa: BLE001
            skipped.append({'item': base, 'game': game, 'why': f'{type(e).__name__}: {e}'[:120]})
            continue
        n = faces(outdir / f'{base}.png', net)
        layout = 'scene' if n == 0 else 'solo' if n == 1 else 'duo'
        hook = coverhook.run(j, font)
        lines = hook.get('lines') or (coverhook.story_lines(j)[0] + ['', ''])[:2]
        chip = j.get('chip') or j.get('label')
        badge = chip if chip in BADGES else CHIP.get(chip, 'جديد')
        corr = []
        alt_focus = 0.25 if (urls[0][1] or 0.5) >= 0.5 else 0.75
        try:
            plate(urls[0][0], alt_focus, outdir / f'{base}--reaim.png')
            corr.append({'plate': f'{base}--reaim.png'})
        except Exception:   # noqa: BLE001
            pass
        if len(urls) > 1:
            try:
                plate(urls[1][0], urls[1][1], outdir / f'{base}--alt.png')
                corr.append({'plate': f'{base}--alt.png'})
            except Exception:   # noqa: BLE001
                pass
        short = coverhook.run({'hook': j.get('hook_short')}, font) if j.get('hook_short') else None
        if short and short.get('lines') and short['lines'] != lines:
            corr.append({'lines': short['lines']})
        elif layout != 'scene':
            corr.append({'layout': 'scene'})
        corr = corr[:3]
        side = {'storyId': story, 'layout': layout, 'lines': lines, 'badge': badge, 'logo': 'mark.jpg',
                'risk': 'routine', 'generatorSession': 'shadow-replay', 'corrections': corr}
        if cover_font:
            side['fontPath'] = cover_font
        (outdir / f'{base}.json').write_text(json.dumps(side, ensure_ascii=False))
        made.append({'item': base, 'story': story, 'game': game, 'genre': j.get('genre'), 'faces': n, 'layout': layout,
                     'hook_first_try': hook.get('status'), 'hook_reason': hook.get('reason'), 'art': urls[0][0],
                     'published_reel': j.get('out'), 'chip': chip, **meta})
    meta_dir = outdir.parent
    (meta_dir / 'replay-index.json').write_text(json.dumps({'made': made, 'skipped': skipped}, ensure_ascii=False, indent=1))
    return made, skipped


if __name__ == '__main__':
    m, s = build(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 300)
    print(len(m), 'built;', len(s), 'skipped')
