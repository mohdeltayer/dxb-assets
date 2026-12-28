"""Hook-first opening: the opening of every Reel (Mohammad, 25 Dec 2026, card adv-20261225-to-p1-hookfirst-default).
One switch, ops/cadence.json "cover_hook_first" (env COVER_HOOK_FIRST=1/0 for tests): true, every Reel opens this way and the
old still cover is never used; false, every Reel gets the old cover again and "hook_first" in a job is ignored.

job["hook_first"] = {"block": "فيلم Zelda", "line": "أول عرض رسمي", "line_at": "above" | "below" (default),
                     "shade": "foot" for a bright picture (default: the soft band)}
The block names the new thing in the story (one row, or two: "\n", or split here when one does not fit); the line gives its
one fact and may be left out. A job without the key opens on its approved cover hook: first row the block, second the line.

Frame 0 (the grid tile): the picture, a light soft band and ONE block with the hook, in the colour of how sure the news is
(certainty.py; the theme's accent with that switch off). On play the band
deepens (0 to 0.45 s), the chip presses in above (from 0.2 s, designpass.py's press) and the line rises 60 px and fades in
(0.3 to 0.75 s) above or below the block. The block never moves.

The picture (pick()): the frame the job names (opener.cover_at) first, whenever the block has a clear place on it; else the
story's official art, the Reel's own shots, then frames across the trailer. The block's place is chosen on each picture so it
covers no face and no printed title: low as always, else higher. No picture at all: the logo on our ground, never the old cover."""
import contextlib
import io
import json
import os

import certainty as CT

BLOCK_SIZES = tuple(range(118, 71, -2))     # one line; 72 is the headline floor (reel.HEAD_MIN)
BLOCK_SIZES_2 = tuple(range(104, 71, -2))   # two rows
LINE_SIZES = (84, 80, 76, 72, 68, 64, 60)     # the second line; 60 is the soft floor (reel.HEAD_FLOOR)
PAD, GAP, RADIUS = 30, 20, 14
BOTTOM = 1470                               # the lowest letter or block edge, above reel's safe floor (1480)
HOLD = 2.5                                  # seconds, the length of the opening jingle (opener.SECS)
SETTLED = 0.8
BAND_LIGHT, BAND_DEEP = 0.40, 0.80
BAND_COL = (13, 11, 32)                     # the indigo ground a step darker, so white type holds on pale pictures
RISE = 60


def on():
    """The one switch. A checkout without ops/ (or an unreadable file) opens hook-first too: only an explicit false undoes it."""
    env = os.environ.get('COVER_HOOK_FIRST')
    if env in ('0', '1'):
        return env == '1'
    try:
        p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'ops', 'cadence.json')
        return json.load(open(p, encoding='utf-8')).get('cover_hook_first') is not False
    except Exception:                           # noqa: BLE001
        return True


def spec(job):
    """The two texts for this job, or None with the switch off: the job's own, else its approved cover hook."""
    if not isinstance(job, dict) or not on():
        return None
    v = job.get('hook_first')
    if isinstance(v, dict) and v.get('block'):
        return v
    return derived(job)


def derived(job):
    """{'block', 'line'} from the job's cover hook, whole and in order (the words the copy edit approved): its first row is
    the block, its second the line. The fit is the old cover's own (opener.cover_hook), narrower for the block's padding."""
    from PIL import Image, ImageDraw
    import opener
    import reel
    opt = job['opener'] if isinstance(job.get('opener'), dict) else {}
    key = json.dumps([job.get(k) for k in ('opener_hook', 'hook', 'hook_short', 'headline', 'label', 'kind', 'game', 'game_short')] + [opt.get('hook'),
                     opt.get('hook_short')], ensure_ascii=False, default=str)
    if key not in _DERIVED:
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                rows, _ = opener.cover_hook(job, opt, ImageDraw.Draw(Image.new('L', (reel.W, reel.H))))
        except opener.HookUnreadable:           # too long for the old cover's two lines: the same words in a two-row block
            two = _fitted([t for _, t in opener.hook_forms(job, opt)])   # and a line, whole; only then does it stop
            if not two and job.get('kind') == 'famitsu':     # the chart's own name and week, both on the chart itself
                two = _fitted(['مبيعات اليابان']) and ['مبيعات اليابان', str(job.get('week_label') or '').rsplit(' ', 1)[0]]
            name = job.get('game_short') or job.get('game')      # last: the game's short official name alone, no line
            if not two and isinstance(name, str) and name.strip():
                two = _fitted([name if '\u0600' <= name.strip()[0] <= '\u06ff' else 'لعبة ' + name.strip()])
                print(f'hook first: the hook does not fit two rows and a line; the name alone: {two}', flush=True)
            if not two:
                raise
            rows = two
        _DERIVED[key] = {'block': rows[0], 'line': ' '.join(rows[1:]), 'derived': True}
    return _DERIVED[key]


