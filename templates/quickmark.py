#!/usr/bin/env python3
"""Quick-post image: watermark plus thin strip (Mohammad, 10 Dec 2026, before The Game Awards).

One official image in, one branded JPEG out for X and Threads. The picture itself is left alone: full, uncropped, not
recoloured, only scaled down so its long side is at most 2048 px. Two marks are added, and both are always present:

  1. A watermark ON the picture: the play mark, «ديجيتال لاونج» and @the_digilounge, small, at about 70% opacity on a
     soft dark fade, set in about 5% of the width from the edges. Corner order bottom right, bottom left, top left: a
     corner that holds a face, a logo or printed text is skipped (faces by OpenCV's frontal-face model, logos and
     text by the density of hard edges in the corner).
  2. A strip BELOW the picture, extra height of about 6% of the picture height (never laid over it): ground #141332, a
     thin azure rule on top; right to left the mark and the name, «المصدر: ...» in the centre, the date on the left in
     Western digits. Dubai type. No pink.

    python3 templates/quickmark.py <image url or file> --source "<Arabic source>" --date "10 Dec 2026" --out out.jpg
                                   [--json out.json]
Exit 0 with the image written; any other exit writes nothing (the caller then posts text only; an unmarked image is
never posted). A watchdog stops the step at QUICK_LIMIT seconds. Off switch: ops/cadence.json "quick_watermark": false.
"""
import argparse
import io
import json
import os
import re
import signal
import sys
import time
import urllib.parse
import urllib.request

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
FONTS = os.environ.get('DUBAI_FONTS', '/root/fonts-private/dubai').rstrip('/') + '/'
MARK = os.path.join(HERE, 'digi-mark.jpg')
AR = dict(direction='rtl', language='ar')
GROUND, AZURE, INK, BODY = (0x14, 0x13, 0x32), (0x28, 0xB6, 0xF6), (0xF4, 0xF3, 0xFF), (0xC9, 0xC8, 0xE6)
NAME, HANDLE = 'ديجيتال لاونج', '@the_digilounge'
LONG_MAX = 2048
MAX_BYTES = 5 * 1024 * 1024
QUICK_LIMIT = 110                     # seconds; the caller gives up at 2 minutes and posts text only
WM_ALPHA = 0.70
INSET = 0.05                          # of the picture width
STRIP = 0.06                          # of the picture height
BUSY = 0.075                          # share of hard-edge pixels above which a corner holds text or a logo
UA = 'Mozilla/5.0 (X11; Linux x86_64) dxb-quickmark'
# Never official: social reposts, fan hosts, chat uploads (the caller must pass an official image URL).
NOT_OFFICIAL = ('pbs.twimg.com', 'video.twimg.com', 'twitter.com', 'x.com', 'i.redd.it', 'preview.redd.it',
                'imgur.com', 'i.imgur.com', 'cdn.discordapp.com', 'media.discordapp.net', 'fbcdn.net',
                'cdninstagram.com', 'tiktokcdn.com', 'pinimg.com', 'deviantart', 'fandom.com', 'wikia.nocookie.net')
MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر']
EN = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec']


def switch_on():
    try:
        with open(os.path.join(REPO, 'ops', 'cadence.json'), encoding='utf-8') as f:
            return json.load(f).get('quick_watermark', True) is not False
    except (OSError, ValueError):
        return True


def font(weight, size):
    path = f'{FONTS}Dubai-{weight}.ttf'
    if not os.path.exists(path):
        raise FileNotFoundError(f'{path} is missing (the Dubai font is fetched by the workflow, never committed)')
    return ImageFont.truetype(path, max(8, int(size)))


def arabic_date(date):
    """'10 Dec 2026' or '2026-12-10' -> '10 ديسمبر 2026' (Western digits)."""
    date = date.strip()
    m = re.match(r'^(\d{4})-(\d{2})-(\d{2})$', date)
    if m:
        return f'{int(m.group(3))} {MONTHS[int(m.group(2)) - 1]} {m.group(1)}'
    day, month, year = date.split()
    return f'{int(day)} {MONTHS[EN.index(month[:3].lower())]} {year}'


