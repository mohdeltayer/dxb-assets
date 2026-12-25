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
import certainty as CT                                     # noqa: E402  the chip's colour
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
LABELS = tuple(RUNG) + ('دليل',) + tuple(x for x in CT.LABELS if x not in RUNG and x != 'دليل')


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


ARABIC_START = re.compile(r'^[\u0600-\u06FF]')


def wrap_balanced(d, text, fnt, width):
    """wrap(), then no word left alone on the last row (Mohammad, 21 Dec 2026, on the KOTOR sample): words move down
    from the row above until the last row holds two or more, every row still fits and still opens on Arabic.
    Returns the rows and whether a lone word remains (only when no move could fix it)."""
    toks = tokens(text)
    rows, cur = [], []
    for t in toks:
        trial = ' '.join(cur + [t])
        if cur and d.textlength(trial, font=fnt, **AR) > width:
            rows.append(cur)
            cur = [t]
        else:
            cur = cur + [t]
    if cur:
        rows.append(cur)
    lone = lambda r: len(' '.join(r).split()) == 1
    if len(rows) >= 2 and lone(rows[-1]):
        prev, last = rows[-2], rows[-1]
        for k in range(1, len(prev)):
            a, b = prev[:-k], prev[-k:] + last
            sa, sb = ' '.join(a), ' '.join(b)
            if (d.textlength(sb, font=fnt, **AR) <= width and ARABIC_START.match(sb)
                    and len(sa.split()) >= 2):
                rows[-2], rows[-1] = a, b
                break
    out = [' '.join(r) for r in rows]
    return out, len(out) >= 2 and len(out[-1].split()) == 1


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


HEAD_SIZES = (76, 72, 68, 64, 60, 56)          # headline: one or two rows, large, ink
SUP_SIZES = (42, 40, 38, 36)                   # supporting line: clearly smaller and lighter, at most two rows
# Mohammad, 20 Dec 2026 (19:11 and 19:17 Dubai): the card may carry a little more text, the same amount as the Threads
# post and no more: up to three short supporting sentences (the key fact, the number or date, what is not confirmed),
# each a complete sentence opening on an Arabic word, each starting its own row. A story with one fact keeps one line.
SUP_SENTENCES = 3
SUP_ROWS = 5                                   # three sentences; a long one may wrap (the safe-area check still decides)
GAP = {'chip': 30, 'pic': 40, 'head': 22, 'rule': 30, 'src': 24}
ATTRIB = re.compile(r'،?\s*(?:بحسب|حسب|وفق ما (?:نقلته|ذكرته)|نقلًا عن)\s+[^.،]+[.،]?')


def no_attribution(t):
    """Rule 4 (advisor, 15 Dec 2026): the source is named once, on the source line; «حسب ...» leaves the body."""
    t = ATTRIB.sub(lambda m: '، ' if m.group(0).rstrip().endswith('،') else '', t or '').strip(' ،')
    return re.sub(r'\s+([،.])', r'\1', re.sub(r'\s+', ' ', t)).strip()


def split_levels(text):
    """Headline = the first sentence, supporting line = the second (each without «حسب ...»)."""
    parts = [p.strip() for p in re.split(r'(?<=[.!؟])\s+', text_lines(text)) if p.strip()]
    head = no_attribution(parts[0]).rstrip('.') if parts else ''
    sup = no_attribution(' '.join(parts[1:2])) if len(parts) > 1 else ''
    return head, sup


def fit_block(d, text, width, sizes, max_rows, weight):
    """Rows for one text block: hand breaks («\n») are kept as they are; otherwise the token wrap (dates, names and
    «حسب X» whole, no row opening on Latin). The largest size whose rows all fit, with no word alone on a row, wins."""
    fallback = None
    for size in sizes:
        fnt = QM.font(weight, size)
        if '\n' in text:
            rows = [r.strip() for r in text.split('\n') if r.strip()]
        else:
            rows, alone = wrap_balanced(d, text, fnt, width)
            if alone:
                fallback = fallback or ((size, fnt, rows) if len(rows) <= max_rows and all(
                    d.textlength(r, font=fnt, **AR) <= width for r in rows) else None)
                continue
        if len(rows) <= max_rows and all(d.textlength(r, font=fnt, **AR) <= width for r in rows):
            return size, fnt, rows
    return fallback or (None, None, None)