_DERIVED = {}


def rows_of(block):
    """The block's rows as written: one, or two with a line break."""
    return [r.strip() for r in str(block or '').split('\n') if r.strip()]


def _fitted(texts):
    """[block, line] for the first of `texts` that fits as a block of one or two rows with the rest as its line, no word
    dropped; the largest block wins."""
    from PIL import Image, ImageDraw
    import reel
    d = ImageDraw.Draw(Image.new('L', (8, 8)))
    room = reel.W - reel.L - reel.R
    wide = lambda t, s: d.textlength(t, font=reel.A.F('Bold', s), **reel.G.AR)
    for t in texts:
        t, best = ' '.join(t.split()), None
        for block, line in [(t, '')] + _splits(t):
            if line and wide(line, LINE_SIZES[-1]) > room:
                continue
            for rows in [(block,)] + _splits(block):
                bs = next((s for s in (BLOCK_SIZES if len(rows) == 1 else BLOCK_SIZES_2)
                           if max(wide(r, s) for r in rows) <= room - 2 * PAD), None)
                if bs and (best is None or bs > best[0]):
                    best = (bs, '\n'.join(rows), line)
        if best:
            return [best[1], best[2]]
    return None


def _splits(text):
    """Every way to cut `text` in two rows that both open on an Arabic word, the most even first."""
    w = text.split()
    out = [(' '.join(w[:k]), ' '.join(w[k:])) for k in range(1, len(w)) if '\u0600' <= w[k].lstrip('«"“')[:1] <= '\u06ff']
    return sorted(out, key=lambda x: max(_weight(x[0]), _weight(x[1])))


# Without the Dubai font (a desk session): each character counts 1 and each Latin letter 0.3 more, as textfit._hook_row_ok
# weighs them. «إضافة Echoes of Spencer» is 27.5 and just fits at 72 px on the server (23 Dec 2026), so the estimate stops
# only what is clearly too long; the server measures with the font before it fetches any footage.
EST_BLOCK, EST_LINE = 28.0, 36.0


def _weight(t):
    return len(t) + 0.3 * sum(c.isascii() and c.isalpha() for c in t)


def problems(job):
    """[(field, text, why)] for the two hook-first texts; [] without the key. Exact with the Dubai font, else the estimate."""
    v = job.get('hook_first') if isinstance(job, dict) else None
    if v is None or not on():
        return []
    if not isinstance(v, dict):
        return [('hook_first_block', str(v), 'hook_first must be {"block", "line"}')]
    block, line = (v.get(k) if isinstance(v.get(k), str) else '' for k in ('block', 'line'))
    block, line = block.strip(), line.strip()
    out = []
    if not block:
        out.append(('hook_first_block', '', 'the block is empty: name the new thing in the story'))
    if '\n' in line:
        out.append(('hook_first_line', line, 'one line only: remove the line break'))
    if len(rows_of(block)) > 2:
        out.append(('hook_first_block', block, 'two rows at most'))
    for f, t in [('hook_first_block', r) for r in rows_of(block)] + [('hook_first_line', line)]:
        if t and not '\u0600' <= t.lstrip('«"“\u200f')[:1] <= '\u06ff':
            out.append((f, t, 'every row must open on an Arabic word'))
    if out:
        return out
    try:
        layout(job)
        return []
    except ValueError as e:
        return [('hook_first_line' if f'«{line}»' in str(e) or line in str(e) else 'hook_first_block',
                 line if line in str(e) else block, str(e))]
    except (ImportError, OSError):                          # no font or no drawing library here: the estimate
        pass
    rows = rows_of(block)
    if len(rows) == 1 and _weight(rows[0]) > EST_BLOCK:
        rows = list(next(iter(_splits(rows[0])), rows))
    if any(_weight(r) > EST_BLOCK for r in rows):
        out.append(('hook_first_block', block, f'too long for the block (about {max(map(_weight, rows)):.0f} a row, limit '
                    f'{EST_BLOCK:.0f}, two rows at most, each opening on an Arabic word): use the short official name'))
    if _weight(line) > EST_LINE:
        out.append(('hook_first_line', line, f'too long for one line (about {_weight(line):.0f}, limit {EST_LINE:.0f}): '
                    'use a shorter fact, or leave the line out'))
    return out


