"""Digital Lounge Reel in the full-screen format (agreed 30 Sep to 1 Oct 2026,
first used on the Ocarina of Time post).

The footage fills the 9:16 frame and keeps its own sound. The chip, a large
headline and a credit line (accent rule, source · date) sit at the top for
the opening seconds, then the story runs low in the frame as short
sentences one after another, white Dubai Bold with an indigo outline and a
soft shadow, no plate and no footer; the end card (outro.py) follows. Text
stays inside the Reels safe zone (ig_ar.SAFE_*), and a line that would run
past it stops the render. Shots run in their source order: cutting back
and forth through a trailer makes its music jump.

Stills get the same treatment: each image fills the frame and pans slowly
across, so nothing is left empty, and with no sound of its own the clip
gets the flavour's bed under it.

    reel(shots, headline, label, lines, source, date, out)

shots: ('clip.mp4', start, seconds, focus) for footage, focus 0 left to 1
       right; ('art.jpg', None, seconds, (from, to)) for a still, the pan
       running from one focus to the other. Files live in uploads.
lines: [(text, t0, t1, opts)] with times on the finished clip, or plain
       strings to spread over the clip by length. '|' sets a line break by
       hand (a newline). opts: top=True (above a lower-third game UI), price='289'
       (digits with the dirham symbol to their left), shade=True (a light
       indigo shade low in the frame, for pale footage).
strip: [(label, value), ...] (2 or 3) pins the `split` template's fact strip low in the
       safe zone from the end of the headline to the end of the clip (14 Oct 2026); the
       lines rise above it and never repeat a value. A value is a string, or
       ('aed', '149') for digits with the dirham symbol left of them.
"""
import json, math, os, re, shutil, subprocess, sys, tempfile, time
from PIL import Image, ImageDraw, ImageFilter
import cards as C, fast_ar as A, ig_ar as G, outro, sonic
import skins as SK
import decodecheck as DC

W, H = 1080, 1920
L, R = G.SAFE_LEFT, G.SAFE_RIGHT
X = 0.4                                   # crossfade between shots
SKIN_STING = False                       # the kits' sting at the first line is off (sfx rule, 30 Oct 2026: no added
                                         # effects over footage); with it off a kit no longer blocks the audio split (21 Nov)
TRANSITION = 'fade'                       # the xfade between shots; a game skin swaps it for its own (advisor, 20 Oct 2026)
SYM = Image.open(os.path.join(os.path.dirname(__file__), 'assets', 'dirham-symbol-mask.png')).convert('L')
STILL = ('.jpg', '.jpeg', '.png', '.webp')
STILL_PUSH = 0.03          # a still's only motion: one push-in of 3% over the shot (2 to 4% allowed; 1 Dec 2026)


def _arabic(ch):
    o = ord(ch)
    return 0x0600 <= o <= 0x06FF or 0x0750 <= o <= 0x077F or 0xFB50 <= o <= 0xFDFF or 0xFE70 <= o <= 0xFEFF


def rtl_starts(lines, what):
    """Every visual line opens on an Arabic word (Mohammad, 27 Sep 2026; checked
    on the wrapped lines since 13 Oct, after a headline wrapped «(Finji)», «30
    دقيقة» and «PS5» to the start of a line). Quotation marks before the word
    are fine; a Latin word, a digit or a bracket is not."""
    for ln in lines:
        t = ln.strip().lstrip('«"“\u200f')
        if t and not _arabic(t[0]):
            raise ValueError(f'{what} line opens on {t[:12]!r}, not an Arabic word; rebreak or reword: {ln}')
        m = GLUED.search(ln)
        if m:                              # 24 Oct 2026: ARMS v3 drew «لـSwitch 2» as «Switch 2لـ»
            raise ValueError(f'{what} line glues an Arabic prefix to a Latin word ({m.group(0)!r}), which flips on '
                             f'screen; reword with a space («لجهاز Switch 2», «و Zelda» or «وسلسلة Zelda»): {ln}')



def arabic_lead_credit(rows):
    """A credit or source row that opens on a Latin name («Techland · 10 ديسمبر 2026») takes an Arabic label in front
    («المصدر: Techland ...»), never a refusal (10 Dec 2026: the Call of Juarez Reel stopped on it at its last attempt)."""
    out, whole = [], ' '.join(rows)
    for r in rows:
        t = r.strip().lstrip('«"“\u200f')
        if t and not _arabic(t[0]):
            lab = 'المصدر: ' if 'المصدر' not in whole else 'اللقطات: ' if 'اللقطات' not in whole else 'من '
            whole += ' ' + lab
            import softgate
            softgate.warn('credit', f'credit row opened on {t[:12]!r}: «{lab.strip()}» put in front')
            r = lab + r.strip()
        out.append(r)
    return out

#: An Arabic letter or tatweel written straight onto a Latin letter or digit («لـSwitch», «وZelda»):
#: the image library's bidi puts the prefix after the name on screen. Post text is not affected.
GLUED = re.compile('[\u0621-\u064A\u0640][A-Za-z]')   # digits after و or ل render in order


def _band(im, y0, y1, up, alpha):
    g = Image.new('L', (1, H), 0)
    for y in range(max(0, y0), min(H, y1)):
        t = (y - y0) / (y1 - y0)
        g.putpixel((0, y), int(alpha * ((1 - t) if up else t) ** 0.8))
    s = Image.new('RGBA', (W, H), A.GROUND + (255,)); s.putalpha(g.resize((W, H))); im.alpha_composite(s)


