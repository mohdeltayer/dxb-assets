#!/usr/bin/env python3
"""The bundle card, 4:5 (Mohammad, card prod-20261226-bundle-card-live, Approve): one card per game in an X and Threads
bundle, in place of the tall Story card. The Story card and the single quick-post picture stay as they are.

1080x1350. The picture at full width over the top half or more, the kind chip on its lower right corner in the certainty
colour, the headline (name row, news row), one short fact, and one footer line (mark and name right, source left). The
picture takes all the height the text leaves. Every row opens on an Arabic word; a name is never cut: a long one keeps one
row at its own smaller size and the news row stays large.

The desk writes it in the story file:
    "bundle_card": {"headline": "لعبة <name>\\n<the news>", "fact": "<about 40 letters>", "focus": [0.5, 0.5], "zoom": 1}
"maker": "<name>" adds «من تطوير <name>» under the game's name (version C, Mohammad, 31 Dec 2026): the developer as the store page or
its own page writes it, never a guess. Without it, with a fact on two rows, or with a name no size fits, the card is the one of before.
"focus" (where the subject sits, 0 to 1 across and down) and "zoom" are optional. "image" and "source" too: without them the
picture and source are the Story card's.

    python3 templates/bundlecard.py --story <story id> --out <card>.jpg [--json out.json] [--image URL] [--source NAME]

A card that fails a check is not written (exit 2): that bundle uses the Story card. Switch: ops/cadence.json "bundle_card".
"""
import argparse
import json
import os
import re
import sys

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import certainty as CT                                     # noqa: E402
import quickmark as QM                                     # noqa: E402
import storycard as SC                                     # noqa: E402

W, H, M = 1080, 1350, 56
COL = W - 2 * M
HEAD = (84, 80, 76, 72, 68, 64, 60)                    # both rows at one size
NAME, NEWS = tuple(range(56, 39, -2)), (80, 76, 72)        # a long name: its own row smaller, the news row large
FACT, FACT2 = (54, 52, 50, 48), (44, 42)               # the fact on one row; a longer one on two smaller rows
PIC = 899                                              # one picture height for every card: in the row X and Threads show, the
                                                       # chip, title and fact of all cards sit on one line (Mohammad, 28 Dec 2026)
ROWS = (114, 218)                                          # the name and news baselines below the picture, no maker row
MAKER, MAKER_ROWS = (44, 42, 40), (98, 154, 242, 323)      # the maker's sizes; the name, maker, news and fact baselines
FOOT = 96
MAX_ENLARGE = 2.5                                          # past this the picture is mush at full width
SPOT = 90                                               # the blurred panel's brightest spot under white text (0 to 255)
AR = QM.AR


def on(root=QM.REPO):
    try:
        with open(os.path.join(root, 'ops', 'cadence.json'), encoding='utf-8') as f:
            return json.load(f).get('bundle_card') is True
    except (OSError, ValueError):
        return False


def panel(root=QM.REPO):
    """ops/cadence.json "bundle_panel": "blur" (Mohammad, 28 Dec 2026) or the plain dark ground of before."""
    try:
        with open(os.path.join(root, 'ops', 'cadence.json'), encoding='utf-8') as f:
            return json.load(f).get('bundle_panel') or 'plain'
    except (OSError, ValueError):
        return 'plain'


def maker_on(root=QM.REPO):
    try:
        with open(os.path.join(root, 'ops', 'cadence.json'), encoding='utf-8') as f:
            return json.load(f).get('bundle_maker') is True
    except (OSError, ValueError):
        return False


def maker_row(d, name, facts):
    """(size, row, why not) for «من تطوير <name>»: no size when the name is missing, too long for one row, or the fact has two."""
    name = re.sub(r'^من تطوير\s+', '', ' '.join(str(name or '').split()))
    if not name:
        return None, None, 'no maker given'
    if facts != 1:
        return None, None, 'the fact takes two rows'
    row = 'من تطوير ' + name + ('\u200e' if re.search(r'[A-Za-z0-9.!?)][.!?)]$', name) else '')
    s = next((s for s in MAKER if width(d, row, 'Medium', s) <= COL), None)
    return (s, row, None) if s else (None, None, 'the name is too long for one row')


def width(d, t, weight, size):
    return d.textlength(t, font=QM.font(weight, size), **AR)


def flush(d, base, t, font, fill):
    """One row on its baseline with its last visible pixel on the right margin (letters carry their own blank edge, which
    grows with the size, so rows set by width alone do not line up)."""
    d.text((W - M - d.textbbox((0, 0), t, font=font, anchor='rs', **AR)[2], base), t, font=font, fill=fill, anchor='rs', **AR)


