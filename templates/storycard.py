#!/usr/bin/env python3
"""Instagram Story card for the strongest quick posts (Mohammad, 15 Dec 2026; samples first, switch story_lane off).

One locked template, 1080x1920, on our indigo ground, everything inside the Stories safe area (clear of the top bar
and the reply box):

  1. the chip on the certainty ladder (رسمي، جديد، متوفر الآن، تقرير، تسريب، شائعة، عاجل ...), one colour per rung;
  2. the story's official image in the upper part, shown whole (contained, never stretched, never cropped), at most
     2x enlarged, with soft rounded corners; no text is ever laid on the picture, so no text sits on a face;
  3. the quick post's own lines below it, large, right to left (Dubai Bold, 64 px down to 44 px, up to nine rows; the picture gives up
     height before the type shrinks); the leading «رسمي:» style label is dropped because the chip carries it;
  4. «المصدر: ...» and our mark with «ديجيتال لاونج» at the foot of the safe area.

Every text box is measured on the real font and checked: inside the safe area, no line wider than the column (no
cut-off letters), every line opening on an Arabic word. A card that fails a check is not written (exit 2).

    python3 templates/storycard.py --story <story id> --out cards/story/2026-12/<id>.jpg [--json out.json]
    python3 templates/storycard.py --image <url|file> --text "<lines>" --label رسمي --source "<source>" --out out.jpg

Publer (docs read 15 Dec 2026): an Instagram Story is one photo or a video of 15 s or less, 9:16, post_type "story";
only the first media item is posted; no links, stickers, emojis, GIFs or music through the API, and the caption never
shows on the Story (all text must be in the image); a published Story cannot be edited or deleted through Publer, and
Stories have no insights. Switch: ops/cadence.json "story_lane" (false until Mohammad says yes).
"""
import argparse
import io
import json
import os
import re
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quickmark as QM                                     # noqa: E402  font, fetch, round mark, colours, name

W, H = 1080, 1920
SAFE = (60, 250, 1020, 1560)        # x0, y0, x1, y1: clear of the top bar (about 250 px) and the reply box (360 px)
GROUND, AZURE, INK, BODY = QM.GROUND, QM.AZURE, QM.INK, QM.BODY
#: One colour per rung of the certainty ladder (no pink): confirmed rungs wear our azure, reported ones amber, leaks
#: orange, rumours a muted violet, عاجل crimson.
RUNG = {'رسمي': AZURE, 'جديد': AZURE, 'متوفر الآن': AZURE, 'تأجيل': AZURE, 'السعر': AZURE, 'نظرة أولى': AZURE,
        'انطباعات': AZURE, 'تحديث': AZURE, 'تقرير': (0xFF, 0xB3, 0x00), 'تسريب': (0xFF, 0x7A, 0x1A),
        'شائعة': (0x9C, 0x98, 0xC8), 'عاجل': (0xD3, 0x2F, 0x2F)}
DARK_TEXT = {(0xFF, 0xB3, 0x00), (0xFF, 0x7A, 0x1A), AZURE}
SIZES = (64, 60, 56, 53, 50, 48, 46, 44)
MAX_ROWS = 9
PIC_MIN_H = 360
LEAD = 1.42
AR = QM.AR
LATIN_START = re.compile(r'^[\sA-Za-z0-9(\[«"\'.:-]')
LABELS = tuple(RUNG) + ('دليل',)


def text_lines(x):
    """The quick post's text without its leading ladder label (the chip carries it) and without hashtags or links."""
    t = re.sub(r'https?://\S+|#\S+', '', x or '').strip()
    for lab in LABELS:
        if t.startswith(lab + ':') or t.startswith(lab + ' :'):
            t = t.split(':', 1)[1].strip()
            break
    return re.sub(r'\s+', ' ', t)


def tokens(text):
    """Words, with every Latin word, digit or bracket glued to the word before it: a row can only break before an
    Arabic word, so no row ever opens on Latin (a long title travels whole with the Arabic word that names it)."""
    months = ('يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر')
    out, glue = [], False
    for w in text.split(' '):
        if out and (glue or (w.strip('،.') in months and out[-1].split(' ')[-1].isdigit())):
            out[-1] += ' ' + w                       # a date stays whole, «حسب» stays with its source
            glue = False
            continue
        glue = w in ('حسب', 'بحسب', 'عبر')
        if out and LATIN_START.match(w):
            out[-1] += ' ' + w
            # an «Arabic (Latin)» name stays whole: the Arabic word before the bracket's own word joins it too
            if w.startswith('(') and len(out) > 1 and ' ' not in out[-2] and len(out[-1].split(' ')) == 2:
                out[-2:] = [out[-2] + ' ' + out[-1]]
        else:
            out.append(w)
    return out