def _waves(im, y1, theme, seed, alpha=0.7, width=2, tighten=0, lift=1.0):
    """The banner's wave lines in the theme's colours, full strength at the
    top and fading out by y1: the colourful part of the vivid look."""
    left, right, freq, amp, gap = A.THEMES[theme]
    gap, amp = gap - tighten, amp * lift
    k = 2; lay = Image.new('RGBA', (W * k, y1 * k), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    ph = (seed % 628) / 100
    for j in range(-4, y1 // gap + 5):
        pts = [(x, (j * gap + amp * math.sin(x / (W * k) * freq + j * 0.22 + ph)
                    + amp * 0.5 * math.sin(x / (W * k) * freq * 2.3 + ph * 1.7)) * k)
               for x in range(0, W * k + 24, 12)]
        for a, b in zip(pts, pts[1:]):
            u = a[0] / (W * k); fade = max(0.0, 1 - a[1] / (y1 * k)) ** 1.3
            c = tuple(int(left[i] + (right[i] - left[i]) * u) for i in range(3))
            d.line((a, b), fill=c + (int(255 * alpha * fade),), width=width * k)
    im.alpha_composite(lay.resize((W, y1), Image.LANCZOS))


def _glow(im, y1, theme, alpha=0.8):
    """A soft wash of the theme's two colours, left to right, fading down."""
    left, right = A.THEMES[theme][:2]
    row = Image.new('RGB', (2, 1)); row.putpixel((0, 0), left); row.putpixel((1, 0), right)
    wash = row.resize((W, y1), Image.BILINEAR).convert('RGBA')
    fade = Image.new('L', (1, y1))
    for y in range(y1):
        fade.putpixel((0, y), int(255 * alpha * max(0.0, 1 - y / y1) ** 1.6))
    wash.putalpha(fade.resize((W, y1))); im.alpha_composite(wash)


#: Four ways to colour the top band, all approved on 2 Oct 2026. `style=None`
#: in reel() rotates them through STYLE_LEDGER so a run of posts varies.
STYLES = ('lines', 'bold', 'glow', 'frame')
STYLE_LEDGER = os.path.join(os.path.dirname(__file__), 'assets', 'style-ledger.json')


def pick_style(out):
    """The style for this file: kept on a re-render, else the one rested longest."""
    import json
    try:
        book = json.load(open(STYLE_LEDGER))
    except (OSError, ValueError):
        book = {}
    key = os.path.basename(out)
    if key not in book:
        used = list(book.values())
        last = {s: max([i for i, v in enumerate(used) if v == s], default=-1) for s in STYLES}
        book[key] = min(STYLES, key=lambda s: last[s])
        json.dump(book, open(STYLE_LEDGER, 'w'), indent=1)
    return book[key]


def _colour(im, y1, theme, seed, style):
    if style == 'bold':
        _waves(im, y1, theme, seed, alpha=0.95, width=3, tighten=4, lift=1.3)
    elif style == 'glow':
        _glow(im, y1, theme)
    else:                                   # 'lines' and the top half of 'frame'
        _waves(im, y1, theme, seed)


def frame_layer(path, theme, seed, h=420):
    """For style 'frame': fainter waves rising from the bottom, behind the story lines."""
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    band = Image.new('RGBA', (W, h), (0, 0, 0, 0)); _waves(band, h, theme, seed + 3, alpha=0.55)
    im.alpha_composite(band.transpose(Image.FLIP_TOP_BOTTOM), (0, H - h)); im.save(path); return path


#: The grid tile (advisor, 19 Oct 2026): Instagram's Reels icon covers the top right of every grid
#: tile, where the chip sat. The chip row drops CHIP_DROP px, the headline with it, and no chip or
#: text may fall in the GRID_CORNER px square at the top right of the first frame's 3:4 window
#: (1080x1440, centred: y 240 to 1680). head_layer stops when it would.
CHIP_DROP, GRID_CORNER = 60, 140
HEAD_TOP = G.SAFE_TOP + 10 + CHIP_DROP
GRID_TOP = (H - W * 4 // 3) // 2
#: Grid tile headlines (advisor, 24 Oct 2026, agreed with Mohammad): at grid size the old 66 px
#: headline read like a caption and faded on bright footage. The first-frame headline is now about
#: 1.5 times larger (HEAD_SIZE), at most HEAD_LINES short lines, never below HEAD_MIN (only a full game name
#: that cannot be cut shrinks it that far; anything else is cut to fewer words), on a stronger band (HEAD_BAND) with a wider
#: glow behind the type, so it holds on pale skies and white scenes.
HEAD_SIZE, HEAD_MIN, HEAD_LINES, HEAD_BAND = 100, 72, 2, 225
HEAD_FLOOR = 60                          # the soft fallback's smallest headline (20 Nov 2026); HEAD_MIN stays the normal floor
#: Design pass (advisor memo of 24 Oct 2026, approved by Mohammad 09:15Z; rolled out to live Reels after the three
#: samples, "Roll out", 24 Oct 19:21Z): chips about 1.3 times their size in the same place (type 38 to 50, chip 57 to
#: 75 px high; the chip's right edge and top stay, the headline moves down by the difference). The grid-corner rule
#: still holds (the chip's right edge is at x 910, the corner starts at 940).
CHIP_SIZE = 50


HEAD_GEOM = {}                           # head_layer's last headline row (end) and credit row (meta_y), for the showcase box


def grid_corner_clear(im, what='head'):
    """Stop when anything drawn on `im` (RGBA, W x H) reaches the grid tile's top-right corner."""
    box = (W - GRID_CORNER, GRID_TOP, W, GRID_TOP + GRID_CORNER)
    if im.getchannel('A').crop(box).point(lambda v: 255 if v > 40 else 0).getbbox():
        raise ValueError(f'{what} reaches the grid tile corner (Reels icon, x {box[0]} to {W}, y {box[1]} to {box[3]})')


CUT_TAIL = {'و', 'في', 'على', 'عبر', 'من', 'مع', 'إلى', 'الى', 'بلا', 'عن', 'بعد', 'قبل', 'حتى', 'منذ', 'ل', 'أو', 'ثم'}


def headline_cuts(h, names=None):
    """Shorter forms of a headline, longest first (order 9 Dec 2026, guard 4: cut words rather than shrink): the
    platform and source words dropped, then words dropped from the end down to a word that can close a headline (never
    a connector or preposition), never below four words. A cut never drops the game's name (Mohammad, 12 Dec 2026,
    Until Dawn 2: «يؤلف Blanck Mass موسيقى» lost «لعبة Until Dawn 2»): with `names` (HEAD_NAMES when None), every form
    offered still carries one of them; none left, nothing is offered and the header keeps every word."""
    names = HEAD_NAMES if names is None else names
    def keeps(t):
        if not names:
            return True
        low = t.lower()
        return any(str(n).lower() in low for n in names if str(n).strip())
    if names and not keeps(' '.join(str(h).split())):
        names = []                             # a header that never named the game is judged as before
    import textrules as TR
    out, flat = [], ' '.join(str(h).split())
    for rx in (TR.SOURCE_RE,):                 # a trailing «بحسب ...» first (the platform regex can orphan a Latin word)
        new = re.sub(r'\s{2,}', ' ', rx.sub('', flat)).strip(' ،,')
        if new and new != flat:
            flat = new
            out.append(flat)
    ws = flat.split()
    for k in range(len(ws) - 1, 3, -1):        # never below four words
        last = ws[k - 1].strip('،,.:')
        if last in CUT_TAIL or (len(last) <= 1 and not last.isdigit()):   # a digit closes a name (Injustice 3)
            continue
        if re.match('[A-Za-z0-9]', ws[k - 1]) and re.match('[A-Za-z0-9]', ws[k]):   # never inside a Latin name
            continue
        if re.match('[A-Za-z0-9]', ws[k]) and not re.match('[A-Za-z0-9]', ws[k - 1]):
            continue                           # never an Arabic word left without the name it governs (9 Dec 2026,
                                               # Injustice 3: «قبل حفل The Game Awards» cut to «قبل حفل»)
        out.append(' '.join(ws[:k]).rstrip(' ،,'))
    return [t for t in out if keeps(t)]


def head_layer(headline, label, path, source, date, country=None, hs=HEAD_SIZE, hst=None,
               vivid=False, theme='cold', seed=0, style='lines', meta_path=None, skin=None, chip_path=None, band_to=None,
               waves=True):
    """Chip and headline on a soft band at the top; the credit line (rule, source · date)
    is written to `meta_path` as its own layer when given, else drawn with the head. `vivid`
    colours the chip with the theme and lays the theme's wave lines in the band. `skin` (a game
    skins pilot kit, skins.KITS) lays the kit's band decoration and a plate behind chip and
    headline instead, and colours the chip and the credit rule with the kit; the chip's place
    and the grid-corner rule do not change. `band_to` (the showcase layout) stops the soft band and the
    wave lines at that row, above the picture box. HEAD_GEOM keeps the headline's last row and the credit row."""
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    probe = ImageDraw.Draw(Image.new('RGBA', (W, H)))
    room = W - R - L
    if hs < HEAD_MIN:
        raise ValueError(f'head_size {hs} is under HEAD_MIN {HEAD_MIN} (grid tile memo, 24 Oct 2026); cut the headline instead')
    hst = hst or hs + 20
    hs0, hst0 = hs, hst

    def fits(size, max_lines):
        f = A.F('Bold', size)
        lines = G._wrap(probe, headline, f, room)
        for i in range(1, len(lines)):           # a wrapped line opening on a Latin name takes the Arabic word before it
            while lines[i] and not _arabic(lines[i].lstrip('«"“‏')[0]):   # (Power Rangers, 5 Dec 2026: «في» stays with
                prev = lines[i - 1].split()                           # the name, so the line opens on Arabic)
                if len(prev) < 2:
                    break
                lines[i - 1], lines[i] = ' '.join(prev[:-1]), prev[-1] + ' ' + lines[i]
        if FIXED_TYPE and len(lines) >= 2:     # never one word alone on a line (order 9 Dec 2026, guard 4)
            for i in range(1, len(lines)):
                a, b = lines[i - 1].split(), lines[i].split()
                if len(b) == 1 and len(a) > 2 and _arabic(a[-1][0]):
                    lines[i - 1], lines[i] = ' '.join(a[:-1]), a[-1] + ' ' + lines[i]
                elif len(a) == 1 and len(b) > 2 and i == 1 and _arabic(b[1][0]):
                    lines[i - 1], lines[i] = lines[i - 1] + ' ' + b[0], ' '.join(b[1:])
        ok = (len(lines) <= max_lines and all(probe.textlength(x, font=f, **G.AR) <= room for x in lines)
              and all(_arabic(x.lstrip('«"“‏')[0]) for x in lines if x))   # a Latin-led wrap shrinks too
        return ok, f, lines

    if FIXED_TYPE and HEAD_TWO and not fits(hs, HEAD_LINES)[0]:   # the hero layout: two header lines (5 Dec 2026), the
        parts = [x.strip() for x in headline.split('\n') if x.strip()]   # same words re-flowed at a break that opens on
        w = ' '.join(parts).split()                                    # Arabic. Never a word dropped (Mohammad, 5 Dec
        cands = sorted([' '.join(w[:k]) + '\n' + ' '.join(w[k:]) for k in range(1, len(w)) if _arabic(w[k][0])
                        and (min(k, len(w) - k) >= 2 or len(w) < 4)],          # no lone word on a line (guard 4)
                       key=lambda t: abs(len(t.split('\n')[0]) - len(t) / 2))   # 2026: a cut header is unreadable text);
        old_h = headline                                               # nothing fits two lines: three, as before
        for form in cands:
            headline = form
            if fits(hs, HEAD_LINES)[0]:
                break
            headline = old_h
        if not fits(hs, HEAD_LINES)[0]:        # still over two lines: cut words, never shrink (order 9 Dec 2026, guard 4;
            full_h = headline                  # a three-line header pushed the picture off full width)
            for cut in headline_cuts(full_h):
                headline = cut
                if fits(hs, HEAD_LINES)[0]:
                    import softgate
                    softgate.warn('headline', f'headline cut to two lines at the fixed {hs} px: «{full_h}» -> «{cut}»')
                    break
            else:
                headline = full_h
    while FIXED_TYPE:                      # one fixed size (Mohammad, 4 Dec 2026): two lines, then three, at the same size;
        for n in (HEAD_LINES, HEAD_LINES + 1):   # only a headline over three lines falls through to the old ladder
            ok, f, lines = fits(hs, n)
            if ok:
                break
        if ok:
            if len(lines) > HEAD_LINES:
                import softgate
                softgate.warn('headline', f'headline on {len(lines)} lines at the fixed {hs} px (write it to two): {headline}')
            break
        import softgate
        softgate.warn('headline', f'headline over three lines at the fixed {hs} px; it steps down (write it shorter): {headline}')
        break
    while True:                            # a long Latin name shrinks the headline a little, never below HEAD_MIN
        if FIXED_TYPE and ok:
            break
        ok, f, lines = fits(hs, HEAD_LINES)
        if ok:
            break
        if hs - 4 < HEAD_MIN:
            if not SOFT:
                raise ValueError(f'headline needs more than {HEAD_LINES} lines at {HEAD_MIN} px; cut it to a few words: {headline}')
            # Templates never refuse (18 Nov 2026): a headline written too long for two lines at HEAD_MIN ships smaller
            # (two lines down to HEAD_FLOOR), then on three lines (HEAD_MIN down to HEAD_FLOOR), every visual line still
            # opening on an Arabic word. 20 Nov 2026: Ace Combat 8 and GTA VI CDPR, both written by the slip lane, died
            # here after 4 to 12 minutes of render. Only a headline that fits none of these stops.
            for size, n in ([(s, HEAD_LINES) for s in range(HEAD_MIN - 4, HEAD_FLOOR - 1, -4)]
                            + [(s, HEAD_LINES + 1) for s in range(HEAD_MIN, HEAD_FLOOR - 1, -4)]):
                ok, f, lines = fits(size, n)
                if ok:
                    hs, hst = size, hst0 - (hs0 - size) * 5 // 4
                    import softgate
                    softgate.warn('headline', f'headline too long for {HEAD_LINES} lines at {HEAD_MIN} px; set at '
                                  f'{size} px on {len(lines)} lines (cut it to a few words next time): {headline}')
                    break
            else:
                raise ValueError(f'headline fits neither {HEAD_LINES} nor {HEAD_LINES + 1} lines at {HEAD_FLOOR} px; '
                                 f'cut it to a few words: {headline}')
            break
        hs, hst = hs - 4, hst - 5
    if any(x and not _arabic(x.lstrip('«"“\u200f')[0]) for x in G._wrap(probe, headline, f, W - L - R)):
        headline = '\n'.join(lines)             # the fitted lines as set by hand, so the drawing keeps the pulled-down word
    hl = L
    if len(lines) == 2 and '\n' not in headline:   # balance two lines so no word hangs alone (a hand-set break is kept)
        words = G._tokens(headline); tw = lambda x: probe.textlength(x, font=f, **G.AR)
        ks = [k for k in range(1, len(words)) if _arabic(words[k][0])]   # never split before a Latin name (24 Oct 2026)
        if ks:
            bw = min(max(tw(' '.join(words[:k])), tw(' '.join(words[k:]))) for k in ks)
            hl = max(L, int(W - R - bw - 16))
            if any(x and not _arabic(x.lstrip('«"“\u200f')[0]) for x in G._wrap(probe, headline, f, W - hl - R)):
                hl = L                     # the balanced width would open a line on Latin: keep the full width
    rtl_starts(G._wrap(probe, headline, f, W - hl - R), 'headline')
    chip = SK.chip(skin) if skin else G._ACC if vivid else None
    if label:                              # the chip says how sure the news is, over theme and kit (certainty.py, 25 Dec 2026)
        import certainty as CT
        chip = CT.chip_colour(label, chip)
    acc = SK.load(skin)['accent'] if skin else G._ACC
    end = G._head(probe, headline, HEAD_TOP, label, country, hs, hst, right=R, left=hl, chip_size=CHIP_SIZE)
    meta_y = end + 30
    HEAD_GEOM.update(end=end, meta_y=meta_y, size=hs)
    lo = (lambda y: min(y, band_to)) if band_to else (lambda y: y)
    _band(im, 0, lo(meta_y + 220), True, HEAD_BAND)
    if skin:                               # the kit's decoration and its plate behind chip and headline
        SK.top(im, lo(meta_y + 140), skin, seed)
        SK.plate(im, (max(L - 20, hl - 28), HEAD_TOP - 18, W - R + 20, end + 14), skin)
    elif vivid and waves:                  # no wave lines over the blurred backdrop (Mohammad, 15 Dec 2026)
        _colour(im, lo(meta_y + 140), theme, seed, style)
    t = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(t)
    G._head(d, headline, HEAD_TOP, label, country, hs, hst, right=R, left=hl, chip=chip, chip_size=CHIP_SIZE)
    grid_corner_clear(t)
    if chip_path and (label or country):   # the chip row on its own layer (designpass.py presses it), not burnt into the head
        fc, ch = A.F('Bold', CHIP_SIZE), int(CHIP_SIZE * 1.5)
        x0 = W - R
        for lab in (label, country):
            if lab:
                x0 = x0 - (probe.textlength(lab, font=fc, **G.AR) + 48) - 14
        box = (int(x0 + 14) - 3, HEAD_TOP - 3, W - R + 3, HEAD_TOP + ch + 3)
        c = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        c.paste(t.crop(box), box[:2])
        t.paste((0, 0, 0, 0), box)
        _glowed(Image.new('RGBA', (W, H), (0, 0, 0, 0)), c, blur=16, gain=2.6).save(chip_path)
        json.dump({'box': box, 'label': label, 'country': country}, open(os.path.splitext(chip_path)[0] + '.json', 'w'),
                  ensure_ascii=False)
    meta_txt, meta_size = source_line(source, date)
    if not meta_path:                      # one layer, as before 14 Oct
        d.rectangle([W - R - 44, meta_y - 2, W - R, meta_y + 2], fill=acc)
        d.text((W - R - 62, meta_y), meta_txt, font=A.F('Medium', meta_size), fill=A.BODY, anchor='rm', **G.AR)
    _glowed(im, t, blur=16, gain=2.6); im.save(path)
    if meta_path:                          # the credit line on its own layer: it enters at CREDIT_AT (advisor, 14 Oct 2026)
        m = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(m)
        d.rectangle([W - R - 44, meta_y - 2, W - R, meta_y + 2], fill=acc)
        d.text((W - R - 62, meta_y), meta_txt, font=A.F('Medium', meta_size), fill=A.BODY, anchor='rm', **G.AR)
        _glowed(Image.new('RGBA', (W, H), (0, 0, 0, 0)), m).save(meta_path)
    return path


def inside(img, x0=None, x1=None):
    """True when every drawn pixel of the layer (alpha above 24) sits inside x0 to x1 (the safe zone, 96 to 910): the
    check on what was rendered, not on an estimated width (Mohammad, 23 Nov 2026)."""
    x0 = L if x0 is None else x0
    x1 = W - R if x1 is None else x1
    a = img.split()[-1] if img.mode in ('RGBA', 'LA') else img
    box = a.point(lambda v: 255 if v > 24 else 0).getbbox()
    return box is None or (box[0] >= x0 - 2 and box[2] <= x1 + 2)   # 2 px: the antialias fringe at an anchored edge


SOURCE_SIZES = (32, 30, 28)


def source_forms(source, date):
    """The source line under the headline, ladder order (Mohammad, 23 Nov 2026): the source and the date only (the
    footage credit «لقطات من ...» has its own credit lower in the frame), then Latin names only, then short names, then
    the primary source alone, then without the date. Every form opens on an Arabic word."""
    import creditfit as CF
    src = ' '.join(str(source or '').split())
    foot = CF.FOOT.search(src)
    if foot:
        src = src[:foot.start()].rstrip(' ،,')
    dt_ = A.arabic_date(date) if date else ''
    sep = '\u200f  ·  \u200f'
    out = [src + (sep + dt_ if dt_ else '')]
    names = CF._names(src) if src else []
    if names:
        _, short = CF._tables()
        la = [CF._latin(n) for n in names]
        sh = [short.get(n.lower(), n) for n in la]
        for group in (la, sh, sh[:1]):
            body = 'المصدر: ' + ', '.join(group)
            out.append(body + (sep + dt_ if dt_ else ''))
        out.append('المصدر: ' + sh[0])
    seen, res = set(), []
    for f in out:
        if f and f not in seen:
            seen.add(f)
            res.append(f)
    return res


def source_line(source, date, right=None):
    """(text, size): the first ladder form and size whose drawn pixels stay inside the safe zone, the anchor at the
    headline's credit position. Logged as a softgate warning when it is not the first form."""
    right = W - R - 62 if right is None else right
    forms = source_forms(source, date)
    for size in SOURCE_SIZES:
        for k, f in enumerate(forms):
            if size != SOURCE_SIZES[0] and k < len(forms) - 1:
                continue                          # smaller type only for the shortest form
            m = Image.new('L', (W, 120), 0)
            ImageDraw.Draw(m).text((right, 60), f, font=A.F('Medium', size), fill=255, anchor='rm', **G.AR)
            if inside(m):
                if (k, size) != (0, SOURCE_SIZES[0]):
                    import softgate
                    softgate.warn('credit', f'source line ladder: «{forms[0]}» -> «{f}» at {size} px (drawn pixels '
                                            'inside x 96 to 910)')
                return f, size
    import softgate
    softgate.warn('credit', f'source line: no form fits inside x 96 to 910; shortest at {SOURCE_SIZES[-1]} px: {forms[-1]}')
    return forms[-1], SOURCE_SIZES[-1]


def _glowed(im, t, blur=10, gain=2):
    """Lay the drawn text `t` on `im` with a soft ground-coloured glow behind it."""
    glow = Image.new('RGBA', (W, H), A.GROUND + (0,))
    glow.putalpha(t.getchannel('A').filter(ImageFilter.GaussianBlur(blur)).point(lambda v: min(255, int(v * gain))))
    im.alpha_composite(glow); im.alpha_composite(t); return im


#: The hook (advisor, 14 Oct 2026): the footage moves from frame one under the chip and
#: headline; the credit line (rule, source · date) enters at CREDIT_AT; the headline is a hook
#: (a number, a question or the surprise), never a label.
CREDIT_AT = 2.0
#: The persistent mark (advisor, 14 Oct 2026): the play mark at MARK_PX, MARK_ALPHA opacity,
#: top left inside the safe zone, on screen for the whole Reel. `MARK_PERSIST = False` turns it off.
MARK_PERSIST, MARK_PX, MARK_ALPHA = True, 48, 0.5
#: Length target (advisor, 14 Oct 2026): 12 to 20 s of story before the end card; four lines is the
#: normal case, six only when the story needs them. reel() warns outside it; the brief states the total.
LENGTH = (12.0, 20.0)


def mark_layer(path):
    """The play mark, round, MARK_PX wide at MARK_ALPHA, on the chip row's empty left end
    (the chip sits at the right): x SAFE_LEFT, centred on the chip row."""
    mark = Image.open(A.MARK).convert('RGB').resize((MARK_PX * 4, MARK_PX * 4), Image.LANCZOS)
    mask = Image.new('L', mark.size, 0)
    ImageDraw.Draw(mask).ellipse((0, 0, mark.width - 1, mark.height - 1), fill=255)
    mark, mask = mark.resize((MARK_PX, MARK_PX), Image.LANCZOS), mask.resize((MARK_PX, MARK_PX), Image.LANCZOS)
    mask = mask.point(lambda v: int(v * MARK_ALPHA))
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    y = HEAD_TOP + 57 - int(57 * 1.5 / 2) - MARK_PX // 2     # the chip row's middle (chip bottom at +57, 57 high)
    im.paste(mark, (G.SAFE_LEFT, y), mask); im.save(path); return path


def length_note(end, exempt=False):
    """One line for the brief and the render log: the total before the end card, and
    a warning when it sits outside LENGTH (`exempt`: handson and edition, formats.LENGTH_EXEMPT)."""
    lo, hi = LENGTH
    note = f'length {end:.1f} s before the end card (target {lo:.0f} to {hi:.0f} s)'
    if exempt:
        return note + ' (exempt template)'
    if not lo <= end <= hi:
        note += ': outside the target; four lines is the normal case, six only when the story needs them'
    return note


#: Attention (advisor, 14 Oct 2026): something changes on screen every PACE seconds (a cut, a line, a strip, a number);
#: the last CLOSE seconds before the end card are a picture, never a card. Both are warnings at the check step.
PACE, CLOSE = 4.0, 2.0


def pace_note(starts, end, lines, strip_at=None):
    """Warn on any stretch longer than PACE with no change on screen."""
    ev = sorted(set([0.0, end] + list(starts) + [a for _, a, _, _ in lines] + ([strip_at] if strip_at else [])))
    gaps = [(a, b) for a, b in zip(ev, ev[1:]) if b - a > PACE + 0.05]
    return '' if not gaps else 'pace: nothing changes for ' + ', '.join(f'{b - a:.1f} s at {a:.1f}' for a, b in gaps) + f' (change every {PACE:.0f} s)'


def close_note(shots):
    """Warn when the Reel ends on our own graphic instead of a picture."""
    f = shots[-1][0]
    return f'close: the last {CLOSE:.0f} s are a card ({f}); end on a picture' if _ours(f) else ''


def reveal_dt(text, a, z):
    """Seconds between the words of a reveal (the key line only, advisor 14 Oct 2026): a quarter second at most."""
    words = [t for t in re.findall(r'\S+', text)]
    return min(0.25, (z - a) * 0.4 / max(len(words), 1)), len(words)


def reveal_layers(text, kw, a, z, stem, skin=None):
    """The word-by-word reveal without a flash (B8, Mohammad on the episode 6 preview: "Sometimes the text flashes when
    words are added to the screen"). The old reveal made each step a line of its own, so the line-after-line trim
    faded each step out before the next faded in: every word already on screen blinked at every step, and a two-line
    sentence was wrapped again at each step. Now the whole sentence is drawn once and cut into one piece per word (its
    visual line's band, from the middle of the space before it to the middle of the space after it, right to left), so
    the pieces add up to exactly the sentence: each word fades in on its own and nothing already up is redrawn or moves;
    all pieces leave together. [(png, a, z)], the first word first."""
    import numpy as np
    dt, n = reveal_dt(text, a, z)
    geo = {}
    line_layer(text, f'{stem}-full.png', skin=skin, geometry=geo, **kw)
    full = np.asarray(Image.open(f'{stem}-full.png').convert('RGBA'))
    probe = ImageDraw.Draw(Image.new('L', (8, 8)))
    tl = lambda x: probe.textlength(x, font=geo['font'], **G.AR)
    space = tl(' ')
    lines, base0, step = geo['lines'], geo['base0'], geo['step']
    regions = []                            # per word: (y0, y1, x0, x1) in the full image
    for i, ln in enumerate(lines):
        b = base0 + i * step
        y0 = 0 if i == 0 else int(round(b - step + step / 3))
        y1 = H if i == len(lines) - 1 else int(round(b + step / 3))
        ws = ln.split()
        right = W                           # the first word of a line takes the margin to its right (outline, shadow)
        for j in range(1, len(ws) + 1):
            left = 0 if j == len(ws) else int(round(W - R - tl(' '.join(ws[:j])) - space / 2))
            regions.append((y0, y1, left, right))
            right = left
    if len(regions) > n:                    # a price drawn after the last word joins the last word's piece
        y0, y1, _, x1 = regions[n - 1]
        regions = regions[:n - 1] + [(y0, y1, 0, x1)]
    out = []
    for k, (y0, y1, x0, x1) in enumerate(regions):
        piece = np.zeros_like(full)
        piece[y0:y1, x0:x1] = full[y0:y1, x0:x1]
        p = f'{stem}-r{k + 1}.png'
        Image.fromarray(piece, 'RGBA').save(p)
        out.append((p, a + k * dt, z))
    return out


def credit_specs(credits, lines, starts, end, head_secs, strip, tmp):
    """The credits as reel() places them: [{'png', 'a', 'z', 'low', 'box'}] (box: the drawn pixels, band included)."""
    out = []
    for j, (first, last, text, *opt) in enumerate(credits or []):
        opt = opt[0] if opt else {}
        # {'from_start': True, 'low': True, 'size': 42, 'band': True}: a stand-in credit readable on the grid tile, low so it
        # clears the headline (23 Oct 2026, the Mass Effect leak Reel, where stand-in footage sat under «تسرب عرض»)
        a = 0.0 if opt.get('from_start') and first == 0 else max(starts[first] + 0.2, head_secs + 0.1)   # not under the headline
        z = starts[last + 1] if last + 1 < len(starts) else end
        low = opt.get('low', any(kw.get('top') and la < z and lz > a for _, la, lz, kw in lines))
        if z - a > 0.5:                                        # a low credit sits just above the strip, not on it
            png = credit_layer(text, f'{tmp}/c{j}.png', low=low, size=opt.get('size', 36),
                               y=STRIP_TOP - 12 if low and strip else None, band=opt.get('band', False))
            box = Image.open(png).getbbox()
            if not low and a < head_secs and box and box[3] > HEAD_TOP - 4:
                # Credit rule (Mohammad, 21 Nov 2026): a credit never touches the headline. Shown with it, a top credit
                # that reaches the chip row waits until the headline clears (it is never dropped); strict jobs stop.
                if not SOFT:
                    raise ValueError(f'credit touches the headline (unreadable text): {text}')
                import softgate
                softgate.warn('credit', f'credit would touch the headline before {head_secs:.1f} s: it enters after it')
                a = head_secs + 0.1
            if z - a > 0.5:
                out.append(dict(png=png, a=a, z=z, low=low, box=box))
    return out


BADGE_GAP = 14      # px between a low credit (the series badge) and the story line it would otherwise sit on


def clear_badge(text, kw, a, z, creds, tmp, skin=None):
    """A low story line that would sit on a low credit showing at the same time (the Road to Ocarina badge from episode
    7: 52 px, on a band, under the beat lines; notes/ocarina-series.md) is lifted just clear of it. Lines that do not
    touch a credit keep their place, so every other Reel draws exactly as before."""
    if kw.get('top'):
        return kw
    hits = [c for c in creds if c['low'] and c['box'] and c['a'] < z and c['z'] > a]
    if not hits:
        return kw
    probe = line_layer(text, f'{tmp}/probe.png', skin=skin, **kw)
    box = Image.open(probe).getbbox()
    top = min(c['box'][1] for c in hits)
    if box and box[3] > top - BADGE_GAP:
        kw = dict(kw, lift=kw.get('lift', 0) + box[3] - (top - BADGE_GAP))
    return kw


def _ease_expr(s0, d):
    u = f'clip((t-{s0:.3f})/{d:.3f}\\,0\\,1)'
    return f'(1-cos(PI*{u}))/2'


def page_positions(groups, moves):
    """{png: (x expr, y expr)}: every layer of a line moves with the storybook page during the camera's glide into and
    out of its picture (the same sine ease as storybook.ease). A move while the line is up stops the render."""
    out = {}
    for g in groups:
        a, z = g[0][1], max(zz for _, _, zz in g)
        tx, ty = [], []
        for t, pre, post, dx, dy in moves:
            if a + 0.05 < t < z - 0.05:
                raise ValueError(f'a line runs across a page move at {t:.2f} s ({a:.2f} to {z:.2f} s): mark that beat stay '
                                 'in the storybeat spec, or end the line at the cut')
            e = _ease_expr(t - pre, pre + post)
            if t <= a + 0.05 and t + post > a - 0.25:          # the glide into this picture: from (dx, dy) to place
                tx.append(f'({dx})*(1-{e})'); ty.append(f'({dy})*(1-{e})')
            elif t >= z - 0.05 and t - pre < z:                # the glide out: the page carries it away
                tx.append(f'({-dx})*{e}'); ty.append(f'({-dy})*{e}')
        if tx:
            for p, _, _ in g:
                out[p] = ('+'.join(tx), '+'.join(ty))
    return out


STILLS = 'stills'   # push-in clips are written under uploads/stills/
#: Stills move at SUB times the frame and are scaled down last (advisor, 18 Oct 2026; Mohammad:
#: "some of the stills feel shaky"): zoompan and crop place the picture in whole pixels, so a 3%
#: push or a slow pan at 1080x1920 stepped a pixel at a time and juddered. At 4x the steps are a
#: quarter pixel at the output. The finish (cas, grade, grain) runs after the downscale, so the
#: grain is not magnified. STILLS_VER is in the clip names, so clips from before the fix are
#: re-rendered, never reused.
SUB = 4
STILLS_VER = 's4'


def _still_finish(f):
    """The picture finish for an official still, applied at the output size."""
    return f',cas=0.5,{GRADE}' if FINISH and not _ours(f) else ''


def stills_clips(images, name, secs=3.0, push=0.03, focus=0.5, cutout=False, theme='cold', fast=False):
    """The `stills` template (advisor, 14 Oct 2026): each official image as a clip of
    `secs` with a slow push-in of `push` (2 to 4%), or with `cutout=True` the subject cut
    out of its backdrop (edition.cutout) and laid still on the drifting living ground, so
    the ground moves behind it (parallax). Pass the result as `shots` with `cut=True` so the
    cuts are hard, and the lines enter on the cuts. Returns [(file, 0.0, secs, 0.5), ...]."""
    out = []
    frames = int(secs * 30)
    if cutout:
        import edition, numgfx as NG
    for i, img in enumerate(images):
        src = img if os.path.isabs(img) else C.U + img
        fo = focus[i] if isinstance(focus, (list, tuple)) else focus
        if cutout:
            os.makedirs(C.U + NG.SUB, exist_ok=True)
            png = f'{C.U}{NG.SUB}/{name}-cut-{i}.png'
            edition.cutout(src, png)
            it = Image.open(png).convert('RGBA'); sc = min(820 / it.width, 1100 / it.height)
            it = it.resize((max(1, int(it.width * sc)), max(1, int(it.height * sc))), Image.LANCZOS)
            lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); lay.alpha_composite(it, ((W - it.width) // 2, (H - it.height) // 2 - 60))
            lay.save(png)
            clip = f'{NG.SUB}/{name}-still-{i}.mp4'
            NG.slide(png, secs, theme, C.U + clip, seed=sum(map(ord, name)) + i, t0=i * secs, fast=fast, check=False)
        else:
            os.makedirs(C.U + STILLS, exist_ok=True)
            clip = f'{STILLS}/{name}-still-{i}-{STILLS_VER}.mp4'
            sw, sh = W * SUB, H * SUB
            vf = (f"scale={sw}:{sh}:force_original_aspect_ratio=increase:flags=lanczos,crop={sw}:{sh}:x='(iw-{sw})*{fo}':y='(ih-{sh})/2',"
                  f"zoompan=z='1+{push}*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={sw}x{sh}:fps=30,"
                  f"scale={W}:{H}:flags=lanczos{_still_finish(img)},format=yuv420p")
            subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-loop', '1', '-t', str(secs), '-i', src, '-vf', vf, '-t', str(secs),
                            '-c:v', 'libx264', '-pix_fmt', 'yuv420p'] + (DRAFT_ENC if fast else ['-preset', 'medium', '-crf', '16']) + [C.U + clip], check=True)
        out.append((clip, 0.0, secs, 0.5))
    return out


WA_LATIN = re.compile(r'^\s*و\s+[A-Za-z0-9]')


def wa_latin_rebreak(lines, fits):
    """Visual lines re-broken so none opens on «و» followed by a Latin name (order 9 Dec 2026, Part 3 guard 4; the
    Arkheron Reel's «و Pure Xbox»): words move down from the line before until the line opens on an Arabic word that is
    not a lone «و», or the «و» chunk moves up when the line before has room. Lines that fit stay as they are."""
    lines = list(lines)
    def good(x):
        x = x.strip().lstrip('«"“\u200f')
        return bool(x) and _arabic(x[0]) and not WA_LATIN.match(x)
    for i in range(1, len(lines)):
        if not WA_LATIN.match(lines[i]):
            continue
        prev, cur = lines[i - 1].split(), lines[i].split()
        done = False
        for n in range(1, min(4, len(prev))):          # move the last n words of the line before down
            a, b = ' '.join(prev[:-n]), ' '.join(prev[-n:] + cur)
            if good(b) and good(a) and fits(a) and fits(b):
                lines[i - 1], lines[i] = a, b
                done = True
                break
        if done:
            continue
        for n in range(len(cur), 1, -1):                # or the «و Latin ...» chunk up to the line before (all of it
            a, b = ' '.join(prev + cur[:n]), ' '.join(cur[n:])   # first: the two lines become one)
            if fits(a) and (not b or good(b)):
                lines[i - 1], lines[i] = a, b
                break
    return [x for x in lines if x.strip()]


def line_layer(text, path, price=None, shade=False, top=False, size=70, step=96, lift=0, ink=None, skin=None, geometry=None):
    """One sentence, right-aligned; bottom line on SAFE_BOTTOM - 40, or
    under SAFE_TOP with top=True. `lift` raises a low line (the split template
    lifts them over its fact strip). `skin` takes the kit's outline and ink.
    `geometry` (a dict) receives the visual lines, the first baseline, the line step and the font, for reveal_layers."""
    f = A.F('Bold', size); probe = ImageDraw.Draw(Image.new('L', (W, H)))
    tw = lambda s: probe.textlength(s, font=f, **G.AR)
    full = text + (f' {price}' if price else '')
    room = W - R - L
    if '\n' in full:
        lines = [x.strip() for x in full.split('\n')]
    else:
        lines = G._wrap(probe, full, f, room - (size if price else 0))
        if len(lines) == 2:               # balance two lines, no word left alone
            words = full.split()
            k = min(range(1, len(words)), key=lambda k: max(tw(' '.join(words[:k])), tw(' '.join(words[k:]))))
            lines = [' '.join(words[:k]), ' '.join(words[k:])]
    for i, x in enumerate(lines):
        if tw(x) > room - (size if price and i == len(lines) - 1 else 0):
            if SOFT and size - 4 >= LINE_FLOOR:     # a long name on its own line (23 Nov 2026): the type steps down, 40 px
                _soft('line size', f'{size} px too wide for {x!r}; {size - 4} px')   # at least, before the render stops
                return line_layer(text, path, price=price, shade=shade, top=top, size=size - 4,
                                  step=max(1, round(step * (size - 4) / size)), lift=lift, ink=ink, skin=skin,
                                  geometry=geometry)
            raise ValueError(f'line runs out of the safe zone: {x}')
    lines = wa_latin_rebreak(lines, lambda s: tw(s) <= room)   # guard 4 (order 9 Dec 2026): no line opens on «و» + Latin
    cap = 2 if lift else 3                 # over a split strip a sentence is two visual lines at most (14 Oct 2026)
    if len(lines) > cap:
        _soft('line count', f'{len(lines)} lines; keep a sentence to {cap}' + (' over the strip' if lift else '') + f': {text}')
    rtl_starts(lines, 'story')
    base0 = G.SAFE_TOP + 110 if top else G.SAFE_BOTTOM - 40 - lift - step * (len(lines) - 1)
    if geometry is not None:
        geometry.update(lines=lines, base0=base0, step=step, font=f, size=size)
    mask = Image.new('L', (W, H), 0); d = ImageDraw.Draw(mask)
    for i, ln in enumerate(lines):
        b = base0 + i * step
        d.text((W - R, b), ln, font=f, fill=255, anchor='rs', **G.AR)
        if price and i == len(lines) - 1:
            _, y0, _, y1 = d.textbbox((0, b), price, font=f, anchor='ls')
            dh = y1 - y0
            s = SYM.resize((round(SYM.width * dh / SYM.height), dh), Image.LANCZOS)
            sx = d.textbbox((W - R, b), ln, font=f, anchor='rs', **G.AR)[0] - round(dh * 0.3) - s.width
            if sx < L:
                raise ValueError(f'price runs out of the safe zone ({sx})')
            mask.paste(255, (sx, b - dh), s)
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    if shade:
        _band(im, 1150, H, False, 110)
    outline = mask.filter(ImageFilter.MaxFilter(7))
    shadow = outline.filter(ImageFilter.GaussianBlur(7)).point(lambda v: int(v * 0.7))
    oc, kink = SK.line_colours(skin) if skin else (A.GROUND, A.INK)
    for col, m, off in [((0, 0, 0), shadow, (3, 4)), (oc, outline, (0, 0)), (ink or kink, mask, (0, 0))]:
        lay = Image.new('RGBA', (W, H), col + (255,)); a = Image.new('L', (W, H), 0)
        a.paste(m, off); lay.putalpha(a); im.alpha_composite(lay)
    im.save(path); return path


def credit_layer(text, path, low=False, size=36, y=None, band=False, min_size=None):
    """A small credit naming footage that is not of the story's subject itself,
    «لقطات من Fortnite» over a delayed game that has never been shown (Mohammad,
    13 Oct 2026, review priority 3). Right-aligned under the safe top, or just
    above the safe bottom when the story lines sit at the top."""
    for squeeze in (0, 24, 48, 96):            # the drawn pixels decide (23 Nov 2026): a miss takes the next ladder step
        out = _credit_layer(text, path, low, size, y, band, room=W - R - L - squeeze, min_size=min_size)
        if inside(_LAST_TYPE[0]):              # the type itself (its outline and band run a few px past it by design)
            return out
    raise ValueError(f'credit leaves x 96 to 910 at every step of the credit ladder: {text}')


_LAST_TYPE = [None]                            # the last credit's type mask, for the pixel check


def _credit_layer(text, path, low=False, size=36, y=None, band=False, room=None, min_size=None):
    room = W - R - L if room is None else room
    text = re.sub('·[\\s\u200f]*·', '·', text)      # one dot between two parts, never «· ·» (Arkheron replay, 9 Dec 2026)
    rows = [t for t in text.split('\n') if t.strip()] or [text]   # two lines when the server set it so (autofix,
    rows = arabic_lead_credit(rows)                                 # a row on a Latin name takes a label (10 Dec 2026)
    text = '\n'.join(rows)
    rtl_starts(rows, 'credit')                                      # adv-20261117-gates-fix-not-refuse B)
    probe = ImageDraw.Draw(Image.new('L', (W, 10)))
    measure = lambda r, s: probe.textlength(r, font=A.F('Medium', s), **G.AR)
    if not (len(rows) == 1 and measure(rows[0], size) <= room):
        # The credit ladder (Mohammad, 21 Nov 2026; templates/creditfit.py): never dropped, never off the frame. One
        # line in the full form, then Latin names only, short names, the primary source and footage owner, smaller
        # type to creditfit.MIN_SIZE, and only then two lines. A credit already set on rows that fit keeps them when
        # no one-line form fits; nothing fitting stops the render as unreadable text.
        import creditfit
        got = creditfit.fit(text, size, measure, room, **({'min_size': min_size} if min_size else {}))
        if got is None and min_size:          # the 40 px floor (order 9 Dec 2026, guard 6) is a fix, never a stop:
            got = creditfit.fit(text, size, measure, room)   # a credit too long for it takes the ladder's own floor
            if got:
                import softgate
                softgate.warn('credit', f"credit under {min_size} px: no form fits at {min_size} px, "
                                        f"{got['size']} px used: {text}")
        if got is None:
            if all(measure(r, size) <= room for r in rows):
                got = {'rows': rows, 'size': size, 'step': 1}
            else:
                raise ValueError(f'credit runs out of the safe zone at every step of the credit ladder: {text}')
        if got['step'] > 1 or got['rows'] != rows:
            import softgate
            softgate.warn('credit', f"credit ladder step {got['step']} ({creditfit.STEP_NAMES.get(got['step'])}): "
                                    f"«{' / '.join(rows)}» -> «{' / '.join(got['rows'])}» at {got['size']} px")
        rows, size = got['rows'], got['size']
        if len(rows) > 1:                      # no row opens on «و» with a Latin name (order 9 Dec 2026, guard 4); when
            for sz in range(size, 27, -2):     # no break fits at this size, the type steps down until one does
                rb = wa_latin_rebreak(rows, lambda r, sz=sz: measure(r, sz) <= room)
                if not any(WA_LATIN.match(r) for r in rb):
                    if sz != size:
                        import softgate
                        softgate.warn('credit', f'credit at {sz} px so no row opens on «و» with a Latin name: {rb}')
                    rows, size = rb, sz
                    break
        rtl_starts(rows, 'credit')
    f = A.F('Medium', size)
    y = y if y is not None else G.SAFE_BOTTOM - 10 if low else G.SAFE_TOP + 40
    mask = Image.new('L', (W, H), 0)
    lh = int(size * 1.3)
    for k, row in enumerate(rows):                                  # one line: exactly as before
        yy = y + k * lh if not low else y - (len(rows) - 1 - k) * lh   # a low credit grows upward, clear of the strip
        ImageDraw.Draw(mask).text((W - R, yy), row, font=f, fill=255, anchor='rs', **G.AR)
        if ImageDraw.Draw(mask).textlength(row, font=f, **G.AR) > W - R - L:
            raise ValueError(f'credit runs out of the safe zone: {text}')
    _LAST_TYPE[0] = mask
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    if band:                                   # a soft dark band behind it, for pale or busy ground (23 Oct 2026,
        box = mask.getbbox()                   # the Miyamoto Reel: a credit over a light grey portrait and a logo rim)
        if box:
            b = Image.new('L', (W, H), 0)
            ImageDraw.Draw(b).rectangle((box[0] - 24, box[1] - 14, box[2] + 24, box[3] + 14), fill=140)
            lay = Image.new('RGBA', (W, H), A.GROUND + (255,)); lay.putalpha(b.filter(ImageFilter.GaussianBlur(10)))
            im.alpha_composite(lay)
    outline = mask.filter(ImageFilter.MaxFilter(5))
    for col, m in [(A.GROUND, outline), (A.BODY, mask)]:
        lay = Image.new('RGBA', (W, H), col + (255,)); lay.putalpha(m); im.alpha_composite(lay)
    im.save(path); return path


#: Showcase layout (Mohammad, 8 Nov 2026, CLAUDE.md "Full frame", point 5; built into reel.py 9 Nov 2026). For two
#: cases only: (a) the trailer itself is the news, (b) the source fails the quality gate enlarged (under 1080p, over the
#: 2x cap, lowbit or blocky) and no better official copy exists. The footage plays uncropped at its own width (never
#: wider than the frame, never enlarged to fill it), centred between two designed bands on the flat ground, no blur.
#: The chip and the headline stay in the top band for the whole Reel; the story lines, the key facts (date, price,
#: platforms) and the credit are text in the bottom band, never over the picture. No band is ever empty: the lines run
#: back to back from SHOW_FIRST to the end card, and the credit row holds the clip's credit or source and date.
#: reel(..., showcase=<reason>) or "layout": "showcase" with "showcase_reason" in a job file; a bare True stops.
SUBTITLES = None                         # [(from, to, Arabic)] under the trailer for this cut (subtitles.py); None: nothing
SHOWCASE = None                          # the picture box (x, y, w, h) while reel() builds a showcase cut
SHOW_LINE = (56, 72)                     # story line size and step in the bottom band; locked (Mohammad, 4 Dec 2026)
SHOW_HEAD = 76                           # the header above the trailer in the new layout; locked (4 Dec 2026)
FIXED_TYPE = False                       # set by reel() for the new layout: the header never shrinks to fit
HEAD_NAMES = []                          # the story's game names (render_job): a cut header keeps one (12 Dec 2026)
HEAD_TWO = False                         # set by reel() for the hero layout: the header is cut to two lines (5 Dec 2026)
PLATFORMS = []                           # chip labels for the first seconds (render_job sets them from the job, 4 Dec 2026)
PLAT_SECS = 4.0                          # how long the platform chips stay in the body
PLAT_PAD = 14                            # between the header and the chip row
SHOW_FACT, SHOW_CREDIT = 40, 40          # key facts and credit sizes; the source line 40 px at least (order 9 Dec 2026
SHOW_CREDIT_ROWS = [1]                   # Part 3, guard 6: no smaller; too long for one line, the footage credit
                                         # moves to a second row and the bands make room for it)
SHOW_CREDIT_Y = G.SAFE_BOTTOM - 6        # credit baseline, the lowest row
SHOW_FACT_Y = SHOW_CREDIT_Y - 58         # key facts baseline, above the credit
SHOW_GAP = 26                            # between a band's text and the picture
SHOW_MIN_W = 760                         # a narrower picture box: cut the headline to one line
SHOW_FIRST = 0.0                         # the first line is up from frame 0 (the headline is up all the way)
SHOW_CASES = re.compile(r'trailer|teaser|تريلر|العرض الدعائي|الإعلان|lowbit|blocky|720p|under 1080|2x|cap|weak|quality|'
                        r'clash|burnt-in|subtitle|send-back', re.I)   # (c) the 16:9 fallback, 20 Nov 2026


def showcase_reason(v):
    """The reason a Reel takes the showcase layout, or None. A bare True, a short phrase or a reason naming neither
    case stops the render."""
    if v is None or v is False or v == '':
        return None
    if not isinstance(v, str) or len(v.split()) < 5 or not SHOW_CASES.search(v):
        raise ValueError('showcase needs its reason (showcase_reason, five words or more) naming one of the two cases: '
                         'the trailer itself is the news ("the news is the trailer: Rockstar\'s Trailer 3"), or the source '
                         'fails the quality gate enlarged and no better copy exists ("720p only: IGN, publisher site, '
                         'Steam checked"); never a bare true')
    return v.strip()


SHOW_FITS = ('fit', 'wide', 'tall', 'hero', 'full')
SHOW_TEXT_ROWS = 2                      # the hero layout shows one or two story lines at a time (5 Dec 2026)
FULL_TEXT_ROWS = 3                      # the fixed layout (7 Dec 2026): the 16:9 picture leaves room for three
FULL_ROWS = [FULL_TEXT_ROWS]            # rows the full box was placed for (two under a two-line headline)
HERO_GAP = 18                           # between the bands' text and the hero picture
FULL_LINE_GAP = 34                      # the full box: room for the Arabic ascenders between the picture and the first line
                                        # (Part 3 replay, Arkheron 9 Dec 2026: at 18 px a two-row source line pushed them onto it)
HERO_FULL = -1                          # a shot's focus meaning "full-width 16:9, no crop" (a face or text the crop would cut)     # studio options (idle build 10 Nov 2026; Mohammad picks in the gallery)


def showcase_box(head_end, facts, rows=2, fit='fit'):
    """(x, y, w, h, lift) for the showcase picture: as wide as the frame when it fits between the bands, centred, 16:9;
    `lift` places the story lines' last baseline above the key facts (or the credit).
    Studio options (not live until Mohammad picks): 'wide' takes the full frame width (1080x608) and pushes the bottom
    band down to the safe floor; 'tall' is a 4:3 box (a light centre crop of the 16:9 source) as large as fits."""
    size, step = SHOW_LINE
    extra = (SHOW_CREDIT_ROWS[0] - 1) * int(SHOW_CREDIT * 1.3)   # a two-row source line grows upward (guard 6)
    last = (SHOW_FACT_Y - SHOW_FACT if facts else SHOW_CREDIT_Y - SHOW_CREDIT) - 30 - extra
    band_top = last - step * (rows - 1) - size
    y0, y1 = head_end + SHOW_GAP, band_top - SHOW_GAP
    if fit == 'wide':
        bw, bh = W, W * 9 // 16 // 2 * 2
        if y0 + bh > y1 + SHOW_GAP:            # the bands may tighten to their own gap, never overlap the picture
            raise ValueError(f'showcase wide: {bh} px picture under a headline ending at {head_end} leaves no room for '
                             'the bottom band; cut the headline to one line or drop the key facts')
        y = y0 + max(0, (y1 - y0 - bh) // 2)
        return 0, y, bw, bh, (G.SAFE_BOTTOM - 40) - last
    if fit in ('hero', 'full'):                # 'hero': edge to edge and taller, cropped toward 5:4 (5 Dec 2026); 'full': the
        size, step = SHOW_LINE                 # agreed layout (Mohammad, 7 Dec 2026): full width in its own 16:9, never cropped
        band_top = last - step * ((FULL_ROWS[0] if fit == 'full' else SHOW_TEXT_ROWS) - 1) - size
        y0, y1 = head_end + HERO_GAP, band_top - (max(HERO_GAP, FULL_LINE_GAP) if fit == 'full' else HERO_GAP)
        bh = (W * 9 // 16 // 2 * 2) if fit == 'full' else min(W * 4 // 5, y1 - y0) // 2 * 2
        if y1 - y0 < bh or (fit == 'hero' and bh < W * 9 // 16 // 2 * 2):   # 'full' is 1080x606 (even rows): the old
                                               # test against 607 refused it every time (7 Dec 2026)
            raise ValueError(f'showcase hero: {bh} px between the header and the lines is shorter than a full-width 16:9 '
                             'picture; fewer platform chips or the fitted box')
        return 0, y0 + (y1 - y0 - bh) // 2, W, bh, (G.SAFE_BOTTOM - 40) - last
    if fit == 'tall':
        bh = min(y1 - y0, int(W * 3 / 4)) // 2 * 2
        bw = min(W, bh * 4 // 3) // 2 * 2
        return (W - bw) // 2, y0 + (y1 - y0 - bh) // 2, bw, bh, (G.SAFE_BOTTOM - 40) - last
    bw = min(W, int((y1 - y0) * 16 / 9)) // 2 * 2
    bh = (bw * 9 // 16) // 2 * 2
    if bw < SHOW_MIN_W:
        raise ValueError(f'showcase: the picture box would be {bw} px wide between the headline and the bottom band; '
                         'cut the headline to one line or drop the key facts')
    return (W - bw) // 2, y0 + (y1 - y0 - bh) // 2, bw, bh, (G.SAFE_BOTTOM - 40) - last


def show_credit_rows(credits, source, date):
    """How many rows the showcase credit row needs at SHOW_CREDIT px, never smaller (order 9 Dec 2026, guard 6): 1, or 2
    when a source and footage credit only fits as two rows (the footage credit moves to the second)."""
    import creditfit
    probe = ImageDraw.Draw(Image.new('L', (W, 10)))
    measure = lambda r, s: probe.textlength(r, font=A.F('Medium', s), **G.AR)
    texts = [' '.join(str(c[2]).split()) for c in (credits or []) if len(c) > 2]
    outlet = re.split('[،\n]', str(source or ''))[0].strip()
    if outlet:
        texts.append(f'{outlet}\u200f  ·  \u200f{A.arabic_date(date)}' if date else outlet)
    n = 1
    for tx in texts:
        if measure(tx, SHOW_CREDIT) <= W - R - L:
            continue
        got = creditfit.fit(tx, SHOW_CREDIT, measure, W - R - L, min_size=SHOW_CREDIT)
        n = max(n, len(got['rows']) if got else 2)
    return min(n, 2)


def facts_layer(items, path, y=SHOW_FACT_Y, size=SHOW_FACT):
    """The showcase's key facts as one text row in the bottom band, right to left: each label in body grey, its value
    in ink, a dot between items. A value is a string or ('aed', '149') for the dirham sign left of the digits. The row
    steps down to SHOW_FACT_MIN when it does not fit, then stops."""
    while True:
        try:
            return _facts_row(items, path, y, size)
        except ValueError:
            if size - 4 < SHOW_FACT_MIN:
                raise
            size -= 4


SHOW_FACT_MIN = 32


def _facts_row(items, path, y, size):
    fv, fl = A.F('Bold', size), A.F('Medium', size - 6)
    probe = ImageDraw.Draw(Image.new('L', (W, H)))
    ink, body = Image.new('L', (W, H), 0), Image.new('L', (W, H), 0)
    di, db = ImageDraw.Draw(ink), ImageDraw.Draw(body)
    rtl_starts([str(lab) for lab, _ in items], 'key fact label')
    x = W - R
    for k, (lab, val) in enumerate(items):
        if k:
            db.text((x, y), '·', font=fv, fill=255, anchor='rs'); x -= probe.textlength('·', font=fv) + 22
        db.text((x, y), str(lab), font=fl, fill=255, anchor='rs', **G.AR); x -= probe.textlength(str(lab), font=fl, **G.AR) + 14
        aed = isinstance(val, (list, tuple)) and len(val) == 2 and val[0] == 'aed'
        txt = str(val[1] if aed else val.get('unknown', 'لم يُعلن بعد') if isinstance(val, dict) else _strip_text(val))
        di.text((x, y), txt, font=fv, fill=255, anchor='rs', **G.AR); x -= probe.textlength(txt, font=fv, **G.AR)
        if aed:                            # the Central Bank's dirham sign, left of the digits
            _, y0, _, y1 = di.textbbox((0, y), txt, font=fv, anchor='ls'); dh = y1 - y0
            sym = SYM.resize((round(SYM.width * dh / SYM.height), dh), Image.LANCZOS)
            x -= round(dh * 0.3) + sym.width; ink.paste(255, (int(x), y - dh), sym)
        x -= 22
    if x + 22 < L:
        raise ValueError('showcase key facts run out of the safe zone; two or three short items: ' + str(items))
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    both = Image.new('L', (W, H), 0); both.paste(255, (0, 0), ink); both.paste(255, (0, 0), body)
    for col, m in [(A.GROUND, both.filter(ImageFilter.MaxFilter(5))), (A.BODY, body), (A.INK, ink)]:
        lay = Image.new('RGBA', (W, H), col + (255,)); lay.putalpha(m); im.alpha_composite(lay)
    im.save(path); return path


SHOW_BG = 'flat'          # 'flat' (the ground) or 'blur' (Mohammad, 9 Nov 2026 evening: behind the wide showcase the
                          # footage itself, enlarged to fill 9:16, blurred and dimmed, moving with the picture)
SHOW_BG_BLUR, SHOW_BG_DIM = 40, 0.50      # gblur sigma (nothing in it readable); about half brightness (Mohammad, 3 Dec 2026)
SHOW_BG_DIMS = {}                          # {(file, start): dim}: a shot too dark to be seen behind our bands at the one dim
                                           # gets more light (render_job.backdrop_dim, 28 Dec 2026); every other shot is as before
SHOW_MAX_ZOOM = None                       # the band picture's enlargement cap (assets station B7: 2.0); None as before
SHOW_FEATHER = 0                           # no soft edge on the picture (Mohammad, 5 Dec 2026: nothing that softens it;
                                           # was 28 px from 3 Dec): the blurred copy is only the backdrop behind it
_SHOW_N = [0]


def _show_mask(bw, bh):
    """A grey ring the size of the showcase box: white (the backdrop) at every edge, falling to black (the sharp picture)
    over SHOW_FEATHER px, so the picture blends into the blurred backdrop with no hard line. Cached in uploads by size."""
    os.makedirs(C.U + 'cache', exist_ok=True)
    p = f'{C.U}cache/showmask-{bw}x{bh}-{SHOW_FEATHER}.png'
    if not os.path.exists(p):
        f = SHOW_FEATHER
        m = Image.new('L', (bw, bh), 0)
        ImageDraw.Draw(m).rectangle([f, f, bw - 1 - f, bh - 1 - f], fill=255)
        m = m.filter(ImageFilter.GaussianBlur(f / 2.2)).point(lambda v: 255 - v)   # opaque at the edge, clear inside
        m.save(p)
    return p


def _bg_dim(f, s):
    return SHOW_BG_DIMS.get((f, round(float(s or 0), 2)), SHOW_BG_DIM)      # a still has no start (None)


def _show_pad(bars, pre, post, fo=None, d=None, dim=None):
    """The showcase picture pass for footage: bars cut, scaled into the box uncropped, on the flat ground or (SHOW_BG
    'blur') on an enlarged, blurred, dimmed copy of the same footage. In the hero box (taller than 16:9, full width) the
    picture is cropped to the box around the shot's focus, or shown at full-width 16:9 when its focus is HERO_FULL."""
    x, y, bw, bh = SHOWCASE
    dim = SHOW_BG_DIM if dim is None else dim
    g = '0x%02X%02X%02X' % A.GROUND
    full = isinstance(fo, (int, float)) and not isinstance(fo, bool) and fo < 0
    if bw * 9 < bh * 16 - 32 and not full:     # a box narrower than 16:9 ('tall', 'hero'): crop to its aspect at the focus
        fx = '0.5' if fo is None or isinstance(fo, str) else _fo_expr(fo, d)
        pre = f"crop='min(iw,ih*{bw}/{bh})':ih:x='(iw-ow)*({fx})':y=0,{pre}"
    fg = f"{pre}scale={bw}:{bh}:force_original_aspect_ratio=decrease:flags=lanczos{post}"
    if SHOW_MAX_ZOOM:                          # B7 (assets station, 11 Dec 2026): never past 2x; a small source is shown
        z = float(SHOW_MAX_ZOOM)               # smaller in the band, on its ground, instead of enlarged
        fg = (f"{pre}scale=w='min({bw},iw*{z:g})':h='min({bh},ih*{z:g})':force_original_aspect_ratio=decrease:"
              f"flags=lanczos{post}")
    if SHOW_BG != 'blur':
        return f"{bars}{fg},pad={W}:{H}:(ow-iw)/2:{y}+({bh}-ih)/2:color={g}"
    _SHOW_N[0] += 1
    n = _SHOW_N[0]
    if not SHOW_FEATHER:                       # a sharp edge: the picture straight over the blurred backdrop
        return (f"{bars}split=2[sf{n}][sb{n}];"
                f"[sb{n}]scale=-2:{H // 8},crop={W // 8}:{H // 8},gblur=sigma={SHOW_BG_BLUR / 8:.1f},eq=saturation=0.85,"
                f"colorchannelmixer=rr={dim:.2f}:gg={dim:.2f}:bb={dim + 0.06:.2f},"
                f"scale={W}:{H}:flags=bicubic[sbg{n}];"
                f"[sf{n}]{fg}[sfg{n}];[sbg{n}][sfg{n}]overlay=(W-w)/2:{y}+({bh}-h)/2")
    ring = _show_mask(bw, bh)                  # the sharp picture's soft feathered edge (Mohammad, 3 Dec 2026): the
    return (f"{bars}split=2[sf{n}][sb{n}];"     # blurred backdrop laid back over the box edges, fading to clear inside
            f"[sb{n}]scale=-2:{H // 8},crop={W // 8}:{H // 8},gblur=sigma={SHOW_BG_BLUR / 8:.1f},eq=saturation=0.85,"
            f"colorchannelmixer=rr={dim:.2f}:gg={dim:.2f}:bb={dim + 0.06:.2f},"
            f"scale={W}:{H}:flags=bicubic,split=2[sbg{n}][sbx{n}];"   # blur and dim at 1/8 size, then up (render time)
            f"[sbx{n}]crop={bw}:{bh}:{x}:{y},format=yuva420p[sbc{n}];"
            f"movie='{ring}',loop=loop=-1:size=1,format=gray[sm{n}];"
            f"[sbc{n}][sm{n}]alphamerge=shortest=1[sring{n}];"
            f"[sf{n}]{fg}[sfg{n}];[sbg{n}][sfg{n}]overlay=(W-w)/2:{y}+({bh}-h)/2[scomp{n}];"
            f"[scomp{n}][sring{n}]overlay={x}:{y}:shortest=1")


#: People stories show the person (advisor, 23 Oct 2026, from Mohammad, after the Miyamoto honour Reel never
#: showed Miyamoto): the person's official photo in a framed window over the running footage, a name plate
#: with their role under the name, in the first 3 to 4 seconds, then back to full footage. The window sits
#: right of centre between the headline band and the story lines, clear of the grid tile's top-right corner.
PERSON_BOX = (450, 750, 460, 490)     # x, y, w, h: right edge on the safe right (910), under the credit line of a two-line HEAD_SIZE headline (24 Oct 2026; was y 700, h 540), bottom at 1240 above a two-line story line
PERSON_MAX_ZOOM = 2.0                 # a photo enlarged past 2x into the window reads soft on a phone; find a larger one


def person_layer(photo, name, role, path, theme='cold', box=PERSON_BOX, focus=(0.5, 0.33), credit=None):
    """`photo` (a file in uploads, ideally the company's press photo) cover-cropped into `box`
    around `focus` (x, y as 0 to 1 of the photo, the face; the default suits a head-and-shoulders
    portrait), with a rounded frame edged in the theme accent, a soft shadow, and a plate inside
    the window's lower part: `name` (Bold) over `role` (Medium, body colour), right-aligned, and
    an optional small `credit` line for a licensed image («الصورة: ويكيميديا كومنز، CC BY-SA 4.0»).
    Every text line opens on an Arabic word. Stops when the photo would be enlarged past
    PERSON_MAX_ZOOM or a text line will not fit the plate."""
    x, y, bw, bh = box
    if not photo:                                       # no photo in the library: the name card (22 Nov 2026, item 2)
        return name_card(name, role, path, theme=theme, box=box)
    src = Image.open(photo if os.path.isabs(photo) else C.U + photo).convert('RGB')
    sw, sh = src.size
    scale = max(bw / sw, bh / sh)
    if scale > PERSON_MAX_ZOOM:
        raise ValueError(f'person photo {photo} is {sw}x{sh}: enlarged {scale:.1f}x into the window; find a larger one')
    cw, ch = bw / scale, bh / scale
    fx, fy = focus
    cx = min(max(fx * sw - cw / 2, 0), sw - cw); cy = min(max(fy * sh - ch / 2, 0), sh - ch)
    pic = src.crop((round(cx), round(cy), round(cx + cw), round(cy + ch))).resize((bw, bh), Image.LANCZOS)
    pad, rad = 26, 22
    texts = [(name, 'Bold', (46, 42, 38, 34, 32, 30), A.INK), (role, 'Medium', (32, 30, 28, 26), A.BODY)]   # 30 px floor, as credits (21 Nov)
    probe = ImageDraw.Draw(Image.new('L', (W, H)))
    if credit:                                          # the library credit, shortened to fit before it is dropped
        for c in _credit_forms(credit):
            if probe.textlength(c, font=A.F('Medium', 20), **G.AR) <= bw - 2 * pad:
                texts.append((c, 'Medium', (22, 20), A.BODY))
                break
    texts = [t for t in texts if str(t[0] or '').strip()]   # a plate with the name alone when no role is known (21 Nov)
    rows = []
    for text, weight, sizes, col in texts:
        plate_rtl(text)
        for s in sizes:
            f = A.F(weight, s)
            if probe.textlength(text, font=f, **G.AR) <= bw - 2 * pad:
                break
        else:
            raise ValueError(f'person plate line will not fit the window: {text}')
        rows.append((text, f, s, col))
    gaps = [int(s * 1.25) for _, _, s, _ in rows]
    plate_h = sum(gaps) + pad + 10
    # the plate: the window's own lower part darkened to the ground colour so the type holds on any photo
    shade = Image.new('L', (1, bh), 0)
    top = bh - plate_h - 70
    for j in range(max(0, top), bh):
        shade.putpixel((0, j), int(235 * min(1, (j - top) / 70) ** 1.2))
    shade = shade.resize((bw, bh))
    win = pic.convert('RGBA')
    win.alpha_composite(Image.merge('RGBA', [Image.new('L', (bw, bh), c) for c in A.GROUND] + [shade]))
    d = ImageDraw.Draw(win)
    yb = bh - pad
    for (text, f, s, col), g in zip(reversed(rows), reversed(gaps)):
        d.text((bw - pad, yb), text, font=f, fill=col + (255,), anchor='rs', **G.AR)
        yb -= g
    mask = Image.new('L', (bw, bh), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, bw - 1, bh - 1), rad, fill=255)
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    sh_m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(sh_m).rounded_rectangle((x + 6, y + 12, x + bw + 6, y + bh + 12), rad, fill=150)
    sh_l = Image.new('RGBA', (W, H), (0, 0, 0, 255)); sh_l.putalpha(sh_m.filter(ImageFilter.GaussianBlur(18)))
    im.alpha_composite(sh_l)
    im.paste(win, (x, y), mask)
    acc = G.ACCENTS.get(theme, A.AZURE)
    ImageDraw.Draw(im).rounded_rectangle((x, y, x + bw - 1, y + bh - 1), rad, outline=acc + (255,), width=4)
    im.save(path); return path


def plate_rtl(text):
    """A plate row opens on an Arabic word, except a row that is a Latin name alone (22 Nov 2026, item 3: a name missing
    from names-ar is written in Latin as given), which has no right-to-left text to flip."""
    if re.search('[\u0600-\u06FF]', str(text)):
        rtl_starts([text], 'person plate')


def _credit_forms(credit):
    """The photo credit as given, then shorter: the author dropped («الصورة: ويكيميديا كومنز، CC BY 4.0»)."""
    out = [credit]
    m = re.match(r'(الصورة:\s*)[^،]+،\s*(.+)$', credit)
    if m:
        out.append(m.group(1) + m.group(2))
    return out


NAME_PLATE_BOTTOM = G.SAFE_BOTTOM - 150   # the lower third: under the person's beat, above the caption's reach


def name_card(name, role, path, theme='cold', box=PERSON_BOX):
    """The person with no photo in the library or found at build time (Mohammad, 23 Nov 2026): no box at all. A lower
    third over the footage in the template's plate style: the ground at 82% in a rounded plate sized to its text, an
    accent bar on its right edge, the name in Bold (60 down to 40) and the role under it in Medium (34 down to 28),
    right-aligned at the safe right edge and held for the person's beat. `box` is unused (kept for the call shape)."""
    pad, rad, bar = 28, 18, 8
    probe = ImageDraw.Draw(Image.new('L', (W, H)))
    acc = G.ACCENTS.get(theme, A.AZURE)
    room = W - R - L - 2 * pad - bar

    def fit(text, weight, sizes):
        for s in sizes:
            f = A.F(weight, s)
            if probe.textlength(text, font=f, **G.AR) <= room:
                return f, s
        raise ValueError(f'name plate line will not fit the safe zone: {text}')
    rows = []
    if str(name or '').strip():
        plate_rtl(name)
        rows.append((name,) + fit(name, 'Bold', (60, 56, 52, 48, 44, 40)) + (A.INK,))
    if str(role or '').strip():
        plate_rtl(role)
        rows.append((role,) + fit(role, 'Medium', (34, 32, 30, 28)) + (A.BODY,))
    if not rows:
        raise ValueError('name plate with no name and no role')
    widths = [probe.textlength(r[0], font=r[1], **G.AR) for r in rows]
    gaps = [int(s * 1.28) for _, _, s, _ in rows]
    pw = int(max(widths)) + 2 * pad + bar
    ph = sum(gaps) + 2 * pad - 6
    x1, y1 = W - R, NAME_PLATE_BOTTOM
    x0, y0 = x1 - pw, y1 - ph
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    sh_m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(sh_m).rounded_rectangle((x0 + 4, y0 + 8, x1 + 4, y1 + 8), rad, fill=110)
    sh_l = Image.new('RGBA', (W, H), (0, 0, 0, 255)); sh_l.putalpha(sh_m.filter(ImageFilter.GaussianBlur(14)))
    im.alpha_composite(sh_l)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((x0, y0, x1, y1), rad, fill=A.GROUND + (209,))
    d.rounded_rectangle((x1 - bar, y0, x1, y1), rad // 2, fill=acc + (255,))
    yb = y0 + pad - 4
    for (text, f, s, col), g in zip(rows, gaps):
        yb += g
        d.text((x1 - bar - pad, yb - int(s * 0.28)), text, font=f, fill=col + (255,), anchor='rs', **G.AR)
    im.save(path); return path


#: The `split` template's fact strip (Mohammad, 14 Oct 2026): footage runs the whole
#: Reel and two or three facts (date, price, platforms) stay pinned low in the safe
#: zone while the lines narrate above it. A fact lives here or in a line, never both.
STRIP_H = 172                         # design pass (pilot, 24 Oct 2026): 12 px taller for the larger values; was 160
STRIP_BOTTOM = G.SAFE_BOTTOM - 24
STRIP_TOP = STRIP_BOTTOM - STRIP_H
STRIP_LIFT = STRIP_H + 32             # how far the story lines rise to clear it
STRIP_VALUE_SIZES = (64, 56, 48, 44)  # one size for the whole strip: the largest at which every value fits
                                      # (design pass, pilot, 24 Oct 2026: a step larger; was 56, 48, 44)
STRIP_LABEL_SIZES = (34, 30)


def _strip_text(v):
    """A strip value as the text a line would have to repeat to duplicate it."""
    return v[1] if isinstance(v, tuple) else v


def strip_check(items, lines=()):
    """Stop on a malformed strip, or on a story line that already says a strip
    value (one fact, one place). `lines` are the (text, t0, t1, opts) of reel()."""
    if not 2 <= len(items) <= 3:
        raise ValueError(f'a strip takes 2 or 3 items, got {len(items)}')
    for label, v in items:
        if isinstance(v, tuple) and (len(v) != 2 or v[0] != 'aed' or not str(v[1]).strip()):
            raise ValueError(f"strip value {v!r}: use a string, or ('aed', '149') for the dirham symbol")
    rtl_starts([label for label, _ in items], 'strip label')
    for text, _, _, kw in lines:
        hay = (text + (f" {kw['price']}" if kw.get('price') else '')).replace('|', ' ').replace('\n', ' ').casefold()
        for label, v in items:
            val = _strip_text(v).strip()
            if val and val.casefold() in hay:
                _soft('strip repeat', f'the strip already shows {val!r} ({label}); a line must not say it again: {text}')


def strip_layer(items, path, theme='cold', skin=None):
    """The fact strip alone, 1080x1920 transparent: a rounded soft band (the
    ground tinted with the theme, about 70% opaque) at x SAFE_LEFT to W - SAFE_RIGHT,
    bottom at SAFE_BOTTOM - 24, items as equal columns right to left with thin
    rules in the theme's second colour. Each item: label in Dubai Medium (34) over
    the value in Dubai Bold (56, or 48 then 44 so every value fits one size). Raises
    when something leaves the safe zone, a label does not open on an Arabic word, or
    a text will not fit its column. `skin` draws the kit's plate and colours instead of the band."""
    strip_check(items)
    left, right = A.THEMES[theme][:2]
    x0, x1, y0, y1 = L, W - R, STRIP_TOP, STRIP_BOTTOM
    if x0 < G.SAFE_LEFT or x1 > W - G.SAFE_RIGHT or y1 > G.SAFE_BOTTOM or y0 < G.SAFE_TOP:
        raise ValueError(f'the strip ({x0}-{x1}, {y0}-{y1}) leaves the safe zone')
    # design pass (pilot, 24 Oct 2026): columns are sized to their own label and value (the room left over shared
    # equally), so the values can take a size up: in a three-item strip such as «99.99 دولار · 19 نوفمبر · 29 أكتوبر»
    # equal columns held every value at 48; sized columns fit 56 (was: equal columns, 14 px padding on each side)
    n = len(items); span = x1 - x0; PAD = 28
    probe = ImageDraw.Draw(Image.new('L', (W, H)))

    def vwidth(v, size):               # (width, symbol width) of a value at a size
        f = A.F('Bold', size)
        if isinstance(v, tuple):
            dh = probe.textbbox((0, 0), v[1], font=f, anchor='ls')[3] - probe.textbbox((0, 0), v[1], font=f, anchor='ls')[1]
            sw = round(SYM.width * dh / SYM.height)
            return probe.textlength(v[1], font=f, **G.AR) + round(dh * 0.3) + sw, dh
        return probe.textlength(v, font=f, **G.AR), 0

    def widths(ls, vs):
        return [max(probe.textlength(l, font=A.F('Medium', ls), **G.AR), vwidth(v, vs)[0]) + PAD for l, v in items]
    pick = next(((ls, vs) for vs in STRIP_VALUE_SIZES for ls in STRIP_LABEL_SIZES if sum(widths(ls, vs)) <= span), None)
    if pick is None:
        raise ValueError(f'the strip items do not fit its width ({span}px at {STRIP_VALUE_SIZES[-1]}): '
                         f'{[(l, _strip_text(v)) for l, v in items]}; shorten them or use 2 items')
    ls, vs = pick
    print(f'strip: values at {vs} px, labels at {ls} px', flush=True)
    ws = widths(ls, vs)
    ws = [w + (span - sum(ws)) / n for w in ws]
    xs = [x1]
    for w in ws:
        xs.append(xs[-1] - w)

    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    soft = Image.new('L', (W, H), 0)   # a wider, blurred shadow so the band's edge is soft
    ImageDraw.Draw(soft).rounded_rectangle([x0 - 8, y0 - 8, x1 + 8, y1 + 8], radius=34, fill=110)
    sh = Image.new('RGBA', (W, H), A.GROUND + (255,)); sh.putalpha(soft.filter(ImageFilter.GaussianBlur(14))); im.alpha_composite(sh)
    tint = tuple(round(A.GROUND[i] * 0.86 + left[i] * 0.14) for i in range(3))
    d = ImageDraw.Draw(im)
    body, ink = A.BODY, A.INK
    if skin:                           # the kit's plate, rules in its edge colour, its ink
        k = SK.load(skin); SK.plate(im, (x0, y0, x1, y1), skin); d = ImageDraw.Draw(im)
        right, body, ink = k['edge'], k['body'], k['ink']
    else:
        d.rounded_rectangle([x0, y0, x1, y1], radius=26, fill=tint + (178,), outline=right + (90,), width=2)
    for i in range(1, n):              # thin rules in the theme's second colour
        rx = round(xs[i])
        d.line([(rx, y0 + 26), (rx, y1 - 26)], fill=right + (170,), width=2)
    fl, fv = A.F('Medium', ls), A.F('Bold', vs)
    lab_y, val_y = y0 + 56, y1 - 34
    for i, (label, v) in enumerate(items):
        cx, cw = (xs[i] + xs[i + 1]) / 2, xs[i] - xs[i + 1]
        d.text((cx, lab_y), label, font=fl, fill=body, anchor='ms', **G.AR)
        w, dh = vwidth(v, vs)
        if isinstance(v, tuple):       # digits with the dirham symbol to their left, as on the price lines
            dw = probe.textlength(v[1], font=fv, **G.AR); sw = round(SYM.width * dh / SYM.height)
            d.text((cx + w / 2, val_y), v[1], font=fv, fill=ink, anchor='rs', **G.AR)
            sym = Image.new('RGBA', (sw, dh), ink + (255,))
            sym.putalpha(SYM.resize((sw, dh), Image.LANCZOS))
            im.alpha_composite(sym, (round(cx - w / 2), val_y - dh))
        else:
            d.text((cx, val_y), v, font=fv, fill=ink, anchor='ms', **G.AR)
        for t, f, yy in ((label, fl, lab_y), (_strip_text(v), fv, val_y)):    # nothing may leave the column or the band
            bb = probe.textbbox((cx, yy), t, font=f, anchor='ms', **G.AR)
            if bb[0] < cx - cw / 2 + 6 or bb[2] > cx + cw / 2 - 6 or bb[1] < y0 + 4 or bb[3] > y1 - 4:
                raise ValueError(f'strip text {t!r} leaves its column or the band: {bb}')
    im.save(path); return path


def _has_audio(p):
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a', '-show_entries',
                        'stream=index', '-of', 'csv=p=0', p], capture_output=True, text=True)
    return bool(r.stdout.strip())


def _height(p):
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                        'stream=height', '-of', 'csv=p=0', p], capture_output=True, text=True)
    return int(r.stdout.strip() or 0)


#: Picture finish for every Reel (Mohammad, 12 Oct 2026, after the TEKKEN three-way test:
#: "make the filters standard for every Reel"): a light denoise before the enlargement so
#: compression blocks are not blown up, contrast-adaptive sharpening after it, a touch of
#: contrast and colour, and a fine moving grain that reads as detail on a phone and survives
#: Instagram's re-encode. Applied to footage and official stills, never to our own graphics
#: (numgfx clips under uploads/numbers/), which stay clean. FINISH = False turns it off.
FINISH = True
#: Picture quality on the server (adv-20261110-picture-quality-on-server, items 2 and 3, Mohammad 10 Nov 2026). QUALITY
#: 'hq' (a job's "quality": "hq", or DXB_QUALITY=hq) turns on the final encode at HQ_ENC and the weak-source path:
#: a shot flagged lowbit or enlarged past WEAK_ZOOM gets a deblock before the denoise and, when this ffmpeg has the
#: raisr filter (OpenVisualCloud Video Super Resolution, BSD-3), a RAISR upscale in place of lanczos; cached per shot
#: like the picture pass. The weak path stops after WEAK_BUDGET seconds per Reel (the rest keeps today's chain), and
#: any failure falls back to today's chain. 'base' is today's look, unchanged.
QUALITY = os.environ.get('DXB_QUALITY', 'base')
HQ_ENC = ['-preset', 'slow', '-crf', '16']
WEAK_ZOOM = 1.5
WEAK_BUDGET = 60.0
DEBLOCK = 'deblock=filter=strong:block=8'
WEAK_SPENT = 0.0
WEAK_SHOTS = []           # [(file, start, how)] the weak path touched in this render
_RAISR = None
DENOISE = 'hqdn3d=1.5:1.5:4:4'
GRADE = 'eq=contrast=1.04:saturation=1.06,noise=alls=3:allf=t'


def _ours(f):
    return f.startswith(('numbers/', 'showcards/'))   # showcards: our cards and plates in the 16:9 window (2 Dec 2026)


STILL_FILL = {}     # file -> [x0, y0, x1, y1]: a still cropped to fill the 16:9 window (render_job.still_fill)
MAX_ZOOM = 2.0      # most a shot may be enlarged to fill 9:16 (Mohammad, 12 Oct 2026: image quality;
                    # the letterboxed Street Fighter trailer went out enlarged 2.4x and looked soft)
MIN_SRC_H = int(H / MAX_ZOOM)   # so a clip must keep 960 rows of picture once its bars are cut (was 700)

# Source quality checks (Mohammad, 24 Oct 2026, inbox 16:26Z, after the ARMS check). The ARMS soundtrack Reel broke
# into big squares at 12.2 to 12.9 s: Nintendo's only copy is 1280x720 at about 2.6 Mbps, enlarged 2.7x, and its own
# compression blocks grew in a fast camera swing. The decode and smear checks look for broken video, not a weak one.
# 1. Bitrate floor: a source under its floor (decodecheck.bitrate_floor: 5 Mbps at 1080p, 3 at 720p) is flagged
#    `lowbit` on the shot sheet and in the check output. A flag, not a stop.
# 2. Block check: a footage shot enlarged past MAX_ZOOM has its source stretch read for the 8x8 block-edge ratio
#    (decodecheck.block_ratio); a peak above DC.BLOCK_MAX is `blocky` on the sheet and stops the render unless
#    blocky_ok names the shot [(file, start, reason)] after someone has looked at it.
# 3. lowres_ok names the copies checked: a string, a list of the sources searched, or {"searched": [...], "result":
#    "..."}. A bare True stops the render (lowres_reason).
LOWRES_EXAMPLE = 'IGN, Nintendo store, publisher press site, Steam: none above 720p'

# Pre-render map (27 Oct 2026, templates/prerender.py, templates/cleanmap.py): a job that carries `clean_map` has had its
# footage read for black frames, fades, frozen stretches, a damaged-download smear, end cards and text before it was
# committed. render_job sets CLEAN_MAP from the job; quality_gate then stops a shot whose span overlaps a bad interval
# and names the suggested start. None (a job without the key, every other caller) changes nothing.
CLEAN_MAP = None


LINE_FLOOR = 40           # a story line steps down to this size on the live path before it stops (23 Nov 2026)
SOFT = False               # templates never refuse (adv-20261118-templates-never-refuse A): render_job sets it on the live path


def _soft(stage, msg):
    """Raise as before, or, with SOFT, log a softgate warning and go on (the Reel ships)."""
    if not SOFT:
        raise ValueError(msg)
    import softgate
    softgate.warn(stage, msg)


def lowres_reason(v):
    """The waiver for a soft source as text, or None when there is none. lowres_ok must name the copies that were
    searched (24 Oct 2026): a string, a list of sources, or {"searched": [...], "result": "..."}; a bare True (or
    an empty or one-word reason) stops with the reason to write."""
    if v is None or v is False or v == '' or v == [] or v == {}:
        return None
    if isinstance(v, dict):
        got = v.get('searched') or v.get('sources') or v.get('checked')
        got = ', '.join(got) if isinstance(got, (list, tuple)) else (got or '')
        res = v.get('result') or v.get('found') or v.get('note') or ''
        txt = (got + (': ' + res if res else '')).strip()
    elif isinstance(v, (list, tuple)) and all(isinstance(x, str) for x in v):
        txt = ', '.join(x.strip() for x in v if x.strip())
    elif isinstance(v, str):
        txt = v.strip()
    else:
        txt = ''
    if len(txt) < 12 or txt.lower() in ('true', 'yes', 'none exists', 'no other copy'):
        if SOFT:
            import softgate
            softgate.warn('lowres_ok', f'lowres_ok {v!r} names no copies checked; accepted (never refuse)')
            return txt or 'not named'
        raise ValueError(f'lowres_ok must name the copies checked (Mohammad, 24 Oct 2026), not {v!r}: write the '
                         f'sources searched and what they had, e.g. "lowres_ok": "{LOWRES_EXAMPLE}", or '
                         '{"searched": ["IGN", "Nintendo store"], "result": "none above 720p"}')
    return txt


def _footage(f):
    """A source file the quality checks read: not a still, not our graphics, not a cached or stills clip."""
    return (os.path.splitext(f)[1].lower() not in STILL and not _ours(f)
            and not f.startswith((CACHE + '/', STILLS + '/')) and os.path.exists(C.U + f))


def source_quality(shots):
    """{shot index: {'zoom', 'bitrate' (flag text or None), 'block' ((median, peak, frames) or None), 'blocky'}}
    for every footage shot. The block ratio is read only where the shot is enlarged past MAX_ZOOM, on the shot's
    own stretch inside its letterbox; a few seconds a shot."""
    out = {}
    for i, (f, s, d, fo) in enumerate(shots):
        if s is None or not _footage(f):
            continue
        bars, rows = _bars(C.U + f, s, d)
        z = H / rows
        blk = None
        if z > MAX_ZOOM:
            crop = tuple(map(int, bars.split('crop=')[1].rstrip(',').split(':'))) if bars else None
            blk = DC.block_ratio(C.U + f, s, d, crop)
        out[i] = {'zoom': round(z, 2), 'rows': rows, 'bitrate': DC.bitrate_flag(C.U + f), 'block': blk,
                  'blocky': bool(blk and blk[1] > DC.BLOCK_MAX)}
    return out


SOURCES = None             # the last reel()'s per-shot source record, written into its render-times entry


def shipped_zoom(w, rows, fill, show=False):
    """The enlargement that ships (Mohammad, 12 Dec 2026, item 4): in the band (showcase) layout the picture is scaled
    into the box (SHOWCASE), never past SHOW_MAX_ZOOM; a box narrower than 16:9 crops to its height; full screen is
    the 9:16 fill. `fill` is the source measure H / rows (what filling 9:16 would take)."""
    if not show or not SHOWCASE or not w or not rows:
        return fill
    _, _, bw, bh = SHOWCASE
    z = bh / rows if bw * 9 < bh * 16 - 32 else min(bw / w, bh / rows)
    if SHOW_MAX_ZOOM:
        z = min(z, float(SHOW_MAX_ZOOM))
    return round(z, 2)


def sources_record(shots, q=None, show=False):
    """Per shot: what the footage was (adv-20261110-picture-quality-on-server, item 1). Until 10 Nov nothing recorded
    the size of a Reel's footage, so a soft Reel could not be told from a good one. Footage: file, start, width and
    height of the source, fps, video Mbps, rows of picture after the letterbox crop, enlargement to 9:16 and the
    lowbit flag; stills: file and enlargement. Our own graphics are left out."""
    q = q if q is not None else source_quality(shots)
    out = []
    for i, (f, s, d, fo) in enumerate(shots):
        if _ours(f) or str(f).startswith((CACHE + '/', STILLS + '/')) or not os.path.exists(C.U + f):
            continue
        if os.path.splitext(f)[1].lower() in STILL:
            try:
                out.append({'shot': i, 'file': f, 'still': True, 'zoom': round(zoom((f, s, d, fo)), 2)})
            except Exception:              # noqa: BLE001
                pass
            continue
        try:
            w, h, fps, bps = DC.probe(C.U + f)
        except Exception:                  # noqa: BLE001
            continue
        r = q.get(i) or {}
        out.append({'shot': i, 'file': f, 'start': s, 'width': w, 'height': h, 'fps': round(fps, 2),
                    'mbps': round(bps / 1e6, 2) if bps else None, 'rows': r.get('rows'),
                    'zoom': shipped_zoom(w, r.get('rows'), r.get('zoom'), show),   # what shipped (12 Dec 2026)
                    'zoom_fill': r.get('zoom'), 'lowbit': bool(r.get('bitrate'))})
    return out


def _waived(f, s, blocky_ok):
    for w in blocky_ok or ():
        if len(w) >= 3 and w[0] == f and abs(float(w[1]) - float(s)) < 0.05 and str(w[2]).strip():
            return str(w[2]).strip()
    return None


def quality_gate(shots, lowres_ok=None, blocky_ok=None, boxed=False):
    """Before the render: print every source-quality flag, then stop on a bare lowres_ok, a clip under MIN_SRC_H
    rows or a still past MAX_ZOOM with no lowres reason, or a blocky shot that blocky_ok does not waive. All the
    problems are listed in one error. Returns source_quality's report. `boxed` (the showcase layout, or reel() while
    SHOWCASE is set): nothing is enlarged to fill the frame, so the rows, zoom and block checks do not apply; the
    bitrate flags still print."""
    boxed = boxed or bool(SHOWCASE)
    problems = []
    try:
        reason = lowres_reason(lowres_ok)
    except ValueError as e:
        reason, problems = None, [str(e)]
    q = source_quality(shots)
    seen, small = set(), []
    for i, (f, s, d, fo) in enumerate(shots):
        if os.path.splitext(f)[1].lower() in STILL and os.path.exists(C.U + f):
            z = zoom((f, s, d, fo))
            if z > MAX_ZOOM and not reason and not boxed:
                problems.append(f'{f}: a still enlarged {z:.1f}x to fill 9:16; find a larger image or name the copies '
                                'checked in lowres_ok')
            continue
        if i not in q:
            continue
        r = q[i]
        if r['bitrate'] and f not in seen:
            print(f'source quality: {f}: {r["bitrate"]} (lowbit)', flush=True)
        seen.add(f)
        if boxed:
            continue
        if r['rows'] < MIN_SRC_H:
            small.append(f'{f} at {s} ({r["rows"]} rows, enlarged {r["zoom"]}x)')
        if r['block']:
            med, peak, _ = r['block']
            w = _waived(f, s, blocky_ok)
            tag = 'blocky' if r['blocky'] else 'ok'
            print(f'source quality: shot {i} {f} at {s} for {d} s, enlarged {r["zoom"]}x: block ratio median {med}, '
                  f'peak {peak} ({tag}{", waived: " + w if r["blocky"] and w else ""})', flush=True)
            if r['blocky'] and not w:
                problems.append(f'shot {i} {f} at {s} for {d} s is blocky: block ratio peak {peak} over '
                                f'{DC.BLOCK_MAX} enlarged {r["zoom"]}x (the source\'s own compression blocks will show); '
                                'use another stretch or a better copy, or after looking pass '
                                f'blocky_ok=[["{f}", {s}, "reason"]]')
    if CLEAN_MAP:
        import cleanmap as CM
        clean_hits, clean_notes = CM.shot_problems(CLEAN_MAP, shots)
        for n in clean_notes:
            print(f'clean map: {n}', flush=True)
        problems += [f'clean map (prerender): {m}' for m in clean_hits]
    if small and reason:
        print(f'source quality: under {MIN_SRC_H} rows: ' + ', '.join(small) + f'; lowres_ok: {reason}', flush=True)
    elif small:
        problems.append(f'under {MIN_SRC_H} rows of picture: ' + ', '.join(small) + '; find a 4K or unletterboxed '
                        f'copy, or name the copies checked in lowres_ok ("{LOWRES_EXAMPLE}")')
    if problems:
        _soft('source quality', 'source quality:\n  ' + '\n  '.join(problems))
    return q


def zoom(shot):
    """How much a shot is enlarged to fill the 9:16 frame: 1080p footage
    1.78x, a letterboxed 2.39:1 trailer about 2.4x, 4K about 1x."""
    f, s, d, _ = shot
    if os.path.splitext(f)[1].lower() in STILL:
        iw, ih = Image.open(C.U + f).size
        return max(W / iw, H / ih)
    return H / _bars(C.U + f, s, d)[1]


NOBARS = set()                            # file names whose black is picture, not letterbox (product renders on black)


def _bars(p, s, d):
    """The picture inside a trailer's letterbox, as an ffmpeg crop (or '').
    On 3 Oct 2026 the Steam Deck Reel enlarged letterboxed Valve clips bars
    and all, leaving black bands across the frame. A file named in NOBARS
    is taken whole (16 Oct 2026: ASUS's product loops float the handheld on
    pure black, which cropdetect read as bars and enlarged 3.4x)."""
    if os.path.basename(p) in NOBARS:
        return '', _height(p)
    r = subprocess.run(['ffmpeg', '-nostdin', '-v', 'info', '-ss', str(s), '-t', str(min(d, 3)), '-i', p,
                        '-vf', 'cropdetect=limit=24:round=2:reset=0', '-f', 'null', '-'],
                       capture_output=True, text=True)
    found = [l.split('crop=')[-1].split()[0] for l in r.stderr.splitlines() if 'crop=' in l]
    if not found:
        return '', _height(p)
    w, h, x, y = map(int, found[-1].split(':'))
    full = _height(p)
    if w <= 0 or h <= 0 or x < 0 or y < 0:   # an all-black stretch gives cropdetect a negative box (Persona 6, 21 Nov):
        return '', full                      # no picture to find, so no crop; the frame check keeps shots off it
    return (f'crop={w}:{h}:{x}:{y},', h) if h < full - 8 else ('', full)


class Pan(list):
    """Two focus keyframes [(t_frac, x), (t_frac, x)] for one scene or one shot
    (14 Oct 2026): the 9:16 window sits at the first x until the first t_frac of
    the scene, pans linearly to the second x, and holds it from the second
    t_frac on. t_frac is 0 at the scene's start and 1 at its end. A plain
    number is still a fixed focus, so nothing existing changes."""


def pan(x0, x1, t0=0.25, t1=0.75):
    """A Pan from focus x0 (at t0 of the scene) to x1 (at t1)."""
    return Pan([(t0, x0), (t1, x1)])


def _pan_at(p, u):
    """Focus of Pan `p` at fraction `u` of its scene, clamped at the ends."""
    (t0, x0), (t1, x1) = p[0], p[1]
    if u <= t0 or t1 - t0 < 1e-6:
        return x0
    if u >= t1:
        return x1
    return x0 + (x1 - x0) * (u - t0) / (t1 - t0)


def _pan_expr(p, a, b):
    """ffmpeg expression for Pan `p` over the scene running a..b seconds."""
    if b is None:
        raise ValueError('a Pan needs the shot length to know where its scene ends')
    (t0, x0), (t1, x1) = p[0], p[1]
    ta, tb = a + t0 * (b - a), a + t1 * (b - a)
    if tb - ta < 1e-3:
        return str(x0)
    return f'if(lt(t,{ta:.3f}),{x0},if(gt(t,{tb:.3f}),{x1},{x0}+({x1}-{x0})*(t-{ta:.3f})/{tb - ta:.3f}))'


def _fo_expr(fo, d=None):
    """A focus for ffmpeg's crop: a number, per-scene keyframes
    [(offset, focus), ...] that switch at the trailer's own cuts, or a Pan
    (the whole shot, or any scene's focus) that moves between two keyframes.
    `d` is the shot length, needed where a Pan runs to the shot's end."""
    if isinstance(fo, Pan):
        return _pan_expr(fo, 0, d)
    if not isinstance(fo, (list, tuple)):
        return str(fo)

    def one(f, a, b):
        return _pan_expr(f, a, b) if isinstance(f, Pan) else str(f)
    expr = one(fo[-1][1], fo[-1][0], d)
    for i in range(len(fo) - 2, -1, -1):
        (t, f), t2 = fo[i], fo[i + 1][0]
        expr = f'if(lt(t,{t2:.3f}),{one(f, t, t2)},{expr})'
    return expr


def _fo_at(fo, off, d):
    """The focus _fo_expr gives `off` seconds into a shot of length `d`."""
    if isinstance(fo, Pan):
        return _pan_at(fo, off / max(d, 1e-6))
    if not isinstance(fo, (list, tuple)):
        return float(fo)
    for i, (t, f) in enumerate(fo):
        t2 = fo[i + 1][0] if i + 1 < len(fo) else d
        if off < t2 or i == len(fo) - 1:
            return _pan_at(f, (off - t) / max(t2 - t, 1e-6)) if isinstance(f, Pan) else float(f)


def scenes(f, start, dur, thresh=0.2):
    """Offsets (from `start`) where the trailer cuts, 0 first."""
    r = subprocess.run(['ffmpeg', '-nostdin', '-v', 'info', '-ss', str(start), '-t', str(dur), '-i', C.U + f,
                        '-vf', f"select='gt(scene,{thresh})',showinfo", '-an', '-f', 'null', '-'],
                       capture_output=True, text=True)
    cuts = [float(l.split('pts_time:')[1].split()[0]) for l in r.stderr.splitlines() if 'pts_time:' in l]
    out = [0.0]
    for c in cuts:
        if c - out[-1] >= 0.5:
            out.append(round(c, 3))
    return out


def _salient_x(img):
    """Where the subject sits across a frame (0 left .. 1 right), from a
    spectral-residual saliency map (Hou and Zhang, 2007), so the 9:16 zoom
    follows faces, ships and logos instead of the centre."""
    import numpy as np
    g = np.asarray(img.convert('L').resize((128, max(16, int(128 * img.height / img.width)))), float)
    F = np.fft.fft2(g); A = np.log(np.abs(F) + 1e-9); P = np.angle(F)
    k = np.ones((3, 3)) / 9
    from numpy.lib.stride_tricks import sliding_window_view as sw
    Ap = np.pad(A, 1, mode='edge'); R = A - (sw(Ap, (3, 3)) * k).sum(axis=(-1, -2))
    S = np.abs(np.fft.ifft2(np.exp(R + 1j * P))) ** 2
    S = np.asarray(Image.fromarray((S / S.max() * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(4)), float)
    S = np.where(S > np.percentile(S, 90), S, 0)
    col = S.sum(axis=0)
    return float((col * np.arange(len(col))).sum() / max(col.sum(), 1e-9) / (len(col) - 1))


#: Subject detector for autofocus (14 Oct 2026): YOLOv8n on the CPU, weights in /root/models
#: (not in git; fetched there on first use). It runs in a child process so its own numpy
#: (YOLO_LIBS, numpy 2.x, which torch needs) never mixes with this process's numpy.
YOLO_WEIGHTS = os.environ.get('YOLO_WEIGHTS', '/root/models/yolov8n.pt')
YOLO_LIBS = os.environ.get('YOLO_LIBS', '/root/models/pylibs')
#: COCO ids: person, bicycle, car, motorcycle, airplane, bus, train, truck, boat, then every animal
#: (bird to giraffe). COCO has no "face", so a person box stands for one.
SUBJECT_CLASSES = list(range(0, 9)) + list(range(14, 24))
SAMPLES = (0.1, 0.5, 0.9)        # where in a scene autofocus looks
KEYS = (0.25, 0.75)              # where in a scene the two keyframes sit
_DETECT_PY = r"""
import json, os, sys
w, cls, paths = sys.argv[1], json.loads(sys.argv[2]), sys.argv[3:]
from ultralytics import YOLO
if not os.path.exists(w):
    os.makedirs(os.path.dirname(w) or '.', exist_ok=True)
    from ultralytics.utils.downloads import attempt_download_asset
    attempt_download_asset(w)
out = []
for r in YOLO(w).predict(paths, imgsz=640, conf=0.25, classes=cls, device='cpu', verbose=False):
    h, wd = r.orig_shape
    best = None
    for (x1, y1, x2, y2) in r.boxes.xyxy.tolist():
        a = (x2 - x1) * (y2 - y1)
        if best is None or a > best[1]:
            best = ((x1 + x2) / 2 / wd, a / (wd * h))
    out.append(best)
print('@@' + json.dumps(out))
"""


def detect_subjects(paths):
    """[(centre x 0..1, box area share) or None] per image: the largest person,
    vehicle or animal YOLOv8n finds. All None (with a note on stderr) when the
    detector cannot run, so autofocus falls back to saliency."""
    env = dict(os.environ)
    if os.path.isdir(YOLO_LIBS):
        env['PYTHONPATH'] = YOLO_LIBS + os.pathsep + env.get('PYTHONPATH', '')
    try:
        r = subprocess.run([sys.executable, '-c', _DETECT_PY, YOLO_WEIGHTS, str(SUBJECT_CLASSES).replace(' ', '')] + list(paths),
                           capture_output=True, text=True, env=env, check=True)
        line = [l for l in r.stdout.splitlines() if l.startswith('@@')][-1]
        import json
        return [tuple(x) if x else None for x in json.loads(line[2:])]
    except Exception as e:
        why = (getattr(e, 'stderr', '') or str(e)).strip().splitlines()[-1:] or ['?']
        print(f'autofocus: detector unavailable ({why[0][:160]}), using saliency', file=sys.stderr)
        return [None] * len(paths)


def _keyframes(samples):
    """samples [(t_frac, x or None)] -> the subject's x at KEYS, interpolated
    from the detected samples only (clamped at their ends); None if none."""
    pts = [(q, x) for q, x in samples if x is not None]
    if not pts:
        return None
    def at(u):
        if u <= pts[0][0]:
            return pts[0][1]
        for (q0, x0), (q1, x1) in zip(pts, pts[1:]):
            if u <= q1:
                return x0 + (x1 - x0) * (u - q0) / (q1 - q0)
        return pts[-1][1]
    return [at(u) for u in KEYS]


#: Face turn for autofocus and the shot sheet (advisor, 21 Oct 2026: no side-on centring). YuNet (OpenCV)
#: finds the faces, profiles included; MediaPipe's face landmarker gives the yaw from its transformation
#: matrix for every face it can mesh. Its own detector skips faces turned past about 45 degrees (the
#: Stellaris man at 148 s, the Aphelion astronaut at 23 s), so for those the yaw comes from YuNet's five
#: points: the eyes close up as the head turns (eye gap over eye-to-mouth height, FACE_E0 when frontal)
#: and the nose's side gives the direction. Both models live in /root/models (not in git; fetched on
#: first use). Needs `pip install mediapipe` and libEGL (`apt-get install -y libegl1`); without them,
#: or on the runner, framing is exactly as before.
FACE_LANDMARKER = os.environ.get('FACE_LANDMARKER', '/root/models/face_landmarker.task')
FACE_DETECTOR = os.environ.get('FACE_DETECTOR', '/root/models/face_detection_yunet_2023mar.onnx')
FACE_URLS = ('https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task',
             'https://huggingface.co/opencv/face_detection_yunet/resolve/main/face_detection_yunet_2023mar.onnx')
FACE_MIN = 0.12          # a face this share of the frame height or taller is the subject; smaller ones are background
FACE_E0 = 1.1            # eye gap over eye-to-mouth height on a frontal face (YuNet points, measured on two trailers)
FRONT_YAW = 30           # |yaw| below this: front
PROFILE_YAW = 60         # |yaw| above this: profile, framed with look room and flagged on the sheet; between: three-quarter
LOOK_ROOM = 2 / 3        # a profile face sits a third in from the side it turns away from
LOOK_MIN = 0.55          # less room than this on the side it looks to: the window cannot frame it, replace the shot
_FACES_PY = r"""
import json, math, os, sys, urllib.request
lmk, det, urls, paths = sys.argv[1], sys.argv[2], json.loads(sys.argv[3]), sys.argv[4:]
import cv2, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
for p, u in zip((lmk, det), urls):
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p) or '.', exist_ok=True)
        urllib.request.urlretrieve(u, p + '.part'); os.replace(p + '.part', p)
lm = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
    base_options=BaseOptions(model_asset_path=lmk), num_faces=4, output_facial_transformation_matrixes=True,
    min_face_detection_confidence=0.3, min_face_presence_confidence=0.3))
E0 = float(os.environ.get('FACE_E0', '1.1'))
out = []
for p in paths:
    im = cv2.imread(p); h, w = im.shape[:2]
    yn = cv2.FaceDetectorYN.create(det, '', (w, h), 0.6, 0.3, 50)
    found = yn.detect(im)[1]
    r = lm.detect(mp.Image.create_from_file(p))
    mesh = []
    for pts, M in zip(r.face_landmarks, r.facial_transformation_matrixes):
        xs, ys = [q.x for q in pts], [q.y for q in pts]
        mesh.append([(min(xs) + max(xs)) / 2, (max(ys) - min(ys)), math.degrees(math.atan2(M[0][2], M[2][2])), (min(ys) + max(ys)) / 2])
    faces = []
    for f in (found if found is not None else []):
        x, y, bw, bh = (float(v) for v in f[:4])
        m = [k for k in mesh if x <= k[0] * w <= x + bw and y <= k[3] * h <= y + bh]
        if m:
            yaw = m[0][2]; mesh.remove(m[0])
        else:
            ex, ey, my = (f[4] + f[6]) / 2, (f[5] + f[7]) / 2, (f[11] + f[13]) / 2
            e = abs(float(f[6] - f[4])) / max(float(my - ey), 1.0)
            yaw = math.degrees(math.acos(min(1.0, e / E0))) * (1 if f[8] >= ex else -1)
        faces.append(((x + bw / 2) / w, bh / h, round(yaw, 1), (y + bh / 2) / h))
    faces += [(k[0], k[1], round(k[2], 1), k[3]) for k in mesh]
    out.append(max(faces, key=lambda q: q[1]) if faces else None)
print('@@' + json.dumps(out))
"""


def turn(yaw):
    """'front', 'three-quarter' or 'profile' for a face's yaw in degrees."""
    a = abs(yaw)
    return 'front' if a < FRONT_YAW else 'profile' if a > PROFILE_YAW else 'three-quarter'


def detect_faces(paths, what='autofocus'):
    """[(centre x 0..1, height share, yaw degrees, centre y 0..1) or None] per image: the tallest face of at least
    FACE_MIN of the frame height. Negative yaw looks towards the frame's left, positive towards its
    right. All None (with a note on stderr) when MediaPipe or a model is missing, so framing stays as it was."""
    try:
        r = subprocess.run([sys.executable, '-c', _FACES_PY, FACE_LANDMARKER, FACE_DETECTOR, json.dumps(FACE_URLS)] + list(paths),
                           capture_output=True, text=True, check=True, env=dict(os.environ, FACE_E0=str(FACE_E0)))
        line = [l for l in r.stdout.splitlines() if l.startswith('@@')][-1]
        return [tuple(x) if x and x[1] >= FACE_MIN else None for x in json.loads(line[2:])]
    except Exception as e:
        why = [l for l in (getattr(e, 'stderr', '') or str(e)).strip().splitlines() if 'Error' in l][-1:] or ['?']
        print(f'{what}: face model unavailable ({why[0][:160]}), faces not measured', file=sys.stderr)
        return [None] * len(paths)


def look_x(face, wf):
    """Where to aim the 9:16 window (centre, 0..1 across the picture) for a face: on it when front or
    three-quarter; for a profile, shifted so the face sits a third in from the side it turns away from
    and the room is on the side it looks to. `wf` is the window's width as a share of the picture."""
    x, yaw = face[0], face[2]
    if turn(yaw) != 'profile':
        return x
    return x + (LOOK_ROOM - 0.5) * wf * (1 if yaw > 0 else -1)


def look_room(face, fo, wf):
    """Share of the 9:16 window on the side a profile face looks to, at focus `fo` (0 when the face
    centre falls outside the window)."""
    x, yaw = face[0], face[2]
    p = (x - fo * (1 - wf)) / wf                 # the face's place across the window, 0 left .. 1 right
    if not 0 <= p <= 1:                          # the face is outside the window: no framing at all
        return 0.0
    return 1 - p if yaw > 0 else p


class Focus(list):
    """autofocus's [(offset, focus)], plus `profile`: [(offset, side, room)] for each scene whose face is
    in profile, `side` the way it looks and `room` the share of the window on that side (LOOK_MIN at
    least, or the shot is replaced). A plain list everywhere else: job files store it as before."""
    def __init__(self, *a):
        super().__init__(*a)
        self.profile = []


def autofocus(f, start, dur, thresh=0.2, keyframes=False, grab=None, cuts=None, min_scene=None):
    """Per-scene focus for one continuous stretch: at each of the trailer's cuts,
    aim the 9:16 window at that scene's subject (Mohammad, 6 Oct 2026: "choose a
    better focus area"; advisor, 14 Oct 2026: aim at a detected subject, not at
    texture). Three frames per scene (10, 50 and 90%) go through YOLOv8n; the
    largest person, vehicle or animal in each sets where the subject is, and the
    scene gets two keyframes, the subject at 25% and at 75% of the scene,
    interpolated from the frames it was found in. Where nothing is detected the
    spectral saliency (_salient_x, the median of the three frames) stays as the
    fallback and the window holds still.

    Returns [(offset, focus)] with one focus per scene (the mean of its two
    keyframes), the shape the render scripts have always taken; with
    keyframes=True each focus is a Pan of the two keyframes, so the window moves
    with the subject. Either goes straight into a shot as its focus.

    Faces (advisor, 21 Oct 2026): the same frames go through the face pass
    (detect_faces). A face of at least FACE_MIN of the frame height is the
    subject: front and three-quarter faces are centred, a profile is framed
    with look room (look_x). The result is a Focus, whose `profile` lists each
    scene with a profile face, the side it looks to and the room it got; under
    LOOK_MIN the window cannot frame it and the shot is replaced. Without faces,
    or without MediaPipe, the focus is exactly as before."""
    bars, rows = _bars(C.U + f, start, dur)
    probe = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width',
                            '-of', 'csv=p=0', C.U + f], capture_output=True, text=True).stdout.strip()
    iw = int(bars.split('crop=')[1].split(':')[0]) if bars else int(probe)
    sw_ = iw * H / rows                       # width after scaling the picture to the frame height
    cuts = (list(cuts) if cuts is not None else scenes(f, start, dur, thresh)) + [dur]
    tmp = tempfile.mkdtemp(prefix='autofocus-')
    try:
        paths, same = [], {}
        short = set()                         # min_scene: scenes too short to hold a shot are not read (centre focus)
        for k, (a, b) in enumerate(zip(cuts, cuts[1:])):
            if min_scene and b - a < min_scene:
                short.add(k)
                continue
            for j, q in enumerate(SAMPLES):
                p = f'{tmp}/{k}-{j}.png'
                if grab is not None:          # the fast shot read (adv-20261117-server-speed-for-p2 A): frames already decoded
                    key = grab(start + a + (b - a) * q, bars, p)
                    if key is not None and key in same:   # a short scene's samples land on one decoded frame: read it once
                        paths.append(same[key])
                        continue
                    same[key] = p
                else:
                    subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-ss', f'{start + a + (b - a) * q:.2f}', '-i', C.U + f,
                                    '-frames:v', '1', '-vf', f'{bars}scale=640:-2', p], check=True)
                paths.append(p)
        uniq = list(dict.fromkeys(paths))
        if grab is not None and uniq:         # the two detectors at once (each is its own process)
            import concurrent.futures as _cf
            with _cf.ThreadPoolExecutor(max_workers=2) as _ex:
                _a, _b = _ex.submit(detect_subjects, uniq), _ex.submit(detect_faces, uniq)
                f1, fc1 = _a.result(), _b.result()
        else:
            f1, fc1 = (detect_subjects(uniq), detect_faces(uniq)) if uniq else ([], [])
        found = [f1[uniq.index(p)] for p in paths]
        faces = [fc1[uniq.index(p)] for p in paths]
        wf = W / sw_                          # the window's width as a share of the picture
        keys = Focus()
        n = 0
        for k, a in enumerate(cuts[:-1]):
            if k in short:
                keys.append((round(a, 3), pan(0.5, 0.5, *KEYS) if keyframes else 0.5))
                continue
            row = found[n * len(SAMPLES):(n + 1) * len(SAMPLES)]
            frow = faces[n * len(SAMPLES):(n + 1) * len(SAMPLES)]
            sp = paths[n * len(SAMPLES):(n + 1) * len(SAMPLES)]
            n += 1
            kf = _keyframes([(q, look_x(fc, wf) if fc else d[0] if d else None) for q, d, fc in zip(SAMPLES, row, frow)])
            if kf is None:                    # nothing detected: saliency, held still
                xs = [_salient_x(Image.open(p)) for p in sp if os.path.exists(p)]   # ffmpeg writes no frame past
                kf = [sorted(xs)[len(xs) // 2] if xs else 0.5] * 2      # the file's end (Prison Legacy, 23 Nov): centre
            fk = [round(min(1, max(0, (c * sw_ - W / 2) / max(sw_ - W, 1))), 3) for c in kf]
            keys.append((round(a, 3), pan(fk[0], fk[1], *KEYS) if keyframes else round(sum(fk) / 2, 3)))
            prof = [(q, fc) for q, fc in zip(SAMPLES, frow) if fc and turn(fc[2]) == 'profile']
            if prof:                          # look room as framed: where the window is at each sampled frame
                side = 'right' if sum(fc[2] for _, fc in prof) > 0 else 'left'
                at = (lambda q: _pan_at(pan(fk[0], fk[1], *KEYS), q)) if keyframes else (lambda q: sum(fk) / 2)
                room = round(min(look_room(fc, at(q), wf) for q, fc in prof), 2)
                keys.profile.append((round(a, 3), side, room))
                print(f'autofocus: profile face at {start + a:.1f} s looks {side}, {room:.0%} look room'
                      + ('' if room >= LOOK_MIN else '; the 9:16 window cannot frame it, replace the shot'), file=sys.stderr)
        return keys
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def montage(shots, out, lowres_ok=False, fast=False):
    """Cut the shots into one 9:16 clip with crossfades; returns (starts, end).
    Letterbox bars are cropped before the enlargement; a clip with fewer than
    MIN_SRC_H rows of picture, or a still enlarged past MAX_ZOOM, stops the
    render (it would look soft) unless lowres_ok names the copies checked
    (lowres_reason: a bare True stops, 24 Oct 2026)."""
    lowres_ok = lowres_reason(lowres_ok)
    stills = [os.path.splitext(s[0])[1].lower() in STILL for s in shots]
    sound = any(not st and _has_audio(C.U + s[0]) for s, st in zip(shots, stills))
    args = ['ffmpeg', '-nostdin', '-y', '-v', 'error']
    fc = []
    if CACHE_PICTURE and not fast:         # the picture pass per footage shot comes from the cache (advisor, 14 Oct 2026)
        shots = [((cached_shot(f, s, d, fo, lowres_ok), 0.0, d, fo) if not st and not _ours(f) and not f.startswith((CACHE + '/', STILLS + '/')) else (f, s, d, fo))
                 for (f, s, d, fo), st in zip(shots, stills)]
    for i, ((f, s, d, fo), st) in enumerate(zip(shots, stills)):
        if st:
            a, b = fo if isinstance(fo, (tuple, list)) else (fo, fo)
            if isinstance(fo, Pan):
                a, b = fo[0][1], fo[1][1]
            z = zoom((f, s, d, fo))
            if z > MAX_ZOOM and not lowres_ok and not SHOWCASE:
                _soft('still zoom', f'{f}: a still enlarged {z:.1f}x to fill 9:16; find a larger image or name the copies checked in lowres_ok')
            args += ['-loop', '1', '-framerate', '30', '-t', str(d), '-i', C.U + f]
            if SHOWCASE:                           # the showcase: the still uncropped in the box, on the flat ground
                sf = STILL_FILL.get(f)             # order 9 Dec 2026, guard 2: a non-16:9 still fills the window
                pre = (f"crop=iw*{sf[2] - sf[0]:.4f}:ih*{sf[3] - sf[1]:.4f}:iw*{sf[0]:.4f}:ih*{sf[1]:.4f}," if sf else '')
                fc.append(f"[{i}:v]{_show_pad('', pre, _still_finish(f), fo if isinstance(fo, (int, float)) else None, d, _bg_dim(f, s))},fps=30,settb=AVTB,setsar=1,format=yuv420p[v{i}]")
                continue
            # Stills motion fix (Mohammad, 1 Dec 2026, after the Helldivers 2 Warbond Reel made him dizzy): a still never
            # pans and never reverses; one fixed crop at the focus (the middle of a (from, to) pair) and one slow push-in
            # of STILL_PUSH over the whole shot, in one direction, at 4x and scaled down last (whole-pixel moves judder).
            sw, sh = W * SUB, H * SUB
            c = (float(a) + float(b)) / 2
            n_f = max(1, int(round(float(d) * 30)))
            fc.append(f'[{i}:v]scale={sw}:{sh}:force_original_aspect_ratio=increase:flags=lanczos,'
                      f"crop={sw}:{sh}:x='(iw-{sw})*{c:.3f}':y='(ih-{sh})/2',"
                      f"zoompan=z='1+{STILL_PUSH}*on/{n_f}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={sw}x{sh}:fps=30,"
                      f'scale={W}:{H}:flags=lanczos{_still_finish(f)},'
                      f'fps=30,settb=AVTB,setsar=1,format=yuv420p[v{i}]')
        elif f.startswith((CACHE + '/', STILLS + '/')):   # already the finished picture at 1080x1920, exactly d long (cache, or stills_clips push-ins)
            args += ['-t', str(d), '-i', C.U + f]
            fc.append(f'[{i}:v]settb=AVTB,setsar=1,format=yuv420p[v{i}]')
        else:
            args += ['-ss', str(s), '-t', str(d), '-i', C.U + f]
            # Footage is 16:9, so filling 9:16 enlarges it (1.78x for 1080p, more
            # for letterboxed trailers): lanczos keeps edges and the FINISH chain
            # cleans and sharpens around it (lighter on 4K, which is not enlarged).
            bars, rows = _bars(C.U + f, s, d)
            if rows < MIN_SRC_H and not lowres_ok and not SHOWCASE:
                _soft('rows', f'{f}: only {rows} rows of picture (bars cut), enlarged {H / rows:.1f}x; '
                                 f'find a 4K or unletterboxed copy, or name the copies checked in lowres_ok ("{LOWRES_EXAMPLE}")')
            if FINISH and not _ours(f) and SHOWCASE:   # the showcase scales the picture down: no denoise (5 Dec 2026)
                pre, post = '', f",cas=0.3,{GRADE}"
            elif FINISH and not _ours(f):     # the standard finish (12 Oct 2026): denoise, enlarge, adaptive sharpen, grade
                pre, post = f'{DENOISE},', f",cas={0.7 if rows < H else 0.4},{GRADE}"
            else:                           # our graphics, or FINISH off: the old lanczos + light unsharp
                pre, post = '', (',unsharp=5:5:0.5:5:5:0.0' if rows < H else '')
            pic = (_show_pad(bars, pre, post, fo, d, _bg_dim(f, s)) if SHOWCASE else
                   f"{bars}{pre}scale=-2:{H}:flags=lanczos,crop={W}:{H}:x='(iw-{W})*({_fo_expr(fo, d)})':y=0{post}")
            fc.append(f"[{i}:v]{pic},fps=30,tpad=stop_mode=clone:stop_duration=0.5,trim=duration={d},setpts=PTS-STARTPTS,settb=AVTB,setsar=1,format=yuv420p[v{i}]")   # padded and trimmed to exactly d: a clip a few frames short ended the xfade chain early (12 Oct)
    if sound:
        for i, ((f, s, d, fo), st) in enumerate(zip(shots, stills)):
            if st or not _has_audio(C.U + f):
                fc.append(f'anullsrc=r=48000:cl=stereo,atrim=0:{d}[a{i}]')
            else:
                fc.append(f'[{i}:a]aformat=sample_rates=48000:channel_layouts=stereo[a{i}]')
    starts, t, pv, pa = [0.0], shots[0][2], 'v0', 'a0'
    if X < 0.1:                             # hard cuts: concat, each shot trimmed to its slot. Chained xfades with a
        n, segs = len(shots), []            # 1-frame overlap drift a frame a shot and stop early (He-Man, 12 Oct: 28 s of 35)
        for i, (_, _, d, _) in enumerate(shots):
            slot = d - X if i < n - 1 else d
            fc.append(f'[v{i}]trim=duration={slot:.3f},setpts=PTS-STARTPTS[cv{i}]'); segs.append(f'[cv{i}]')
            if sound:
                fc.append(f'[a{i}]atrim=duration={slot:.3f},asetpts=PTS-STARTPTS[ca{i}]'); segs.append(f'[ca{i}]')
            if i: starts.append(starts[-1] + shots[i - 1][2] - X)
        t = starts[-1] + shots[-1][2]
        fc.append(''.join(segs) + f'concat=n={n}:v=1:a={1 if sound else 0}' + ('[cv][ca]' if sound else '[cv]'))
        pv, pa = 'cv', 'ca'
    for i in range(1, len(shots) if X >= 0.1 else 1):
        off = t - X; starts.append(off)
        fc.append(f'[{pv}][v{i}]xfade=transition={TRANSITION}:duration={X}:offset={off:.3f}[xv{i}]'); pv = f'xv{i}'
        if sound:
            fc.append(f'[{pa}][a{i}]acrossfade=d={X}[xa{i}]'); pa = f'xa{i}'
        t = off + shots[i][2]
    aenc = ['-c:a', 'aac', '-b:a', '192k'] if fast else ['-c:a', 'pcm_s16le']   # lossless sound in the intermediate
    maps = ['-map', f'[{pv}]'] + (['-map', f'[{pa}]'] + aenc if sound else [])
    subprocess.run(args + ['-filter_complex', ';'.join(fc)] + maps + ['-c:v', 'libx264', '-pix_fmt', 'yuv420p'] + (DRAFT_ENC if fast else inter_enc()) + [out], check=True)
    return starts, t


def read_secs(text):
    """Time a viewer needs to read a line once: about 14 characters a second
    plus half a second to find it, never under 2.2 s (Mohammad, 3 Oct 2026:
    the Steam Deck lines went by too fast to read)."""
    return max(2.2, 0.5 + len(text.replace('\n', ' ').replace('|', ' ')) / 14)


DRAFT_ENC = ['-preset', 'ultrafast', '-crf', '30']
#: Render time (advisor, 14 Oct 2026). One encode per Reel: the montage and the text pass write lossless intermediates
#: (INTER_ENC; a near-lossless crf 8 when the disk has under 3 GB free), and only outro.append encodes, at FINAL_ENC
#: (Instagram re-encodes to about 5 Mbps, so slow/15 bought nothing visible). The picture pass per footage shot
#: (bars, denoise, enlarge, cas, grade) is cached under uploads/cache keyed by (file, start, duration, focus) so a text
#: or strip change only re-burns the text. PROFILES['breaking'] is the breaking lane's fast path.
FINAL_ENC = ['-preset', 'medium', '-crf', '18']
INTER_ENC = ['-preset', 'ultrafast', '-qp', '0']
CACHE = 'cache'                      # uploads/cache/<key>.mkv
CACHE_PICTURE = True
PROFILES = {'breaking': dict(finish=True, enc=['-preset', 'veryfast', '-crf', '20'], music=False)}   # 15 Dec 2026: the
# breaking profile only saves time (faster encode, no demucs); the picture finish stays, it is part of the look
TIMES = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'render-times.json')


def inter_enc():
    free = shutil.disk_usage(C.U).free
    return INTER_ENC if free > 3e9 else ['-preset', 'ultrafast', '-crf', '8']


def has_raisr():
    global _RAISR
    if _RAISR is None:
        try:
            r = subprocess.run(['ffmpeg', '-hide_banner', '-filters'], capture_output=True, text=True, timeout=20)
            _RAISR = bool(re.search(r'\sraisr\s', r.stdout))
        except Exception:                    # noqa: BLE001
            _RAISR = False
    return _RAISR


def weak_source(f, s, d, rows=None):
    """'deblock' or 'deblock+raisr' when the hq weak-source path applies to this shot, else None."""
    if QUALITY != 'hq' or _ours(f) or WEAK_SPENT >= WEAK_BUDGET:
        return None
    try:
        rows = rows or _bars(C.U + f, s, d)[1]
        low = bool(DC.bitrate_flag(C.U + f))
    except Exception:                        # noqa: BLE001
        return None
    if not (low or H / rows > WEAK_ZOOM):
        return None
    return 'deblock+raisr' if has_raisr() else 'deblock'


def _shot_key(f, s, d, fo):
    import hashlib
    src = C.U + f
    raw = json.dumps([f, s, d, repr(fo), FINISH, MAX_ZOOM, DENOISE, GRADE, os.path.getmtime(src), os.path.getsize(src)]
                     + ([list(SHOWCASE), SHOW_BG] if SHOWCASE else [])
                     + ([_bg_dim(f, s)] if SHOWCASE and SHOW_BG == 'blur' and _bg_dim(f, s) != 0.50 else [])       # a showcase box is its own picture pass
                     + ([weak_source(f, s, d)] if QUALITY == 'hq' else []))   # the weak-source path is its own pass
    return hashlib.sha1(raw.encode()).hexdigest()[:16]


def cached_shot(f, s, d, fo, lowres_ok=False):
    """The picture pass for one footage shot, rendered once to uploads/cache/<key>.mkv
    (video at inter_enc, the shot's own sound as pcm) and reused by every later
    render of the same (file, start, duration, focus). Returns the cache path
    relative to uploads."""
    lowres_ok = lowres_reason(lowres_ok)
    os.makedirs(C.U + CACHE, exist_ok=True)
    key = _shot_key(f, s, d, fo)
    rel = f'{CACHE}/{key}.mkv'
    if os.path.exists(C.U + rel):
        return rel
    bars, rows = _bars(C.U + f, s, d)
    if rows < MIN_SRC_H and not lowres_ok and not SHOWCASE:
        _soft('rows', f'{f}: only {rows} rows of picture (bars cut), enlarged {H / rows:.1f}x; '
                         f'find a 4K or unletterboxed copy, or name the copies checked in lowres_ok ("{LOWRES_EXAMPLE}")')
    if FINISH and not _ours(f) and SHOWCASE:   # the showcase scales the picture down: no denoise (5 Dec 2026)
        pre, post = '', f",cas=0.3,{GRADE}"
    elif FINISH and not _ours(f):
        pre, post = f'{DENOISE},', f",cas={0.7 if rows < H else 0.4},{GRADE}"
    else:
        pre, post = '', (',unsharp=5:5:0.5:5:5:0.0' if rows < H else '')
    weak = weak_source(f, s, d, rows) if FINISH and not SHOWCASE else None

    def chain(weak):
        p0, sc = pre, f'scale=-2:{H}:flags=lanczos'
        if weak:
            p0 = f'{DEBLOCK},' + pre
            if 'raisr' in weak:              # RAISR to 2x, then lanczos to the frame height
                sc = f'raisr=ratio=2:bits=8:range=low:threadcount={max(1, (os.cpu_count() or 2) - 1)},scale=-2:{H}:flags=lanczos'
        pic = (_show_pad(bars, p0, post, fo, d, _bg_dim(f, s)) if SHOWCASE else
               f"{bars}{p0}{sc},crop={W}:{H}:x='(iw-{W})*({_fo_expr(fo, d)})':y=0{post}")
        return (f"{pic},"
                f"fps=30,tpad=stop_mode=clone:stop_duration=0.5,trim=duration={d},setpts=PTS-STARTPTS,setsar=1,format=yuv420p")
    a = ['-map', '0:a?', '-c:a', 'pcm_s16le', '-ar', '48000', '-ac', '2'] if _has_audio(C.U + f) else ['-an']
    tmp = C.U + rel + f'.{os.getpid()}.part.mkv'   # per process: two renders may build the same shot at once (item I)

    def run(vf):
        subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-ss', str(s), '-t', str(d), '-i', C.U + f, '-vf', vf,
                        '-map', '0:v', '-c:v', 'libx264', '-pix_fmt', 'yuv420p'] + inter_enc() + a + ['-t', str(d), tmp], check=True)
    if weak:
        global WEAK_SPENT
        t0 = time.time()
        try:
            run(chain(weak))
            WEAK_SHOTS.append((f, s, weak))
        except Exception as e:               # noqa: BLE001  the weak path never holds a render: today's chain
            print(f'weak-source path: {f} at {s}: {e}; today\'s chain', flush=True)
            run(chain(None))
        WEAK_SPENT += time.time() - t0
    else:
        run(chain(None))
    os.replace(tmp, C.U + rel)
    return rel


