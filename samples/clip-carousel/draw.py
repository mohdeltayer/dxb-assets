"""Text layers of one sample carousel with clip slides (card adv-20261230-to-p1-carousel-with-clips-sample). Branch only.
The look is the live one: the bundle card's rows, chip and footer, and the live first card's block, as see-through layers."""
import json, os, sys
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', '..', 'templates'))
import bundlecard as BC, certainty as CT, firstcard as FC, quickmark as QM
W, H, M, PH = BC.W, BC.H, BC.M, BC.PIC


def slide(g):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); soft = (0xE6, 0xE6, 0xF2)
    f = QM.font('Bold', 46); t = 'دليل'; cw = round(d.textlength(t, font=f, **BC.AR)) + 60; x1, y1 = W - M, PH - 26
    d.rounded_rectangle((x1 - cw, y1 - 80, x1, y1), 16, fill=CT.COLOUR['ours'])
    d.text((x1 - cw / 2, y1 - 40), t, font=f, anchor='mm', fill=QM.GROUND, **BC.AR)
    size = next(s for s in range(84, 47, -2) if BC.width(d, g['name'], 'Bold', s) <= BC.COL)
    BC.flush(d, PH + 114, g['name'], QM.font('Bold', size), QM.INK)
    BC.flush(d, PH + 214, g['date'], QM.font('Bold', 76), QM.INK)
    p = ' · '.join(g['on']); f = QM.font('Medium', 50); x = W - M - f.getlength(p)
    d.text((x, PH + 304), p, font=f, fill=soft, anchor='ls')
    top = H - BC.FOOT; cy = top + BC.FOOT / 2
    d.rectangle((M, top, W - M, top + 1), fill=(255, 255, 255, 70))
    mark, mask = QM.round_mark(52); im.paste(mark, (W - M - 52, round(cy - 26)), mask)
    d.text((W - M - 68, cy), QM.NAME, font=QM.font('Bold', 34), fill=QM.INK, anchor='rm', **BC.AR)
    d.text((M, cy), 'اللقطات: ' + g['by'], font=QM.font('Medium', 34), fill=soft, anchor='lm', **BC.AR)
    print('OK', g['id'], size); return im


if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); C = json.load(open(os.path.join(HERE, 'slides.json'), encoding='utf-8'))
    for g in C['games']: slide(g).save(f"{out}/{g['id']}.png")
    c = C['cover']; job = {'label': 'دليل', 'certainty': 'ours', 'hook_first': {'block': c['block'], 'line': c['line']}}
    im = FC.overlay(job); d = ImageDraw.Draw(im); x, y = W - 62, 610      # a small arrow, no word
    d.ellipse((x - 38, y - 38, x + 38, y + 38), fill=(*QM.GROUND, 215)); d.line([(x - 8, y - 16), (x + 9, y), (x - 8, y + 16)], fill=(255, 255, 255, 255), width=8, joint='curve')
    im.save(out + '/cover.png'); print('OK cover')
