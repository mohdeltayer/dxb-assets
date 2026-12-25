#!/usr/bin/env python3
"""SAMPLE, not live (Mohammad, 25 Dec 2026, card adv-20261225-to-p1-bundle-card-samples): a 4:5 card for bundles.

1080x1350. The picture at full width over the top half or more, the kind chip on its lower right corner in the certainty
colour, the headline, one short fact line, and one footer line (mark and name right, source left). The picture takes all
the height the text leaves, so there is no empty band. Every row opens on an Arabic word; a name is never cut.

    python3 bundlecard.py cards.json OUTDIR      renders each entry; a card that fails a check is not written (exit 2)
"""
import json
import os
import re
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.environ.get('DXB_TEMPLATES') or os.path.dirname(os.path.abspath(__file__)))
import certainty as CT                                     # noqa: E402
import quickmark as QM                                     # noqa: E402
import storycard as SC                                     # noqa: E402

W, H, M = 1080, 1350, 56
COL = W - 2 * M
HEAD = (96, 92, 88, 84, 80, 76, 72, 68, 64, 60)            # today's bundle headline: 76
FACT = (54, 52, 50, 48)                                    # today's detail line: 42
PIC_MIN = H // 2                                           # the picture is never less than the top half
FOOT = 96
AR = QM.AR


def width(d, t, weight, size):
    return d.textlength(t, font=QM.font(weight, size), **AR)


def head_rows(d, c):
    """The rows as written in the entry (one per line): the name row, then the news, at the largest size that fits. With
    "small_name" a long name keeps one row at its own smaller step and the news row stays large. Returns [(size, row)]."""
    # a row that ends on Latin punctuation (a name broken after its colon) keeps the mark on the Latin side
    rows = [r + '\u200e' if re.search(r'[A-Za-z0-9][:.!?]$', r) else r for r in c['headline'].split('\n')]
    fits = lambda r, steps: next((s for s in steps if width(d, r, 'Bold', s) <= COL), None)
    if c.get('small_name'):
        a, b = fits(rows[0], (56, 54, 52, 50, 48, 46, 44, 42, 40)), fits(rows[1], (80, 76, 72))
        return [(a, rows[0]), (b, rows[1])] if a and b else None
    s = next((s for s in HEAD if all(width(d, r, 'Bold', s) <= COL for r in rows)), None)
    return [(s, r) for r in rows] if s else None


def fact_rows(d, text):
    for s in FACT:
        rows, lone = SC.wrap_balanced(d, text, QM.font('Medium', s), COL)
        if len(rows) == 1 and width(d, rows[0], 'Medium', s) <= COL:
            return s, rows
    for s in FACT:
        rows, lone = SC.wrap_balanced(d, text, QM.font('Medium', s), COL)
        if len(rows) == 2 and not lone and all(width(d, r, 'Medium', s) <= COL for r in rows):
            return s, rows
    return None, []


def cover(im, w, h, fx=0.5, fy=0.5, zoom=1):
    """Fill w x h, cropped around the focus point; nothing is stretched."""
    s = max(w / im.width, h / im.height) * zoom
    im = im.resize((max(w, round(im.width * s)), max(h, round(im.height * s))), Image.LANCZOS)
    x = min(max(0, round(im.width * fx - w / 2)), im.width - w)
    y = min(max(0, round(im.height * fy - h / 2)), im.height - h)
    return im.crop((x, y, x + w, y + h)), s


def build(c, out):
    card = Image.new('RGB', (W, H), QM.GROUND)
    d = ImageDraw.Draw(card)
    bad = []
    hrows = head_rows(d, c)
    fs, frows = fact_rows(d, c['fact'])
    if not hrows:
        return ['headline does not fit: break the name over two rows']
    if not fs:
        return ['fact line does not fit two rows']
    for i, r in enumerate([r for _, r in hrows] + frows):
        if not SC.ARABIC_START.match(r) and not (c.get('latin_row_ok') and i == 1):
            bad.append(f'row opens on Latin: {r}')
    fl = round(fs * 1.36)
    text_h = 34 + sum(round(s * 1.24) for s, _ in hrows) + 14 + fl * len(frows) + 26
    ph = H - FOOT - text_h
    if ph < PIC_MIN:
        bad.append(f'picture {ph} px tall, under half the card')
    pic, scale = cover(QM.fetch(c['image']).convert('RGB'), W, ph, *c.get('focus', (0.5, 0.5)), c.get('zoom', 1))
    card.paste(pic, (0, 0))
    # chip: on the picture, with a ring of our ground so it holds on a pale or busy picture
    f = QM.font('Bold', 46)
    cw, ch = round(d.textlength(c['label'], font=f, **AR)) + 60, 80
    x1, y1 = W - M, ph - 26
    d.rounded_rectangle((x1 - cw - 8, y1 - ch - 8, x1 + 8, y1 + 8), 24, fill=QM.GROUND)
    d.rounded_rectangle((x1 - cw, y1 - ch, x1, y1), 16, fill=CT.COLOUR[c['certainty']])
    d.text((x1 - cw / 2, y1 - ch / 2), c['label'], font=f, anchor='mm', fill=QM.GROUND, **AR)
    y = ph + 34
    for hs, r in hrows:
        hl = round(hs * 1.24)
        d.text((W - M, y + hl / 2), r, font=QM.font('Bold', hs), fill=QM.INK, anchor='rm', **AR)
        y += hl
    y += 14
    for r in frows:
        d.text((W - M, y + fl / 2), r, font=QM.font('Medium', fs), fill=QM.BODY, anchor='rm', **AR)
        y += fl
    top = H - FOOT
    d.rectangle((M, top, W - M, top + 2), fill=(0x2B, 0x2A, 0x5C))
    cy = top + FOOT / 2
    mark, mask = QM.round_mark(52)
    card.paste(mark, (W - M - 52, round(cy - 26)), mask)
    d.text((W - M - 68, cy), QM.NAME, font=QM.font('Bold', 34), fill=QM.INK, anchor='rm', **AR)
    src = 'المصدر: ' + c['source']
    d.text((M, cy), src, font=QM.font('Medium', 34), fill=QM.BODY, anchor='lm', **AR)
    if width(d, src, 'Medium', 34) + width(d, QM.NAME, 'Bold', 34) + 110 > COL:
        bad.append('footer too long for one line')
    print(c['id'], 'headline', [s for s, _ in hrows], 'px; fact', fs, 'px', len(frows), 'rows; picture', W, 'x', ph,
          'scale', round(scale, 2), bad or 'ok', flush=True)
    if not bad:
        card.save(out, 'JPEG', quality=93)
    return bad


if __name__ == '__main__':
    os.makedirs(sys.argv[2], exist_ok=True)
    res = [build(c, os.path.join(sys.argv[2], c['id'] + '.jpg')) for c in json.load(open(sys.argv[1], encoding='utf-8'))]
    sys.exit(2 if any(res) else 0)