def warm_cache(shots, lowres_ok=False):
    """Rule 6 (advisor, 14 Oct 2026): for a dated story, run the picture pass the
    evening before so the render on the day is text and outro only."""
    out = []
    for f, s, d, fo in shots:
        if os.path.splitext(f)[1].lower() not in STILL and not _ours(f) and not f.startswith(CACHE + '/'):
            out.append(cached_shot(f, s, d, fo, lowres_ok))
    return out


def _record_times(name, profile, stages):
    try:
        led = json.load(open(TIMES))
    except (OSError, ValueError):
        led = []
    import datetime
    now = datetime.datetime.utcnow(); total = sum(stages.values())
    led.append(dict(name=name, profile=profile or 'standard', at=now.strftime('%Y-%m-%dT%H:%MZ'),
                    stages={k: round(v, 1) for k, v in stages.items()}, total=round(total, 1),
                    # lanes (advisor, 20 Oct 2026): runner or container, queued and finished, render minutes
                    lane=os.environ.get('RENDER_LANE', 'container'),
                    queued_at=os.environ.get('RENDER_QUEUED_AT') or (now - datetime.timedelta(seconds=total)).strftime('%Y-%m-%dT%H:%MZ'),
                    finished_at=now.strftime('%Y-%m-%dT%H:%MZ'), render_min=round(total / 60, 2)))
    global SOURCES
    if SOURCES is not None:
        led[-1]['sources'] = SOURCES
        zs = [x['zoom'] for x in SOURCES if x.get('zoom')]
        hs = [x['height'] for x in SOURCES if x.get('height')]
        zf = [x.get('zoom_fill') for x in SOURCES if x.get('zoom_fill')]
        led[-1]['source_summary'] = {'min_height': min(hs) if hs else None, 'max_zoom': max(zs) if zs else None,
                                     'max_zoom_basis': 'shipped (band box, capped) since 12 Dec 2026',
                                     'max_fill_zoom': max(zf) if zf else None,
                                     'lowbit_shots': sum(1 for x in SOURCES if x.get('lowbit'))}
        SOURCES = None
    led[-1]['final_enc'] = ' '.join(FINAL_ENC) if (profile or 'standard') == 'standard' else (profile or '')
    led[-1]['quality'] = QUALITY
    global WEAK_SPENT
    if WEAK_SHOTS:
        led[-1]['weak_path'] = {'shots': [{'file': f, 'start': st, 'how': how} for f, st, how in WEAK_SHOTS],
                                'secs': round(WEAK_SPENT, 1), 'raisr': has_raisr()}
    WEAK_SHOTS.clear(); WEAK_SPENT = 0.0
    json.dump(led[-100:], open(TIMES, 'w'), indent=1)
    return led[-1]