def ease(u):
    u = min(1.0, max(0.0, u))
    return 1 - (1 - u) ** 3


def chip_state(t):
    """(opacity, scale) of the chip at t: in at 0.2 s, then the kit's press, 0.94, 1.02, 1."""
    t -= 0.2
    if t < 0:
        return 0.0, 1.0
    steps = ((0.0, 1.14), (0.12, 0.94), (0.22, 1.02), (0.30, 1.0))
    s = 1.0
    for (a, x), (b, y) in zip(steps, steps[1:]):
        if a <= t < b:
            s = x + (y - x) * (t - a) / (b - a)
            break
    return min(1.0, t / 0.08), s


def _tight(d, text, font, ar):
    return d.textbbox((0, 0), text, font=font, anchor='rs', **ar)


def layout(job):
    """The fitted sizes and places, or a ValueError naming what does not fit (pick a shorter hook)."""
    from PIL import Image, ImageDraw
    import reel
    A, G, sp = reel.A, reel.G, spec(job)
    W, H = reel.W, reel.H
    room = W - reel.L - reel.R
    d = ImageDraw.Draw(Image.new('L', (W, H)))
    line = str(sp.get('line') or '').strip()
    rows = rows_of(sp['block'])
    reel.rtl_starts(rows + ([line] if line else []), 'hook first')
    fit = lambda rs, sizes: next((s for s in sizes if all(d.textlength(r, font=A.F('Bold', s), **G.AR) <= room - 2 * PAD
                                                          for r in rs)), None)
    bs = fit(rows, BLOCK_SIZES if len(rows) == 1 else BLOCK_SIZES_2)
    if not bs and len(rows) == 1:                           # the name does not fit one row: two, never a cut name
        for two in _splits(rows[0]):
            bs = fit(two, BLOCK_SIZES_2)
            if bs:
                rows = list(two)
                break
    block = ' '.join(rows)
    if not bs:
        raise ValueError(f'hook first: «{block}» does not fit two rows at {BLOCK_SIZES[-1]} px; use the short official name')
    ls = next((s for s in LINE_SIZES if d.textlength(line, font=A.F('Bold', s), **G.AR) <= room), None) if line else 0
    if line and not ls:
        raise ValueError(f'hook first: «{line}» does not fit one line at {LINE_SIZES[-1]} px; shorten the line')
    ls = min(ls, bs) if line else 0                         # the line is never larger than the hook
    foot = int((job.get('_hf') or {}).get('foot') or BOTTOM)    # the group's lowest edge, chosen by pick()
    x1 = W - reel.R
    step = int(bs * 1.24)                                   # row to row inside the block
    bh = int(bs * 1.42) + step * (len(rows) - 1)
    bw = int(max(d.textlength(r, font=A.F('Bold', bs), **G.AR) for r in rows)) + 2 * PAD
    lh = int(ls * 1.36)                                     # the line's full height with its tails
    if line and sp.get('line_at') != 'above':
        by1 = foot - lh - GAP // 2
        ly = by1 + GAP // 2 + int(ls * 1.0)                 # baseline
        top = by1 - bh
    else:
        by1 = foot - (GAP if not line else 0)
        ly = by1 - bh - GAP - int(ls * 0.30)
        top = by1 - bh - (GAP + lh if line else 0)
    ch = int(reel.CHIP_SIZE * 1.5)
    chip_y1 = top - GAP                                     # the chip's bottom edge
    return {'block': block, 'rows': rows, 'step': step, 'foot': foot, 'line': line, 'bs': bs, 'ls': ls,
            'box': (x1 - bw, by1 - bh, x1, by1), 'ly': ly, 'x1': x1,
            'chip_y1': chip_y1, 'ch': ch, 'top': chip_y1 - (ch if job.get('label') else 0)}


