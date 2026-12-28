"""The picture and the join of the hook-first opening (Mohammad, 25 Dec 2026, card adv-20261225-to-p1-hookfirst-default).
opener.build, safe_cover, fallback_cover, own_frame_cover and cover_still all come here while hookfirst.on().

pick() reads every official picture of the story once (faces, figures, printed text), tries every crop and every place for
the block, and keeps the best one. The picture the job names (opener.cover_at) stands whenever the block has a clear place on
it and no printed title is in view. The four conditions that sent a Reel back to the old cover are now these checks:
  - no whole, well-lit face: a picture with one is preferred; without one the block still goes on, clear of the character;
  - a title printed on the picture: another official picture first, else the block clear of the title, never on it;
  - the name does not fit one row: two rows (hookfirst.layout), never cut;
  - no line: the block alone.
Nothing here raises for a picture: with none at all the game's logo stands on our ground under the same block."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

IMG, VID = ('.jpg', '.jpeg', '.png', '.webp'), ('.mp4', '.mov', '.mkv', '.webm', '.m4v')
FEET = (1470, 1330, 1190, 1050, 910, 770)    # the block's lowest edge, low first (the approved place), then higher
SPREAD, TOP = 10, 26                          # frames across each trailer; pictures read at most
GRID = (240 / 1920, 1680 / 1920)              # the 3:4 tile inside the 9:16 frame
DARK, BRIGHT = 46, 205
NAMED_OK = 12.0                               # the named picture stands from this score up; "cover_fixed" at any score
ZOOMS = ((1.0, 0.3), (1.25, 0.0), (1.25, 1.0), (1.5, 0.0), (1.5, 1.0))   # crop: enlarged by, top (0) or foot (1) kept
ART = ('key art', 'story image', 'event art', 'person photo')
SURE = 0.45                                   # a figure read weaker than this is smoke or scenery
BIG_TITLE = 0.012                             # printed text covering this share of the tile is a title, not a small sign


def _probe(p):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p], capture_output=True,
                       text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def _grab(src, t, out):
    subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-ss', f'{max(0.0, t):.3f}', '-i', src, '-frames:v', '1',
                    '-vf', "scale='min(2560,iw)':-2", out],
                   capture_output=True)
    return out if os.path.exists(out) else None


def candidates(job, upath, tmp, resolved=None):
    """[{'tier', 'kind', 'path', 'file', 't', 'url'}]: 0 named by the job, 1 official art and stills, 2 trailer frames."""
    import blocked
    import opener as OP
    opt = job['opener'] if isinstance(job.get('opener'), dict) else {}
    items = [it for it in job.get('footage') or [] if isinstance(it, dict) and it.get('file')
             and os.path.exists(os.path.join(upath, it['file'])) and it.get('kind') not in ('voice', 'logo')
             and '-gfx-' not in it['file']]
    ft = job.get('full_trailer') or {}
    out, seen, grabs = [], set(), []

    def add(tier, kind, f, t=None, path=None, url=None):
        key = (path or f, None if t is None else round(t, 1))
        if key in seen or len(out) >= 60:
            return
        seen.add(key)
        if path is None:
            src = os.path.join(upath, f)
            if f.lower().endswith(IMG):
                path, t = src, None
            elif os.path.exists(src):
                if tier and blocked.hit(job, f, float(t or 0), 0.1):
                    return
                path = f'{tmp}/c{len(out):02d}.png'
                grabs.append((src, float(t or 0), path))
        if path and (os.path.exists(path) or grabs and grabs[-1][2] == path):
            out.append({'tier': tier, 'kind': kind, 'path': path, 'file': f, 't': t, 'url': url or
                        next((it.get('url') for it in items if it['file'] == f and f.lower().endswith(IMG)), None)})
    named = list(opt.get('cover_at') or [])
    if named and not isinstance(named[0], (list, tuple)):
        named = [named]
    if ft.get('cover_at') is not None:
        named.append([ft.get('file') or (items[0]['file'] if items else ''), ft['cover_at']])
    for x in named:
        f, t = (x[0], x[1]) if len(x) > 1 else (x[0], 0.0)
        add(0, 'named by the job', str(f), float(t or 0.0))
    top = next(iter(job.get('rows') or []), None) if job.get('kind') == 'famitsu' else None
    if isinstance(top, dict):                   # the chart opens on its number one, never on another game's picture
        first = {str(x) for x in list(top.get('shot') or [])[:1] + list(top.get('alts') or [])}
        items = [it for it in items if it['file'] in first] or items
    try:
        for kind, path, url in [] if top else OP.cover_sources(job, upath, tmp):
            add(1, kind, None, path=path, url=url)
    except Exception as e:                      # noqa: BLE001  the store not reachable: the Reel's own pictures
        print(f'hook first: official art not read ({type(e).__name__}: {e})', flush=True)
    for it in items:
        if it['file'].lower().endswith(IMG) and not str(it.get('role', '')).startswith('person'):
            add(1, 'official still', it['file'])
    for sh in resolved or job.get('shots') or []:
        if isinstance(sh, (list, tuple)) and len(sh) > 2 and isinstance(sh[1], (int, float)) and \
                any(it['file'] == sh[0] for it in items):
            add(2, 'the Reel\'s own shot', sh[0], float(sh[1]) + 0.5 * float(sh[2] or 1))
    vids = [it['file'] for it in items if it['file'].lower().endswith(VID)]
    if ft.get('file') and ft['file'] not in vids and os.path.exists(os.path.join(upath, ft['file'])):
        vids.append(ft['file'])
    for f in vids[:2]:
        d = _probe(os.path.join(upath, f))
        for k in range(SPREAD if d > 6 else 0):
            add(2, 'trailer frame', f, d * (0.05 + 0.8 * k / (SPREAD - 1)))
    with ThreadPoolExecutor(4) as ex:           # a 4K trailer read frame by frame took minutes
        list(ex.map(lambda g: _grab(*g), grabs))
    return [c for c in out if os.path.exists(c['path'])]


_TEXT_PY = r"""
import cv2, json, sys, numpy as np
m = cv2.dnn_TextDetectionModel_DB(sys.argv[1])
m.setBinaryThreshold(0.3).setPolygonThreshold(0.5).setMaxCandidates(200).setUnclipRatio(2.0)
out = []
for p in sys.argv[2:]:
    im, rows = cv2.imread(p), []
    if im is not None:
        h, w = im.shape[:2]
        for n in (736, 448):
            k = n / max(w, h)
            W, H = max(64, round(w * k / 32) * 32), max(64, round(h * k / 32) * 32)
            m.setInputParams(1.0 / 255.0, (W, H), (122.67891434, 116.66876762, 104.00698793), True)
            for b in m.detect(cv2.resize(im, (W, H)))[0]:
                b = np.array(b, float)
                x0, y0, x1, y1 = b[:, 0].min(), b[:, 1].min(), b[:, 0].max(), b[:, 1].max()
                if x1 - x0 >= 1.15 * (y1 - y0) and (x1 - x0) / W >= 0.05:
                    r = [float(x0 / W), float(y0 / H), float(x1 / W), float(y1 / H)]
                    if not any(min(r[2], q[2]) - max(r[0], q[0]) > 0.5 * (r[2] - r[0]) and
                               min(r[3], q[3]) - max(r[1], q[1]) > 0.5 * (r[3] - r[1]) for q in rows):
                        rows.append(r)
    out.append(rows)