def fetch(src):
    if os.path.exists(src):
        return Image.open(src)
    u = urllib.parse.urlparse(src)
    if u.scheme != 'https':
        raise ValueError('image must be an https URL')
    host = (u.hostname or '').lower()
    if any(h in host for h in NOT_OFFICIAL):
        raise ValueError(f'{host} is not an official source (social, fan or chat host)')
    req = urllib.request.Request(src, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=40) as r:
        data = r.read(40 * 1024 * 1024)
    return Image.open(io.BytesIO(data))


def fit(im):
    im = im.convert('RGB')
    w, h = im.size
    s = LONG_MAX / max(w, h)
    if s < 1:                          # only ever scaled down, never up, never cropped
        im = im.resize((round(w * s), round(h * s)), Image.LANCZOS)
    return im


def round_mark(size):
    mark = Image.open(MARK).convert('RGB').resize((size * 4, size * 4), Image.LANCZOS)
    mask = Image.new('L', mark.size, 0)
    ImageDraw.Draw(mask).ellipse((0, 0, mark.width - 1, mark.height - 1), fill=255)
    return mark.resize((size, size), Image.LANCZOS), mask.resize((size, size), Image.LANCZOS)


def watermark_layer(W):
    """The watermark block (RGBA, text and mark at full strength; opacity applied when it is laid down)."""
    size = max(44, round(W * 0.040))          # 44 px floor: the handle stays readable on a 600 px capsule
    fn, fh = font('Bold', size * 0.52), font('Medium', size * 0.36)
    probe = ImageDraw.Draw(Image.new('RGB', (10, 10)))
    tw = max(probe.textlength(NAME, font=fn, **AR), probe.textlength(HANDLE, font=fh))
    gap = round(size * 0.28)
    bw, bh = round(size + gap + tw) + 2, size
    layer = Image.new('RGBA', (bw, bh), (0, 0, 0, 0))
    mark, mask = round_mark(size)
    layer.paste(mark, (bw - size, 0), mask)
    d = ImageDraw.Draw(layer)
    x_right = bw - size - gap
    d.text((x_right, size * 0.30), NAME, font=fn, fill=INK + (255,), anchor='rm', **AR)
    d.text((x_right, size * 0.76), HANDLE, font=fh, fill=BODY + (255,), anchor='rm')
    return layer


def corner_boxes(W, H, bw, bh):
    ix = round(W * INSET)
    iy = min(round(W * INSET), round(H * 0.08))
    return {'bottom right': (W - ix - bw, H - iy - bh), 'bottom left': (ix, H - iy - bh), 'top left': (ix, iy)}


def faces(im):
    try:
        import cv2
        import numpy as np
    except ImportError:
        return []
    g = cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2GRAY)
    s = 640 / max(g.shape)
    small = cv2.resize(g, (round(g.shape[1] * s), round(g.shape[0] * s))) if s < 1 else g
    s = min(s, 1)
    found = []
    for name in ('haarcascade_frontalface_default.xml', 'haarcascade_profileface.xml'):
        det = cv2.CascadeClassifier(os.path.join(cv2.data.haarcascades, name))
        for (x, y, w, h) in det.detectMultiScale(small, scaleFactor=1.1, minNeighbors=6, minSize=(18, 18)):
            found.append((x / s, y / s, (x + w) / s, (y + h) / s))
    return found


def busyness(im, box):
    """Share of hard-edge pixels in the box: printed text and logos are dense with them, skies and walls are not."""
    try:
        import cv2
        import numpy as np
    except ImportError:
        return 0.0
    x0, y0, x1, y1 = [round(v) for v in box]
    crop = np.asarray(im.crop((max(0, x0), max(0, y0), min(im.width, x1), min(im.height, y1))).convert('L'))
    if crop.size == 0:
        return 0.0
    e = cv2.Canny(crop, 120, 240)
    return float((e > 0).mean())