def contain(im, bw, bh, max_zoom=2.0):
    w, h = im.size
    s = min(bw / w, bh / h, max_zoom)
    return im.resize((max(1, round(w * s)), max(1, round(h * s))), Image.LANCZOS)


def rounded(im, r=26):
    mask = Image.new('L', im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, im.width - 1, im.height - 1), r, fill=255)
    return mask


def support_sentences(support):
    """The supporting text as sentences: one per line («\n»), else split after . ! ؟ (at most SUP_SENTENCES)."""
    if isinstance(support, (list, tuple)):
        parts = [str(s).strip() for s in support]
    elif '\n' in (support or ''):
        parts = [s.strip() for s in support.split('\n')]
    else:
        parts = [s.strip() for s in re.split(r'(?<=[.!؟])\s+', support or '')]
    return [p for p in parts if p]


def support_is_desk_line(support):
    """The desk's single line arrives as plain text; the Threads lines arrive as a list."""
    return not isinstance(support, (list, tuple))


def fit_support(d, sentences, width):
    """Rows for up to three sentences, each wrapped on its own and starting its own row; the largest size whose rows
    all fit in SUP_ROWS wins. Returns size, font, rows and the index of the first row of each sentence."""
    if len(sentences) > SUP_SENTENCES:
        return None, None, None, None
    fallback = None
    for size in SUP_SIZES:
        fnt = QM.font('Medium', size)
        rows, starts, alone = [], [], False
        for s in sentences:
            starts.append(len(rows))
            r, a = wrap_balanced(d, s, fnt, width)
            rows += r
            alone = alone or a
        if len(rows) <= SUP_ROWS and all(d.textlength(r, font=fnt, **AR) <= width for r in rows):
            if not alone:
                return size, fnt, rows, starts
            fallback = fallback or (size, fnt, rows, starts)
    return fallback or (None, None, None, None)


