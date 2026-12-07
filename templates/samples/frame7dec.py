#!/usr/bin/env python3
"""SAMPLES ONLY (Mohammad, 7 Dec 2026): a new Reel frame after a carousel style he likes. Nothing here is used by
render_job, the slip lane or any live template; it runs only from the frame-samples branch's own workflow.

The frame, the same in every sample: the game's official key art blurred and softened as the ground; a section pill in
the brand colours; one rounded window in a fixed place playing the trailer at 16:9, uncropped; the content area below
(fact rows with an icon, a text card in white with key words in the accent colour); platform logos; a slim brand
footer. Cards, pills and the footer in the Digital Lounge palette and Dubai; the game supplies the ground and the
window. Each sample opens on its cover: the key art placed once, whole, the hook in white clear of faces and the logo.

    python3 templates/samples/frame7dec.py <spec.json> <out.mp4>
"""
import json
import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import reel                                     # noqa: E402
import framepick as FP                          # noqa: E402
import opener as OP                             # noqa: E402
from PIL import Image, ImageDraw, ImageFilter   # noqa: E402

A, G = reel.A, reel.G
W, H = 1080, 1920
SAFE_L, SAFE_R, SAFE_T, SAFE_B = 96, 910, 285, 1480
WIN_W = 980                                      # the window: nearly full width, 16:9 (v2, Mohammad 7 Dec: larger)
WIN_MIN = 900
VAL, LAB, CARD, CHIPS, TITLE = 84, 46, 76, 44, 44   # v2 sizes: fact values and card text twice v1's (42, 38)
RADIUS = 34
PANEL = (30, 29, 74)
EDGE = (63, 61, 168)
ACCENT = A.AZURE
PLAT = os.path.join(os.path.dirname(HERE), 'assets', 'platforms')
MARK = os.path.join(os.path.dirname(HERE), 'digi-mark.jpg')


def font(w, s):
    return A.F(w, s)


def rounded(size, r, fill):
    m = Image.new('L', size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), r, fill=255)
    im = Image.new('RGBA', size, fill)
    im.putalpha(m)
    return im


def text_w(d, s, f, rtl=True):
    return d.textlength(s, font=f, **(G.AR if rtl else {}))


def is_latin(s):
    import re
    return not re.search('[؀-ۿ]', s)


def draw_runs(d, right, y, runs, f, base=A.INK, accent=ACCENT, safe_l=SAFE_L):
    """A right-to-left line from runs [(text, accent?)]: each run placed from the right edge leftward in reading
    order; Latin runs keep their own direction. Returns the left edge."""
    x = right
    sp = d.textlength(' ', font=f)
    for k, (t, acc) in enumerate(runs):
        t = t.strip()
        if not t:
            continue
        rtl = not is_latin(t)
        w = text_w(d, t, f, rtl)
        d.text((x - w, y), t, font=f, fill=(accent if acc else base), **(G.AR if rtl else {}))
        x -= w + sp
    if x + sp < safe_l - 2:
        raise ValueError('samples: line wider than the safe zone: ' + ' '.join(t for t, _ in runs))
    return x


def parse(line):
    """«…[key]…» -> runs: words inside [ ] take the accent colour."""
    import re
    out = []
    for part in re.split(r'(\[[^\]]+\])', line):
        if not part:
            continue
        if part.startswith('['):
            out.append((part[1:-1], True))
        else:                                    # Latin and Arabic stretches split so each keeps its direction
            for seg in re.findall(r'[A-Za-z0-9&:\'’.\-]+(?:\s+[A-Za-z0-9&:\'’.\-]+)*|[^A-Za-z0-9&:\'’.\-]+', part):
                if seg.strip():
                    out.append((seg, False))
    merged = []                                  # a run of punctuation only joins the run before it («المهام.»)
    for t, a in out:
        if merged and re.fullmatch(r'\s*[.،,؛:!؟?]+\s*', t):
            merged[-1] = (merged[-1][0].rstrip() + t.strip(), merged[-1][1])
        else:
            merged.append((t, a))
    return merged