def wrap(d, text, fnt, width):
    """Greedy RTL wrap over tokens(); a token wider than the column makes this size fail (the next size down tries)."""
    rows, cur = [], ''
    for t in tokens(text):
        trial = (cur + ' ' + t).strip()
        if cur and d.textlength(trial, font=fnt, **AR) > width:
            rows.append(cur)
            cur = t
        else:
            cur = trial
    if cur:
        rows.append(cur)
    return rows


def text_forms(text, source):
    """The quick post's text as written, then the same text without a closing «، بحسب X» clause when the source line
    already names X (the card says it once, in the source line). Nothing else is ever cut or reworded."""
    forms = [('full', text)]
    m = re.search(r'،?\s*(?:بحسب|حسب|وفق ما (?:نقلته|ذكرته)|نقلًا عن)\s+([^.،]+)\.?\s*$', text)
    if m:
        named = re.sub(r'[()]', ' ', m.group(1)).split()
        if named and any(w in source for w in named if len(w) > 2):
            forms.append(('attribution in the source line', text[:m.start()].rstrip(' ،') + '.'))
    return forms


def layout_text(d, text, width, max_h):
    """The largest size whose rows fit the column, the row cap and the height left after the picture's minimum; a size
    that leaves one short word alone on a row is passed over while a smaller size avoids it."""
    fallback = None
    for size in SIZES:
        fnt = QM.font('Bold', size)
        rows = wrap(d, text, fnt, width)
        if len(rows) > MAX_ROWS or round(size * LEAD) * len(rows) > max_h:
            continue
        if not all(d.textlength(r, font=fnt, **AR) <= width for r in rows):
            continue
        lone = any(len(r.split()) == 1 and len(r) < 8 for r in rows)
        if not lone:
            return size, fnt, rows
        fallback = fallback or (size, fnt, rows)
    return fallback or (None, None, None)


def contain(im, bw, bh, max_zoom=2.0):
    w, h = im.size
    s = min(bw / w, bh / h, max_zoom)
    return im.resize((max(1, round(w * s)), max(1, round(h * s))), Image.LANCZOS)


def rounded(im, r=26):
    mask = Image.new('L', im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, im.width - 1, im.height - 1), r, fill=255)
    return mask


def build(image, text, label, source, out):
    x0, y0, x1, y1 = SAFE
    col = x1 - x0
    card = Image.new('RGB', (W, H), GROUND)
    d = ImageDraw.Draw(card)
    boxes, problems = {}, []

    # 1. chip, right aligned at the top of the safe area
    label = label if label in RUNG else 'جديد'
    cf = QM.font('Bold', 40)
    tw = d.textlength(label, font=cf, **AR)
    ch, pad = 66, 26
    cbox = (x1 - round(tw) - 2 * pad, y0, x1, y0 + ch)
    colr = RUNG[label]
    d.rounded_rectangle(cbox, 14, fill=colr)
    d.text(((cbox[0] + cbox[2]) / 2, y0 + ch / 2), label, font=cf, anchor='mm',
           fill=GROUND if colr in DARK_TEXT else INK, **AR)
    boxes['chip'] = cbox

    # 4 first (fixed foot): mark and name, then the source line above it
    ms = 64
    mark, mask = QM.round_mark(ms)
    fy = y1 - ms
    card.paste(mark, (x1 - ms, fy), mask)
    nf = QM.font('Bold', 36)
    d.text((x1 - ms - 18, fy + ms / 2), QM.NAME, font=nf, fill=INK, anchor='rm', **AR)
    nw = d.textlength(QM.NAME, font=nf, **AR)
    boxes['mark'] = (round(x1 - ms - 18 - nw), fy, x1, y1)
    src = source.strip()
    if not src.startswith('المصدر'):
        src = 'المصدر: ' + src
    sf_size = 38
    sf = QM.font('Medium', sf_size)
    while d.textlength(src, font=sf, **AR) > col and sf_size > 30:
        sf_size -= 2
        sf = QM.font('Medium', sf_size)
    if d.textlength(src, font=sf, **AR) > col and '(' in src:
        src = re.sub(r'\s*\([^)]*\)', '', src)
    sy = fy - 30 - sf_size
    d.text((x1, sy + sf_size / 2), src, font=sf, fill=BODY, anchor='rm', **AR)
    sw = d.textlength(src, font=sf, **AR)
    boxes['source'] = (round(x1 - sw), sy, x1, sy + sf_size)
    if sw > col:
        problems.append('source line wider than the column')
    d.rectangle((x0, sy - 28, x1, sy - 25), fill=(0x2B, 0x2A, 0x5C))     # thin divider above the source

    # 3. the lines: measured first, they take what they need between the picture and the divider
    form = None
    max_text_h = (sy - 56) - (cbox[3] + 34 + PIC_MIN_H + 40)
    for form, body in text_forms(text, src):
        size, fnt, rows = layout_text(d, body, col, max_text_h)
        if rows:
            break
    if not rows:
        problems.append('text does not fit nine rows at 44 px beside a 360 px picture')
        return None, boxes, problems
    lh = round(size * LEAD)
    text_h = lh * len(rows)
    text_bottom = sy - 56
    text_top = text_bottom - text_h

    # 2. the picture in the space left between the chip and the text
    pic_top = cbox[3] + 34
    pic_h = text_top - 40 - pic_top
    if pic_h < PIC_MIN_H:
        problems.append(f'picture would be {pic_h} px tall (minimum {PIC_MIN_H})')
    im = QM.fetch(image).convert('RGB')
    pic = contain(im, col, max(pic_h, PIC_MIN_H))
    px = x0 + (col - pic.width) // 2
    py = pic_top + (max(pic_h, PIC_MIN_H) - pic.height) // 2
    card.paste(pic, (px, py), rounded(pic))
    boxes['picture'] = (px, py, px + pic.width, py + pic.height)
    boxes['picture_scale'] = round(pic.width / im.width, 3)

    for i, r in enumerate(rows):
        cy = text_top + i * lh + lh / 2
        d.text((x1, cy), r, font=fnt, fill=INK, anchor='rm', **AR)
        if LATIN_START.match(r):
            problems.append(f'row {i + 1} opens on a Latin word, digit or bracket: {r[:30]}')
        if d.textlength(r, font=fnt, **AR) > col:
            problems.append(f'row {i + 1} wider than the column')
    boxes['text'] = (x0, text_top, x1, text_bottom)

    for k, b in boxes.items():
        if isinstance(b, tuple) and (b[0] < x0 or b[1] < y0 or b[2] > x1 or b[3] > y1):
            problems.append(f'{k} outside the Stories safe area: {b}')
    if boxes['picture'][3] > text_top:
        problems.append('picture overlaps the text')

    info = {'out': out, 'size': [W, H], 'safe': SAFE, 'label': label, 'text_px': size, 'rows': rows, 'text_form': form,
            'picture': boxes['picture'], 'picture_scale': boxes['picture_scale'], 'source': src,
            'boxes': {k: v for k, v in boxes.items() if isinstance(v, tuple)}, 'problems': problems}
    if problems:
        return None, info, problems
    os.makedirs(os.path.dirname(os.path.abspath(out)) or '.', exist_ok=True)
    buf = io.BytesIO()
    card.save(buf, 'JPEG', quality=92, optimize=True, progressive=True)
    with open(out, 'wb') as f:
        f.write(buf.getvalue())
    info['bytes'] = buf.tell()
    return out, info, []


