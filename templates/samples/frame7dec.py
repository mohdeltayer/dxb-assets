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
WIN = (90, 432, 900, 506)                        # x, y, w, h: the one window, same place and size in every sample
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


def draw_runs(d, right, y, runs, f, base=A.INK, accent=ACCENT):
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
    if x + sp < SAFE_L - 2:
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


def body_layer(spec, art):
    """The frame without the window's picture: ground, pill, title, window edge, rows, logos, card, footer."""
    bg = ground(art)
    d = ImageDraw.Draw(bg)
    y = pill(d, bg, spec['pill'], SAFE_R, SAFE_T + 10)
    ft = font('Bold', 44)
    title = spec['title']
    d.text((SAFE_R - text_w(d, title, ft, not is_latin(title)), y + 4), title, font=ft, fill=A.INK,
           **(G.AR if not is_latin(title) else {}))
    x, wy, ww, wh = WIN
    sh = Image.new('RGBA', (ww + 40, wh + 40), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((20, 26, ww + 20, wh + 20), RADIUS, fill=(0, 0, 0, 150))
    bg.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)), (x - 20, wy - 20))
    edge = rounded((ww + 6, wh + 6), RADIUS + 3, EDGE + (255,))
    bg.alpha_composite(edge, (x - 3, wy - 3))
    cy = wy + wh + 28
    fl, fv = font('Medium', 34), font('Bold', 42)
    for row in spec.get('rows') or []:           # fact rows: icon right, label, value
        icon(d, SAFE_R - 26, cy + 28, row.get('icon', 'bullet'), r=24)
        if row.get('label'):
            lx = draw_runs(d, SAFE_R - 72, cy + 8, [(row['label'], False)], fl, base=A.BODY)
            draw_runs(d, lx - 18, cy + 2, parse(row['value']), fv)
        else:
            draw_runs(d, SAFE_R - 72, cy + 2, parse(row['value']), fv)
        cy += 66
    if spec.get('card'):
        fc = font('Bold', 38)
        lines = spec['card']
        ch = 32 + len(lines) * 54
        card = rounded((SAFE_R - SAFE_L, ch), 28, PANEL + (236,))
        bg.alpha_composite(card, (SAFE_L, cy + 8))
        d.rounded_rectangle((SAFE_R - 8, cy + 28, SAFE_R - 2, cy + ch - 12), 3, fill=ACCENT)
        ty = cy + 18
        for ln in lines:
            draw_runs(d, SAFE_R - 34, ty, parse(ln), fc)
            ty += 54
        cy += ch + 16
    if spec.get('platforms'):
        lx = SAFE_R
        for name in spec['platforms']:
            p = os.path.join(PLAT, name + '.png')
            if not os.path.exists(p):
                print(f'samples: no logo for {name}', flush=True)
                continue
            lg = Image.open(p).convert('RGBA')
            k = 40 / lg.height
            lg = lg.resize((max(1, round(lg.width * k)), 40), Image.LANCZOS)
            plate = rounded((lg.width + 32, 62), 16, PANEL + (220,))
            plate.alpha_composite(lg, (16, 11))
            lx -= plate.width
            bg.alpha_composite(plate, (lx, cy + 6))
            lx -= 14
        cy += 76
    if cy > SAFE_B - 64:
        raise ValueError(f'samples: content runs to y {cy}, past the footer; fewer rows')
    fy = SAFE_B - 52                             # the slim footer: mark, name, handle
    d.line((SAFE_L, fy - 12, SAFE_R, fy - 12), fill=EDGE, width=2)
    mk = Image.open(MARK).convert('RGBA').resize((44, 44), Image.LANCZOS)
    mm = Image.new('L', (44, 44), 0)
    ImageDraw.Draw(mm).ellipse((0, 0, 43, 43), fill=255)
    mk.putalpha(mm)
    bg.alpha_composite(mk, (SAFE_R - 44, fy))
    ff = font('Bold', 30)
    nx = draw_runs(d, SAFE_R - 58, fy + 4, [('ديجيتال لاونج', False)], ff)
    fh = font('Medium', 28)
    d.text((SAFE_L, fy + 6), '@the_digilounge', font=fh, fill=A.BODY)
    return bg


def cover(spec, art, tmp):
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
    body = body_layer(spec, ground_art)
    bp = f'{tmp}/body.png'
    body.save(bp)
    x, y, ww, wh = WIN
    mask = rounded((ww, wh), RADIUS, (255, 255, 255, 255)).split()[3]
    mp = f'{tmp}/mask.png'
    mask.save(mp)
    hold, secs, st = float(spec.get('hold', 1.0)), float(spec.get('secs', 14)), float(spec.get('start', 0))
    raw = f'{tmp}/raw.mkv'
    fc = (f"[2:v]trim=start={st + hold:.3f}:duration={secs:.3f},setpts=PTS-STARTPTS,"
          f"scale={ww}:{wh}:force_original_aspect_ratio=decrease:flags=lanczos,"
          f"pad={ww}:{wh}:(ow-iw)/2:(oh-ih)/2:color=0x0b0a20,format=rgba[t];[3:v]format=gray,scale={ww}:{wh}[m];"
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
            'ground_art': os.path.basename(ground_art), 'arts_found': len(arts), 'cover': cinfo,
            'art_urls': spec.get('_art_note', '')}
    json.dump(info, open(out.replace('.mp4', '-info.json'), 'w'), indent=1, ensure_ascii=False, default=str)
    print('SAMPLE_JSON: ' + json.dumps(info, ensure_ascii=False, default=str), flush=True)


if __name__ == '__main__':
    run(sys.argv[1], sys.argv[2])
