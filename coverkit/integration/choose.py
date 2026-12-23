"""Turn a viewer's choice into a plate (replay 16). The choice is what an eye can say in one line:

  {"src": url, "t": seconds or null, "kind": ..., "x": 0.54, "y": 0.30, "head": 0.25, "s": null}

src   the official picture (or trailer, with t = the second of the frame)
x, y  the centre of the character's head, as shares of the picture's width and height
head  the head's height (hair, hat or helmet included) as a share of the picture's height
box   (replay 17, used instead of x, y and head) [left, top, right, bottom] of the whole head with hair, hat, ears and
      horns, as shares of the picture: the whole box stays in the frame or the picture is refused (HeadCut)
s     optional scale the viewer asks for instead of the computed one; under the filling scale the picture's own edge
      colour is carried on, for art on a plain ground only
extend  true: the head stays where it is asked even if that uncovers an edge, carried on the same way
mirror  true: the uncovered strip is the picture mirrored, for a strip that falls under the grid tile's lower edge
bottom  optional: nothing below this share of the picture is shown (subtitles, a HUD)
lift  optional: exposure lift for a dark official picture, 1.0 (none) to 2.0
yc    optional: where the head's centre goes on the canvas

The head goes to the middle of the band between the top of the grid tile (240) and the headline (1080), about 380 px tall.
Nothing is judged here: whoever chose looks at the finished cover."""
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import aim  # noqa: E402

W, H = 1080, 1920
HEAD_PX, HEAD_Y, HEAD_X = 380, 740, 540
MAX_LIFT = 2.0      # more than this turns a night scene grey
BOTTOM_ZOOM = 2.6   # a subtitle cropped off is worth a slightly softer picture
TOP = 250           # the grid tile starts at 240: a head should not start above it when the picture allows


def frame(src, t, out):
    """One frame of an official trailer at t seconds. HLS is read from the start (its fMP4 segments do not decode
    while seeking), then the exact frame is taken from the local copy; the same source and time always give the same frame."""
    clip = Path(str(out) + '.mp4')
    try:
        subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', str(src), '-t', str(float(t) + 2), '-map', '0:v:0',
                        '-c', 'copy', str(clip)], capture_output=True, timeout=240)
        subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-ss', str(max(0.0, float(t) - 8)), '-copyts',
                        '-i', str(clip), '-vf', f'select=gte(t\\,{float(t)})',
                        '-frames:v', '1', str(out)], capture_output=True, timeout=240)
    finally:
        clip.unlink(missing_ok=True)
    return out


def placement(im, c):
    if c.get('box'):
        return placement_box(im, c)
    hp = max(1.0, c['head'] * im.height)
    cover = aim.cover_scale(im)
    if c.get('bottom') and not c.get('s'):
        s = max(cover, min(BOTTOM_ZOOM, H / (c['bottom'] * im.height)))
        return s, *aim.clamp_offset(im, s, (c.get('xc') or HEAD_X) - c['x'] * im.width * s, 0)
    s = c.get('s') or min(max(HEAD_PX / hp, cover), max(aim.MAX_ZOOM, cover))
    if not c.get('s') and s < aim.MAX_ZOOM and c['y'] * im.height * s > HEAD_Y:
        # the head sits low in the picture: zoom just enough to lift it clear of the headline
        s = min(aim.MAX_ZOOM, max(s, (H - HEAD_Y) / max(1, (1 - c['y']) * im.height)))
    hh = hp * s
    yc = c.get('yc') or max(HEAD_Y, TOP + hh / 2)
    x0, y0 = (c.get('xc') or HEAD_X) - c['x'] * im.width * s, yc - c['y'] * im.height * s
    if s >= cover - 1e-6 and not c.get('extend'):
        x0, y0 = aim.clamp_offset(im, s, x0, y0)
    return s, x0, y0


class HeadCut(ValueError):
    """The whole head cannot be shown from this picture: it is refused, never cut."""


ZONE = (36, 256, 1044, 1070)    # where a whole head must lie: inside the grid tile (it starts at 240), above the headline
PAD = 0.06                      # air kept round the head, as a share of its height
SKY = 340                       # at most this much background is carried up above a picture whose head sits near its top
EDGE = 0.004                    # a head box that touches the picture's own edge is already cut in the picture


