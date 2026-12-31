#!/usr/bin/env python3
"""Sample only: the Arabic subtitles and story lines of two trailer Reels as transparent PNGs in the house font.
Subtitle: Medium 46, centred under the trailer, on a dark plate. Story line: Bold 56, right-aligned, no plate."""
import json, os, sys
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'templates'))
import quickmark as QM
INK = (244, 243, 255)
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
W = json.load(open(os.path.join(HERE, 'words.json'), encoding='utf-8'))


def sub(text, path):
    f = QM.font('Medium', 46); d0 = ImageDraw.Draw(Image.new('L', (8, 8)))
    ls = text.split('\n'); w = max(d0.textlength(l, font=f, **QM.AR) for l in ls); step = 64
    im = Image.new('RGBA', (round(w) + 56, step * len(ls) + 26), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, im.width - 1, im.height - 1], radius=16, fill=(12, 10, 30, 200))
    for i, l in enumerate(ls):
        d.text((im.width / 2, 13 + step * i + step / 2), l, font=f, fill=INK + (255,), anchor='mm', **QM.AR)
    im.save(path); print('sub', os.path.basename(path), im.size, 'WIDE' if im.width > 796 else 'ok')


def story(text, path):
    ls = text.split('\n'); size = 56; d0 = ImageDraw.Draw(Image.new('L', (8, 8)))
    while max(d0.textlength(l, font=QM.font('Bold', size), **QM.AR) for l in ls) > 800: size -= 1
    f = QM.font('Bold', size); step = round(size * 1.35)
    im = Image.new('RGBA', (860, step * len(ls) + 40), (0, 0, 0, 0)); sh = Image.new('L', im.size, 0)
    for i, l in enumerate(ls):
        ImageDraw.Draw(sh).text((830, 20 + step * i + step / 2), l, font=f, fill=200, anchor='rm', **QM.AR)
    im.paste((8, 6, 24, 255), (0, 0), sh.filter(ImageFilter.GaussianBlur(6)))
    d = ImageDraw.Draw(im)
    for i, l in enumerate(ls):
        d.text((830, 20 + step * i + step / 2), l, font=f, fill=INK + (255,), anchor='rm', **QM.AR)
    im.save(path); print('story', os.path.basename(path), size, im.size)


for k, v in W.items():
    for i, t in enumerate(v['ar']):
        if t: sub(t, f'{out}/{k}-sub{i}.png')
    for i, s in enumerate(v['story']): story(s[2], f'{out}/{k}-story{i}.png')
