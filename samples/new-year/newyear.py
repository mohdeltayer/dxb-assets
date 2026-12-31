#!/usr/bin/env python3
"""The New Year greeting card (Mohammad, 31 Dec 2026): everything on it is ours. 4:5 for the feed, 9:16 for the Story.
The round play mark is the zero of 2027; the burst behind it is made of the mark's own shape.
    python3 newyear.py --out DIR      writes <wording>-<size>.jpg and report.json; a row outside its room stops it."""
import argparse, json, math, os, random, sys
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.environ.get('TPL', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'templates')))
import quickmark as QM
AR = QM.AR
NAVY, INDIGO, AZURE, LAV, GOLD, INK, BODY = (20,19,50), (85,82,224), (40,182,246), (165,163,255), (255,200,61), (244,243,255), (201,200,230)
WORDS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'words.json'), encoding='utf-8'))
SIZES = {'feed': dict(w=1080, h=1350, cy=400, main=822, foot=1262, m=76),
         'story': dict(w=1080, h=1920, cy=660, main=1110, foot=1530, m=84)}

def tri(cx, cy, r, a):
    return [(cx + r*math.cos(a+t), cy + r*math.sin(a+t)) for t in (0, 2*math.pi/3, -2*math.pi/3)]

def ground(s):
    w, h, cy = s['w'], s['h'], s['cy']
    im = Image.new('RGB', (w, h), NAVY)
    g = Image.new('L', (w//4, h//4), 0)
    ImageDraw.Draw(g).ellipse((w/8-155, cy/4-135, w/8+155, cy/4+135), fill=190)
    g = g.filter(ImageFilter.GaussianBlur(46)).resize((w, h), Image.BICUBIC)
    im.paste(Image.new('RGB', (w, h), INDIGO), (0, 0), g)
    k = 2
    lay = Image.new('RGBA', (w*k, h*k), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    rnd = random.Random(2027)
    cols = [AZURE, LAV, GOLD, AZURE, INK, LAV]
    n = 0
    for ring, (rad, cnt, size) in enumerate(((255, 18, 10), (335, 24, 15), (425, 28, 21), (525, 32, 26), (640, 36, 30))):
        for i in range(cnt):
            a = 2*math.pi*(i + (ring % 2)*0.5)/cnt + rnd.uniform(-.045, .045)
            r = rad + rnd.uniform(-20, 20)
            x, y = w/2 + r*1.02*math.cos(a), cy + r*math.sin(a)
            if abs(y-cy) < 175 and abs(x-w/2) < 460: continue          # the digits
            z = size*rnd.uniform(.75, 1.15)
            if y > s['main'] - 165 or x < 34+z or x > w-34-z or y < 34+z: continue
            c = cols[(i*5+ring) % len(cols)]
            d.polygon([(p*k, q*k) for p, q in tri(x, y, z, a)], fill=c + (int(255*(.95-.13*ring)),)); n += 1
    lay = lay.resize((w, h), Image.LANCZOS)
    glow = lay.filter(ImageFilter.GaussianBlur(9))
    im = Image.alpha_composite(Image.alpha_composite(im.convert('RGBA'), glow), lay).convert('RGB')
    return im

def year(im, s, k=1.0):
    d = ImageDraw.Draw(im); f = QM.font('Bold', 400)
    x0, y0, x1, y1 = d.textbbox((0, 0), '2', font=f, anchor='ls'); hgt = y1-y0
    size = int(400*285*k/hgt); f = QM.font('Bold', size)
    box = lambda t: d.textbbox((0, 0), t, font=f, anchor='ls')
    gap, D = round(22*k), round(300*k)
    a, b, c = box('2'), box('2'), box('7')
    W = (a[2]-a[0]) + D + (b[2]-b[0]) + (c[2]-c[0]) + 3*gap
    if W > 936: return year(im, s, k*936/W*.999)
    x = (s['w']-W)/2; base = s['cy'] - (a[1]+a[3])/2; left = x
    d.text((x-a[0], base), '2', font=f, fill=INK, anchor='ls'); x += a[2]-a[0]+gap
    mark, mask = QM.round_mark(D)
    ring = Image.new('L', (D*4+48, D*4+48), 0); ImageDraw.Draw(ring).ellipse((0, 0, D*4+47, D*4+47), fill=255)
    ring = ring.resize((D+12, D+12), Image.LANCZOS)
    im.paste(Image.new('RGB', ring.size, AZURE), (round(x)-6, round(s['cy']-D/2)-6), ring)
    im.paste(mark, (round(x), round(s['cy']-D/2)), mask); x += D+gap
    d.text((x-b[0], base), '2', font=f, fill=INK, anchor='ls'); x += b[2]-b[0]+gap
    d.text((x-c[0], base), '7', font=f, fill=INK, anchor='ls')
    return [round(left), round(left+W)]

def row(d, s, base, t, weight, sizes, fill):
    room = s['w']-2*s['m']
    for z in sizes:
        f = QM.font(weight, z); b = d.textbbox((0, 0), t, font=f, anchor='ls', **AR)
        if b[2]-b[0] <= room:
            d.text(((s['w']-(b[2]-b[0]))/2-b[0], base), t, font=f, fill=fill, anchor='ls', **AR)
            return dict(text=t, size=z, width=round(b[2]-b[0]), top=round(base+b[1]), bottom=round(base+b[3]))
    raise SystemExit(f'too long: {t}')

def card(key, name):
    s = SIZES[name]; im = ground(s); rep = {'year': year(im, s), 'rows': []}; d = ImageDraw.Draw(im); m = s['main']
    a, b, c = WORDS[key]
    rep['rows'] += [row(d, s, m, a, 'Bold', range(136, 90, -4), INK), row(d, s, m+122, b, 'Bold', range(64, 46, -2), AZURE),
                    row(d, s, m+212, c, 'Medium', range(50, 40, -2), BODY)]
    fy = s['foot']
    d.rounded_rectangle((s['w']/2-36, fy-118, s['w']/2+36, fy-113), 3, fill=GOLD)
    rep['rows'] += [row(d, s, fy-36, QM.NAME, 'Bold', (50,), INK)]
    f = QM.font('Medium', 36); d.text((s['w']/2, fy+20), QM.HANDLE, font=f, fill=BODY, anchor='ms')
    for p, q in zip(rep['rows'], rep['rows'][1:]):
        if q['top'] - p['bottom'] < 8: raise SystemExit(f'rows touch: {p} {q}')
    return im, rep

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--out', required=True); o = ap.parse_args().out
    os.makedirs(o, exist_ok=True); R = {}
    for k in WORDS:
        for n in SIZES:
            im, R[f'{k}-{n}'] = card(k, n); im.save(f'{o}/new-year-2027-{k}-{n}.jpg', quality=95, subsampling=0)
    json.dump(R, open(f'{o}/report.json', 'w'), ensure_ascii=False, indent=1); print(json.dumps(R, ensure_ascii=False))
