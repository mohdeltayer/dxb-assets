"""Our cards and the person plate inside the 16:9 window of the new default layout (Mohammad, 2 Dec 2026).

Every template takes the new layout: the trailer at 16:9 in the middle, the headline above, the story text below. A
numbers, reviews, list, explainer or quote card no longer fills the screen: its content (cropped to its own bounds) sits
in the 16:9 window over the game's trailer, which keeps playing behind it, dimmed. A people story's photo and name plate
sit in the window beside the running footage. Both are written as plain 16:9 clips that reel()'s showcase layout plays
like any footage (uncropped, in the box).

  card16(stages_or_png, secs, out, footage=None, theme=None)   -> out (1920x1080)
  person16(footage, start, secs, out, photo, name, role, credit=None, focus=(0.5, 0.4))   -> out (1920x1080)
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

W16, H16 = 1920, 1080
MARGIN = 0.06            # the card's share of the window kept clear at the top and bottom
DIM = 0.45               # the trailer behind a card: dimmed and softened so the card reads
SUB = 'showcards'        # under uploads; not numgfx's 'numbers/', so reel() plays these as footage


def _bbox(pngs):
    """The union of the non-transparent bounds of the stages (the card's content, without the empty canvas)."""
    from PIL import Image
    box = None
    for p in pngs:
        im = Image.open(p).convert('RGBA')
        b = im.split()[3].point(lambda v: 255 if v > 16 else 0).getbbox()
        if not b:
            continue
        box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
    if box is None:
        raise ValueError('showbox: the card is empty')
    pad = 24
    im = Image.open(pngs[-1])
    return (max(0, box[0] - pad), max(0, box[1] - pad), min(im.width, box[2] + pad), min(im.height, box[3] + pad))


def _ground(footage, secs, theme):
    """ffmpeg input args and the filter for the 16:9 ground: the trailer (dimmed, softened) or the theme's flat ground."""
    if footage:
        f, at = footage
        return (['-ss', f'{max(0.0, float(at)):.3f}', '-t', f'{secs:.3f}', '-i', f],
                f"scale={W16}:{H16}:force_original_aspect_ratio=increase,crop={W16}:{H16},boxblur=4:1,"
                f"eq=brightness=-{DIM * 0.5:.2f}:saturation=0.8,fps=30,setsar=1")
    col = '#141332'                         # the Digital Lounge ground (brand kit, 26 Sep 2026)
    return (['-f', 'lavfi', '-t', f'{secs:.3f}', '-i', f'color=c={col}:s={W16}x{H16}:r=30'], 'setsar=1')


def card16(card, secs, out, footage=None, theme=None):
    """A 16:9 clip of `secs`: the card's content (a png, or stages [(png, from second)]) centred in the window, as large
    as the window allows, over the trailer stretch `footage` = (file, start)."""
    stages = card if isinstance(card, list) else [(card, 0.0)]
    pngs = [p for p, _ in stages]
    x0, y0, x1, y1 = _bbox(pngs)
    cw, ch = x1 - x0, y1 - y0
    k = min((W16 * (1 - MARGIN)) / cw, (H16 * (1 - 2 * MARGIN)) / ch)
    sw, sh = int(cw * k) // 2 * 2, int(ch * k) // 2 * 2
    gin, gf = _ground(footage, secs, theme)
    args = ['ffmpeg', '-nostdin', '-y', '-v', 'error', *gin]
    fc = [f'[0:v]{gf},format=yuv420p[g0]']
    prev = 'g0'
    for i, (p, t) in enumerate(stages):
        args += ['-loop', '1', '-t', f'{secs:.3f}', '-i', p]
        end = stages[i + 1][1] if i + 1 < len(stages) else secs + 1
        fc.append(f'[{i + 1}:v]crop={cw}:{ch}:{x0}:{y0},scale={sw}:{sh}:flags=lanczos,format=rgba[c{i}]')
        fc.append(f"[{prev}][c{i}]overlay=(W-w)/2:(H-h)/2:enable='between(t,{t:.3f},{end:.3f})'[g{i + 1}]")
        prev = f'g{i + 1}'
    os.makedirs(os.path.dirname(out), exist_ok=True)
    subprocess.run(args + ['-filter_complex', ';'.join(fc), '-map', f'[{prev}]', '-an', '-t', f'{secs:.3f}',
                           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '12', '-pix_fmt', 'yuv420p', '-r', '30', out],
                   check=True)
    return out


def _plate(path, photo, name, role, credit, focus):
    """The person panel (transparent 1920x1080): the photo framed at the right, the name and role under it."""
    from PIL import Image, ImageDraw, ImageOps
    import fast_ar as A
    import ig_ar as G
    im = Image.new('RGBA', (W16, H16), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pw, ph = 560, 640
    px, py = W16 - pw - 90, 80
    edge = (40, 182, 246, 255)
    if photo and os.path.exists(photo):
        ph_im = Image.open(photo).convert('RGB')
        ph_im = ImageOps.fit(ph_im, (pw, ph), method=Image.LANCZOS, centering=tuple(focus or (0.5, 0.4)))
        im.paste(ph_im, (px, py))
        d.rectangle([px - 4, py - 4, px + pw + 4, py + ph + 4], outline=edge, width=6)
        ty = py + ph + 30
    else:
        ty = 330
    d.rounded_rectangle([px - 40, ty - 10, px + pw + 40, ty + 230], radius=22, fill=(20, 19, 50, 215))
    fb, fm, fs = A.F('Bold', 64), A.F('Medium', 48), A.F('Medium', 30)
    cx = px + pw // 2
    for text, f, y, fill in ((name, fb, ty + 8, (244, 243, 255, 255)), (role, fm, ty + 100, (201, 200, 230, 255)),
                             (credit, fs, ty + 175, (201, 200, 230, 200))):
        if not text:
            continue
        w = d.textlength(text, font=f, **G.AR)
        while w > pw + 60 and f.size > 28:
            f = A.F('Bold' if f is fb else 'Medium', f.size - 4)
            w = d.textlength(text, font=f, **G.AR)
        d.text((cx - w / 2, y), text, font=f, fill=fill, **G.AR)
    im.save(path)
    return path


def person16(footage, start, secs, out, photo, name, role, credit=None, focus=(0.5, 0.4)):
    """A 16:9 clip of the footage stretch (file, start, secs) with the person's photo and name plate laid in the window
    (no photo: the name plate alone); the footage keeps playing at the left."""
    png = os.path.splitext(out)[0] + '-plate.png'
    _plate(png, photo, name, role, credit, focus)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-ss', f'{float(start):.3f}', '-t', f'{secs:.3f}',
                    '-i', footage, '-loop', '1', '-t', f'{secs:.3f}', '-i', png, '-filter_complex',
                    f'[0:v]scale={W16}:{H16}:force_original_aspect_ratio=increase,crop={W16}:{H16},fps=30,setsar=1[b];'
                    f'[b][1:v]overlay=0:0,format=yuv420p[v]', '-map', '[v]', '-map', '0:a?', '-t', f'{secs:.3f}',
                    '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '12', '-c:a', 'aac', '-r', '30', out], check=True)
    return out
