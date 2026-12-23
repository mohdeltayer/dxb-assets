#!/usr/bin/env python3
"""Step 2, quality, after the render and before scheduling (Mohammad, 8 Dec 2026). Time limit 30 seconds, target 15.
Output only: a label for the Publer posts (qc:ok, qc:check or qc:skipped), written to <base>-quality.json and to
newsroom/quality-flags.jsonl when flagged (the desk board line and the morning digest read it). It never stops, skips
or delays a Reel: past 30 seconds, or on any error, the Reel goes ahead with qc:skipped.

Numeric checks
- enlargement: the cover's (opener's job["cover_scale"]) and each body video's (1080 / source width for the full-width
  window, 1920 / source height for a full-screen crop). Ideal 1.0, accepted up to 1.5; above that the art is shown
  smaller and whole (the opener does this for key art) and the Reel is flagged.
- cover sharpness: detail lost when the cover is halved and enlarged back (mean absolute difference on 0-255); a cover
  under SHARP_MIN reads as soft.
- text size on screen: story lines, header and cover hook in the 56 to 84 px band (ideal 64), never below 56.
- lines per card or caption: 2, at most 3.

The look (a small, low-cost model): when ANTHROPIC_API_KEY is set, the cover and two body frames at phone size go to
MODEL with one question list (blurry or pixelated art, stretched or doubled art, text cut or over a face or logo, a half
sentence, empty areas, a cover that does not show the story's subject). Without a key the look is "not configured".

    python3 templates/quality.py <video.mp4> <job.json>       prints QUALITY_JSON
"""
import base64
import io
import json
import os
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)

BUDGET, TARGET = 30.0, 15.0
MAX_ENLARGE = 1.5
TEXT_MIN, TEXT_MAX, TEXT_IDEAL = 56, 84, 64
SHARP_MIN = 1.2
MODEL = 'claude-haiku-5-5'
FLAGS = os.path.join(ROOT, 'newsroom', 'quality-flags.jsonl')
LOOK = ('You check a 9:16 games-news Reel for Instagram. Image 1 is the cover, images 2 and 3 are body frames, all at '
        'phone size. The story: {story}. Answer only JSON: {{"flags": [short English notes]}}, empty when nothing is '
        'wrong. Note only these: blurry or pixelated art; stretched or doubled art; text cut off, or text over a face or '
        'a logo; a caption line that is a half sentence; large empty areas; a cover that does not show the story\'s '
        'subject.')


def _left(t0):
    return BUDGET - (time.time() - t0)


def _probe(path, entries):
    try:
        r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', entries, '-of',
                            'default=nw=1:nk=1', path], capture_output=True, text=True, timeout=5)
        return [x for x in r.stdout.split() if x]
    except Exception:                                   # noqa: BLE001
        return []


def frame(video, t, timeout=6):
    from PIL import Image
    if video.endswith('.jpg'):                 # the cover beside the Reel: ffmpeg gives no frame for -ss on a still
        return Image.open(video).convert('RGB')
    b = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.2f}', '-i', video, '-frames:v', '1', '-f', 'image2pipe',
                        '-vcodec', 'png', '-'], capture_output=True, timeout=timeout).stdout
    return Image.open(io.BytesIO(b)).convert('RGB')


