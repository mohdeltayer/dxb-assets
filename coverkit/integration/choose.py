"""Turn a viewer's choice into a plate (replay 16). The choice is what an eye can say in one line:

  {"src": url, "t": seconds or null, "kind": ..., "x": 0.54, "y": 0.30, "head": 0.25, "s": null}

src   the official picture (or trailer, with t = the second of the frame)
x, y  the centre of the character's head, as shares of the picture's width and height
head  the head's height (hair, hat or helmet included) as a share of the picture's height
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


def lifted(p, g):
    """The same picture, exposed brighter: a plain gamma curve, blacks and whites stay where they are."""
    return p.point([round(255 * (v / 255) ** (1 / g)) for v in range(256)] * 3)


def plate(im, c):
    if c.get('lift'):
        im = lifted(im, min(float(c['lift']), MAX_LIFT))
    s, x0, y0 = placement(im, c)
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
    hh = c['head'] * im.height * s
    cx, cy = c['x'] * im.width * s + x0, c['y'] * im.height * s + y0
    return [round(cx - hh / 2), round(cy - hh / 2), round(hh), round(hh)]
