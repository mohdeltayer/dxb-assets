#!/usr/bin/env python3
"""The first card of an Instagram carousel (Mohammad, 28 Dec 2026: version B, label, block and line; the cards behind it are
the bundle cards of templates/bundlecard.py).

1080x1350 (4:5), the bundle cards' shape: Instagram crops every card to the first one's. The profile grid shows the middle
1012x1350 (3:4). A Reel's tile is the middle 1080x1440 of its first frame, so the Reel's own hook block
(templates/hookfirst.py, settled) is drawn at 0.9375 and lands on the grid exactly where it lands on a Reel's tile.

    python3 firstcard.py --card card.json --out OUT.jpg --json OUT.json
card.json: {"block", "line", "label", "certainty", "image", "focus": [x, y]}; the certainty is that of the least sure item.
Off until ops/cadence.json "carousel" is true (samples only).
"""
import argparse
import json
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bundlecard as BC                                    # noqa: E402
import certainty as CT                                     # noqa: E402
import quickmark as QM                                     # noqa: E402

W, H, TILE = 1080, 1350, 1012
TOP = (1920 - 1440) // 2                                   # where a Reel's grid tile starts


def on(root=QM.REPO):
    try:
        with open(os.path.join(root, 'ops', 'cadence.json'), encoding='utf-8') as f:
            return json.load(f).get('carousel') is True
    except (OSError, ValueError):
        return False


def overlay(job):
    import hookfirst as HF
    im = HF.frame(job, HF.SETTLED, HF.layout(job)).crop((0, TOP, 1080, TOP + 1440)).resize((TILE, H), Image.LANCZOS)
    out, x = Image.new('RGBA', (W, H)), (W - TILE) // 2
    for side, at in ((im.crop((0, 0, 1, H)), 0), (im.crop((TILE - 1, 0, TILE, H)), x + TILE)):
        out.paste(side.resize((x, H)), (at, 0))            # the soft band runs to the card's own edges
    out.paste(im, (x, 0))
    return out


def tile(card):
    """What the profile grid shows of the card."""
    x = (W - TILE) // 2
    return card.crop((x, 0, x + TILE, H))


def problems(c):
    bad = [f'{k}: missing' for k in ('block', 'line', 'label', 'image') if not str(c.get(k) or '').strip()]
    if c.get('certainty') not in CT.VALUES:
        bad.append('certainty: one of ' + ', '.join(CT.VALUES) + ', the least sure of the items')
    if c.get('image') and str(c['image']) in [str(u) for u in c.get('inside') or []]:
        bad.append('picture: the same as a card behind it, pick another')
    return bad


def build(c, out):
    """(info, problems); the card is written only with no problem."""
    bad = problems(c)
    if bad:
        return {'problems': bad}, bad
    job = {'label': c['label'], 'certainty': c['certainty'], 'hook_first': {'block': c['block'], 'line': c['line']}}
    try:
        over = overlay(job)
    except ValueError as e:                                # a block or line that does not fit, or a Latin opening
        bad = [str(e)]
        return {'problems': bad}, bad
    pic, scale = BC.cover(QM.fetch(c['image']).convert('RGB'), W, H, *(c.get('focus') or (0.5, 0.5)))
    info = {'size': [W, H], 'tool': 'firstcard', 'picture_scale': round(scale, 2), 'from_image': c['image'],
            **{k: c[k] for k in ('block', 'line', 'label', 'certainty')}}
    if scale > SCALE_MAX:
        bad = [f'picture: enlarged {scale:.2f} times, at most {SCALE_MAX}; use a larger official one']
        return dict(info, problems=bad), bad
    im = pic.convert('RGBA')
    im.alpha_composite(over)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    im.convert('RGB').save(out, 'JPEG', quality=93)
    return info, []


SCALE_MAX = 1.6


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--card', required=True, help='a JSON file, or the JSON itself')
    ap.add_argument('--image')
    ap.add_argument('--out', required=True)
    ap.add_argument('--json')
    a = ap.parse_args()
    c = json.load(open(a.card, encoding='utf-8')) if os.path.exists(a.card) else json.loads(a.card)
    if a.image:
        c['image'] = a.image
    info, bad = build(c, a.out)
    if a.json:
        with open(a.json, 'w', encoding='utf-8') as f:
            json.dump(dict(info, problems=bad), f, ensure_ascii=False, indent=1)
    print('firstcard:', 'not written: ' + '; '.join(bad) if bad else a.out)
    return 2 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