def from_story(sid, repo=QM.REPO):
    """Image, text, label and source of a quick post: the story file and the quick-post image's record."""
    st = json.load(open(os.path.join(repo, 'newsroom', 'stories', sid + '.json'), encoding='utf-8'))
    t = st.get('texts') or {}
    text = t.get('quick_x') or st.get('quick_x') or t.get('x') or st.get('x')
    label = st.get('label') or st.get('chip') or 'جديد'
    rec = None
    for row in reversed(open(os.path.join(repo, 'newsroom', 'quickpost.jsonl'), encoding='utf-8').read().splitlines()):
        r = json.loads(row)
        if r.get('story') == sid and r.get('card'):
            rec = os.path.join(repo, r['card'][:-4] + '.json')
            break
    if not rec:
        import glob
        hits = sorted(glob.glob(os.path.join(repo, 'cards', 'quick', '*', sid + '.json')))
        rec = hits[-1] if hits else None
    meta = json.load(open(rec, encoding='utf-8')) if rec and os.path.exists(rec) else {}
    return {'image': meta.get('from') or st.get('story_image'), 'text': text_lines(text), 'label': label,
            'source': meta.get('source') or st.get('credit') or ''}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--story')
    ap.add_argument('--image')
    ap.add_argument('--text')
    ap.add_argument('--label')
    ap.add_argument('--source')
    ap.add_argument('--out', required=True)
    ap.add_argument('--json')
    a = ap.parse_args()
    src = from_story(a.story) if a.story else {}
    image = a.image or src.get('image')
    text = text_lines(a.text) if a.text else src.get('text')
    label = a.label or src.get('label') or 'جديد'
    source = a.source or src.get('source') or ''
    if not (image and text and source):
        print('storycard: needs an official image, the quick post text and a source')
        return 2
    out, info, problems = build(image, text, label, source, a.out)
    if a.json:
        with open(a.json, 'w', encoding='utf-8') as f:
            json.dump(info, f, ensure_ascii=False, indent=1)
    if problems:
        print('storycard: not written:', '; '.join(problems))
        return 2
    print(f'storycard: {out} {info["label"]}, {len(info["rows"])} rows at {info["text_px"]} px, picture '
          f'{info["picture"][2] - info["picture"][0]}x{info["picture"][3] - info["picture"][1]}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