def pill(d, im, text, right, y, size=40):
    f = font('Bold', size)
    w = int(text_w(d, text, f)) + 56
    h = int(size * 1.55)
    p = rounded((w, h), h // 2, ACCENT + (255,))
    im.alpha_composite(p, (right - w, y))
    d.text((right - 28 - text_w(d, text, f), y + (h - size) // 2 - size * 0.18), text, font=f, fill=A.GROUND, **G.AR)
    return y + h


def icon(d, cx, cy, kind, r=26):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=EDGE)
    c = A.INK
    if kind == 'date':
        d.rectangle((cx - 13, cy - 10, cx + 13, cy + 13), outline=c, width=3)
        d.line((cx - 13, cy - 3, cx + 13, cy - 3), fill=c, width=3)
        d.line((cx - 7, cy - 16, cx - 7, cy - 8), fill=c, width=3)
        d.line((cx + 7, cy - 16, cx + 7, cy - 8), fill=c, width=3)
    elif kind == 'price':
        d.polygon([(cx - 14, cy - 4), (cx - 2, cy - 15), (cx + 15, cy - 15), (cx + 15, cy + 2), (cx + 3, cy + 14)], outline=c, width=3)
        d.ellipse((cx + 5, cy - 9, cx + 10, cy - 4), fill=c)
    elif kind == 'source':
        d.rounded_rectangle((cx - 15, cy - 12, cx + 15, cy + 8), 5, outline=c, width=3)
        d.polygon([(cx - 6, cy + 8), (cx - 12, cy + 16), (cx + 2, cy + 8)], fill=c)
    elif kind == 'claim':
        d.line((cx, cy - 13, cx, cy + 4), fill=c, width=4)
        d.ellipse((cx - 3, cy + 9, cx + 3, cy + 15), fill=c)
    elif kind == 'unconfirmed':
        d.ellipse((cx - 14, cy - 14, cx + 14, cy + 14), outline=c, width=3)
        d.line((cx - 9, cy + 9, cx + 9, cy - 9), fill=c, width=3)
    else:                                        # a bullet: a small play triangle, the brand's mark
        d.polygon([(cx + 9, cy - 11), (cx + 9, cy + 11), (cx - 10, cy)], fill=ACCENT)


def ground(art):
    """The key art blurred and softened, filling 9:16, dimmed toward the indigo so white text holds."""
    im = Image.open(art).convert('RGB')
    k = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * k) + 1, round(im.height * k) + 1), Image.LANCZOS)
    l, t = (im.width - W) // 2, (im.height - H) // 2
    im = im.crop((l, t, l + W, t + H)).filter(ImageFilter.GaussianBlur(34))
    shade = Image.new('RGB', (W, H), A.GROUND)
    return Image.blend(im, shade, 0.58).convert('RGBA')


def wrap(d, text, f, width):
    """Lines of runs no wider than `width`: words kept whole, [accent] spans kept whole, every line opening on an
    Arabic word or an accent span (never a Latin word first)."""
    runs = parse(text)
    words = []
    for t, a in runs:
        if a or is_latin(t):
            words.append((t.strip(), a))
        else:
            words += [(w, False) for w in t.split()]
    lines, cur = [], []
    sp = d.textlength(' ', font=f)
    wid = lambda ws: sum(text_w(d, t, f, not is_latin(t)) for t, _ in ws) + sp * max(0, len(ws) - 1)
    for w in words:
        if cur and wid(cur + [w]) > width:
            lines.append(cur)
            cur = []
        cur.append(w)
    if cur:
        lines.append(cur)
    for ln in lines:
        if is_latin(ln[0][0]) and not ln[0][1]:
            raise ValueError(f'samples: a card line opens on a Latin word: {" ".join(t for t, _ in ln)}')
    return lines


