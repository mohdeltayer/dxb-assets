#!/usr/bin/env python3
"""SAMPLE, not live (card adv-20261228-to-p1-instagram-carousel-samples): the first card of an Instagram carousel.

1080x1350 (4:5), the shape of the bundle cards behind it: Instagram crops every card to the first one's shape. The profile grid
shows the middle 1012x1350 (3:4). A Reel's tile is the middle 1080x1440 of its first frame, so the Reel's own hook block
(templates/hookfirst.py) is drawn at 0.9375 and lands on the grid exactly where it lands on a Reel's tile.

    python3 firstcard.py spec.json OUTDIR      writes <id>-a.jpg (block only, as a Reel's tile) and <id>-b.jpg (label, block, line)
"""
import json
import os
import sys

from PIL import Image

sys.path.insert(0, os.environ.get('DXB_TEMPLATES') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'templates'))
import bundlecard as BC                                    # noqa: E402
import hookfirst as HF                                     # noqa: E402
import quickmark as QM                                     # noqa: E402

W, H, TILE = 1080, 1350, 1012
TOP = (1920 - 1440) // 2                                   # where a Reel's grid tile starts


def overlay(job, t):
    lay = HF.layout(job)
    im = HF.frame(job, t, lay).crop((0, TOP, 1080, TOP + 1440)).resize((TILE, H), Image.LANCZOS)
    out = Image.new('RGBA', (W, H))
    x = (W - TILE) // 2
    for side, at in ((im.crop((0, 0, 1, H)), 0), (im.crop((TILE - 1, 0, TILE, H)), x + TILE)):
        out.paste(side.resize((x, H)), (at, 0))            # the soft band runs to the card's own edges
    out.paste(im, (x, 0))
    return out


def tile(card):
    x = (W - TILE) // 2
    return card.crop((x, 0, x + TILE, H))


if __name__ == '__main__':
    os.makedirs(sys.argv[2], exist_ok=True)
    for c in json.load(open(sys.argv[1], encoding='utf-8')):
        pic, scale = BC.cover(QM.fetch(c['image']).convert('RGB'), W, H, *c.get('focus', (0.5, 0.5)), c.get('zoom', 1))
        job = {'label': c['label'], 'certainty': c['certainty'], 'hook_first': {'block': c['block'], 'line': c['line']}}
        for v, t in (('a', 0.0), ('b', HF.SETTLED)):
            im = pic.convert('RGBA')
            im.alpha_composite(overlay(job, t))
            im.convert('RGB').save(os.path.join(sys.argv[2], f"{c['id']}-{v}.jpg"), quality=93)
        print(c['id'], 'picture scale', round(scale, 2), HF.layout(job)['bs'], HF.layout(job)['ls'])
    here = os.path.dirname(os.path.abspath(sys.argv[1]))
    for c in json.load(open(os.path.join(here, 'inside.json'), encoding='utf-8')):
        info, bad = BC.build(c, os.path.join(sys.argv[2], c['id'] + '.jpg'))
        print(c['id'], info.get('headline_px'), info.get('fact_px'), info.get('picture_scale'), bad or 'ok')