print('@@' + json.dumps(out))
"""


def printed(paths):
    """[[(x0, y0, x1, y1) in 0..1, ...] per picture]: printed lettering, the text model run in the picture's own shape at two
    sizes. framepick's own read squeezes every picture to 16:9 and drops squarish words, so it misses large stacked logos
    (Rhythm Heaven, ANANTA, 25 Dec 2026). [] each when the model cannot run."""
    import framepick as FP
    import reel
    env = dict(os.environ)
    if os.path.isdir(reel.YOLO_LIBS):
        env['PYTHONPATH'] = reel.YOLO_LIBS + os.pathsep + env.get('PYTHONPATH', '')
    try:
        r = subprocess.run([sys.executable, '-c', _TEXT_PY, FP.TEXT_MODEL] + list(paths), capture_output=True, text=True, env=env,
                           check=True, timeout=180)
        return json.loads([ln for ln in r.stdout.splitlines() if ln.startswith('@@')][-1][2:])
    except Exception as e:                      # noqa: BLE001  the other reads stand
        print(f'hook first: printed text not read a second time ({type(e).__name__})', flush=True)
        return [[] for _ in paths]


def _over(a, b):
    """Share of box a that box b covers."""
    w, h = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    return max(0.0, w) * max(0.0, h) / max(1e-9, (a[2] - a[0]) * (a[3] - a[1]))


SHADE = 60        # the shade is already strong this far above the first text


def judge(c, places, W, H, used=()):
    """The best (score, focus, foot, why) of one picture. `places`: [(foot, [boxes in output pixels])]."""
    import framepick as FP
    from PIL import Image, ImageFilter, ImageStat
    det = FP.detect([c['path']])[0]
    im = Image.open(c['path']).convert('RGB')
    iw, ih = im.size
    faces = [tuple(f) for f in det.get('faces') or []]
    if not faces and det.get('face'):
        faces = [tuple(det['face'][:4])]
    people = [tuple(b[:4]) for b in det.get('boxes') or [] if (b[4] == 0 or b[4] >= 14) and (len(b) < 6 or b[5] >= SURE)]
    texts = [tuple(t) for t in det.get('text') or []] + [tuple(w[1:]) for w in FP.words(c['path'])]
    texts += [tuple(t) for t in c.get('printed') or [] if not any(_over(t, q) > 0.6 for q in texts)]
    texts = [t for t in texts if not any(_over(t, f) > 0.5 for f in faces)]     # drawn eyes read as letters (Famitsu, 25 Dec)
    gy0, gy1 = GRID[0] * H, GRID[1] * H
    best, view = None, []
    low = any(f[3] >= 0.4 for f in faces)
    for zoom, ytop in ZOOMS if texts or low else ZOOMS[:1]:   # a tighter crop leaves a printed title out, or lifts a low face
        k = max(W / iw, H / ih) * zoom
        if zoom > 1 and k > 2.25:
            continue
        sw, sh = iw * k, ih * k
        small = im.resize((max(8, round(sw / 8)), max(8, round(sh / 8)))).convert('L')
        steps = 25 if sw > W + 2 else 1
        view += [(zoom, ytop, k, sw, sh, small, small.filter(ImageFilter.FIND_EDGES), i, steps) for i in range(steps)]
    for zoom, ytop, k, sw, sh, small, edge, i, steps in view:
        y0 = (sh - H) * ytop
        fo = i / (steps - 1) if steps > 1 else 0.5
        x0 = (sw - W) * fo
        px = lambda b: (b[0] * sw - x0, b[1] * sh - y0, b[2] * sw - x0, b[3] * sh - y0)
        inside = lambda b: b[2] > 0 and b[0] < W and b[3] > gy0 and b[1] < gy1
        why, s, figure = [], 0.0, False
        fs = [b for b in map(px, faces) if inside(b)]
        whole = [b for b in fs if b[0] >= W * 0.02 and b[2] <= W * 0.98 and b[1] >= gy0 and b[3] <= gy1]
        big = [b for b in whole if b[3] - b[1] >= 0.05 * H]
        if big:
            b = max(big, key=lambda b: (b[2] - b[0]) * (b[3] - b[1]))
            lum = ImageStat.Stat(small.crop(tuple(int(v / 8) for v in (b[0] + x0, b[1] + y0, b[2] + x0, b[3] + y0)))).mean[0]
            lit = 60 <= lum <= 225
            sure = any(_over(b, p) > 0.5 for p in map(px, people))   # the figure model agrees: not a pattern read as a face
            s += (30 if lit and sure else 18 if lit else 12) + 14 * min(1.0, (b[3] - b[1]) / (0.22 * H)) - 10 * abs((b[0] + b[2]) / 2 / W - 0.5)
            why.append(('whole face' if sure else 'perhaps a face') + ('' if lit else f', dim ({lum:.0f})'))
            body = [p for p in map(px, people) if _over(b, p) > 0.5]
            if (min(p[1] for p in body) + 8 if body else b[1] - 0.4 * (b[3] - b[1])) < gy0:   # the figure's own top, else the
                # brow and hair a face box leaves out
                s -= 16
                why.append('the head is cut at the top')
        cut = [b for b in fs if b not in whole and (b[3] - b[1]) >= 0.05 * H]
        if cut:
            s -= 22
            why.append('a face cut by the edge')
        ps = [b for b in map(px, people) if inside(b)]
        tall = [b for b in ps if b[3] - b[1] >= 0.2 * H]
        if tall and not big:
            keep = max(_over(b, (0, gy0, W, gy1)) for b in tall)
            s += 16 * keep
            figure = keep >= 0.7
            why.append(f'a character ({keep:.0%} in the tile)')
        ts = [b for b in map(px, texts) if b[2] > 0 and b[0] < W and b[3] > 0 and b[1] < H and b[2] - b[0] >= 0.05 * W]
        share = sum((min(W, b[2]) - max(0, b[0])) * (min(H, b[3]) - max(0, b[1])) for b in ts) / (W * (gy1 - gy0))
        title = share >= BIG_TITLE
        if ts:
            s -= min(34.0, 10 + 500 * share) if title else 5
            why.append(f'printed text ({share:.1%} of the tile)')
            if any(b[0] < 0 or b[2] > W or b[1] < gy0 - 4 < b[3] - 8 for b in ts):
                s -= 10
                why.append('printed text cut by the edge')
        win = (int(x0 / 8), int((y0 + gy0) / 8), int((x0 + W) / 8), int((y0 + gy1) / 8))
        st = ImageStat.Stat(small.crop(win))
        if zoom > 1:
            s -= 4 * zoom
        if c['kind'].startswith(ART) and not title:         # key art is drawn around the character, read or not
            s += 16
        if st.mean[0] < DARK:
            s -= 16 + (DARK - st.mean[0]) * 0.8
            why.append(f'dark ({st.mean[0]:.0f})')
        elif st.mean[0] > BRIGHT:
            s -= 8
            why.append(f'very bright ({st.mean[0]:.0f})')
        if st.stddev[0] < 22:
            s -= 14
            why.append('flat')
        if k > 3.2:
            s -= 3 * (k - 3.2) + 4
            why.append(f'enlarged {k:.1f}x')
        mid = ImageStat.Stat(edge.crop((win[0] + 20, win[1], win[2] - 20, (win[1] + win[3]) // 2 + 20))).mean[0]
        s += min(9.0, mid * 0.35)                          # detail in the clear upper middle: a subject, not a wall
        s -= 4 * abs(fo - 0.5) if not fs and not ps else 0
        heads = [b for b in map(px, FP._heads(dict(det, face=None) if det.get('faces') else det, (0, 0, 1, 1))) if inside(b)]
        guard = [(b[0] - 8, b[1] - 8, b[2] + 8, b[3] + 8) for b in fs + heads if b[3] - b[1] >= 0.03 * H]
        for n, (foot, bx) in enumerate(places):
            p, w2 = s - 2.5 * n, []
            hid = max((sum(_over(g, b) for b in bx) for g in guard), default=0)
            if hid > 0.04:
                p -= 45 + 30 * hid
                w2.append('the text covers a face')
            dim = (0, min(b[1] for b in bx) - SHADE, W, foot + SHADE)   # the shade behind the texts: a face in it reads dark
            veil = max((_over(b, dim) for b in big), default=0)
            if veil > 0.15 and hid <= 0.04:
                p -= 10 + 20 * veil
                w2.append('a face in the shade of the text')
            on = max((_over(t, b) for t in ts for b in bx), default=0)
            if on > 0.05:
                p -= 40 if title else 14
                w2.append('the text covers printed text')
            if tall:
                p -= 10 * max(sum(_over(b, x) for x in bx) for b in tall)
            if best is None or p > best[0]:
                best = (p, fo, foot, why + w2, {'title': title, 'covers': bool(w2) and hid > 0.04 or on > 0.05 and title,
                                                 'face': bool(big and lit and sure), 'figure': figure or bool(big and sure), 'scale': k, 'zoom': zoom, 'ytop': ytop})
    s, fo, foot, why, m = best
    if c['tier'] == 1:
        s += 5
    if used:
        h = FP.dhash(c['path'])
        if any((c.get('url') and u.get('url') == c['url']) or (h is not None and u.get('hash') is not None and
               bin(int(u['hash']) ^ h).count('1') <= 10) for u in used):
            s -= 40
            why = why + ['another story\'s cover in the last day']
            m['used'] = True
    return s, fo, foot, why, m


def places_for(job):
    """[(foot, boxes)] where the whole group stays inside the safe zone."""
    import hookfirst as HF
    import reel
    out = []
    for foot in HF.open_places(job, FEET):      # 28 Dec 2026: only places the drawing step accepts (Finish the Kabsa)
        j = dict(job, _hf={'foot': foot})
        lay = HF.layout(j)
        if lay['top'] >= reel.G.SAFE_TOP + 5:
            out.append((foot, HF.boxes(j, lay)))
    return out


def small_print(rows, tmp, W, H):
    """Per row, the lettering a tile shows at full size and the read of the whole picture missed: a game's own player names
    and labels (Steam top five, 25 Dec 2026: «Orange», «Purple» along the top). The picture is read in five overlapping
    tiles side by side, so moving the crop never uncovers an unread one. Boxes in 0..1 of the picture."""
    from PIL import Image
    d = tempfile.mkdtemp(dir=tmp)
    y0, y1 = int(GRID[0] * H), int(GRID[1] * H)
    at, paths = [], []
    for i, r in enumerate(rows):
        im = Image.open(r[0]['path']).convert('RGB')
        k = max(W / im.width, H / im.height)
        for fo in ((0, 0.25, 0.5, 0.75, 1) if im.width * k > W * 1.2 else (0.5,)):
            p = os.path.join(d, f'{i}-{fo}.png')
            crop(im, fo, 1.0, 0.3, W, H).crop((0, y0, W, y1)).save(p)
            paths.append(p)
            at.append((i, im.width * k, im.height * k, (im.width * k - W) * fo, (im.height * k - H) * 0.3))
    out = [[] for _ in rows]
    for (i, sw, sh, x, y), found in zip(at, printed(paths)):
        for b in found:
            b = ((b[0] * W + x) / sw, (b[1] * (y1 - y0) + y0 + y) / sh, (b[2] * W + x) / sw, (b[3] * (y1 - y0) + y0 + y) / sh)
            if not any(_over(b, q) > 0.5 for q in (rows[i][0].get('printed') or []) + out[i]):
                out[i].append(b)
    return out


def pick(job, upath, tmp, resolved=None):
    """(candidate, focus, foot, note) and the job's cover record; candidate None when the story has no picture at all."""
    import framepick as FP
    import reel
    places = places_for(job)
    cs = [dict(c, path=FP.unbar(c['path'])) for c in candidates(job, upath, tmp, resolved)]
    cs = cs[:TOP] if len(cs) <= TOP else cs[:TOP // 2] + cs[TOP // 2::max(1, -(-(len(cs) - TOP // 2) // (TOP // 2)))]
    if not cs:
        return None, 0.5, places[0][0], 'no picture'
    FP.detect([c['path'] for c in cs])                      # one run for all; it also fetches the text model
    for c, t in zip(cs, printed([c['path'] for c in cs])):
        c['printed'] = t
    used = [] if job.get('cover_repeat_ok') else [u for u in FP.recent_covers_all(1) if u.get('name') != job.get('name')]
    rows = []
    for c in cs:
        try:
            rows.append((c,) + tuple(judge(c, places, reel.W, reel.H, used)))
        except Exception as e:                  # noqa: BLE001  an unreadable picture is passed over
            print(f"hook first: {c['kind']} {c.get('file') or ''} passed over ({type(e).__name__}: {e})", flush=True)
    if not rows:
        return None, 0.5, places[0][0], 'no readable picture'
    rows.sort(key=lambda r: -r[1])
    look = rows[:4] + [r for r in rows[4:] if r[0]['tier'] == 0][:1]
    for r, more in zip(look, small_print(look, tmp, reel.W, reel.H)):
        if more:                                            # judged again, now with every label known
            r[0]['printed'] = (r[0].get('printed') or []) + more
            rows[next(i for i, x in enumerate(rows) if x is r)] = (r[0],) + tuple(judge(r[0], places, reel.W, reel.H, used))
    rows.sort(key=lambda r: -r[1])
    for r in rows[:6] + [r for r in rows[6:] if r[0]['tier'] == 0]:
        print(f"hook first: {r[1]:6.1f} {r[0]['kind']} {r[0].get('file') or os.path.basename(r[0]['path'])} "
              f"{'' if r[0]['t'] is None else '%.1f s ' % r[0]['t']}focus {r[2]:.2f} foot {r[3]}: {', '.join(r[4]) or 'no subject read'}",
              flush=True)
    fixed = cover_fixed(job)                                # the desk's word: used as named (28 Dec 2026)
    own = next((r for r in rows if r[0]['tier'] == 0 and not r[5].get('used') and (fixed or not r[5]['title']
                and not r[5]['covers'] and (r[1] >= NAMED_OK or r[1] >= rows[0][1] - 14))), None)
    if own and not own[5]['figure'] and not fixed:          # an official picture with a
        better = next((r for r in rows if r[5]['figure'] and not r[5]['title'] and not r[5]['covers'] and not r[5].get('used')
                       and r[1] >= own[1] + 12), None)      # clear character goes before a named one without ("cover_fixed" keeps it)
        if better:
            print('hook first: the named picture shows no character we can read; one that does takes its place', flush=True)
            own = better
    r = own or rows[0]
    c = r[0]
    note = f"{c['kind']}: {c.get('file') or os.path.basename(c['path'])}" + ('' if c['t'] is None else f" at {c['t']:.1f} s")
    job['cover_source'] = f'hook-first ({note})'[:200]
    job['cover_rung'] = 'hook-first: ' + ('named picture' if c['tier'] == 0 else 'official art' if c['tier'] == 1 else 'trailer frame')
    job['cover_art'] = (c.get('url') or note)[:300]
    job['cover_scale'] = round(r[5]['scale'], 2)
    job['cover_rule4'] = 'hook-first checks: ' + (', '.join(r[4]) or 'no subject read')
    if r[5]['covers'] or r[5]['title']:
        job['cover_fallback'] = 'hook-first, best available'
        job['cover_reason'] = ', '.join(r[4])
    return dict(c, zoom=r[5]['zoom'], ytop=r[5]['ytop']), r[2], r[3], note


def cover_fixed(job):
    """The desk named the cover and fixed it (opener.cover_fixed)."""
    return bool((job.get('opener') if isinstance(job.get('opener'), dict) else {}).get('cover_fixed'))


def named_files(job):
    """[(file, seconds)] the job names for its cover: opener.cover_at first, else the job's own cover_at."""
    op = job.get('opener') if isinstance(job.get('opener'), dict) else {}
    v = op.get('cover_at') or job.get('cover_at') or []
    if v and not isinstance(v[0], (list, tuple)):
        v = [v]
    return [(str(x[0]), float((x[1] if len(x) > 1 else 0) or 0)) for x in v]


def named_stop(job, upath):
    """The check for a fixed cover, after the fetch and before any render (card adv-20261228-to-p1-server-faults-from-
    reel-desk). The Reel stops when none of the named pictures can be read, or when each was another story's cover in the
    last day (one picture never covers two stories). Nothing here picks another picture."""
    import hookfirst as HF
    if not cover_fixed(job) or not HF.on():
        return None
    import framepick as FP
    from PIL import Image
    names, why = named_files(job), []
    used = [] if job.get('cover_repeat_ok') else [u for u in FP.recent_covers_all(1) if u.get('name') != job.get('name')]
    tmp = tempfile.mkdtemp(prefix='named-')
    try:
        for f, t in names:
            p = os.path.join(upath, f)
            if not os.path.exists(p):
                why.append(f'{f} was not fetched (put it in "footage")')
                continue
            if not f.lower().endswith(IMG):
                q = os.path.join(tmp, 'n.png')
                _grab(p, t, q)
                p = q
            try:
                Image.open(p).convert('RGB')
            except Exception:                   # noqa: BLE001
                why.append(f'{f} cannot be read as a picture')
                continue
            h = FP.dhash(p)
            url = next((it.get('url') for it in job.get('footage') or [] if isinstance(it, dict) and it.get('file') == f
                        and f.lower().endswith(IMG)), None)
            hit = next((u for u in used if url and u.get('url') == url or h is not None and u.get('hash') is not None
                        and bin(int(u['hash']) ^ h).count('1') <= 10), None)
            if hit:
                why.append(f'{f} was the cover of {hit.get("name")} in the last day')
                continue
            print(f'hook first: the fixed cover {f} is there and will be used', flush=True)
            return f
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    raise SystemExit('render_job: the fixed cover cannot be used: ' + ('; '.join(why) or 'cover_fixed without cover_at') +
                     '. Name another picture, or leave cover_fixed out')


def settle(job):
    """The texts that will be drawn. Hook-first words that do not fit (a session's slip) never stop the Reel: the approved
    cover hook takes their place, and it is recorded."""
    import hookfirst as HF
    try:
        HF.layout(job)
    except ValueError as e:
        if not isinstance(job.get('hook_first'), dict):
            raise
        print(f'{e}; the approved cover hook takes the opening', flush=True)
        job['hook_first_dropped'] = job.pop('hook_first')
        HF.layout(job)


def crop(im, focus, zoom, ytop, W, H):
    """The W x H window judge() measured."""
    from PIL import Image
    k = max(W / im.width, H / im.height) * zoom
    im = im.resize((max(W, round(im.width * k)), max(H, round(im.height * k))), Image.LANCZOS)
    x, y = round((im.width - W) * focus), round((im.height - H) * ytop)
    return im.crop((x, y, x + W, y + H))


def picture(job, upath, tmp, resolved=None):
    """The 1080x1920 picture under the block (path, note); job['_hf'] holds the block's place."""
    import hookfirst as HF
    import opener as OP
    import reel
    from PIL import Image
    settle(job)
    try:
        c, focus, foot, note = pick(job, upath, tmp, resolved)
    except Exception as e:                      # noqa: BLE001
        print(f'hook first: the picture step failed ({type(e).__name__}: {e})', flush=True)
        c, focus, foot, note = None, 0.5, FEET[0], f'picture step failed: {type(e).__name__}'
    job['_hf'] = {'foot': foot}
    if c is None:
        lay = HF.layout(job)
        try:
            logo = OP.logo_file(job, upath, tmp)
        except Exception:                       # noqa: BLE001
            logo = None
        path = OP.designed_cover(job, upath, (reel.L, lay['top'], lay['x1'], lay['foot']), tmp, logo=logo)
        job.update(cover_source='hook-first (logo or name on our ground)', cover_rung='hook-first: logo on our ground',
                   cover_fallback='designed', cover_reason=note)
        return path, note, None
    out = f'{tmp}/hf-frame.png'
    crop(Image.open(c['path']).convert('RGB'), focus, c['zoom'], c['ytop'], reel.W, reel.H).save(out)
    return out, f'{note}, focus {focus:.2f}, block at {foot}', c


def still(job, upath, out):
    """The settled opening as an image (cover_proof)."""
    import hookfirst as HF
    from PIL import Image
    tmp = tempfile.mkdtemp(prefix='hookpick-')
    try:
        p, note, _ = picture(job, upath, tmp)
        im = Image.open(p).convert('RGBA')
        first = im.copy()
        im.alpha_composite(HF.frame(job, HF.SETTLED))
        im.convert('RGB').save(out, quality=92)
        first.alpha_composite(HF.frame(job, 0.0))
        first.convert('RGB').save(os.path.splitext(out)[0] + '-first.jpg', quality=92)
        return note
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def build(job, upath, video, resolved=None):
    """Join the hook-first opening ahead of the finished Reel `video` (in place). Returns the note for the log."""
    import framepick as FP
    import hookfirst as HF
    import opener as OP
    import reel
    W, H = reel.W, reel.H
    tmp = tempfile.mkdtemp(prefix='hookpick-')
    try:
        v, a = OP._probe(video)
        num, den = (v.get('r_frame_rate') or '30/1').split('/')
        fps = float(num) / float(den or 1)
        frame, note, c = picture(job, upath, tmp, resolved)
        secs, n_f = HF.HOLD, max(1, int(round(HF.HOLD * fps)))
        HF.card(job, f'{tmp}/card.png')                     # the safe zone and grid corner checks
        ar = int(a['sample_rate']) if a else 48000
        ch = int(a.get('channels') or 2) if a else 2
        style = job.get('jingle') or OP.flavour(job)
        snd = None if job.get('voice_open') else OP.jingle_wav(style, secs, tmp)
        vf = (f"[0:v]scale={W * 4}:{H * 4}:flags=lanczos,zoompan=z='1+0.03*on/{n_f}':x='iw/2-(iw/zoom/2)':"
              f"y='ih/2-(ih/zoom/2)':d=1:s={W * 4}x{H * 4}:fps={fps:.3f},scale={W}:{H}:flags=lanczos,setsar=1,"
              f"format=yuv420p[bg];[bg][1:v]overlay=0:0[v];"
              f"[2:a]aresample={ar},aformat=channel_layouts={'stereo' if ch == 2 else 'mono'}[a]")
        ain = (['-t', f'{secs:.3f}', '-i', snd] if snd else
               ['-f', 'lavfi', '-t', f'{secs:.3f}', '-i', f'anullsrc=r={ar}:cl=stereo'])
        subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-loop', '1', '-framerate', f'{fps:.3f}', '-t', f'{secs:.3f}',
                        '-i', frame, '-framerate', f'{fps:.3f}', '-i', HF.frames(job, tmp, fps), *ain, '-filter_complex', vf,
                        '-map', '[v]', '-map', '[a]', '-t', f'{secs:.3f}', '-c:v', 'libx264', *reel.FINAL_ENC, '-pix_fmt',
                        'yuv420p', '-r', f'{fps:.3f}', '-c:a', 'aac', '-b:a', '192k', '-ar', str(ar), '-ac', str(ch),
                        f'{tmp}/opener.mp4'], check=True)
        body = os.path.abspath(video)
        if not a:                                           # a silent Reel: the join needs a sound track on both parts
            subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-i', body, '-f', 'lavfi', '-i',
                            f'anullsrc=r={ar}:cl=stereo', '-shortest', '-c:v', 'copy', '-c:a', 'aac', f'{tmp}/body.mp4'], check=True)
            body = f'{tmp}/body.mp4'
        subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-i', f'{tmp}/opener.mp4', '-i', body,
                        '-filter_complex', f'[0:v]fps={fps:.3f},setsar=1[v0];[1:v]fps={fps:.3f},setsar=1[v1];'
                        f'[0:a]aresample={ar}[a0];[1:a]aresample={ar}[a1];[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]',
                        '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', *reel.FINAL_ENC, '-pix_fmt', 'yuv420p',
                        '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', f'{tmp}/joined.mp4'], check=True)
        shutil.move(f'{tmp}/joined.mp4', video)
        url = (c or {}).get('url') or next((it.get('url') for it in job.get('footage') or [] if isinstance(it, dict) and c and
                                            it.get('file') == c.get('file')), None)
        if url and c and job.get('game'):                   # one picture never covers two stories
            FP.remember(job['game'], {'kind': 'cover', 'url': url if c['t'] is None else f"{url}#t={c['t']:.1f}",
                                      'hash': FP.dhash(c['path']), 'name': job.get('name'), 'kind_used': c['kind']})
        print('render_job: hook-first opening: ' + json.dumps(HF.spec(job), ensure_ascii=False), flush=True)
        return f'hook-first opening, {secs:.1f} s, jingle {style}, on {note}'
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