PINK_FLAG = False         # Mohammad, 4 Oct 2026: pink in game footage and official art is fine
PINK = (210, 242)       # PIL HSV hue band for pink and magenta (red and purple stay out)


def _frame(f, t, w=240):
    tmp = tempfile.mktemp(suffix='.png')
    for back in range(13):                  # a seek past the picture's last frame writes nothing and exits 0
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{max(0, t - 0.25 * back):.2f}', '-i', f,
                        '-frames:v', '1', '-vf', f'scale={w}:-2', tmp], check=True)   # (SteamOS v3 sheet, 24 Oct)
        if os.path.exists(tmp):
            if back:
                print(f'sheet frame: {os.path.basename(f)} has no picture at {t:.2f} s, used {t - 0.25 * back:.2f} s')
            im = Image.open(tmp).convert('RGB'); os.remove(tmp); return im
    raise SystemExit(f'sheet frame: {os.path.basename(f)} has no picture at or 3 s before {t:.2f} s')


def _flags(im):
    """'pink' when over 3% of the frame is saturated pink or magenta, 'black'
    for a near-black frame (a fade or a gap between scenes)."""
    out = []
    h, sat, v = im.convert('HSV').split()
    hd, sd, vd = h.getdata(), sat.getdata(), v.getdata()
    n = len(hd)
    pink = sum(1 for a, b, c in zip(hd, sd, vd) if PINK[0] <= a <= PINK[1] and b > 90 and c > 90)
    if PINK_FLAG and pink / n > 0.03:      # off: the no-pink rule is for our colours, not the games
        out.append('pink')
    if sum(vd) / n < 22:
        out.append('black')
    return out


