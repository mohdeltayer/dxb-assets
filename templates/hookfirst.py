"""Hook-first opening (Mohammad, 22 Dec 2026, inbox card adv-20261222-to-p1-cover-hook-first). Nothing
uses it unless a job carries "hook_first"; without that key every cover is today's cover, unchanged. A 10-Reel test was
approved on 24 Dec 2026 (card prod-20261224-hookfirst-plan). The copy edit reads both texts (copyedit.texts), and
problems() stops a text that does not fit at the copy edit (estimate) and before the render (the real font).

job["hook_first"] = {"block": "فيلم Zelda", "line": "أول عرض رسمي", "line_at": "above" | "below" (default),
                     "shade": "foot" for a bright picture (default: the soft band)}

Frame 0 (the grid tile): the cover picture, a light soft band low in the frame and ONE block in the theme's accent with
the hook. On play the band deepens (0 to 0.45 s), the chip presses in above (from 0.2 s, designpass.py's press) and the
rest of the headline rises 60 px and fades in (0.3 to 0.75 s) above or below the block. The block never moves."""
import os

BLOCK_SIZES = tuple(range(118, 71, -2))     # one line; 72 is the headline floor (reel.HEAD_MIN)
LINE_SIZES = (84, 80, 76, 72, 68, 64, 60)     # the second line; 60 is the soft floor (reel.HEAD_FLOOR)
PAD, GAP, RADIUS = 30, 20, 14
BOTTOM = 1470                               # the lowest letter or block edge, above reel's safe floor (1480)
HOLD = 2.5                                  # seconds, the length of the opening jingle (opener.SECS)
SETTLED = 0.8
BAND_LIGHT, BAND_DEEP = 0.40, 0.80
BAND_COL = (13, 11, 32)                     # the indigo ground a step darker, so white type holds on pale pictures
RISE = 60


def spec(job):
    v = job.get('hook_first') if isinstance(job, dict) else None
    return v if isinstance(v, dict) and v.get('block') else None


# Without the Dubai font (a desk session): each character counts 1 and each Latin letter 0.3 more, as textfit._hook_row_ok
# weighs them. «إضافة Echoes of Spencer» is 27.5 and just fits at 72 px on the server (23 Dec 2026), so the estimate stops
# only what is clearly too long; the server measures with the font before it fetches any footage.
EST_BLOCK, EST_LINE = 28.0, 36.0


def _weight(t):
    return len(t) + 0.3 * sum(c.isascii() and c.isalpha() for c in t)


def problems(job):
    """[(field, text, why)] for the two hook-first texts; [] without the key. Exact with the Dubai font, else the estimate."""
    v = job.get('hook_first') if isinstance(job, dict) else None
    if v is None:
        return []
    if not isinstance(v, dict):
        return [('hook_first_block', str(v), 'hook_first must be {"block", "line"}')]
    block, line = (v.get(k) if isinstance(v.get(k), str) else '' for k in ('block', 'line'))
    block, line = block.strip(), line.strip()
    out = []
    if not block:
        out.append(('hook_first_block', '', 'the block is empty: name the new thing in the story'))
    if not line:
        out.append(('hook_first_line', '', 'the line is empty: give its one fact'))
    for f, t in (('hook_first_block', block), ('hook_first_line', line)):
        if '\n' in t:
            out.append((f, t, 'one line only: remove the line break'))
        elif t and not '\u0600' <= t.lstrip('«"“\u200f')[:1] <= '\u06ff':
            out.append((f, t, 'it must open on an Arabic word'))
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
    for f, t, top in (('hook_first_block', block, EST_BLOCK), ('hook_first_line', line, EST_LINE)):
        if _weight(t) > top:
            out.append((f, t, f'too long for one line (about {_weight(t):.0f}, limit {top:.0f}): use a shorter name or '
                              'fact, or leave hook_first out'))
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
    block, line = sp['block'].strip(), str(sp.get('line') or '').strip()
    reel.rtl_starts([block] + ([line] if line else []), 'hook first')
    bs = next((s for s in BLOCK_SIZES if d.textlength(block, font=A.F('Bold', s), **G.AR) <= room - 2 * PAD), None)
    if not bs:
        raise ValueError(f'hook first: «{block}» does not fit one line at {BLOCK_SIZES[-1]} px; pick a shorter hook')
    ls = next((s for s in LINE_SIZES if d.textlength(line, font=A.F('Bold', s), **G.AR) <= room), None) if line else 0
    if line and not ls:
        raise ValueError(f'hook first: «{line}» does not fit one line at {LINE_SIZES[-1]} px; shorten the line')
    ls = min(ls, bs) if line else 0                         # the line is never larger than the hook
    x1 = W - reel.R
    bh = int(bs * 1.42)
    bw = int(d.textlength(block, font=A.F('Bold', bs), **G.AR)) + 2 * PAD
    lh = int(ls * 1.36)                                     # the line's full height with its tails
    if line and sp.get('line_at') != 'above':
        by1 = BOTTOM - lh - GAP // 2
        ly = by1 + GAP // 2 + int(ls * 1.0)                 # baseline
        top = by1 - bh
    else:
        by1 = BOTTOM - (GAP if not line else 0)
        ly = by1 - bh - GAP - int(ls * 0.30)
        top = by1 - bh - (GAP + lh if line else 0)
    ch = int(reel.CHIP_SIZE * 1.5)
    chip_y1 = top - GAP                                     # the chip's bottom edge
    return {'block': block, 'line': line, 'bs': bs, 'ls': ls, 'box': (x1 - bw, by1 - bh, x1, by1), 'ly': ly, 'x1': x1,
            'chip_y1': chip_y1, 'ch': ch, 'top': chip_y1 - (ch if job.get('label') else 0)}


