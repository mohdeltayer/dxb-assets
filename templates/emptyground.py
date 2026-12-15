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


def check(video, until=3.0, cover_secs=None):
    faults = []
    for t, p in frames(video, until, cover_secs):
        s = empty_share(p)
        if s > LIMIT:
            faults.append(f'empty ground {round(s * 100)}% at {t:.1f} s (more than {round(LIMIT * 100)}%)')
        if crossing(p):
            faults.append(f'headline crosses the picture edge at {t:.1f} s')
    return faults


def main(argv):
    if not argv:
        print(__doc__)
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