ACCENT = (40, 182, 246)      # azure, the Digital Lounge accent: the crop window on the sheet


def _src_size(p):
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height',
                        '-of', 'csv=p=0', p], capture_output=True, text=True)
    w, h = r.stdout.strip().split(',')[:2]
    return int(w), int(h)


def show_bottom(shots, box):
    """The lowest edge the trailer's picture reaches in the showcase box: a wide (cinema) trailer does not fill it, and
    its subtitles sit under the picture, not under the box."""
    _, y, bw, bh = box
    low = y
    for f, s, d, _ in shots:
        try:
            crop = re.match(r'crop=(\d+):(\d+)', _bars(C.U + f, s, d)[0])
            w, h = (int(crop[1]), int(crop[2])) if crop else _src_size(C.U + f)
            low = max(low, y + (bh + min(bh, bw * h / w)) / 2)
        except (OSError, ValueError, ZeroDivisionError):
            return y + bh
    return round(low)


def _window(bars, srcw, srch, focus):
    """The 9:16 window a shot takes from its source, in source pixels
    (left, top, right, bottom), given the letterbox crop and the focus."""
    px, py, pw, ph = 0, 0, srcw, srch
    if bars:
        pw, ph, px, py = map(int, bars.split('crop=')[1].rstrip(',').split(':'))
    ww = ph * W / H                          # window width in picture pixels
    x0 = px + (pw - ww) * min(1, max(0, focus))
    return x0, py, x0 + ww, py + ph


