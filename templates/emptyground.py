"""Empty ground and the headline across the picture edge (advisor order, 15 Dec 2026, after the TGA 5.77 million
viewers Reel: its cover was a small 16:9 band on our empty ground, the hook half over the picture and half off it).

empty_share(img): the share of the frame's rows that are our template ground and nothing else (the indigo #141332
family with its wave lines, no picture, no text). A full-screen cover reads near 0; the TGA band cover read about 0.6.
picture_rows(img): (top, bottom) of the largest run of rows that carry a picture, or None.
crossing(img): True when a block of bright text rows runs across the top or bottom edge of that picture run (part of
the line on the picture, part on the ground).
check(video, until=3.0): reads frames over the first `until` seconds (only the cover's own frames when `cover_secs`
is given) and returns a list of faults: 'empty ground N% at Ts' (more than 40%) and 'headline crosses the picture
edge at Ts'. CLI: python3 templates/emptyground.py <video> [--until 3] [--cover-secs S]."""
import json
import os
import subprocess
import sys
import tempfile

STILL_LEVELS = 10     # a row whose mean colour moves more than this between body frames is picture, not our ground
LIMIT = 0.40          # more than 40% of the frame empty ground fails (advisor order, 15 Dec 2026, d)


def _arr(img):
    import numpy as np
    from PIL import Image
    im = img if hasattr(img, 'size') else Image.open(img)
    return np.asarray(im.convert('RGB').resize((270, 480)), dtype=np.int16)


def ground_mask(a):
    """Pixels of our ground: dark, blue over red and green (the indigo and its slightly lighter wave lines)."""
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return (b - r >= 12) & (b - g >= 12) & (b <= 120) & (r <= 70) & (g <= 70)


def ground_rows(a):
    """Per row: True when the row is ground only (at least 97% ground pixels)."""
    return ground_mask(a).mean(axis=1) >= 0.97


def empty_share(img):
    return float(ground_rows(_arr(img)).mean())


def picture_mask(a):
    """Pixels of a picture: neither our ground, nor our white letters, nor their dark shadow."""
    lum = a.mean(axis=2)
    white = (a[..., 0] > 215) & (a[..., 1] > 215) & (a[..., 2] > 215)
    return ~ground_mask(a) & ~white & (lum > 30)


def picture_rows(img):
    a = _arr(img)
    pic = picture_mask(a).mean(axis=1) > 0.50     # a row mostly picture
    best, cur = None, None
    for y, p in enumerate(pic):
        if p:
            cur = (cur[0], y) if cur else (y, y)
            if not best or (cur[1] - cur[0]) > (best[1] - best[0]):
                best = cur
        else:
            cur = None
    return (best[0] / 480, best[1] / 480) if best and best[1] - best[0] >= 24 else None


def crossing(img):
    """A line of our white text running across the picture's top or bottom edge. The edge is where rows of ground
    (our ground with our letters and their shadow on it) meet rows of picture."""
    a = _arr(img)
    if ground_rows(a).mean() < 0.15:              # a full-screen picture has no edge to cross
        return False
    lum = a.mean(axis=2)
    white = (a[..., 0] > 215) & (a[..., 1] > 215) & (a[..., 2] > 215)
    backing = (ground_mask(a) | white | (lum < 45)).mean(axis=1) >= 0.93   # rows that are our ground with text on it
    edges = [y for y in range(1, 480) if backing[y] != backing[y - 1]]
    text = white.sum(axis=1) >= 6                  # a row with letters in it
    blocks, cur = [], None                         # runs of letter rows (a gap of 2 rows closes a line)
    for y, t in enumerate(text):
        if t:
            if cur and y - cur[1] <= 2:
                cur[1] = y
            else:
                cur = [y, y]
                blocks.append(cur)
    for y0, y1 in blocks:
        if y1 - y0 < 6:
            continue
        for edge in edges:
            if y0 + 3 <= edge <= y1 - 3:           # at least 3 rows of the line on each side of the edge
                return True
    return False


def frames(video, until, cover_secs=None):
    end = min(until, cover_secs) if cover_secs else until
    ts = [0.1] + [round(t, 2) for t in (0.9, 1.6, 2.2, 2.9) if t < end]
    out, tmp = [], tempfile.mkdtemp(prefix='eground-')
    for t in ts:
        p = os.path.join(tmp, f'f{t}.png')
        subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-ss', f'{t:.2f}', '-i', video, '-frames:v', '1', p],
                       check=False)
        if os.path.exists(p):
            out.append((t, p))
    return out