def detail(im):
    """Mean absolute difference (0-255) between the picture and itself halved and enlarged back: low = soft."""
    import numpy as np
    from PIL import Image
    g = im.convert('L')
    d = g.resize((g.width // 2, g.height // 2), Image.BICUBIC).resize(g.size, Image.BICUBIC)
    return round(float(np.abs(np.asarray(g, float) - np.asarray(d, float)).mean()), 2)


def body_scales(job, upath):
    out = []
    if job.get('full_trailer') and job.get('_full_scale') is not None:   # full-trailer mode: the one scale it used
        ft = job['full_trailer']
        return [[ft.get('file') or (job.get('footage') or [{}])[0].get('file'), job['_full_scale']]]
    full = job.get('layout') == 'showcase' or job.get('showcase_fit') in ('full', 'hero')
    for it in job.get('footage') or []:
        f = os.path.join(upath or '', str(it.get('file', '')))
        if not it.get('file') or not os.path.exists(f) or it.get('kind') in ('voice', 'keyart'):
            continue
        wh = _probe(f, 'stream=width,height')
        if len(wh) < 2:
            continue
        w, h = int(wh[0]), int(wh[1])
        s = 1080 / w if full or w > h else 1920 / h
        if not full and w > h:                          # a 16:9 source cropped to fill 9:16
            s = 1920 / h
        if full and job.get('max_zoom'):                # the assets station's cap in the band (B7, 11 Dec 2026)
            s = min(s, float(job['max_zoom']))
        out.append((it['file'], round(s, 2)))
    return out


def text_sizes(job):
    import reel
    sizes = {'hook': 84}
    try:
        import opener as OP
        sizes['hook'] = OP.HOOK_SIZE
    except Exception:                                   # noqa: BLE001
        pass
    sizes['header'] = int(job.get('head_size') or 76)
    if job.get('layout') == 'showcase' or job.get('showcase_rows'):
        sizes['lines'] = int(reel.SHOW_LINE[0])
    else:
        ls = [o.get('size') for ln in job.get('lines') or [] if isinstance(ln, (list, tuple)) and len(ln) > 2
              for part in ln[2] if isinstance(part, (list, tuple)) and len(part) > 1 for o in [part[1]] if isinstance(o, dict)]
        sizes['lines'] = int(min(ls)) if ls else int(reel.SHOW_LINE[0])
    return sizes


def lines_per_card(job):
    most = 0
    for ln in job.get('lines') or []:
        if isinstance(ln, (list, tuple)) and len(ln) > 2:
            for part in ln[2]:
                if isinstance(part, (list, tuple)) and part:
                    most = max(most, str(part[0]).count('\n') + 1)
    for c in (job.get('captions') or []):
        most = max(most, str(c.get('text') if isinstance(c, dict) else c).count('\n') + 1)
    return most


def look(images, story, timeout):
    key = os.environ.get('ANTHROPIC_API_KEY')
    if not key:
        return None, 'not configured (no ANTHROPIC_API_KEY on this runner)'
    content = []
    for im in images:
        b = io.BytesIO()
        im.copy().resize((360, 640)).save(b, 'JPEG', quality=80)
        content.append({'type': 'image', 'source': {'type': 'base64', 'media_type': 'image/jpeg',
                                                    'data': base64.b64encode(b.getvalue()).decode()}})
    content.append({'type': 'text', 'text': LOOK.format(story=story[:300])})
    req = urllib.request.Request('https://api.anthropic.com/v1/messages', method='POST',
                                 data=json.dumps({'model': MODEL, 'max_tokens': 300,
                                                  'messages': [{'role': 'user', 'content': content}]}).encode(),
                                 headers={'x-api-key': key, 'anthropic-version': '2023-06-01',
                                          'content-type': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        txt = ''.join(c.get('text', '') for c in json.loads(r.read()).get('content', []))
    s, e = txt.find('{'), txt.rfind('}')
    return [str(x)[:160] for x in json.loads(txt[s:e + 1]).get('flags', [])][:6], 'ran'


def run(job, video, base=None, upath=None):
    t0 = time.time()
    rep = {'label': 'qc:skipped', 'flags': [], 'numbers': {}, 'look': None, 'secs': 0.0}
    try:
        dur = float((_probe(video, 'format=duration') or ['0'])[0] or 0) or float(
            subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', video],
                           capture_output=True, text=True, timeout=5).stdout.strip() or 0)
        cs = job.get('cover_scale')
        n = rep['numbers']
        n['cover_scale'] = cs
        if cs and cs > MAX_ENLARGE and not job.get('cover_whole'):
            rep['flags'].append(f'cover picture enlarged {cs}x (accepted up to {MAX_ENLARGE}x)')
        bs = body_scales(job, upath)
        n['body_scales'] = bs
        big = [f'{f} {s}x' for f, s in bs if s > MAX_ENLARGE]
        if big:
            rep['flags'].append('body footage enlarged past 1.5x: ' + ', '.join(big[:3]))
        thumb = os.path.splitext(video)[0] + '-thumb.jpg'   # the cover beside the Reel ("cover_in_video": false)
        ims = [frame(thumb, 0) if os.path.exists(thumb) else frame(video, 0.3), frame(video, max(1.0, dur * 0.4)), frame(video, max(1.5, dur * 0.7))]
        n['cover_detail'] = detail(ims[0])
        if n['cover_detail'] < SHARP_MIN:
            rep['flags'].append(f'cover looks soft (detail {n["cover_detail"]}, minimum {SHARP_MIN})')
        ts = text_sizes(job)
        n['text_px'] = ts
        low = [f'{k} {v}px' for k, v in ts.items() if v < TEXT_MIN]
        high = [f'{k} {v}px' for k, v in ts.items() if v > TEXT_MAX]
        if low:
            rep['flags'].append('text below 56 px: ' + ', '.join(low))
        if high:
            rep['flags'].append('text above 84 px: ' + ', '.join(high))
        lp = lines_per_card(job)
        n['lines_per_card'] = lp
        if lp > 3:
            rep['flags'].append(f'{lp} lines on one card (at most 3)')
        if _left(t0) > 6:
            try:
                story = ' '.join(str(job.get(k) or '') for k in ('game', 'headline')).replace('\n', ' ')
                fl, how = look(ims, story, timeout=min(15.0, _left(t0) - 2))
                rep['look'] = how
                if fl:
                    rep['flags'] += ['look: ' + x for x in fl]
            except Exception as e:                      # noqa: BLE001
                rep['look'] = f'failed: {type(e).__name__}'
        else:
            rep['look'] = 'no time left'
        rep['label'] = 'qc:check' if rep['flags'] else 'qc:ok'
    except Exception as e:                              # noqa: BLE001  never a stop: the Reel goes ahead
        rep['error'] = f'{type(e).__name__}: {e}'[:300]
        rep['label'] = 'qc:skipped'
    rep['secs'] = round(time.time() - t0, 1)
    if rep['secs'] > BUDGET:
        rep['label'] = 'qc:skipped'
        rep['over_budget'] = True
    if base:
        try:
            json.dump(rep, open(base + '-quality.json', 'w'), ensure_ascii=False, indent=1)
        except Exception:                               # noqa: BLE001
            pass
    print('QUALITY_JSON: ' + json.dumps(rep, ensure_ascii=False), flush=True)
    return rep


def label_for(base):
    """The label serverpost puts on the Publer posts: from <base>-quality.json, else qc:skipped."""
    p = base + '-quality.json'
    try:
        if os.path.exists(p):
            return json.load(open(p)).get('label') or 'qc:skipped'
        rel = os.path.relpath(p, ROOT)                  # a sparse checkout without cards/ (the server step): read it
        r = subprocess.run(['git', '-C', ROOT, 'show', f'HEAD:{rel}'], capture_output=True, text=True, timeout=20)
        return json.loads(r.stdout).get('label') or 'qc:skipped' if r.returncode == 0 else 'qc:skipped'
    except Exception:                                   # noqa: BLE001
        return 'qc:skipped'


def flag(qpath, job_path):
    """Appends a qc:check Reel to newsroom/quality-flags.jsonl (the render workflows' commit step; the board line and the
    morning digest read it). Nothing for qc:ok or qc:skipped."""
    rep = json.load(open(qpath))
    if rep.get('label') != 'qc:check':
        return 1
    try:
        job = json.load(open(job_path))
    except Exception:                                   # noqa: BLE001
        job = {}
    with open(FLAGS, 'a', encoding='utf-8') as f:
        f.write(json.dumps({'at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'job': job.get('name') or
                            os.path.basename(qpath).replace('-quality.json', ''), 'story': job.get('story'),
                            'flags': rep.get('flags', []), 'secs': rep.get('secs')}, ensure_ascii=False) + '\n')
    return 0


def recent(hours=24):
    """The flags of the last `hours` (the morning digest lists them)."""
    import datetime as dt
    cut = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=hours)
    out = []
    for ln in open(FLAGS, encoding='utf-8') if os.path.exists(FLAGS) else []:
        try:
            r = json.loads(ln)
            if dt.datetime.fromisoformat(r['at'].replace('Z', '+00:00')) >= cut:
                out.append(r)
        except Exception:                               # noqa: BLE001
            continue
    return out


if __name__ == '__main__':
    if sys.argv[1] == 'flag':
        flag(sys.argv[2], sys.argv[3])
        sys.exit(0)
    if sys.argv[1] == 'recent':
        for r in recent(int(sys.argv[2]) if len(sys.argv) > 2 else 24):
            print(f"{r['at'][:16]}Z {r.get('job')}: " + '; '.join(r.get('flags', [])))
        sys.exit(0)
    run(json.load(open(sys.argv[2])), sys.argv[1])