def _word_boxes(im, conf=70, letters=3):
    """(word, left, top, right, bottom) for each word tesseract reads in `im` (PIL), with at
    least `letters` letters at `conf` or better; None when the tesseract binary is absent."""
    import shutil, tempfile
    if not shutil.which('tesseract'):
        return None
    with tempfile.NamedTemporaryFile(suffix='.png') as tf:
        im.convert('L').save(tf.name)
        r = subprocess.run(['tesseract', tf.name, '-', '--psm', '11', 'tsv'], capture_output=True, text=True)
    out = []
    for ln in r.stdout.splitlines()[1:]:
        c = ln.split('\t')
        if len(c) == 12 and c[11].strip() and float(c[10]) >= conf:
            w = ''.join(ch for ch in c[11] if ch.isalpha())
            if len(w) >= letters:
                l, t, ww, hh = map(int, c[6:10])
                out.append((w, l, t, l + ww, t + hh))
    return out


def _words(im, conf=70):
    """Words tesseract reads in `im` (PIL), at least three letters at `conf` or better. The
    first frame is the grid tile (advisor, 19 Oct 2026): a slate, title card or publisher text
    behind the headline ("GAMES PRESENTS" on the Rockstar tile) is caught by this. Needs the
    tesseract binary (`apt-get install -y tesseract-ocr` in a new container); None when absent."""
    b = _word_boxes(im, conf)
    return None if b is None else [w for w, *_ in b]