def frame(job, t, lay=None):
    """The overlay (RGBA) at t seconds. t >= SETTLED is the settled opening."""
    from PIL import Image, ImageDraw, ImageFilter
    import reel
    A, G = reel.A, reel.G
    W, H = reel.W, reel.H
    lay = lay or layout(job)
    acc = G.ACCENTS.get('crimson' if job.get('label') == 'عاجل' else job.get('theme') or 'cold', A.AZURE)   # as the body does
    acc = CT.colour(job, acc)                               # how sure the news is (certainty.py, 25 Dec 2026)
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    peak = BAND_LIGHT + (BAND_DEEP - BAND_LIGHT) * ease(t / 0.45)
    y0, y1 = lay['top'] - 30, lay['foot'] + 25                 # full strength between; soft above and below
    col = Image.new('L', (1, H), 0)
    foot = (spec(job) or {}).get('shade') == 'foot' and lay['foot'] == BOTTOM         # a bright picture: the shade runs to the picture's foot with a
    fade = 420 if foot else 180                             # long fade and lighter, or it reads as a grey bar (Zelda, 23 Dec)
    peak *= (0.55 + 0.33 * ease(t / 0.45)) if foot else 1   # 0.22 on the grid tile, 0.70 under the white line
    for y in range(H):
        u = (1.0 if y0 <= y and (foot or y <= y1) else 1 - (y0 - y) / fade if y < y0 else 1 - (y - y1) / 180)
        u = max(0.0, u)
        col.putpixel((0, y), int(255 * peak * u * u * (3 - 2 * u)))
    band = Image.new('RGBA', (W, H), BAND_COL + (255,))
    band.putalpha(col.resize((W, H)))
    im.alpha_composite(band)
    x0, by0, x1, by1 = lay['box']
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([x0, by0, x1, by1], radius=RADIUS, fill=tuple(acc[:3]) + (255,))
    f = A.F('Bold', lay['bs'])
    n = len(lay['rows'])
    tb = [_tight(d, r, f, G.AR) for r in lay['rows']]       # the ink's own height centred in the block
    y = (by0 + by1) / 2 - (tb[0][1] + tb[-1][3] + lay['step'] * (n - 1)) / 2
    for i, r in enumerate(lay['rows']):
        d.text((x1 - PAD, y + i * lay['step']), r, font=f, anchor='rs', fill=tuple(A.GROUND[:3]) + (255,), **G.AR)
    if lay['line']:
        u = ease((t - 0.3) / 0.45)
        if u > 0:
            fl = A.F('Bold', lay['ls'])
            y = lay['ly'] + round(RISE * (1 - u))
            m = Image.new('L', (W, H), 0)
            ImageDraw.Draw(m).text((x1, y), lay['line'], font=fl, anchor='rs', fill=255, **G.AR)
            sh = Image.new('RGBA', (W, H), (0, 0, 0, 255))
            sh.putalpha(m.filter(ImageFilter.GaussianBlur(9)).point(lambda v: int(min(255, v * 0.8) * u)))
            tx = Image.new('RGBA', (W, H), tuple(A.INK[:3]) + (255,))
            tx.putalpha(m.point(lambda v: int(v * u)))
            low = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            low.alpha_composite(sh)
            low.alpha_composite(tx)
            clip = Image.new('L', (W, H), 255)              # it rises from behind the block, never across it
            ImageDraw.Draw(clip).rounded_rectangle([x0, by0, x1, by1], radius=RADIUS, fill=0)
            from PIL import ImageChops
            low.putalpha(ImageChops.multiply(low.getchannel('A'), clip))
            im.alpha_composite(low)
    op, sc = chip_state(t)
    if job.get('label') and op > 0:
        c = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        cx0 = G._chip(ImageDraw.Draw(c), str(job['label']), x1, lay['chip_y1'], tuple(acc[:3]), tuple(A.GROUND[:3]),
                      size=reel.CHIP_SIZE)
        box = (int(cx0) - 2, lay['chip_y1'] - lay['ch'] - 2, x1 + 2, lay['chip_y1'] + 2)
        p = c.crop(box)
        if sc != 1.0:
            q = p.resize((round(p.width * sc), round(p.height * sc)), Image.LANCZOS)
        else:
            q = p
        q.putalpha(q.getchannel('A').point(lambda v: int(v * op)))
        im.alpha_composite(q, (min(W - q.width, box[0] + (p.width - q.width) // 2), box[1] + (p.height - q.height) // 2))
    return im


class CoverShowsMore(ValueError):
    """The first frame carries the chip or the line: a hard stop, never softened into a warning."""
    hard = True


def _first_parts(job, lay):
    """[(name, alpha mask, colours)] of what must NOT be on the first frame: the settled chip and the settled line, alone."""
    from PIL import Image, ImageDraw
    import reel
    A, G = reel.A, reel.G
    out = []
    if lay['line']:
        m = Image.new('L', (reel.W, reel.H), 0)
        ImageDraw.Draw(m).text((lay['x1'], lay['ly']), lay['line'], font=A.F('Bold', lay['ls']), anchor='rs', fill=255, **G.AR)
        out.append(('line', m))
    if job.get('label'):
        m = Image.new('L', (reel.W, reel.H), 0)
        c = Image.new('RGBA', (reel.W, reel.H), (0, 0, 0, 0))
        G._chip(ImageDraw.Draw(c), str(job['label']), lay['x1'], lay['chip_y1'], (255, 255, 255), (0, 0, 0), size=reel.CHIP_SIZE)
        r, a = c.getchannel('R'), c.getchannel('A')        # the letters are dark on the chip: read as the hole in it
        m.paste(r, (0, 0), a)
        out.append(('chip', m))
    return out


def extras(job, first, later):
    """Names of the parts ('chip', 'line') already drawn on `first` (the cover frame), read against `later` (settled).
    Both are 1080x1920 pictures. The lettering's own shape is matched, so a pale or coloured picture is not mistaken for it."""
    import numpy as np
    lay = layout(job)
    out = []
    for name, m in _first_parts(job, lay):
        box = m.getbbox()
        if not box:
            continue
        if name == 'line':
            box = (max(0, box[0] - 12), box[1] - 12, min(m.width, box[2] + 12), box[3] + 12)
        k = np.asarray(m.crop(box), float).ravel()
        k = k - k.mean()

        def shape(im):                                      # how strongly the letters' own shape stands in the picture, a
            g, best = im.convert('L'), 0.0                  # few pixels up or down included
            for dy in range(-16, 17):
                v = np.asarray(g.crop((box[0], box[1] + dy, box[2], box[3] + dy)), float).ravel()
                best = max(best, float((k * (v - v.mean())).sum() / max(1e-9, (k * k).sum())))
            return best
        a, b = shape(first), shape(later)
        if b <= 0.2:
            print(f'hook first: the settled {name} could not be read, so the first frame is judged alone', flush=True)
        if a > max(0.2, 0.35 * b):
            out.append(name)
    return out


class NoCover(ValueError):
    """The Reel does not open on its cover: a hard stop, never softened into a warning (Finish the Kabsa, 28 Dec 2026)."""
    hard = True


BLOCK_MIN_H = 88                            # px: one row at 72 px is a 102 px block; the body's chip is 75


def block_seen(im):
    """(top, bottom) of the hook block on a frame, or None. Read from the picture alone, no fonts and no job: a tall flat
    panel in one of our colours whose right edge stands on the text margin. The body's chip is too low to count."""
    import numpy as np
    from PIL import Image
    x1 = 910                                                # reel.W - reel.R; a test holds the two together
    a = np.asarray(im.convert('RGB').resize((1080, 1920), Image.BILINEAR), float)
    inside, outside = a[:, x1 - 20:x1 - 5], a[:, x1 + 6:x1 + 20].mean(1)
    mean, flat = inside.mean(1), inside.std(1).max(1) < 12
    best = None
    for c in palette():
        c = np.asarray(c, float)
        ok = flat & (np.abs(mean - c).max(1) < 26) & (np.abs(outside - c).max(1) > 26)
        run = 0
        for y in range(len(ok) + 1):
            if y < len(ok) and ok[y]:
                run += 1
                continue
            if run + 2 * 6 >= BLOCK_MIN_H and (best is None or run > best[1] - best[0]):
                best = (y - run, y)
            run = 0
    return best


def palette():
    """Every colour the block can take: how sure the news is, and the theme colours of before."""
    out = list(CT.COLOUR.values())
    try:
        import reel
        out += [tuple(v[:3]) for v in reel.G.ACCENTS.values()]
    except Exception:                           # noqa: BLE001  no drawing library here: the five colours
        pass
    return list(dict.fromkeys(out))


def cover_fault(video):
    """None, or the plain sentence saying the finished Reel's first frame is not the cover with its hook block."""
    import subprocess
    import tempfile
    from PIL import Image
    if not on():
        return None
    with tempfile.TemporaryDirectory(prefix='cover-') as d:
        p = os.path.join(d, 'f.png')
        subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-i', video, '-frames:v', '1', p], check=True)
        seen = block_seen(Image.open(p))
    return None if seen else 'the first frame has no hook block: the Reel does not open on its cover'


def open_places(job, feet):
    """The block places `card` accepts, in the order given: a place it refuses is never offered to the picture step."""
    import reel
    out = []
    for foot in feet:
        j = dict(job, _hf={'foot': foot})
        lay = layout(j)
        try:
            for t in (SETTLED, 0.0):
                reel.grid_corner_clear(frame(j, t, lay), 'hook first')
        except ValueError:
            continue
        if lay['top'] >= reel.GRID_TOP and lay['foot'] <= reel.G.SAFE_BOTTOM:
            out.append(foot)
    return out


def places_stop(job):
    """Before the render: the opening must have at least one place for its block, else the job stops with the reason."""
    if not spec(job):
        return
    import hookpick as HP
    if not HP.places_for(job):
        raise SystemExit('render_job: the cover has no place for its hook block (every place reaches the grid tile corner or '
                         'leaves the safe zone); shorten the hook')


def check_first(job, video):
    """Stops a render whose cover shows more than the block (Mohammad, 25 Dec 2026): the first frame of the finished Reel
    is read, and the chip or the line on it is a hard stop. Nothing for the old cover or a Reel with no opening."""
    if not spec(job):
        return None
    fault = cover_fault(video) if job.get('opener') or job.get('_hf') else None
    if fault:
        raise NoCover(f'hook first: {fault}')
    if not job.get('_hf'):
        return None
    import subprocess
    import tempfile
    from PIL import Image
    import reel
    ims = []
    with tempfile.TemporaryDirectory(prefix='first-') as d:
        for i, t in enumerate((0.0, SETTLED + 0.4)):
            p = os.path.join(d, f'{i}.png')
            subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-ss', f'{t:.2f}', '-i', video, '-frames:v', '1', p], check=True)
            ims.append(Image.open(p).convert('RGB').resize((reel.W, reel.H)))
    bad = extras(job, *ims)
    if bad:
        raise CoverShowsMore(f"hook first: the first frame (the grid tile) shows the {' and the '.join(bad)}; it must show the block only")
    print('hook first: first frame checked: the block only', flush=True)
    return True


def card(job, path):
    """The settled overlay as a PNG and its text box, for the cover judge (as opener.card_png returns them)."""
    import reel
    lay = layout(job)
    im = frame(job, SETTLED, lay)
    first = frame(job, 0.0, lay)
    for x in (im, first):
        reel.grid_corner_clear(x, 'hook first')
    if lay['top'] < reel.GRID_TOP or lay['foot'] > reel.G.SAFE_BOTTOM:
        raise ValueError('hook first: outside the safe zone')
    im.save(path)
    print(f"hook first: block «{lay['block']}» {lay['bs']} px, line «{lay['line']}» {lay['ls']} px", flush=True)
    return path, (reel.L, lay['top'], lay['x1'], lay['foot'])


def boxes(job, lay=None):
    """What truly covers the picture, in output pixels: the block, the line, the chip."""
    from PIL import Image, ImageDraw
    import reel
    lay = lay or layout(job)
    d = ImageDraw.Draw(Image.new('L', (8, 8)))
    out = [tuple(lay['box'])]
    if lay['line']:
        w = d.textlength(lay['line'], font=reel.A.F('Bold', lay['ls']), **reel.G.AR)
        out.append((lay['x1'] - w, lay['ly'] - lay['ls'], lay['x1'], lay['ly'] + lay['ls'] * 0.3))
    if job.get('label'):
        out.append((lay['x1'] - 190, lay['chip_y1'] - lay['ch'], lay['x1'], lay['chip_y1']))
    return out


def mask_card(job, path):
    """Text and block only (no band), so the judge reads what truly covers the picture."""
    from PIL import Image, ImageDraw
    import reel
    im = Image.new('RGBA', (reel.W, reel.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for b in boxes(job):
        d.rectangle(b, fill=(255, 255, 255, 255))
    im.save(path)
    return path


def frames(job, folder, fps):
    """ov000.png ... at `fps` until everything is settled; ffmpeg's overlay then repeats the last one."""
    lay = layout(job)
    n = int(round(SETTLED * fps)) + 1
    for i in range(n):
        frame(job, i / fps if i < n - 1 else SETTLED, lay).save(os.path.join(folder, f'ov{i:03d}.png'), compress_level=1)
    return os.path.join(folder, 'ov%03d.png')