def head_rows(d, headline):
    """[(size, row)]: both rows at the largest size that fits; else the long name on one row at a smaller size. Or None."""
    # a row that ends on Latin punctuation keeps the mark on the Latin side
    rows = [r.strip() for r in str(headline or '').split('\n') if r.strip()]
    rows = [r + '\u200e' if re.search(r'[A-Za-z0-9][:.!?]$', r) else r for r in rows]
    if len(rows) != 2:
        return None

    def fits(r, steps):
        return next((s for s in steps if width(d, r, 'Bold', s) <= COL), None)
    s = next((s for s in HEAD if all(width(d, r, 'Bold', s) <= COL for r in rows)), None)
    if s:
        return [(s, r) for r in rows]
    a, b = fits(rows[0], NAME), fits(rows[1], NEWS)
    return [(a, rows[0]), (b, rows[1])] if a and b else None


def fact_rows(d, text):
    for want, sizes in ((1, FACT), (2, FACT2)):
        for s in sizes:
            rows, lone = SC.wrap_balanced(d, text, QM.font('Medium', s), COL)
            if len(rows) == want and not (want == 2 and lone) and all(width(d, r, 'Medium', s) <= COL for r in rows):
                return s, rows
    return None, []


def cover(im, w, h, fx=0.5, fy=0.5, zoom=1):
    """Fill w x h, cropped around the focus point; nothing is stretched."""
    s = max(w / im.width, h / im.height) * max(1, zoom)
    im = im.resize((max(w, round(im.width * s)), max(h, round(im.height * s))), Image.LANCZOS)
    x = min(max(0, round(im.width * fx - w / 2)), im.width - w)
    y = min(max(0, round(im.height * fy - h / 2)), im.height - h)
    return im.crop((x, y, x + w, y + h)), s