def thumb_of(video):
    """<reel>-thumb.jpg when the job kept its cover out of the video ("cover_in_video": false, 23 Dec 2026), or None."""
    p = os.path.splitext(video)[0] + '-thumb.jpg'
    return p if os.path.exists(p) else None


def check(video, until=3.0, cover_secs=None):
    faults = []
    thumb = thumb_of(video)
    if thumb:                                     # the cover is a picture beside the Reel: that picture is measured
        s = empty_share(thumb)
        return ([f'empty ground {round(s * 100)}% in the cover picture (more than {round(LIMIT * 100)}%)'] if s > LIMIT
                else []) + (['headline crosses the picture edge in the cover picture'] if crossing(thumb) else [])
    for t, p in frames(video, until, cover_secs):
        s = empty_share(p)
        if s > LIMIT:
            faults.append(f'empty ground {round(s * 100)}% at {t:.1f} s (more than {round(LIMIT * 100)}%)')
        if crossing(p):
            faults.append(f'headline crosses the picture edge at {t:.1f} s')
    return faults


def backdrop_on(root=None):
    """ops/cadence.json "body_backdrop" is "blur" (the default)."""
    root = root or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    try:
        return json.load(open(os.path.join(root, 'ops', 'cadence.json'), encoding='utf-8')).get('body_backdrop', 'blur') != 'ground'
    except Exception:                           # noqa: BLE001
        return True


# The body as reel.py draws it on the fixed layout, at _arr's 270x480 (28 Dec 2026, card adv-20261228-to-p1-server-faults-
# from-reel-desk). Our header band and the shade under the lines are laid over the blurred clip in the ground's own
# colour, so a dark blue or purple clip read as «plain ground» although it was there.
GROUND = (20, 19, 50)                           # cards_ar GROUND #141332
BOX = (629 / 1920, 1235 / 1920)                 # the 16:9 picture, full width
HEAD_ALPHA, HEAD_END, FOOT_ALPHA, FOOT_FROM = 225, 625 / 1920, 110, 1150 / 1920     # reel.HEAD_BAND and line_layer's shade
SEEN = 5.0                                      # the backdrop differs from our ground by this many levels or more

SHAPE = 2.0                                     # and it has at least this much light and dark in it


def _over_alpha():
    import numpy as np
    y = (np.arange(480) + 0.5) / 480
    a = np.where(y < HEAD_END, HEAD_ALPHA / 255 * np.clip(1 - y / HEAD_END, 0, 1) ** 0.8, 0.0)
    b = np.where(y > FOOT_FROM, FOOT_ALPHA / 255 * np.clip((y - FOOT_FROM) / (1 - FOOT_FROM), 0, 1) ** 0.8, 0.0)
    return a[:, None, None], b[:, None, None]


def _blurred(picture):
    """The clip as the backdrop: filled to 9:16, blurred, a little less colour, not yet dimmed (270x480x3 floats)."""
    import numpy as np
    from PIL import Image, ImageFilter
    im = picture.convert('RGB')
    im = im.resize((max(135, round(im.width * 240 / im.height)), 240), Image.BILINEAR)
    x = (im.width - 135) // 2
    a = np.asarray(im.crop((x, 0, x + 135, 240)).filter(ImageFilter.GaussianBlur(5)).resize((270, 480), Image.BICUBIC), dtype=float)
    g = a.mean(axis=2, keepdims=True)
    return g + (a - g) * 0.85


def compose(picture, dim):
    """One body frame as it will be drawn, without its text: `picture` over its own blurred copy at `dim`, under our band
    and shade. The render reads it before anything is encoded."""
    import numpy as np
    from PIL import Image
    a = np.clip(_blurred(picture) * np.array([dim, dim, dim + 0.06]), 0, 255)
    y0, y1 = round(BOX[0] * 480), round(BOX[1] * 480)
    a[y0:y1] = np.asarray(picture.convert('RGB').resize((270, y1 - y0)), dtype=float)
    for al in _over_alpha():
        a = a * (1 - al) + np.array(GROUND, dtype=float) * al
    return a.astype(np.int16)