def edge_text(im, x0, x1, conf=60):
    """Words in the full frame `im` whose box crosses an edge of the crop window x0..x1 (in
    `im` pixels): printed text, a logo or a subtitle the 9:16 crop would cut (advisor, 20 Oct
    2026). Drop the shot when the text does not matter; when it is the point (the Edgerunners 2
    Oshima card), rebuild it as a vertical card in the game's own style. Returns
    [(word, box)], [] when clean, None without tesseract."""
    b = _word_boxes(im, conf)
    if b is None:
        return None
    return [(w, (l, t, r, bt)) for w, l, t, r, bt in b if l < x0 < r or l < x1 < r]


def _vert(f, s, d, fo, t, width=1280):
    """The cropped vertical frame the phone shows at seek time `t` of shot (f, s, d, fo)."""
    full = _frame(C.U + f, t, width)
    bars = _bars(C.U + f, s, d)[0]; srcw, srch = _src_size(C.U + f)
    x0, y0, x1, y1 = _window(bars, srcw, srch, _fo_at(fo, t - s, d)); k = full.width / srcw
    return full.crop((round(x0 * k), round(y0 * k), round(x1 * k), round(y1 * k)))


def first_clean(shot, step=0.2, upto=3.0):
    """The first seek time in the shot whose vertical frame carries no readable text, or None."""
    f, s, d, fo = shot
    t = s
    while t <= s + min(upto, d - 0.5):
        w = _words(_vert(f, s, d, fo, t))
        if w is not None and not w:
            return round(t, 2)
        t += step
    return None


def shotsheet(shots, out):
    """Before any render: the first, middle and last frame of every shot, in
    one sheet, labelled with the seek time, so title cards, end slates,
    logos and pink are caught before the encode (3 Oct 2026: Nagoshi and
    Micron each rendered four times over things this sheet shows). Each
    footage frame is a pair (14 Oct 2026): the cropped vertical frame the
    phone will show, and beside it the full 16:9 frame with the crop window
    outlined in the accent, so the editor sees what the crop took. Returns
    (sheet path, [(shot index, time, flags)]) for frames flagged pink or black, for
    readable text in the first shot's first frame (the grid tile; advisor, 19 Oct 2026),
    with the first clean seek time after it, and for text, a logo or a subtitle that the
    crop window cuts (`cut-text`, outlined in red; advisor, 20 Oct 2026), and for frames whose
    main face is in profile (`profile`, the face outlined in amber; advisor, 21 Oct 2026): fix it
    or justify it in the brief. Source quality (24 Oct 2026, after ARMS): `lowbit` for a source under its bitrate
    floor and `blocky` for a shot enlarged past MAX_ZOOM whose source stretch reads blocky (source_quality)."""
    from PIL import ImageDraw as D
    FW, FH = 288, 162                        # the full frame; the vertical crop beside it is FH tall
    VW = round(FH * W / H)
    tiles, flagged = [], []
    f0, s0, d0, fo0 = shots[0]               # the grid tile: no text in the first frame (advisor, 19 Oct 2026)
    if os.path.splitext(f0)[1].lower() in STILL:
        w0 = _words(Image.open(C.U + f0).convert('RGB'))
    else:
        w0 = _words(_vert(f0, s0, d0, fo0, s0))
    if w0 is None:
        print('shotsheet: tesseract missing, first-frame text not checked (apt-get install -y tesseract-ocr)')
    elif w0:
        fc = None if os.path.splitext(f0)[1].lower() in STILL else first_clean(shots[0])
        flagged.append((0, s0, ['text: ' + ' '.join(w0[:4]) + (f'; first clean frame at {fc}' if fc is not None else '; no clean frame in the first 3 s')]))
    seen = {(i, t): _frame(C.U + f, t, 640) for i, (f, s, d, fo) in enumerate(shots)
            if os.path.splitext(f)[1].lower() not in STILL for t in (s + 0.15, s + d / 2, s + d - 0.15)}
    tmp = tempfile.mkdtemp(prefix='sheetfaces-')
    try:                                     # every footage frame through the face pass at once (advisor, 21 Oct 2026)
        for n, im in enumerate(seen.values()):
            im.save(f'{tmp}/{n}.png')
        faces = dict(zip(seen, detect_faces([f'{tmp}/{n}.png' for n in range(len(seen))], 'shotsheet') if seen else []))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    qual = source_quality(shots)              # bitrate floor and block check (24 Oct 2026, after ARMS)
    for i, (f, s, d, fo) in enumerate(shots):
        z = zoom(shots[i])
        soft = ['soft'] if z > MAX_ZOOM else []       # enlarged past MAX_ZOOM: look for a sharper copy
        if soft:
            flagged.append((i, s, soft))
        q = qual.get(i) or {}
        if q.get('bitrate'):
            soft = soft + ['lowbit']
            flagged.append((i, s, [q['bitrate']]))
        if q.get('blocky'):
            soft = soft + ['blocky']
            flagged.append((i, s, [f'blocky: block ratio peak {q["block"][1]} (median {q["block"][0]}) enlarged {q["zoom"]}x']))
        if os.path.splitext(f)[1].lower() in STILL:
            im = Image.open(C.U + f).convert('RGB'); im.thumbnail((240, 240))
            tiles.append((i, f'still x{z:.1f}' + (' +soft' if soft else ''), im)); continue
        bars = _bars(C.U + f, s, d)[0]
        srcw, srch = _src_size(C.U + f)
        for t in (s + 0.15, s + d / 2, s + d - 0.15):
            full = seen[i, t]
            face = faces.get((i, t))
            side = face and turn(face[2]) == 'profile' and ['profile']
            fl = _flags(full.resize((240, round(240 * full.height / full.width)))) + soft + (side or [])
            if fl:
                flagged.append((i, round(t, 2), fl))
            x0, y0, x1, y1 = _window(bars, srcw, srch, _fo_at(fo, t - s, d))
            k = full.width / srcw
            big = _frame(C.U + f, t, 1280); kb = big.width / srcw   # text cut by the crop (advisor, 20 Oct 2026)
            cut = edge_text(big, x0 * kb, x1 * kb) or []
            if cut:
                fl = fl + ['cut-text']
                flagged.append((i, round(t, 2), ['text cut by the crop: ' + ' '.join(w for w, _ in cut[:4])]))
            vert = full.crop((round(x0 * k), round(y0 * k), round(x1 * k), round(y1 * k))).resize((VW, FH))
            thumb = full.resize((FW, round(FW * full.height / full.width)))
            dr = D.Draw(thumb)
            k2 = thumb.width / srcw
            dr.rectangle([x0 * k2, y0 * k2, x1 * k2 - 1, y1 * k2 - 1], outline=ACCENT, width=3)
            if side:                                             # the profile face, outlined in amber on the full frame
                fx, fy, fh = face[0] * thumb.width, face[3] * thumb.height, face[1] * thumb.height
                dr.rectangle([fx - fh * 0.4, fy - fh * 0.5, fx + fh * 0.4, fy + fh * 0.5],
                             outline=(255, 176, 0), width=2)
            for _, (l, tp, r, bt) in cut:                        # the cut words, outlined in red on the full frame
                q = k2 / kb
                dr.rectangle([l * q - 1, tp * q - 1, r * q + 1, bt * q + 1], outline=(255, 60, 60), width=2)
            tile = Image.new('RGB', (FW + 4 + VW, max(thumb.height, FH)), (20, 19, 50))
            tile.paste(vert, (0, 0)); tile.paste(thumb, (VW + 4, 0))
            tiles.append((i, f'{t:.1f} x{z:.1f}' + (' +' + '+'.join(fl) if fl else ''), tile))
    cw = max(im.width for _, _, im in tiles) + 6
    th = max(im.height for _, _, im in tiles)
    cols = max(1, 1560 // cw)
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new('RGB', (cw * cols, (th + 22) * rows), (20, 19, 50))
    d = D.Draw(sheet)
    for k, (i, lab, im) in enumerate(tiles):
        x, y = (k % cols) * cw, (k // cols) * (th + 22)
        sheet.paste(im, (x, y + 22))
        d.text((x + 4, y + 4), f'#{i} {shots[i][0][:16]} @{lab}', fill=(255, 80, 80) if '+' in lab else (255, 230, 120))
    sheet.save(out)
    return out, flagged


def strip(video, out, every=2.5):
    """After a render: a frame every `every` seconds across the finished
    Reel, for the last look before it is shown."""
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', video],
                       capture_output=True, text=True)
    dur = float(r.stdout)
    ts = [0.3] + [1.5 + k * every for k in range(int((dur - 2) / every))]
    ims = [_frame(video, t, 216) for t in ts]
    cols = 10
    sheet = Image.new('RGB', (216 * cols, ims[0].height * ((len(ims) + cols - 1) // cols)))
    for k, im in enumerate(ims):
        sheet.paste(im, ((k % cols) * 216, (k // cols) * im.height))
    sheet.save(out)
    return out


def timeline(shots):
    """Shot start times and total length of the cut, as montage() builds it."""
    starts, t = [0.0], shots[0][2]
    for sh in shots[1:]:
        starts.append(t - X); t = t - X + sh[2]
    return starts, t


def spread(texts, t0, t1, gap=0.0):
    """Give each sentence a share of [t0, t1] by its length, at least its
    reading time."""
    w = [max(len(x), 14) for x in texts]
    span = t1 - t0; out, t = [], t0
    for x, k in zip(texts, w):
        d = max(read_secs(x), span * k / sum(w))
        out.append((x, t, min(t + d, t1), {})); t += d
    return out


def by_shot(groups, first=3.6):
    """groups: [(first_shot, last_shot, [texts or (text, opts)])]; each group's
    sentences share the time from the first shot's start to the next shot
    after the last one. Returns a function for reel(lines=...). `first`: where
    a line on the first shot starts (3.6, after the head band; 0 for the
    showcase layout, whose headline stays up in its own band)."""
    def place(starts, end):
        out = []
        for a, b, texts in groups:
            t0 = starts[a] + (0.25 if a else first)   # the first line waits for the head band
            t1 = starts[b + 1] if b + 1 < len(starts) else end
            span = (t1 - t0) / len(texts)
            for i, x in enumerate(texts):
                text, kw = (x, {}) if isinstance(x, str) else x
                out.append((text, t0 + i * span, t0 + (i + 1) * span, kw))
        return out
    return place


def _voice_over(body, voice, end, duck_db, out):
    """Lay the read over the cut: the footage's sound drops `duck_db` while he
    speaks (40 ms down, 450 ms back up) and returns in the pauses; a cut with
    no sound gets the voice alone (outro still adds the jingle)."""
    import numpy as np, soundfile as sf
    tmp = os.path.dirname(out)
    sr, n = 48000, int(round(end * 48000))
    def wav(src, dst, extra=()):
        subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-i', src, *extra, '-vn', '-ac', '2',
                        '-ar', str(sr), '-c:a', 'pcm_f32le', dst], check=True)
        x, _ = sf.read(dst, dtype='float32', always_2d=True); return x
    v = wav(voice, f'{tmp}/v.wav')
    if len(v) > n + sr // 20:
        raise ValueError(f'the read runs {len(v) / sr:.1f}s but the shots only {end:.1f}s; add footage')
    v = np.pad(v, ((0, max(0, n - len(v))), (0, 0)))[:n]
    mix = v.copy()
    if _has_audio(body):
        bg = wav(body, f'{tmp}/bg.wav'); bg = np.pad(bg, ((0, max(0, n - len(bg))), (0, 0)))[:n]
        hop = sr // 100; frames = n // hop
        rms = np.sqrt((v[:frames * hop].mean(axis=1) ** 2).reshape(frames, hop).mean(axis=1))
        db = 20 * np.log10(rms + 1e-9)
        active = (db > db.max() - 30).astype('float32')      # speaking: within 30 dB of the loudest
        target = 1 - (1 - 10 ** (-duck_db / 20)) * active
        g = np.empty_like(target); cur = 1.0
        down, up = 1 - np.exp(-1 / 4), 1 - np.exp(-1 / 45)  # about 40 ms down, 450 ms up
        for i, t in enumerate(target):
            cur += (t - cur) * (down if t < cur else up); g[i] = cur
        gain = np.interp(np.arange(n), np.arange(frames) * hop + hop / 2, g).astype('float32')
        mix = bg * gain[:, None] + v
    peak = np.abs(mix).max()
    if peak > 0.89:
        mix *= 0.89 / peak
    sf.write(f'{tmp}/mix.wav', mix, sr, subtype='FLOAT')
    subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-i', body, '-i', f'{tmp}/mix.wav',
                    '-map', '0:v', '-map', '1:a', '-c:v', 'copy'] + (['-c:a', 'pcm_s16le'] if out.endswith('.mkv') else ['-c:a', 'aac', '-b:a', '192k']) + [
                    '-t', f'{end:.3f}', out], check=True)
    return out


def _music(f):
    """`f` without its voices: demucs' two-stem split keeps the music and
    effects. Cached next to the upload as <name>-music.wav. demucs runs in
    DEMUCS_PY (a Python with demucs installed), default this one."""
    dst = C.U + os.path.splitext(f)[0] + '-music.wav'
    if not os.path.exists(dst):
        tmp = tempfile.mkdtemp(prefix='demucs-')
        try:
            subprocess.run([os.environ.get('DEMUCS_PY', sys.executable), '-m', 'demucs', '--two-stems=vocals',
                            '-o', tmp, C.U + f], check=True, capture_output=True)
            stem = os.path.splitext(os.path.basename(f))[0]
            shutil.move(f'{tmp}/htdemucs/{stem}/no_vocals.wav', dst)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return dst


def _track(body, track, end, out):
    """Put one continuous stretch of a trailer's own sound under the cut, so
    the music runs on instead of jumping at every shot (Mohammad, 3 Oct 2026).
    `track` is (file, start) or (file, start, 'music') to strip the voices."""
    f, start, *mode = track
    src = _music(f) if mode and mode[0] == 'music' else C.U + f
    subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-i', body, '-ss', str(start), '-t', f'{end:.3f}', '-i', src,
                    '-filter_complex', '[1:a]aformat=sample_rates=48000:channel_layouts=stereo,afade=t=in:d=0.3[a]',
                    '-map', '0:v', '-map', '[a]', '-c:v', 'copy'] + (['-c:a', 'pcm_s16le'] if out.endswith('.mkv') else ['-c:a', 'aac', '-b:a', '192k']) +
                   ['-t', f'{end:.3f}', out], check=True)
    return out


def _sting(body, sting, at, out, draft=False):
    """Mix a skin's short sting into the body's sound at `at` seconds, under the footage (advisor, 20 Oct 2026)."""
    ms = int(at * 1000)
    subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-i', body, '-i', sting, '-filter_complex',
                    f'[1:a]aformat=sample_rates=48000:channel_layouts=stereo,adelay={ms}|{ms},volume=0.8[s];'
                    f'[0:a][s]amix=inputs=2:duration=first:normalize=0[a]', '-map', '0:v', '-map', '[a]', '-c:v', 'copy']
                   + (['-c:a', 'aac'] if draft else ['-c:a', 'pcm_s16le']) + [out], check=True)
    return out


def check_reading(lines, end):
    """Stop when a line is on screen for less than its reading time, naming
    the line and how much footage would fix it. Lines placed by hand are
    trimmed so one leaves before the next arrives, so check after that."""
    short = []
    for k, (text, a, z, _) in enumerate(lines):
        z = min(z, end, lines[k + 1][1] if k + 1 < len(lines) else end)
        need = read_secs(text)
        if z - a < need - 0.05:
            short.append(f'  "{text.splitlines()[0]}…" {z - a:.1f}s of {need:.1f}s')
    if short:
        _soft('reading', 'lines too fast to read; add related footage or move the line:\n' + '\n'.join(short))