def build(image, headline, support, label, source, out, certainty=None):
    """Two levels of text (advisor, 15 Dec 2026): headline (1 or 2 rows, large) and one supporting line (smaller, lighter).
    Picture nearly full width; the whole block (chip, picture, headline, support, source, mark) centred vertically in
    the Stories safe area."""
    x0, y0, x1, y1 = SAFE
    col = x1 - x0
    card = Image.new('RGB', (W, H), GROUND)
    d = ImageDraw.Draw(card)
    problems = []
    label = label if label in RUNG or (CT.on() and label in CT.LABELS) else 'جديد'
    src = source.strip()
    if not src.startswith('المصدر'):
        src = 'المصدر: ' + src

    hs, hf, hrows = fit_block(d, headline, col, HEAD_SIZES, 2, 'Bold')
    if not hrows:
        hs, hf, hrows = fit_block(d, headline, col, HEAD_SIZES[-2:], 3, 'Bold')
        if hrows:
            problems.append('headline needs three rows: shorten it or break it by hand')
        else:
            return None, {'problems': ['headline does not fit']}, ['headline does not fit three rows at 56 px']
    ss, sfnt, srows, sstarts = (None, None, [], [])
    sents = support_sentences(support)
    if len(sents) > 1:
        ss, sfnt, srows, sstarts = fit_support(d, sents, col)
        if not srows:
            return None, {'problems': ['support too long']}, [
                f'support: at most {SUP_SENTENCES} sentences in {SUP_ROWS} rows at 36 px']
    elif sents:
        ss, sfnt, srows = fit_block(d, sents[0], col, SUP_SIZES, 2, 'Medium')
        sstarts = [0]
        if not srows and not support_is_desk_line(support):
            ss, sfnt, srows, sstarts = fit_support(d, sents, col)
        if not srows:
            return None, {'problems': ['support line too long']}, ['supporting line does not fit two rows at 36 px']
    sf_size = 36
    sf = QM.font('Medium', sf_size)
    while d.textlength(src, font=sf, **AR) > col and sf_size > 28:
        sf_size -= 2
        sf = QM.font('Medium', sf_size)
    if d.textlength(src, font=sf, **AR) > col and '(' in src:
        src = re.sub(r'\s*\([^)]*\)', '', src)

    chip_h, ms = 66, 64
    hlh, slh = round(hs * 1.30), round((ss or 40) * 1.40)
    sgap = 10                                        # a little air between supporting sentences
    text_h = hlh * len(hrows) + (GAP['head'] + slh * len(srows) + sgap * (len(sstarts) - 1) if srows else 0)
    fixed = chip_h + GAP['chip'] + GAP['pic'] + text_h + GAP['rule'] + 3 + GAP['src'] + sf_size + GAP['src'] + ms
    im = QM.fetch(image).convert('RGB')
    room = (y1 - y0) - fixed
    if room < PIC_MIN_H:
        problems.append(f'picture would be {room} px tall (minimum {PIC_MIN_H})')
    pic = contain(im, col, max(room, PIC_MIN_H))
    total = fixed + pic.height
    # Mohammad, 20 Dec 2026: balance the block on the screen, not on the safe area, so no large empty band sits
    # below it (the reply bar reserves more than the top bar); it still never leaves the safe area.
    y = min(max(y0, (H - total) // 2), max(y0, y1 - total))
    boxes = {}

    tw = d.textlength(label, font=QM.font('Bold', 40), **AR)
    cbox = (x1 - round(tw) - 52, y, x1, y + chip_h)
    colr = CT.colour({'label': label, 'certainty': certainty}) or RUNG[label]   # how sure the news is (25 Dec 2026)
    d.rounded_rectangle(cbox, 14, fill=colr)
    d.text(((cbox[0] + cbox[2]) / 2, y + chip_h / 2), label, font=QM.font('Bold', 40), anchor='mm',
           fill=GROUND if colr in DARK_TEXT or colr in CT.COLOUR.values() else INK, **AR)
    boxes['chip'] = cbox
    y += chip_h + GAP['chip']

    px = x0 + (col - pic.width) // 2
    card.paste(pic, (px, y), rounded(pic))
    boxes['picture'] = (px, y, px + pic.width, y + pic.height)
    y += pic.height + GAP['pic']

    top = y
    for r in hrows:
        d.text((x1, y + hlh / 2), r, font=hf, fill=INK, anchor='rm', **AR)
        y += hlh
    if srows:
        y += GAP['head']
        for i, r in enumerate(srows):
            if i and i in sstarts:
                y += sgap
            d.text((x1, y + slh / 2), r, font=sfnt, fill=BODY, anchor='rm', **AR)
            y += slh
    boxes['text'] = (x0, top, x1, y)
    for i, r in enumerate(hrows + srows):
        if LATIN_START.match(r):
            problems.append(f'row {i + 1} opens on a Latin word, digit or bracket: {r[:30]}')
    y += GAP['rule']
    d.rectangle((x0, y, x1, y + 2), fill=(0x2B, 0x2A, 0x5C))
    y += 3 + GAP['src']
    d.text((x1, y + sf_size / 2), src, font=sf, fill=BODY, anchor='rm', **AR)
    sw = d.textlength(src, font=sf, **AR)
    boxes['source'] = (round(x1 - sw), y, x1, y + sf_size)
    y += sf_size + GAP['src']
    mark, mask = QM.round_mark(ms)
    card.paste(mark, (x1 - ms, y), mask)
    nf = QM.font('Bold', 34)
    d.text((x1 - ms - 18, y + ms / 2), QM.NAME, font=nf, fill=INK, anchor='rm', **AR)
    boxes['mark'] = (round(x1 - ms - 18 - d.textlength(QM.NAME, font=nf, **AR)), y, x1, y + ms)

    for k, b in boxes.items():
        if b[0] < x0 or b[1] < y0 or b[2] > x1 or b[3] > y1:
            problems.append(f'{k} outside the Stories safe area: {b}')
    info = {'out': out, 'size': [W, H], 'safe': SAFE, 'label': label, 'headline_px': hs, 'headline': hrows,
            'support_px': ss, 'support': srows, 'picture': boxes['picture'],
            'picture_scale': round(pic.width / im.width, 3), 'source': src, 'boxes': boxes, 'problems': problems}
    if problems:
        return None, info, problems
    os.makedirs(os.path.dirname(os.path.abspath(out)) or '.', exist_ok=True)
    buf = io.BytesIO()
    card.save(buf, 'JPEG', quality=92, optimize=True, progressive=True)
    with open(out, 'wb') as f:
        f.write(buf.getvalue())
    info['bytes'] = buf.tell()
    return out, info, []


def threads_support(threads):
    """Mohammad, 20 Dec 2026 (19:17 Dubai): the card carries the same context as the Threads post, no more. The
    supporting sentences are the Threads post's body (after the lead, before «المصدر»), each without «حسب ...»; used
    only when that is one to three sentences, each opening on an Arabic word. Otherwise None (the desk's line stands)."""
    if not threads:
        return None
    paras = [p.strip() for p in re.split(r'\n\s*\n', threads) if p.strip()]
    body = [p for p in paras[1:] if not p.startswith(('المصدر', 'http'))]
    sents = [no_attribution(x) for x in re.split(r'(?<=[.!؟])\s+', ' '.join(body).strip()) if x.strip()]
    sents = [x if x.endswith(('.', '!', '؟')) else x + '.' for x in sents if x.strip(' .')]
    if not 1 <= len(sents) <= SUP_SENTENCES or not all(ARABIC_START.match(x) for x in sents):
        return None
    return sents


def from_story(sid, repo=QM.REPO):
    """Picture, headline, supporting line, label and source. The story's own "story_card" {"headline", "support"}
    (hand breaks allowed) comes first; else the quick post's first and second sentences, without «حسب ...». The
    supporting lines come from the Threads post's body when it gives one to three Arabic-opening sentences."""
    st = json.load(open(os.path.join(repo, 'newsroom', 'stories', sid + '.json'), encoding='utf-8'))
    t = st.get('texts') or {}
    sc = st.get('story_card') or {}
    text = t.get('quick_x') or st.get('quick_x') or t.get('x') or st.get('x')
    head, sup = (sc.get('headline'), sc.get('support', '')) if sc.get('headline') else split_levels(text)
    lines = threads_support(t.get('threads') or st.get('threads'))
    desk = sup
    sup = lines or sup
    label = st.get('label') or st.get('chip') or 'جديد'
    import glob
    hits = sorted(glob.glob(os.path.join(repo, 'cards', 'quick', '*', sid + '.json')))
    meta = json.load(open(hits[-1], encoding='utf-8')) if hits else {}
    return {'image': sc.get('image') or meta.get('from') or st.get('story_image'), 'headline': head, 'support': sup,
            'label': label, 'source': sc.get('source') or meta.get('source') or st.get('credit') or '',
            'support_desk': desk, 'certainty': CT.derive(dict(st, label=label), {})}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--story')
    ap.add_argument('--image')
    ap.add_argument('--headline')
    ap.add_argument('--support', help='supporting sentences, one per line (at most three)')
    ap.add_argument('--label')
    ap.add_argument('--certainty', choices=CT.VALUES)
    ap.add_argument('--source')
    ap.add_argument('--out', required=True)
    ap.add_argument('--json')
    a = ap.parse_args()
    src = from_story(a.story) if a.story else {}
    image = a.image or src.get('image')
    head = a.headline or src.get('headline')
    sup = a.support if a.support is not None else src.get('support', '')
    label = a.label or src.get('label') or 'جديد'
    source = a.source or src.get('source') or ''
    sure = a.certainty or (src.get('certainty') if label == src.get('label') else None)
    if not (image and head and source):
        print('storycard: needs an official image, a headline and a source')
        return 2
    out, info, problems = build(image, head, sup, label, source, a.out, sure)
    if (any('support' in p for p in problems) and a.support is None and src.get('support_desk') is not None
            and sup != src['support_desk']):
        # the Threads lines do not fit this card: the desk's own line stands, as before 21 Dec
        print('storycard: Threads lines do not fit (' + '; '.join(problems) + '); using the desk line')
        out, info, problems = build(image, head, src['support_desk'], label, source, a.out, sure)
    if a.json:
        with open(a.json, 'w', encoding='utf-8') as f:
            json.dump(info, f, ensure_ascii=False, indent=1)
    if problems:
        print('storycard: not written:', '; '.join(problems))
        return 2
    print(f'storycard: {out} {info["label"]}, headline {len(info["headline"])} rows at {info["headline_px"]} px, '
          f'support {len(info["support"])} rows at {info["support_px"]} px, picture '
          f'{info["picture"][2] - info["picture"][0]}x{info["picture"][3] - info["picture"][1]}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