def placement_box(im, c):
    """Replay 17 (Mohammad, 23 Dec 2026, "fix the head cuts"): the choice names the four edges of the WHOLE head, with
    hair, hat, helmet, ears and horns, and the whole box is kept inside ZONE. The size nearest HEAD_PX that manages it
    wins; when no size does, the picture is refused (HeadCut). No picture is ever placed with the head over an edge."""
    l, t, r, b = c['box']
    if not (0 <= l < r <= 1 and 0 <= t < b <= 1):
        raise ValueError(f'head box is not a box: {c["box"]}')
    if l <= EDGE or t <= EDGE or r >= 1 - EDGE or b >= 1 - EDGE:
        raise HeadCut('the picture itself cuts the head')
    bw, bh = (r - l) * im.width, (b - t) * im.height
    cover = aim.cover_scale(im)
    top = max(aim.MAX_ZOOM, cover)
    want = min(max(HEAD_PX / bh, cover), top)
    n = 60
    tries = sorted({cover + (top - cover) * i / n for i in range(n + 1)} | {want}, key=lambda s: abs(s - want))
    for s in tries:
        m = PAD * bh * s
        w, h = bw * s + 2 * m, bh * s + 2 * m
        if w > ZONE[2] - ZONE[0] or h > ZONE[3] - ZONE[1]:
            continue
        cx, cy = (l + r) / 2 * im.width * s, (t + b) / 2 * im.height * s
        yc = min(max(HEAD_Y, ZONE[1] + h / 2), ZONE[3] - h / 2)
        x0, y0 = aim.clamp_offset(im, s, HEAD_X - cx, yc - cy)
        if y0 + cy - h / 2 < ZONE[1]:            # no room above the head in the picture: carry its top edge up, softly
            y0 = min(SKY, ZONE[1] + h / 2 - cy)
        if c.get('bottom'):                      # nothing below this share of the picture: subtitles, a HUD
            y0 = max(y0, H - c['bottom'] * im.height * s)
            if y0 > SKY:
                continue
        X0, Y0 = cx + x0 - w / 2, cy + y0 - h / 2
        if X0 >= ZONE[0] and Y0 >= ZONE[1] and X0 + w <= ZONE[2] and Y0 + h <= ZONE[3]:
            return s, x0, y0
    raise HeadCut('the whole head does not fit above the headline from this picture')


def lifted(p, g):
    """The same picture, exposed brighter: a plain gamma curve, blacks and whites stay where they are."""
    return p.point([round(255 * (v / 255) ** (1 / g)) for v in range(256)] * 3)


def with_sky(im, s, x0, y0):
    """The placed picture with its top edge carried up: the colours of its first rows, blurred more the higher they go."""
    import cv2
    from PIL import Image
    y = int(round(y0))
    p = np.asarray(aim.render(im, s, x0, 0.0))
    out = np.empty_like(p)
    out[y:] = p[:H - y]
    # the picture mirrored about its edge gives the grain, its edge colours give the light; the mirror is blurred at once
    # and fades out within 40 px, long before a head could show in it
    edge = p[2:8].astype(np.float32).mean(axis=0, keepdims=True)
    for k in range(y):
        up = y - k
        far = cv2.GaussianBlur(edge, (0, 0), sigmaX=1 + up / 5, sigmaY=1, borderType=cv2.BORDER_REPLICATE)[0]
        near = p[min(2 + up, 40)].astype(np.float32)
        m = max(0.0, 1 - up / 24)
        out[k] = np.clip(near * m + far * (1 - m), 0, 255)
    for i in range(3):                           # the first rows of a scaled picture can be a dark line
        out[y + i] = p[3]
    return Image.fromarray(out)


def plate(im, c):
    if c.get('lift'):
        im = lifted(im, min(float(c['lift']), MAX_LIFT))
    s, x0, y0 = placement(im, c)
    if c.get('box') and y0 >= 1:
        return with_sky(im, s, x0, y0), s
    if s >= aim.cover_scale(im) - 1e-6 and not c.get('extend'):
        return aim.render(im, s, x0, y0), s
    import cv2
    from PIL import Image
    a = np.asarray(im.resize((round(im.width * s), round(im.height * s)), Image.Resampling.LANCZOS))
    l, t = round(x0), round(y0)
    a = a[max(0, -t):max(0, -t) + H - max(0, t), max(0, -l):max(0, -l) + W - max(0, l)]
    t, l = max(0, t), max(0, l)
    a = cv2.copyMakeBorder(a, t, max(0, H - t - a.shape[0]), l, max(0, W - l - a.shape[1]), cv2.BORDER_REFLECT_101 if c.get('mirror') else cv2.BORDER_REPLICATE)
    return Image.fromarray(a), s


def head_box(im, c):
    """The viewer's head box on the canvas, for the record."""
    s, x0, y0 = placement(im, c)
    if c.get('box'):
        l, t, r, b = c['box']
        return [round(l * im.width * s + x0), round(t * im.height * s + y0), round((r - l) * im.width * s),
                round((b - t) * im.height * s)]
    hh = c['head'] * im.height * s
    cx, cy = c['x'] * im.width * s + x0, c['y'] * im.height * s + y0
    return [round(cx - hh / 2), round(cy - hh / 2), round(hh), round(hh)]