def frame(job, t, lay=None):
    """The overlay (RGBA) at t seconds. t >= SETTLED is the settled opening."""
    from PIL import Image, ImageDraw, ImageFilter
    import reel
    A, G = reel.A, reel.G
    W, H = reel.W, reel.H
    lay = lay or layout(job)
    acc = G.ACCENTS.get(job.get('theme') or 'cold', A.AZURE)
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    peak = BAND_LIGHT + (BAND_DEEP - BAND_LIGHT) * ease(t / 0.45)
    y0, y1 = lay['top'] - 30, BOTTOM + 25                   # full strength between; soft above and below
    col = Image.new('L', (1, H), 0)
    foot = (spec(job) or {}).get('shade') == 'foot'         # a bright picture: the shade runs to the picture's foot with a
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
    bb = _tight(d, lay['block'], f, G.AR)                   # the ink's own height centred in the block
    d.text((x1 - PAD, (by0 + by1) / 2 - (bb[1] + bb[3]) / 2), lay['block'], font=f, anchor='rs',
           fill=tuple(A.GROUND[:3]) + (255,), **G.AR)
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


def card(job, path):
    """The settled overlay as a PNG and its text box, for the cover judge (as opener.card_png returns them)."""
    import reel
    lay = layout(job)
    im = frame(job, SETTLED, lay)
    first = frame(job, 0.0, lay)
    for x in (im, first):
        reel.grid_corner_clear(x, 'hook first')
    if lay['top'] < reel.GRID_TOP or BOTTOM > reel.G.SAFE_BOTTOM:
        raise ValueError('hook first: outside the safe zone')
    im.save(path)
    print(f"hook first: block «{lay['block']}» {lay['bs']} px, line «{lay['line']}» {lay['ls']} px", flush=True)
    return path, (reel.L, lay['top'], lay['x1'], BOTTOM)


def mask_card(job, path):
    """Text and block only (no band), so the judge reads what truly covers the picture."""
    from PIL import Image, ImageDraw
    import reel
    lay = layout(job)
    im = Image.new('RGBA', (reel.W, reel.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle(lay['box'], fill=(255, 255, 255, 255))
    if lay['line']:
        w = d.textlength(lay['line'], font=reel.A.F('Bold', lay['ls']), **reel.G.AR)
        d.rectangle([lay['x1'] - w, lay['ly'] - lay['ls'], lay['x1'], lay['ly'] + lay['ls'] * 0.3], fill=(255, 255, 255, 255))
    if job.get('label'):
        d.rectangle([lay['x1'] - 170, lay['chip_y1'] - lay['ch'], lay['x1'], lay['chip_y1']], fill=(255, 255, 255, 255))
    im.save(path)
    return path


def frames(job, folder, fps):
    """ov000.png ... at `fps` until everything is settled; ffmpeg's overlay then repeats the last one."""
    lay = layout(job)
    n = int(round(SETTLED * fps)) + 1
    for i in range(n):
        frame(job, i / fps if i < n - 1 else SETTLED, lay).save(os.path.join(folder, f'ov{i:03d}.png'), compress_level=1)
    return os.path.join(folder, 'ov%03d.png')