def clip_shows(a):
    """True when the bands around the 16:9 picture are a dimmed copy of that picture, seen apart from our plain ground.
    The picture is read from the frame itself, its blurred copy is worked out, and the bands must be nearer to it than
    to the ground, by eye as well as by number (SEEN). A frame on the plain ground, with or without wave lines, fails."""
    import numpy as np
    from PIL import Image
    y0, y1 = round(BOX[0] * 480), round(BOX[1] * 480)
    B = _blurred(Image.fromarray(np.clip(a[y0 + 2:y1 - 2], 0, 255).astype('uint8')))
    al, be = _over_alpha()
    keep = (1 - al) * (1 - be)
    ground = np.array(GROUND, dtype=float)
    E, R = B * keep, a - ground * (1 - keep)
    lum = a.mean(axis=2)
    use = np.zeros(a.shape[:2], dtype=bool)
    use[70:y0 - 4], use[y1 + 4:476] = True, True            # above 70 the header band is nearly all there is
    text = lum > max(70.0, float(np.percentile(lum[use], 50)) + 45)
    pad = np.pad(text, 3)                                    # letters, with 3 px around them
    grown = np.zeros_like(text)
    for dy in range(7):
        for dx in range(7):
            grown |= pad[dy:dy + 480, dx:dx + 270]
    use &= ~grown
    if use.sum() < 4000 or not (E[use] ** 2).sum():
        return False
    k = float((R[use] * E[use]).sum() / (E[use] ** 2).sum())
    if not 0.15 <= k <= 1.2:
        return False
    miss = float(np.sqrt(((R - k * E)[use] ** 2).mean()))
    plain = float(np.sqrt(((a - ground)[use] ** 2).mean()))
    shape = float((R[use].mean(axis=1) / keep[..., 0][np.nonzero(use)[0], 0]).std())   # light and dark in it, not one flat tone
    return plain >= SEEN and shape >= SHAPE and miss < 0.6 * plain


def body_ground(video, end_card=2.2):
    """(Mohammad, 15 Dec 2026, 7) With the blurred backdrop on, a footage Reel's body never shows the plain ground above
    and below the trailer: three body frames (30, 50 and 70% of the body) are read; two or more with more than 25% of
    the frame our plain ground fail. Returns the fault or None.
    Static ground only (Mohammad, 17 Dec 2026, card prod-20261217-plain-ground-check, "Fix the check"): a row counts
    as our ground only when it is ground-coloured in all three frames AND its colour holds still between them (our
    ground is static; a blurred copy of the clip moves and changes with the shots). A dark-blue night trailer's blurred
    backdrop no longer reads as plain ground; a Reel that truly shows our ground still fails."""
    import numpy as np
    try:
        dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', video],
                                   capture_output=True, text=True, timeout=60).stdout.strip())
    except Exception:                           # noqa: BLE001
        return None
    body = max(0.0, dur - end_card)
    tmp, frames_ = tempfile.mkdtemp(prefix='bground-'), []
    for q in (0.3, 0.5, 0.7):
        t = body * q
        p = os.path.join(tmp, f'b{q}.png')
        subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-ss', f'{t:.2f}', '-i', video, '-frames:v', '1', p],
                       check=False)
        if os.path.exists(p):
            frames_.append((t, _arr(p)))
    return ground_fault(frames_)


def ground_fault(frames_):
    """body_ground's judgement on [(seconds, 270x480 array)]; also read before the render on composed frames."""
    import numpy as np
    if len(frames_) < 2:
        return None
    arrs = [a for _, a in frames_]
    grs = [ground_rows(a) for a in arrs]
    means = [a.mean(axis=1) for a in arrs]                             # (rows, 3) mean colour per row
    hits = []
    for i, (t, a) in enumerate(frames_):
        moved = np.zeros_like(grs[i])
        for j in range(len(arrs)):
            if j != i:                                                 # ground-coloured in both, but its colour moved
                moved |= grs[j] & (np.abs(means[i] - means[j]).max(axis=1) > STILL_LEVELS)
        s = float((grs[i] & ~moved).mean())
        if s > 0.25 and not clip_shows(a):                             # 28 Dec 2026: the dark clip itself is not ground
            hits.append(f'{t:.1f} s ({round(s * 100)}%)')
    return ('plain ground above and below the trailer at ' + ', '.join(hits)) if len(hits) >= 2 else None


def main(argv):
    if not argv:
        print(__doc__)
        return 0
    if argv[0] == 'body':
        print(json.dumps({'body_ground': body_ground(argv[1])}, ensure_ascii=False))
        return 0
    if argv[0] == 'share':
        for p in argv[1:]:
            print(p, round(empty_share(p), 3), picture_rows(p), 'crosses' if crossing(p) else '')
        return 0
    until = float(argv[argv.index('--until') + 1]) if '--until' in argv else 3.0
    cs = float(argv[argv.index('--cover-secs') + 1]) if '--cover-secs' in argv else None
    f = check(argv[0], until, cs)
    print(json.dumps({'faults': f}, ensure_ascii=False))
    return 1 if f else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