def overlaps(a, b):
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


def choose_corner(im, bw, bh):
    W, H = im.size
    pad = round(bw * 0.15)
    fs = faces(im)
    notes, best = [], None
    for name, (x, y) in corner_boxes(W, H, bw, bh).items():
        box = (x - pad, y - pad, x + bw + pad, y + bh + pad)
        face = any(overlaps(box, f) for f in fs)
        busy = busyness(im, box)
        notes.append(f'{name}: face {"yes" if face else "no"}, edges {busy:.3f}')
        if not face and busy <= BUSY:
            return name, (x, y), notes
        if not face and (best is None or busy < best[2]):
            best = (name, (x, y), busy)
    # Every corner is busy (a HUD, printed text): slide along the bottom and top edges, same inset, for the
    # cleanest stretch with no face, and take it when it is clearly cleaner than the best corner.
    ix = round(W * INSET)
    iy = min(round(W * INSET), round(H * 0.08))
    step = max(8, round(W * 0.025))
    slide = None
    for edge, y in (('bottom', H - iy - bh), ('top', iy)):
        for x in range(ix, W - ix - bw + 1, step):
            box = (x - pad, y - pad, x + bw + pad, y + bh + pad)
            if any(overlaps(box, f) for f in fs):
                continue
            busy = busyness(im, box)
            if slide is None or busy < slide[2]:
                slide = (f'{edge} edge at {round(100 * x / W)}% from the left', (x, y), busy)
    if slide and (best is None or slide[2] < best[2] * 0.8):
        notes.append(f'every corner busy: {slide[0]}, edges {slide[2]:.3f}, the cleanest stretch of the edges')
        return slide[0], slide[1], notes
    if best:
        notes.append(f'every corner busy: {best[0]}, the least busy without a face')
        return best[0], best[1], notes
    notes.append('a face in every corner: bottom right')
    return 'bottom right', corner_boxes(W, H, bw, bh)['bottom right'], notes


def lay_watermark(im, layer, pos):
    """A soft dark fade under the block, then the block at about 70% opacity. Nothing else on the picture changes."""
    bw, bh = layer.size
    x, y = pos
    m = round(bh * 0.9)
    fade = Image.new('L', (bw + 2 * m, bh + 2 * m), 0)
    from PIL import ImageStat
    lum = ImageStat.Stat(im.convert('L').crop((max(0, x), max(0, y), min(im.width, x + bw), min(im.height, y + bh)))).mean[0]
    depth = int(min(190, max(120, 120 + (lum - 100) * 0.7)))     # a darker fade on bright ground, same softness
    ImageDraw.Draw(fade).rounded_rectangle((m * 0.55, m * 0.55, bw + m * 1.45, bh + m * 1.45), radius=m, fill=depth)
    fade = fade.filter(ImageFilter.GaussianBlur(m * 0.45))
    base = im.convert('RGBA')
    dark = Image.new('RGBA', fade.size, (8, 8, 20, 0))
    dark.putalpha(fade)
    base.alpha_composite(dark, (x - m, y - m))
    a = layer.getchannel('A').point(lambda v: round(v * WM_ALPHA))
    layer = layer.copy()
    layer.putalpha(a)
    base.alpha_composite(layer, (x, y))
    return base.convert('RGB')


def rule_colour(certainty):
    """The thin rule above the strip says how sure the news is (certainty.py, 25 Dec 2026); azure without a value."""
    try:
        import certainty as CT
        return CT.COLOUR.get(certainty, AZURE) if certainty and CT.on() else AZURE
    except ImportError:
        return AZURE