def reel(shots, headline, label, lines, source, date, out, theme='stylized', sound=None,
         country=None, head_secs=3.5, vivid=True, style=None, voice=None, duck_db=18,
         lowres_ok=False, read_check=True, track=None, draft=False, head_size=HEAD_SIZE, cut=False, credits=None, strip=None,
         facts_at=None, timed=False,
         products=None, template=None, tribute=False, reveal=None, profile=None, pace_ok=False, skin=None,
         person=None, blocky_ok=None, apart=None, page=None, showcase=None, showcase_fit=None, showcase_bg='blur', showcase_rows=2,
         sound_fixed=False):
    """`showcase`: the reason this Reel takes the showcase layout (showcase_reason; see SHOWCASE above): the footage
    uncropped in a box between the bands, the headline up for the whole Reel, the lines, `strip` (as key facts) and the
    credits as text in the bottom band, the lines back to back so no band is ever empty. Cards, products, person
    windows, the storybook page, the design pass and the tribute variant are not part of it and stop the render.
    `page`: [(t, pre, post, dx, dy)], the storybook camera's moves in Reel seconds (storybook.py, B8 29 Oct 2026;
    render_job maps the job's `page_motion` onto the cut): the camera glides by (dx, dy) on the page from t - pre to
    t + post, and each story line moves with its page, so the words stay written where the picture is. A line that
    would be on screen across a move stops the render (mark the next beat `stay`). None (the default) moves nothing.
    `apart`: the design pass (designpass.py, 24 Oct 2026), {'dir': folder, 'chip': bool, 'person': bool,
    'strip': bool}: the chip row, the first person window when it opens on frame 0, and the split strip are left out
    of the burnt-in text and written to `dir` as layers, with their times and fades in `dir`/apart.json, so the kit
    can press or open them over the Reel's own frames, or lay them back exactly as drawn when a step fails. None (the
    default) draws everything into the Reel as before.
    `blocky_ok`: [(file, start, reason)], shots enlarged past MAX_ZOOM whose source reads blocky (quality_gate,
    24 Oct 2026) and that someone has looked at; `lowres_ok` names the copies checked (lowres_reason), never True.
    `person`: [(photo, name, role, t0, t1, opts), ...] (advisor, 23 Oct 2026, people stories show the person):
    the person's official photo in a framed window with a name plate over the running footage from t0 to t1
    (Reel seconds; the first appearance within the first 3 to 4 s, with the line that names them), opts
    {'focus': (x, y), 'credit': text} as in person_layer. The footage and its sound keep running under it.
    `skin`: a game skins pilot kit, 'scifi' or 'fantasy' (advisor, 20 Oct 2026; skins.py, the kit's tokens in
    templates/web/skins/<kit>.css): the kit's band decoration and plates, its line outline and entrance, its shot
    to shot transition, a light leak over each cut (fantasy) and a short sting at the first line. None (the default)
    is the house look exactly as before; عاجل always keeps its crimson house skin.
    `strip`: [(label, value), ...], 2 or 3 facts for the `split` template
    (Mohammad, 14 Oct 2026): a slim strip pinned low in the safe zone from the end
    of the headline to the end of the clip, the story lines rising above it. A
    value is a string or ('aed', '149'); a line that already says a value stops
    the render (one fact, one place). See strip_layer.
    `products`: [(png, name, note_or_None), ...], the `edition` template (advisor, 14 Oct 2026),
    4 to 6 items: `shots` is then just [hook, closing] (a trailer stretch for the headline,
    and about 2 s of footage under the closing line). The items go between them as
    edition.products() clips, one per item, and ONE composition frame of every item,
    all on the living ground; the `strip` is pinned on the composition frame only
    (a line may not overlap it, and no line is lifted). Shot indices for by_shot()
    and credits count the expanded list: hook 0, items 1..n, composition n + 1,
    closing n + 2. Run the trailer's music under the whole Reel with `track=`. See edition.py.
    `credits`: [(first_shot, last_shot, text)] labels footage that is not
    of the story's subject («لقطات من Fortnite»), shown over those shots.
    `cut=True` joins the shots with hard cuts instead of crossfades: the
    Comparison format (Mohammad, 10 Oct 2026), two states side by side in time
    with their labels as lines, no soft blending.
    `track`: (file, start) plays one continuous stretch of that trailer's
    sound under the whole cut, in place of each shot's own; `track='bed'` drops
    the footage's sound for our own bed (`sound=` picks the flavour to match the
    tone, default the everyday rotation) when no stretch of the trailer is good
    (Mohammad, 6 Oct 2026); add 'music' as a third item to strip its voices
    (demucs). Otherwise footage keeps its own sound (Mohammad, 3 Oct 2026).
    `draft=True` is the quick look before the real encode: ultrafast at a
    low quality, no end card, written next to `out` as <name>-draft.mp4 and
    about three times faster. Fix shots on the draft, then render for real.
    `voice`: his processed read (templates/voice.py output). It plays over
    the footage, whose own sound drops about `duck_db` under it and comes back
    up in the pauses; the shots should add up to at least the read's length.
    Without a voice every line must stay up for its reading time (read_secs);
    the render stops otherwise, so a short story gets more related footage."""
    global X
    lowres_ok = lowres_reason(lowres_ok)   # a bare True stops here, before anything is built (24 Oct 2026)
    show = showcase_reason(showcase)       # a bare True or a reason naming neither case stops here (9 Nov 2026)
    if show and (products or person or page or apart or tribute):
        raise ValueError('showcase: products, person windows, the storybook page, the design pass and the tribute '
                         'variant are not part of the layout')
    if show and any((_ours(sh[0]) and not sh[0].startswith('showcards/')) or sh[0].startswith(STILLS + '/') for sh in shots):
        raise ValueError('showcase: our cards and pre-cut stills clips are not part of the layout; the key facts go in '
                         'the bottom band (strip=) and the footage or official stills play in the box')
    if label == 'عاجل':                    # عاجل is a skin on any template (advisor, 14 Oct 2026): crimson and the breaking bed
        theme, sound = 'crimson', sound or 'breaking'
        skin = None                        # and stays crimson on any game skin (advisor, 20 Oct 2026)
    if skin == 'house':
        skin = None
    if skin and skin not in SK.KITS:
        raise ValueError(f'skin {skin!r}: the pilot kits are {", ".join(SK.KITS)}; the others wait for the pilot result')
    if tribute:                            # the stills variant for a death (advisor, 14 Oct 2026): cold, no waves, no chip, body-grey
        theme, vivid, label, sound = 'cold', False, None, sound or 'neon_c'   # lines, slow dissolves, a calm bed, a quiet end card
    if (cut or tribute) and X not in (0.04, 1.0):   # hard cuts for Comparison and stills, slow dissolves for a tribute; restored on the way out
        keep, X = X, (1.0 if tribute else 0.04)
        try:
            return reel(shots, headline, label, lines, source, date, out, theme, sound, country, head_secs, vivid,
                        style, voice, duck_db, lowres_ok, read_check, track, draft, head_size, credits=credits, strip=strip,
                        products=products, template=template, tribute=tribute, reveal=reveal, profile=profile, pace_ok=pace_ok,
                        skin=skin, person=person, blocky_ok=blocky_ok, apart=apart, page=page, showcase=showcase, showcase_fit=showcase_fit, showcase_bg=showcase_bg, showcase_rows=showcase_rows, sound_fixed=sound_fixed,
                        facts_at=facts_at, timed=timed)
        finally:
            X = keep
    global FINISH
    if profile and not PROFILES[profile].get('finish', True) and FINISH:   # the breaking profile: no picture finish, no demucs
        keep_f, FINISH = FINISH, False
        try:
            return reel(shots, headline, label, lines, source, date, out, theme, sound, country, head_secs, vivid,
                        style, voice, duck_db, lowres_ok, read_check, track, draft, head_size, cut, credits=credits, strip=strip,
                        products=products, template=template, tribute=tribute, reveal=reveal, profile=profile, pace_ok=pace_ok,
                        skin=skin, person=person, blocky_ok=blocky_ok, apart=apart, page=page, showcase=showcase, showcase_fit=showcase_fit, showcase_bg=showcase_bg, showcase_rows=showcase_rows, sound_fixed=sound_fixed,
                        facts_at=facts_at, timed=timed)
        finally:
            FINISH = keep_f
    if profile and not PROFILES[profile].get('music', True) and isinstance(track, (tuple, list)) and len(track) > 2:
        track = tuple(track[:2])
    import time
    stages, _t = {}, time.time()
    def lap(k):
        nonlocal _t
        stages[k] = time.time() - _t; _t = time.time()
    G._ACC = G.ACCENTS[theme]
    comp = None                            # index of the composition shot (edition template)
    if products:                           # hook + items + composition + closing (14 Oct 2026)
        if len(shots) < 2:
            raise ValueError('products needs shots=[hook, closing]: a trailer stretch first, footage for the closing line last')
        import edition
        mid = edition.shots(products, theme, os.path.splitext(os.path.basename(out))[0], fast=draft)
        comp = len(shots) - 1 + len(products)
        shots = list(shots[:-1]) + mid + list(shots[-1:])
    tmp = tempfile.mkdtemp(prefix='reel-')
    try:
        starts, end = timeline(shots)          # known before the slow encode
        import formats
        print(length_note(end, exempt=template in formats.LENGTH_EXEMPT))   # 12 to 20 s target (advisor, 14 Oct 2026)
        if callable(lines):                    # lines placed against the cut's own shot starts
            lines = lines(starts, end)
        if lines and isinstance(lines[0], str):
            lines = spread(lines, SHOW_FIRST if show else head_secs + 0.1, end)
        global SHOWCASE, FIXED_TYPE
        SHOW_CREDIT_ROWS[0] = 1
        FIXED_TYPE = bool(show and showcase_rows >= 3)   # the new layout's header is locked (4 Dec 2026)
        global HEAD_TWO
        HEAD_TWO = bool(FIXED_TYPE and showcase_fit in ('hero', 'full'))
        if show:                               # the box between the bands, the lines in the bottom band, back to back
            if not lines:
                raise ValueError('showcase: the bottom band carries the story lines; a Reel with no lines would leave it empty')
            head_layer(headline, label, f'{tmp}/probe.png', source, date, country, hs=head_size, hst=head_size + 20,
                       theme=theme, meta_path=f'{tmp}/probe-meta.png', skin=skin)
            SHOW_CREDIT_ROWS[0] = show_credit_rows(credits, source, date)   # guard 6: room for a two-row source line
            if SHOW_CREDIT_ROWS[0] > 1:
                print('showcase: the source line takes two rows at 40 px; the footage credit on the second', flush=True)
                if strip:
                    print('showcase: the fact row left out for the two-row source line', flush=True)
                    strip = None
            import platchips as PCH            # the platform chips' row under the header (Mohammad, 4 Dec 2026)
            plats = list(PLATFORMS) if PLATFORMS and PCH.fits(PLATFORMS, W - L - R) else []
            got = None
            if showcase_fit == 'full':            # the fixed layout (Mohammad, 7 Dec 2026): the picture keeps full width;
                FULL_ROWS[0] = FULL_TEXT_ROWS      # the text gives way instead, in order: two story rows, the chips to the
                chip_opts = [plats, plats[:4], []] if len(plats) > 4 else [plats, []]   # cover, then the fact row
                for rows_, facts_ in ((FULL_TEXT_ROWS, True), (SHOW_TEXT_ROWS, True), (SHOW_TEXT_ROWS, False),
                                      (1, False)):   # guard 1 (order 9 Dec 2026): one story row before the picture shrinks
                    FULL_ROWS[0] = rows_
                    for opt in chip_opts:
                        try:
                            got = showcase_box(HEAD_GEOM['end'] + (PCH.row_height(opt) + PLAT_PAD if opt else 0),
                                               bool(strip) and facts_, rows=showcase_rows, fit='full')
                        except ValueError:
                            continue
                        if opt != plats:
                            print('showcase: platform chips left to the cover so the picture keeps full width', flush=True)
                        if rows_ != FULL_TEXT_ROWS:
                            print('showcase: two story rows under the full-width picture (two-line headline)', flush=True)
                        if strip and not facts_:
                            print('showcase: the fact row left out so the picture keeps full width', flush=True)
                            strip = None
                        plats = opt
                        break
                    if got:
                        break
                if not got:                       # guard 1: a 16:9 picture is never inset with margins (GTA VI Samsung,
                    global HERO_GAP               # 9 Dec 2026): the gaps tighten and the box keeps the full frame width
                    gap0, HERO_GAP = HERO_GAP, 4
                    FULL_ROWS[0] = 1
                    try:
                        got = showcase_box(HEAD_GEOM['end'], False, rows=showcase_rows, fit='full')
                        plats, strip = [], None
                        print('showcase: tight bands, one story row, no chips or fact row: the picture keeps full width', flush=True)
                    except ValueError:
                        bh_ = W * 9 // 16 // 2 * 2   # last resort: full width straight under the header
                        got = (0, HEAD_GEOM['end'] + 4, W, bh_, (G.SAFE_BOTTOM - 40) - (SHOW_CREDIT_Y - SHOW_CREDIT - 30))
                        plats, strip = [], None
                        import softgate
                        softgate.warn('showcase', 'full-width picture placed under the header with no gap; check the strip')
                    finally:
                        HERO_GAP = gap0
            elif showcase_fit == 'hero':           # the hero box first with every chip option (5 Dec 2026): the body's
                for opt in ([plats, plats[:4], []] if len(plats) > 4 else [plats, []]):   # chips go before the
                    try:                           # picture shrinks to the old window (the cover keeps the chips)
                        got = showcase_box(HEAD_GEOM['end'] + (PCH.row_height(opt) + PLAT_PAD if opt else 0),
                                           bool(strip), rows=showcase_rows, fit=showcase_fit)
                        if opt != plats:
                            print(f'showcase: platform chips left to the cover so the picture keeps the hero size', flush=True)
                        plats = opt
                        break
                    except ValueError:
                        continue
            for plats in ([plats] if got else [plats, plats[:4], []] if len(plats) > 4 else [plats, []]):   # two rows, the four main ones,
                plat_h = PCH.row_height(plats) + PLAT_PAD if plats else 0             # then none (the cover keeps them)
                if got:
                    bx, by, bw, bh, lift = got
                    fit_used = showcase_fit
                    break
                try:                           # Mohammad, 9 Nov 2026 evening: wide is the default; a two-line headline
                    fit_used = showcase_fit or 'wide'   # that leaves no room for it falls back to the fitted box
                    bx, by, bw, bh, lift = showcase_box(HEAD_GEOM['end'] + plat_h, bool(strip), rows=showcase_rows, fit=fit_used)
                    break
                except ValueError:
                    if showcase_fit and showcase_fit not in ('hero', 'full'):
                        raise
                    try:
                        fit_used = 'fit'
                        bx, by, bw, bh, lift = showcase_box(HEAD_GEOM['end'] + plat_h, bool(strip), rows=showcase_rows, fit='fit')
                        break
                    except ValueError:
                        if not plats:
                            raise
                        print(f'showcase: platform chips ({len(plats)}) leave too small a picture; fewer', flush=True)
                print('showcase: the headline needs two lines, so the fitted box (cut it to one line for the wide one)', flush=True)
            showcase_fit = fit_used
            SHOWCASE = (bx, by, bw, bh)
            global SHOW_BG
            SHOW_BG = 'blur' if showcase_bg == 'blur' else 'flat'
            print(f'showcase: picture box {bw}x{bh} at y {by}, fit {showcase_fit} ({show})', flush=True)
            drop = ('top', 'lift', 'size', 'step', 'shade', 'show_size')
            shade_kw = {'shade': True} if SHOW_BG == 'blur' else {}   # a soft dark shade behind the text (3 Dec 2026)
            lines = sorted(lines, key=lambda x: x[1])
            lines = [(t, (min(a, SHOW_FIRST) if k == 0 and not timed else a), (lines[k + 1][1] if k + 1 < len(lines) else end),
                      {**{q: v for q, v in kw.items() if q not in drop}, 'size': kw.get('show_size') or SHOW_LINE[0],
                       'step': round((kw.get('show_size') or SHOW_LINE[0]) * SHOW_LINE[1] / SHOW_LINE[0]), 'lift': lift,
                       **shade_kw})
                     for k, (t, a, z, kw) in enumerate(lines)]
        if SUBTITLES:                          # our lines go into the pauses, never on screen with a subtitle
            import subtitles as SUB
            lines = SUB.clear_lines(lines, SUBTITLES, end, read_secs)
            edge = show_bottom(shots, (bx, by, bw, bh))
            for k, (a, z, text) in enumerate(SUBTITLES):   # drawn now, so a fault stops before the encode
                SUB.layer(text, f'{tmp}/sub{k}.png', edge)
        if read_check and not voice:
            check_reading(lines, end)
        pn = pace_note(starts, end, lines, head_secs if strip else None)
        if pn and not pace_ok:                 # review of the Nano Reel (advisor, 14 Oct 2026): ten seconds on one still went out
            _soft('pace', pn + '; cut to a second angle, add a line or a strip, or pass pace_ok=True with the reason in the brief')
        for note in (pn, close_note(shots)):
            if note: print(note)               # attention rules (advisor, 14 Oct 2026)
        if reveal is not None and not 0 <= reveal < len(lines):
            raise ValueError(f'reveal {reveal}: there are {len(lines)} lines')
        if tribute:
            lines = [(t, a, z, {**kw, 'ink': A.BODY}) for t, a, z, kw in lines]
        if strip and show:                     # the showcase's key facts: a text row in the bottom band, not the strip
            strip_check(strip, lines); facts_layer(strip, f'{tmp}/facts.png')
        elif strip:                            # lines rise over the strip; a repeated fact or a bad strip stops here
            strip_check(strip, lines); strip_layer(strip, f'{tmp}/strip.png', theme, skin=skin)
            if comp is None:
                lines = [(t, a, z, kw if kw.get('top') else {**kw, 'lift': STRIP_LIFT}) for t, a, z, kw in lines]
            else:                          # edition: the strip owns the composition frame, no line may share it
                sa, sz = starts[comp], starts[comp + 1]
                for t, a, z, _ in lines:
                    if a < sz and z > sa:
                        raise ValueError(f'the composition frame ({sa:.1f} to {sz:.1f}s) carries the strip only, never a line: {t}')
        for i, (text, _, _, kw) in enumerate(lines):   # a line outside the safe zone stops here, not after the encode
            line_layer(text, f'{tmp}/l{i}.png', skin=skin, **kw)
        global SOURCES
        qg = quality_gate(shots, lowres_ok, blocky_ok, boxed=bool(show))   # bitrate floor, block check, named lowres_ok (24 Oct 2026)
        try:                                        # what the footage was, for render-times.json (10 Nov 2026)
            SOURCES = sources_record(shots, qg if isinstance(qg, dict) else None, show=bool(show))
        except Exception as e:                      # noqa: BLE001  never holds a render
            print(f'source record: skipped ({e})', flush=True)
            SOURCES = None
        lap('checks')
        ext = 'mp4' if draft else 'mkv'             # lossless intermediates for the real render (advisor, 14 Oct 2026)
        global TRANSITION
        keep_tr = TRANSITION
        if skin:                                    # the kit's cut between shots
            TRANSITION = SK.transition(skin)
        try:
            montage(shots, f'{tmp}/cut.{ext}', lowres_ok, fast=draft)
        finally:
            TRANSITION = keep_tr
        lap('montage')
    except Exception:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    finally:
        SHOWCASE = None                        # the box is for this cut only
        SHOW_BG = 'flat'
    style = style or ('lines' if skin else pick_style(out))   # after the checks, so a stopped render takes no turn; a skin takes none
    layers = [(head_layer(headline, label, f'{tmp}/head.png', source, date, country, hs=head_size,   # HEAD_SIZE unless a job asks for more; never below HEAD_MIN
                          hst=head_size + 20, vivid=vivid, theme=theme, seed=sum(map(ord, out)), style=style,
                          meta_path=f'{tmp}/meta.png', skin=skin,
                          chip_path=os.path.join(apart['dir'], 'chip.png') if apart and apart.get('chip') else None,
                          band_to=(by - 4) if show else None, waves=not (show and showcase_bg == 'blur')),
               0, end if show else head_secs)]
    kept = []                               # the design pass's layers, left out of the burn (apart)
    if apart and apart.get('chip') and os.path.exists(os.path.join(apart['dir'], 'chip.json')):
        kept.append(dict(json.load(open(os.path.join(apart['dir'], 'chip.json'))), what='chip',
                         png=os.path.join(apart['dir'], 'chip.png'), segs=[[0.0, head_secs, 0.2]]))
    if vivid and not skin and (style == 'frame' or (show and showcase_bg != 'blur')):   # the bottom waves stay for the whole
        # clip; the flat showcase's bottom band is designed, never bare (new default layout, Mohammad, 1 Dec 2026)
        layers.insert(0, (frame_layer(f'{tmp}/frame.png', theme, sum(map(ord, out))), 0, end))
    if show and plats:                      # platform chips for the first seconds, under the header (4 Dec 2026)
        import platchips as PCH
        layers.append((PCH.layer(plats, f'{tmp}/plat.png', HEAD_GEOM['end'] + PLAT_PAD), 0, min(PLAT_SECS, end)))
    if MARK_PERSIST:                        # the play mark, small and half transparent, for the whole Reel (14 Oct 2026)
        layers.insert(0, (mark_layer(f'{tmp}/mark.png'), 0, end))
    fixed = len(layers)                     # these never get trimmed by the next line
    if show:                                # the credit row: each clip's credit over its shots, else source and date
        creds, row, k = [], [], 0
        for cr in (credits or []):           # (first, last, text) or (first, last, text, opts): slip jobs carry opts (18 Nov 2026)
            a_s, b_s, text = cr[0], cr[1], cr[2]
            a0, z0 = starts[a_s], (starts[b_s + 1] if b_s + 1 < len(starts) else end)
            row.append((a0, z0, credit_layer(' '.join(str(text).split()), f'{tmp}/sc{k}.png', size=SHOW_CREDIT, y=SHOW_CREDIT_Y,
                                             low=True, min_size=SHOW_CREDIT))); k += 1   # the lowest row; a second row grows up
        outlet = re.split('[،\n]', str(source))[0].strip()          # the outlet only (20 Nov 2026)
        meta = credit_layer(f'{outlet}\u200f  ·  \u200f{A.arabic_date(date)}', f'{tmp}/smeta.png', size=SHOW_CREDIT,
                            y=SHOW_CREDIT_Y, low=True, min_size=SHOW_CREDIT)
        t0 = 0.0
        for a0, z0, _ in sorted(row):
            if a0 - t0 > 0.05:
                layers.append((meta, t0, a0))
            t0 = max(t0, z0)
        if end - t0 > 0.05:
            layers.append((meta, t0, end))
        layers += [(png, a0, z0) for a0, z0, png in row]
        if strip:                              # facts_at: the row only while the voice says it (voiced Reels, 6 Dec 2026)
            layers.append((f'{tmp}/facts.png', *(facts_at or (0, end))))
    else:
        layers.append((f'{tmp}/meta.png', min(CREDIT_AT, head_secs - 0.5), head_secs))   # the credit line enters at 2 s
        creds = credit_specs(credits, lines, starts, end, head_secs, strip, tmp)   # drawn now, laid after the lines as before
    groups = []                             # one per line: [(png, a, z)]; a reveal line is its word steps (B8)
    for i, (text, a, z, kw) in enumerate(lines):
        kw = clear_badge(text, kw, a, min(z, end), creds, tmp, skin)
        if i == reveal:
            groups.append(reveal_layers(text, kw, a, min(z, end), f'{tmp}/l{i}', skin))
        else:
            groups.append([(line_layer(text, f'{tmp}/l{i}.png', skin=skin, **kw), a, min(z, end))])
    line_paths = {g[0][0] for g in groups}
    for i in range(len(groups) - 1):       # a line leaves before the next arrives (the head and credit are not lines)
        zz = groups[i + 1][0][1]
        groups[i] = [(p, a, min(z, zz)) for p, a, z in groups[i]]
    pos_of = page_positions(groups, page) if page else {}
    for g in groups:
        layers.extend(g)
    for k, (a, z, _) in enumerate(SUBTITLES or []):
        layers.append((f'{tmp}/sub{k}.png', a, z))
    if strip and not show:                 # after the trim: the strip stays for the rest of the clip, fading in over 0.4 s
        if comp is None:                   # it hides under a card (advisor review, 14 Oct 2026): never card, frame line and strip stacked
            a0, segs = head_secs, []
            for i, (f, _, _, _) in enumerate(shots):
                if _ours(f):
                    z = starts[i]; a1 = starts[i + 1] if i + 1 < len(starts) else end
                    if z - a0 > 0.6: segs.append((a0, z))
                    a0 = a1
            if end - a0 > 0.6: segs.append((a0, end))
        else:
            segs = [(starts[comp], starts[comp + 1])]
        if apart and apart.get('strip'):   # the design pass's frame may replace it; laid back as drawn if it fails
            shutil.copy(f'{tmp}/strip.png', os.path.join(apart['dir'], 'strip.png'))
            kept.append(dict(what='strip', png=os.path.join(apart['dir'], 'strip.png'),
                             segs=[[round(a, 3), round(z, 3), 0.4] for a, z in segs]))
        else:
            for a, z in segs:
                layers.append((f'{tmp}/strip.png', a, z))
    for j, (photo, name, role, a, z, *opt) in enumerate(person or []):   # after the trim: the window overlaps the lines
        opt = opt[0] if opt else {}
        if not 0 <= a < z <= end:
            raise ValueError(f'person window {name} runs {a} to {z} s, outside the clip (0 to {end:.1f} s)')
        if apart and apart.get('person') and j == 0 and a == 0:   # on the cover: the kit's photo box, or this window laid back
            png = person_layer(photo, name, role, os.path.join(apart['dir'], 'person.png'), theme=theme,
                               focus=tuple(opt.get('focus', (0.5, 0.33))), credit=opt.get('credit'))
            kept.append(dict(what='person', png=png, segs=[[0.0, z, 0.2]], box=list(PERSON_BOX)))
            continue
        try:
            layers.append((person_layer(photo, name, role, f'{tmp}/p{j}.png', theme=theme, focus=tuple(opt.get('focus', (0.5, 0.33))),
                                        credit=opt.get('credit')), a, z))
        except (ValueError, OSError) as e:
            if not SOFT:
                raise
            import softgate as _SG               # templates never refuse: the Reel ships without the window (21 Nov)
            _SG.warn('person', f'{e}; the window is left out')
    for c in creds:                         # after the trim: credits overlap the lines
        layers.append((c['png'], c['a'], c['z']))
    if skin and SK.leak_layer(f'{tmp}/leak.png', skin):   # fantasy: a warm light leak over each cut
        for s0 in starts[1:]:
            if s0 + 0.35 < end:
                layers.append((f'{tmp}/leak.png', max(0.05, s0 - 0.3), s0 + 0.35))
    if apart:                               # what the design pass lays back: layer, its spans (a, z, fade in) and the clip end
        json.dump({'end': round(end, 3), 'head_secs': head_secs, 'starts': [round(x, 3) for x in starts], 'layers': kept},
                  open(os.path.join(apart['dir'], 'apart.json'), 'w'), ensure_ascii=False, indent=1)
    if facts_at:                            # voiced Reels: the fact row only while the voice says it (6 Dec 2026)
        layers = [(p_, *facts_at) if p_ == f'{tmp}/facts.png' else (p_, a_, z_) for p_, a_, z_ in layers]
        print('facts row: ' + ', '.join(f'{a_:.2f} to {z_:.2f} s' for p_, a_, z_ in layers if p_ == f'{tmp}/facts.png'),
              flush=True)
    ent = SK.entrance(skin) if skin else None
    args = ['ffmpeg', '-nostdin', '-y', '-v', 'error', '-i', f'{tmp}/cut.{ext}']
    for p, _, _ in layers:
        args += ['-loop', '1', '-t', f'{end:.2f}', '-i', p]
    fc = ['[0:v]setsar=1,fps=30[v0]']
    for i, (p, a, z) in enumerate(layers, 1):
        moving = bool(ent) and p in line_paths and a > 0 and (ent[0] or ent[1]) and p not in pos_of
        fd = 0.4 if strip and p == f'{tmp}/strip.png' else (round(ent[2] * 0.8, 2) if moving else 0.2)
        fin = f",fade=t=in:st={a:.2f}:d={fd}:alpha=1" if a > 0 else ''
        fout = f',fade=t=out:st={z - 0.2:.2f}:d=0.2:alpha=1' if z < end - 0.01 else ''
        if moving:                          # the kit's entrance: in from dx right and dy below, easing out over its duration
            u = f'min(1\\,max(0\\,(t-{a:.2f})/{ent[2]}))'
            pos = f"x='{ent[0]}*pow(1-{u}\\,3)':y='{ent[1]}*pow(1-{u}\\,3)':eval=frame"
        elif p in pos_of:                   # the storybook page carries the line (B8)
            pos = f"x='{pos_of[p][0]}':y='{pos_of[p][1]}':eval=frame"
        else:
            pos = '0:0'
        fc += [f'[{i}:v]format=rgba{fin}{fout}[l{i}]', f'[v{i - 1}][l{i}]overlay={pos}:shortest=1[v{i}]']
    fc.append(f'[v{len(layers)}]format=yuv420p[v]')
    body = f'{tmp}/body.{ext}'
    amap = ['-map', '0:a?'] + (['-c:a', 'aac'] if draft else ['-c:a', 'copy'])
    subprocess.run(args + ['-filter_complex', ';'.join(fc), '-map', '[v]'] + amap +
                   ['-c:v', 'libx264', '-pix_fmt', 'yuv420p'] + (DRAFT_ENC if draft else inter_enc())
                   + [body], check=True)
    lap('text')
    if track == 'bed':                     # no good stretch in the trailer: our own bed under the cut (6 Oct 2026)
        subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-i', body, '-map', '0:v', '-c:v', 'copy', '-an',
                        f'{tmp}/silent.{ext}'], check=True)
        body = f'{tmp}/silent.{ext}'
    elif track:
        body = _track(body, track, end, f'{tmp}/track.{ext}')
    if voice:
        body = _voice_over(body, voice, end, duck_db, f'{tmp}/voiced.{ext}')
    if skin and lines and _has_audio(body) and SKIN_STING:   # the kit's sting at the cut into the first line
        body = _sting(body, sonic.sting(skin, f'{tmp}/sting.wav'), lines[0][1], f'{tmp}/sting.{ext}', draft)
    lap('audio')
    if draft:                              # no end card, no bed: the draft is for checking the cut
        done = os.path.splitext(out)[0] + '-draft.mp4'
        shutil.move(body, done)
        shutil.rmtree(tmp, ignore_errors=True)
        return done, starts, end
    sound = sound or G.SOUNDS.get(label, 'neon')
    bed = None                             # clips with no sound rotate the everyday bed; the jingle stays
    if sound_fixed:                        # one flavour per Reel (opening jingle, 2 Dec 2026): outro's bed of `sound`
        pass
    elif sound == 'neon':
        bed = outro.evolving_bed(sonic.rotate(os.path.basename(out)), end)
    elif sound in sonic.EVERYDAY:              # a named everyday bed (the tribute's calm neon_c)
        bed = outro.evolving_bed(sound, end)
    done = outro.append(body, out, sound, bed=bed, accent=G.ACCENTS[theme], quiet=tribute,
                        enc=PROFILES[profile]['enc'] if profile else None)   # the one real encode (advisor, 14 Oct 2026)
    lap('outro')
    shutil.rmtree(tmp, ignore_errors=True)  # the temp renders filled the disk on 2 Oct
    print('render times', _record_times(os.path.basename(out), profile, stages))
    return done, starts, end