def tile(spec_row, w, d0):
    """One fact tile: icon and label on top, the value large under it, on the indigo card."""
    fl, fv = font('Medium', LAB), font('Bold', VAL)
    th = 28 + LAB + 8 + int(VAL * 1.15) + 20
    im = rounded((w, th), 30, PANEL + (238,))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((w - 8, 24, w - 2, th - 24), 3, fill=ACCENT)
    icon(d, w - 52, 28 + LAB // 2 + 4, spec_row.get('icon', 'bullet'), r=26)
    if spec_row.get('label'):
        draw_runs(d, w - 96, 22, [(spec_row['label'], False)], fl, base=A.BODY, safe_l=20)
    vr = parse(spec_row['value'])
    vw = sum(text_w(d, t.strip(), fv, not is_latin(t)) for t, _ in vr) + d.textlength(' ', font=fv) * (len(vr) - 1)
    if vw > w - 44:
        raise ValueError(f'samples: tile value too wide for {w} px: {spec_row["value"]}')
    draw_runs(d, w - 26, 28 + LAB + 8, vr, fv, safe_l=14)
    return im


def chips_img(names):
    import platchips as PC
    labels = []
    for n in names:
        lab = PC.label({'windows': 'PC', 'steam': 'PC', 'xbox-series': 'Xbox Series X|S', 'switch2': 'Switch 2'}.get(n, n))
        if lab not in labels:
            labels.append(lab)
    f = font('Bold', CHIPS)
    probe = ImageDraw.Draw(Image.new('L', (10, 10)))
    bh = int(CHIPS * 1.5)
    ws = [int(probe.textlength(n, font=f) + 44) for n in labels]
    im = Image.new('RGBA', (SAFE_R - SAFE_L, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = im.width
    for n, bw in zip(labels, ws):
        d.rounded_rectangle([x - bw, 0, x, bh], radius=12, fill=PC.COLOURS.get(n, (58, 68, 92)) + (255,))
        d.text((x - bw / 2, bh / 2 + 1), n, font=f, fill=(255, 255, 255, 255), anchor='mm')
        x -= bw + 14
    if x < 0:
        raise ValueError('samples: platform chips wider than the safe zone')
    return im, labels


def body_layer(spec, art):
    """v2: the frame without the window's picture, spread over the full height from under the pill to the footer:
    title, the window (as wide as the content allows, 900 to 980 px), fact tiles two to a row, the card, our platform
    chips; the space left over is shared out evenly between them."""
    bg = ground(art)
    d = ImageDraw.Draw(bg)
    top = pill(d, bg, spec['pill'], SAFE_R, SAFE_T + 6, size=44)
    ft = font('Bold', TITLE)                      # the title on the pill's row, at the left (v2: room for the window)
    pl = spec['title']
    d.text((SAFE_L, SAFE_T + 6 + (68 - TITLE) // 2 - 6), pl, font=ft, fill=A.INK, **(G.AR if not is_latin(pl) else {}))
    fy = SAFE_B - 46                              # the slim footer
    bottom = fy - 16
    blocks = [('window', 0, None)]                # (kind, height, payload)
    rows = spec.get('rows') or []
    half = (SAFE_R - SAFE_L - 14) // 2
    k = 0
    while k < len(rows):
        pair = rows[k:k + 2]
        if len(pair) == 2 and not any(r.get('wide') for r in pair):
            ims = [tile(r, half, d) for r in pair]
        else:
            ims = [tile(rows[k], SAFE_R - SAFE_L, d)]
            pair = pair[:1]
        blocks.append(('tiles', max(i.height for i in ims), ims))
        k += len(pair)
    if spec.get('card'):
        fc = font('Bold', CARD)
        lines = ([parse(l) for l in spec['card']] if isinstance(spec['card'], list)
                 else wrap(d, spec['card'], fc, SAFE_R - SAFE_L - 70))
        blocks.append(('card', 40 + len(lines) * int(CARD * 1.22), lines))
    if spec.get('platforms'):
        cim, labels = chips_img(spec['platforms'])
        blocks.append(('chips', cim.height, cim))
    fixed = sum(b[1] for b in blocks)
    room = bottom - top
    ww = WIN_W
    while ww >= WIN_MIN:
        wh = ww * 9 // 16 // 2 * 2                 # even, for the encoder
        gaps = room - fixed - wh
        if gaps >= 10 * (len(blocks) + 1):
            break
        ww -= 20
    else:
        raise ValueError(f'samples: content {fixed} px and a {WIN_MIN} px window do not fit {room} px; shorten the card')
    gap = gaps // (len(blocks) + 1)
    y = top + gap
    win = None
    for kind, h, pl in blocks:
        if kind == 'window':
            x = (W - ww) // 2                     # the window first, under the pill
            sh = Image.new('RGBA', (ww + 40, wh + 40), (0, 0, 0, 0))
            ImageDraw.Draw(sh).rounded_rectangle((20, 26, ww + 20, wh + 20), RADIUS, fill=(0, 0, 0, 150))
            bg.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)), (x - 20, y - 20))
            bg.alpha_composite(rounded((ww + 6, wh + 6), RADIUS + 3, EDGE + (255,)), (x - 3, y - 3))
            win = (x, y, ww, wh)
            y += wh + gap
        elif kind == 'tiles':
            xr = SAFE_R
            for im in pl:
                bg.alpha_composite(im, (xr - im.width, y))
                xr -= im.width + 14
            y += h + gap
        elif kind == 'card':
            fc = font('Bold', CARD)
            card = rounded((SAFE_R - SAFE_L, h), 30, PANEL + (238,))
            bg.alpha_composite(card, (SAFE_L, y))
            d.rounded_rectangle((SAFE_R - 8, y + 22, SAFE_R - 2, y + h - 22), 3, fill=ACCENT)
            ty = y + 20
            for ln in pl:
                draw_runs(d, SAFE_R - 34, ty, ln, fc)
                ty += int(CARD * 1.22)
            y += h + gap
        elif kind == 'chips':
            bg.alpha_composite(pl, (SAFE_L, y))
            y += h + gap
    d.line((SAFE_L, fy - 10, SAFE_R, fy - 10), fill=EDGE, width=2)
    mk = Image.open(MARK).convert('RGBA').resize((40, 40), Image.LANCZOS)
    mm = Image.new('L', (40, 40), 0)
    ImageDraw.Draw(mm).ellipse((0, 0, 39, 39), fill=255)
    mk.putalpha(mm)
    bg.alpha_composite(mk, (SAFE_R - 40, fy))
    draw_runs(d, SAFE_R - 54, fy + 2, [('ديجيتال لاونج', False)], font('Bold', 28))
    d.text((SAFE_L, fy + 4), '@the_digilounge', font=font('Medium', 26), fill=A.BODY)
    return bg, win


def banner_text(spec, art):
    """Words printed on the art that are not the game's own name (a store banner's sales badge, a sticker, a date):
    such art is shown whole, never stretched across the cover (v2, the Gran Turismo case)."""
    import re
    name = set(re.findall(r'[a-z0-9]+', spec['game'].lower()))
    extra = [w for w, *_ in FP.words(art) if len(w) >= 3 and not set(re.findall(r'[a-z0-9]+', w.lower())) <= name]
    return extra


def hook_layer(cv, lines, ty, fh):
    probe = ImageDraw.Draw(Image.new('L', (W, H)))
    for ln in lines:
        runs = parse(ln)
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        draw_runs(ImageDraw.Draw(lay), SAFE_R, ty, runs, fh)
        a = lay.split()[3]
        shadow = Image.new('RGBA', (W, H), (12, 11, 30, 0))
        shadow.putalpha(a.filter(ImageFilter.MaxFilter(7)))
        soft = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        soft.putalpha(a.filter(ImageFilter.GaussianBlur(10)).point(lambda v: v * 3 // 4))
        cv.alpha_composite(soft)
        cv.alpha_composite(shadow)
        cv.alpha_composite(lay)
        ty += 104
    return ty


def cover_whole(spec, art, tmp, why):
    """The art whole in its own rounded frame on its blurred copy; the pill and the hook in their own clear area above
    it, never on the art. For store banners and art with badges or stickers."""
    cv = ground(art)
    d = ImageDraw.Draw(cv)
    py = pill(d, cv, spec['pill'], SAFE_R, SAFE_T + 6, size=44)
    lines = spec['hook'].split('\n')
    ty = hook_layer(cv, lines, py + 40, font('Bold', 84))
    im = Image.open(art).convert('RGB')
    aw = 1000
    ah = round(im.height * aw / im.width)
    room = SAFE_B - 40 - (ty + 40)
    if ah > room:
        ah = room
        aw = round(im.width * ah / im.height)
    im = im.resize((aw, ah), Image.LANCZOS).convert('RGBA')
    im.putalpha(rounded((aw, ah), RADIUS, (255, 255, 255, 255)).split()[3])
    x = (W - aw) // 2
    y = ty + 40 + (room - ah) // 2
    sh = Image.new('RGBA', (aw + 60, ah + 60), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((30, 38, aw + 30, ah + 30), RADIUS, fill=(0, 0, 0, 170))
    cv.alpha_composite(sh.filter(ImageFilter.GaussianBlur(18)), (x - 30, y - 30))
    cv.alpha_composite(rounded((aw + 6, ah + 6), RADIUS + 3, EDGE + (255,)), (x - 3, y - 3))
    cv.alpha_composite(im, (x, y))
    out = f'{tmp}/cover.png'
    cv.convert('RGB').save(out)
    print(f'samples: cover shows the art whole ({aw}x{ah}): printed text on it: {why[:6]}', flush=True)
    return out, {'mode': 'whole', 'why': why[:6], 'art_box': [x, y, aw, ah]}


def cover(spec, art, tmp):
    why = banner_text(spec, art) if not spec.get('cover_crop') else []
    if spec.get('cover_whole') or len(why) >= 2:
        return cover_whole(spec, art, tmp, why or ['cover_whole in the spec'])
    return cover_crop(spec, art, tmp)


def cover_crop(spec, art, tmp):
    """The key art placed once, whole: scaled to cover 9:16 and cropped around its subject, the logo whole or out,
    the hook in white with a dark edge where it crosses no face and no printed text; the pill above it. Crops are
    tried until one is clean; a cover that repeats or seams is refused."""
    im0 = Image.open(art).convert('RGB')
    ww = min(1.0, im0.height * W / H / im0.width)
    first = spec.get('cover_focus') if spec.get('cover_focus') is not None else (OP.salient_focus(art, ww) if ww < 1.0 else 0.5)
    OP.HOOK_HALF = 0.72                          # samples: the hook may sit in the calm band under the logo too
    tries = [first] + ([f for f in (0.5, 0.2, 0.8, 0.35, 0.65, 0.05, 0.95) if abs(f - first) > 0.04] if ww < 1.0 else [])
    lines = spec['hook'].split('\n')
    bh = len(lines) * 104
    box = (SAFE_L, 384, SAFE_R, 384 + bh)
    k = max(W / im0.width, H / im0.height)
    im = im0.resize((max(W, round(im0.width * k)), max(H, round(im0.height * k))), Image.LANCZOS)
    pick = None
    for f0 in tries:
        focus = OP.logo_safe_focus(art, ww, f0)
        x, y = round((im.width - W) * focus), round((im.height - H) * 0.3)
        fr = im.crop((x, y, x + W, y + H))
        fp = f'{tmp}/cover-art-{len(tries)}-{f0:.2f}.png'
        fr.save(fp)
        s = OP.hook_shift(fp, box)
        bad = OP.cover_defects(fp)
        hit = []
        if s is not None:
            y0, y1 = (box[1] + s) / H, (box[3] + s) / H
            hit = [w[0] for w in FP.words(fp) if w[1] < box[2] / W and w[3] > box[0] / W and w[2] < y1 and w[4] > y0]
        print(f'samples: cover crop {focus:.2f}: hook place {s}, text under the hook {hit}, defects {bad}', flush=True)
        if s is not None and not hit and not bad:
            pick = (fr, fp, focus, s, bad)
            break
        if pick is None and s is not None and not bad:
            pick = (fr, fp, focus, s, bad)
    if pick is None:
        raise ValueError('samples: no crop of the key art leaves the hook clear of faces')
    fr, fp, focus, s, bad = pick
    fh = font('Bold', 84)
    probe = ImageDraw.Draw(Image.new('L', (W, H)))
    cv = fr.convert('RGBA')
    d = ImageDraw.Draw(cv)
    py = pill(d, cv, spec['pill'], SAFE_R, SAFE_T + 10)
    ty = box[1] + s
    for ln in lines:
        runs = parse(ln)
        tw = sum(text_w(probe, t.strip(), fh, not is_latin(t)) for t, _ in runs) + probe.textlength(' ', font=fh) * (len(runs) - 1)
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        dl = ImageDraw.Draw(lay)
        draw_runs(dl, SAFE_R, ty, runs, fh)
        a = lay.split()[3]
        edge = a.filter(ImageFilter.MaxFilter(7))
        shadow = Image.new('RGBA', (W, H), (12, 11, 30, 0))
        shadow.putalpha(edge.point(lambda v: min(255, v)))
        soft = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        soft.putalpha(a.filter(ImageFilter.GaussianBlur(10)).point(lambda v: v * 3 // 4))
        cv.alpha_composite(soft)
        cv.alpha_composite(shadow)
        cv.alpha_composite(lay)
        ty += 104
    out = f'{tmp}/cover.png'
    cv.convert('RGB').save(out)
    return out, {'focus': focus, 'hook_shift': s, 'defects': bad}


def bright_start(vid, t0, span=40.0, step=0.5):
    """The first moment at or after t0 where the trailer shows a bright, clear picture (mean light 70 or more, real
    detail, and the same a second later, so not a flash): the window never opens on a dark or empty frame."""
    import numpy as np
    for k in range(int(span / step)):
        t = t0 + k * step
        ok = True
        for dt in (0.0, 1.0):
            raw = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-ss', f'{t + dt:.2f}', '-i', vid, '-frames:v', '1',
                                  '-vf', 'scale=160:90,format=gray', '-f', 'rawvideo', '-'], capture_output=True).stdout
            if len(raw) < 160 * 90:
                return t0
            g = np.frombuffer(raw[:160 * 90], dtype=np.uint8).reshape(90, 160).astype(float)
            edge = np.abs(np.diff(g, axis=1)).mean()
            if g.mean() < 70 or g.std() < 30 or edge < 4:
                ok = False
                break
        if ok:
            print(f'samples: the window opens at {t:.1f} s (bright and clear)', flush=True)
            return t
    print(f'samples: no bright frame within {span:.0f} s of {t0:.1f}; kept', flush=True)
    return t0


def run(spec_path, out):
    t0 = time.time()
    spec = json.load(open(spec_path))
    tmp = tempfile.mkdtemp(prefix='sample-')
    import render_job as RJ
    vid = RJ.fetch(spec['trailer'])
    arts = FP.keyart({'game': spec['game'], 'footage': [spec['trailer']] + spec.get('art', []),
                      'footage_source': spec.get('footage_source')}, RJ.C.U)
    if not arts:
        raise ValueError('samples: no key art found')
    portrait = [a for a in arts if Image.open(a).height > Image.open(a).width]
    cover_art = (portrait or arts)[0]
    ground_art = (sorted([a for a in arts if a not in portrait], key=lambda a: -Image.open(a).width) or arts)[0]
    cov, cinfo = cover(spec, cover_art, tmp)
    body, win = body_layer(spec, ground_art)
    bp = f'{tmp}/body.png'
    body.save(bp)
    x, y, ww, wh = win
    st0 = bright_start(vid, float(spec.get('start', 0)) + float(spec.get('hold', 1.0)))
    mask = rounded((ww, wh), RADIUS, (255, 255, 255, 255)).split()[3]
    mp = f'{tmp}/mask.png'
    mask.save(mp)
    hold, secs = float(spec.get('hold', 1.0)), float(spec.get('secs', 14))
    st = st0 - hold                              # the window opens on a bright, clear shot (v2)
    raw = f'{tmp}/raw.mkv'
    fc = (f"[2:v]trim=start={st0:.3f}:duration={secs:.3f},setpts=PTS-STARTPTS,split=2[s1][s2];"
          f"[s1]scale={ww}:{wh}:force_original_aspect_ratio=increase:flags=bilinear,crop={ww}:{wh},"
          f"boxblur=28:2,eq=brightness=-0.10:saturation=0.9[sb];"   # an ultrawide trailer: soft bars of its own picture
          f"[s2]scale={ww}:{wh}:force_original_aspect_ratio=decrease:flags=lanczos[sf];"
          f"[sb][sf]overlay=(W-w)/2:(H-h)/2,format=rgba[t];[3:v]format=gray,scale={ww}:{wh}[m];"
          f"[t][m]alphamerge[tw];[1:v][tw]overlay={x}:{y}:shortest=1,fps=30,format=yuv420p,setsar=1[b];"
          f"[0:v]scale={W}:{H},fps=30,format=yuv420p,setsar=1,trim=duration={hold:.3f}[c];"
          f"[c][b]concat=n=2:v=1:a=0[v];"
          f"[2:a]atrim=start={st:.3f}:duration={hold + secs:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.3,"
          f"afade=t=out:st={hold + secs - 0.6:.3f}:d=0.6[a]")
    subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-loop', '1', '-t', f'{hold:.3f}', '-i', cov,
                    '-loop', '1', '-t', f'{secs:.3f}', '-i', bp, '-i', vid, '-loop', '1', '-i', mp,
                    '-filter_complex', fc, '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-preset', 'ultrafast',
                    '-qp', '0', '-c:a', 'pcm_s16le', '-t', f'{hold + secs:.3f}', raw], check=True)
    import outro
    outro.append(raw, out, style='neon', accent=ACCENT)
    Image.open(cov).save(out.replace('.mp4', '-cover.png'))
    body.convert('RGB').save(out.replace('.mp4', '-frame.png'))
    info = {'name': os.path.basename(out), 'secs': round(time.time() - t0, 1), 'cover_art': os.path.basename(cover_art),
            'ground_art': os.path.basename(ground_art), 'arts_found': len(arts), 'cover': cinfo, 'window': list(win), 'window_start_s': round(st0, 2),
            'art_urls': spec.get('_art_note', '')}
    json.dump(info, open(out.replace('.mp4', '-info.json'), 'w'), indent=1, ensure_ascii=False, default=str)
    print('SAMPLE_JSON: ' + json.dumps(info, ensure_ascii=False, default=str), flush=True)


if __name__ == '__main__':
    run(sys.argv[1], sys.argv[2])