def strip(W, H, source, date, rule_col=AZURE):
    sh = max(56, min(160, round(H * STRIP)))
    s = Image.new('RGB', (W, sh), GROUND)
    d = ImageDraw.Draw(s)
    rule = max(2, round(sh * 0.05))
    d.rectangle((0, 0, W, rule - 1), fill=rule_col)
    cy = rule + (sh - rule) / 2
    ms = round((sh - rule) * 0.62)
    fs = min((sh - rule) * 0.40, W * 0.030)
    m = round(W * 0.03)
    mark, mask = round_mark(ms)
    s.paste(mark, (W - m - ms, round(cy - ms / 2)), mask)
    fn = font('Bold', fs)
    name_r = W - m - ms - round(ms * 0.3)
    d.text((name_r, cy), NAME, font=fn, fill=INK, anchor='rm', **AR)
    name_w = d.textlength(NAME, font=fn, **AR)
    fd = font('Medium', fs * 0.92)
    dt_txt = arabic_date(date)
    d.text((m, cy), dt_txt, font=fd, fill=BODY, anchor='lm', **AR)
    date_w = d.textlength(dt_txt, font=fd, **AR)
    src = source.strip()
    if not src.startswith('المصدر'):
        src = 'المصدر: ' + src
    room = W - 2 * m - ms - name_w - date_w - 4 * round(ms * 0.3)
    size = fs * 0.92
    fsrc = font('Medium', size)
    while d.textlength(src, font=fsrc, **AR) > room and size > fs * 0.6:
        size -= 1
        fsrc = font('Medium', size)
    if d.textlength(src, font=fsrc, **AR) > room and '(' in src:
        src = src.split('(')[0].strip()            # the Latin bracket goes first when there is no room
    left_end, right_start = m + date_w, name_r - name_w
    d.text(((left_end + right_start) / 2, cy), src, font=fsrc, fill=BODY, anchor='mm', **AR)
    return s


def make(src, source, date, out, info=None, certainty=None):
    t0 = time.time()
    im = fit(fetch(src))
    W, H = im.size
    layer = watermark_layer(W)
    corner, pos, notes = choose_corner(im, *layer.size)
    pic = lay_watermark(im, layer, pos)
    st = strip(W, H, source, date, rule_colour(certainty))
    full = Image.new('RGB', (W, H + st.height), GROUND)
    full.paste(pic, (0, 0))
    full.paste(st, (0, H))
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    q = 90
    while True:
        buf = io.BytesIO()
        full.save(buf, 'JPEG', quality=q, optimize=True, progressive=True)
        if buf.tell() <= MAX_BYTES or q <= 60:
            break
        q -= 8
    with open(out, 'wb') as f:
        f.write(buf.getvalue())
    r = {'out': out, 'picture': [W, H], 'size': list(full.size), 'strip_h': st.height, 'corner': corner,
         'corner_notes': notes, 'bytes': buf.tell(), 'quality': q, 'secs': round(time.time() - t0, 2)}
    if info is not None:
        info.update(r)
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('image')
    ap.add_argument('--source', required=True)
    ap.add_argument('--date', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--json')
    ap.add_argument('--certainty', default='', help='confirmed, reported, unverified, ours or breaking: the rule\'s colour')
    a = ap.parse_args()
    if not switch_on():
        print('quickmark: off (ops/cadence.json quick_watermark false): post text only')
        return 3
    signal.signal(signal.SIGALRM, lambda *_: (_ for _ in ()).throw(TimeoutError('quickmark: over the time limit')))
    signal.alarm(QUICK_LIMIT)
    try:
        r = make(a.image, a.source, a.date, a.out, certainty=a.certainty)
    except Exception as e:                              # noqa: BLE001  any failure: no image, the caller posts text only
        if os.path.exists(a.out):
            os.remove(a.out)
        print(f'quickmark: failed: {type(e).__name__}: {e}')
        return 1
    finally:
        signal.alarm(0)
    print(f'quickmark: {r["out"]} {r["size"][0]}x{r["size"][1]}, watermark {r["corner"]}, {r["bytes"] // 1024} KB, '
          f'{r["secs"]} s')
    if a.json:
        with open(a.json, 'w', encoding='utf-8') as f:
            json.dump(r, f, ensure_ascii=False, indent=1)
    return 0


if __name__ == '__main__':
    sys.exit(main())