def backdrop(im, ph, fx, fy):
    """(card-sized picture, dim): the Reels' backdrop on a still. The same picture fills the card, blurred and dimmed with
    reel.py's own numbers (SHOW_BG_BLUR 40, SHOW_BG_DIM 0.50, a little less colour, a touch more blue). A bright picture is
    dimmed further, until its brightest spot under the text holds white letters."""
    w, h = W // 8, round(H / 8)
    a, _ = cover(im, w, h, fx, fy)
    a = ImageEnhance.Color(a.filter(ImageFilter.GaussianBlur(5))).enhance(0.85)
    top = max(a.convert('L').crop((0, ph // 8, w, h)).getdata())
    dim = max(0.25, min(0.50, SPOT / max(1, top)))
    a = Image.merge('RGB', [b.point(lambda v, k=k: round(v * k)) for b, k in zip(a.split(), (dim, dim, dim + 0.06))])
    return a.resize((W, H), Image.BICUBIC), round(dim, 2)


def no_bars(im):
    """The picture without the black bars a video still carries at its edges (at most a fifth of each side)."""
    g = im.convert('L').point(lambda v: 255 if v > 18 else 0)

    def edge(size, strip):
        n = 0
        while n < size // 5 and sum(strip(n).histogram()[128:]) == 0:
            n += 1
        return n + 2 if n >= 4 else 0
    w, h = g.size
    t, b = edge(h, lambda i: g.crop((0, i, w, i + 1))), edge(h, lambda i: g.crop((0, h - 1 - i, w, h - i)))
    x, r = edge(w, lambda i: g.crop((i, 0, i + 1, h))), edge(w, lambda i: g.crop((w - 1 - i, 0, w - i, h)))
    return im.crop((x, t, w - r, h - b))


def build(c, out):
    """(info, problems) for {"headline", "fact", "label", "certainty", "image", "source"}; written only with no problem."""
    blur = (c.get('panel') or panel()) == 'blur'           # the picture's own blurred copy behind the text
    ink, soft = (QM.INK, (0xE6, 0xE6, 0xF2)) if blur else (QM.INK, QM.BODY)
    card = Image.new('RGB', (W, H), QM.GROUND)
    d = ImageDraw.Draw(card)
    info = {'out': out, 'kind': 'bundle', 'size': [W, H], 'label': c.get('label'), 'certainty': c.get('certainty')}
    hrows = head_rows(d, c.get('headline'))
    fs, frows = fact_rows(d, str(c.get('fact') or '').strip()) if str(c.get('fact') or '').strip() else (None, [])
    bad = []
    if not hrows:
        bad.append('headline: needs two rows, the name then the news, and the name must fit one row')
    if not fs:
        bad.append('fact: one short line, two rows at most')
    if c.get('certainty') not in CT.COLOUR:
        bad.append(f"certainty: {c.get('certainty')!r} is not one of {', '.join(CT.COLOUR)}")
    if not c.get('source'):
        bad.append('source: missing')
    if bad:
        return info, bad
    for r in [r for _, r in hrows] + frows:
        if not SC.ARABIC_START.match(r):
            bad.append(f'row opens on Latin: {r}')
    ph = PIC
    ms, mrow, why = maker_row(d, c.get('maker'), len(frows)) if c.get('maker_on', maker_on()) else (None, None, 'switched off')
    heads, ones = (MAKER_ROWS[::2], MAKER_ROWS[3:]) if ms else (ROWS, (306,))
    fx, fy = c.get('focus') or (0.5, 0.5)
    whole = no_bars(QM.fetch(c['image']).convert('RGB'))
    pic, scale = cover(whole, W, ph, fx, fy, c.get('zoom') or 1)
    if scale > MAX_ENLARGE:
        bad.append(f'picture enlarged {scale:.1f}x: use a larger official picture (a Steam screenshot, not header.jpg)')
    if blur:
        back, info['dim'] = backdrop(whole, ph, fx, fy)
        card.paste(back, (0, 0))
    card.paste(pic, (0, 0))
    f = QM.font('Bold', 46)                                # the chip sits on the picture, its edge on the text's edge
    cw, ch = round(d.textlength(c['label'], font=f, **AR)) + 60, 80
    x1, y1 = W - M, ph - 26
    d.rounded_rectangle((x1 - cw, y1 - ch, x1, y1), 16, fill=CT.COLOUR[c['certainty']])
    d.text((x1 - cw / 2, y1 - ch / 2), c['label'], font=f, anchor='mm', fill=QM.GROUND, **AR)
    for (hs, r), base in zip(hrows, (ph + y for y in heads)):
        flush(d, base, r, QM.font('Bold', hs), ink)
    for r, base in zip(frows, (ph + y for y in (ones if len(frows) == 1 else (284, 338)))):
        flush(d, base, r, QM.font('Medium', fs), soft)
    if ms:
        flush(d, ph + MAKER_ROWS[1], mrow, QM.font('Medium', ms), soft)
    top = H - FOOT
    if blur:
        line = Image.new('RGB', (W - 2 * M, 2), (255, 255, 255))
        card.paste(line, (M, top), Image.new('L', line.size, 70))
    else:
        d.rectangle((M, top, W - M, top + 2), fill=(0x2B, 0x2A, 0x5C))
    cy = top + FOOT / 2
    mark, mask = QM.round_mark(52)
    card.paste(mark, (W - M - 52, round(cy - 26)), mask)
    d.text((W - M - 68, cy), QM.NAME, font=QM.font('Bold', 34), fill=ink, anchor='rm', **AR)
    src = 'المصدر: ' + c['source']
    d.text((M, cy), src, font=QM.font('Medium', 34), fill=soft, anchor='lm', **AR)
    if width(d, src, 'Medium', 34) + width(d, QM.NAME, 'Bold', 34) + 110 > COL:
        bad.append('source: too long for one footer line')
    info.update(headline=[r for _, r in hrows], headline_px=[s for s, _ in hrows], fact=frows, fact_px=fs, picture=[W, ph],
                maker=mrow, maker_px=ms, maker_left_out=why,
                picture_scale=round(scale, 2), source=c['source'], from_image=c['image'], problems=bad)
    if not bad:
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        card.save(out, 'JPEG', quality=93)
    return info, bad


def from_story(sid, repo=QM.REPO):
    """The desk's "bundle_card" lines, with the label, colour, picture and source the Story card takes."""
    with open(os.path.join(repo, 'newsroom', 'stories', sid + '.json'), encoding='utf-8') as f:
        bc = json.load(f).get('bundle_card') or {}
    if os.environ.get('BUNDLE_CARD', '').strip():           # the workflow's own input, for a card without a story edit
        bc = json.loads(os.environ['BUNDLE_CARD'])
    if not isinstance(bc, dict):
        raise SystemExit('bundlecard: bundle_card must be {"headline": ..., "fact": ...}')
    st = SC.from_story(sid, repo)
    return dict({k: st.get(k) for k in ('label', 'certainty', 'image', 'source')}, **{k: v for k, v in bc.items() if v})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--story', required=True)
    ap.add_argument('--image')
    ap.add_argument('--source')
    ap.add_argument('--out', required=True)
    ap.add_argument('--json')
    a = ap.parse_args()
    c = from_story(a.story)
    c.update({k: v for k, v in (('image', a.image), ('source', a.source)) if v})
    c['source'] = re.sub(r'^\s*المصدر\s*:\s*', '', str(c.get('source') or '')).strip()     # the footer writes the word itself
    info, bad = build(c, a.out) if c.get('image') else ({}, ['picture: none on the story, pass its https link in the image input'])
    if a.json:
        with open(a.json, 'w', encoding='utf-8') as f:
            json.dump(dict(info, problems=bad), f, ensure_ascii=False, indent=1)
    print('bundlecard:', 'not written: ' + '; '.join(bad) if bad else f"{a.out} headline {info['headline_px']} px, fact "
          f"{info['fact_px']} px, developer {str(info['maker_px']) + ' px' if info['maker_px'] else 'left out: ' + info['maker_left_out']}, picture {info['picture'][0]}x{info['picture'][1]}")
    return 2 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
