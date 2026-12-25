"""Digital Lounge fast-lane card, Arabic.

The same 1600 x 900 frame as `fast.py`, media full bleed, mirrored right to
left: the chip sits bottom right on the media, the footer runs mark and
name right, source centre, date left. Indigo ground, azure chip and rule,
Dubai type, the play mark. No pink or magenta.

Dubai's licence forbids redistribution and this repo is public, so the
font is not in git. Unzip Mohammad's dubai.zip into FONTS before rendering.
"""
import math
import os
import subprocess
import tempfile
import zlib

from PIL import Image, ImageDraw, ImageFont
import fast

FONTS = os.environ.get('DUBAI_FONTS', '/root/fonts-private/dubai').rstrip('/') + '/'   # the render runner points it at its temp folder
MARK = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'digi-mark.jpg')


def hx(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


GROUND, AZURE, INDIGO = hx('#141332'), hx('#28B6F6'), hx('#5552E0')
INK, BODY = hx('#F4F3FF'), hx('#C9C8E6')
AR = dict(direction='rtl', language='ar')

#: The banner's wave lines, repeated faintly behind the footer. The theme
#: follows the story the way DXB-KNIGHT's accent does; the chip and rule
#: stay azure on every theme. Each entry: left colour, right colour,
#: wave frequency, amplitude, line spacing. No pink or magenta.
THEMES = {
    'cold':      (INDIGO, AZURE, 4.0, 34, 16),        # sci-fi, horror, hardware, business
    'stylized':  (INDIGO, hx('#A5A3FF'), 2.4, 46, 18),  # RPG, fantasy, anime, story-led
    'playful':   (AZURE, hx('#3DDCB4'), 9.0, 20, 14),   # platformers, party, sports
    'spectacle': (AZURE, hx('#FFB547'), 6.0, 40, 11),   # blockbusters, film and TV
    # Added 2 Oct 2026 with the vivid Reel look (Mohammad: "I like them all").
    'emerald':   (hx('#1FB59A'), hx('#B8E36A'), 5.0, 30, 15),  # general news, a change from blue
    'gold':      (hx('#D99A1E'), hx('#F5D06B'), 3.0, 38, 15),  # numbers and milestones (أرقام، إنجاز)
    'crimson':   (hx('#E5383B'), hx('#FFB547'), 7.0, 30, 13),  # breaking only (عاجل); red into amber, never pink
    # «الطريق إلى GTA VI» only (Mohammad, 11 Nov 2026: "Miami neon, sunset amber, azure, teal, violet, no pink"): wave
    # lines teal into a blue violet (the blend passes through azure, never magenta), the chip sunset amber.
    'gtavi':     (hx('#2EE6D6'), hx('#7C6CFF'), 5.5, 38, 12),
}
#: The source sits between the name and the date. Wider than this, the
#: Latin in brackets is dropped and the Arabic stands alone.
SOURCE_MAX = 620

#: How far the lines rise out of the ground: subtle, the type sits on top.
STRENGTH = 0.45

#: The agreed picks, then the alternatives used only when Mohammad asks.
PICKS = ('عاجل', 'جديد', 'رسمي', 'تقرير', 'تسريب', 'شائعة', 'نظرة أولى',
         'متوفر الآن', 'تأجيل', 'السعر', 'انطباعات')
#: Chip for kind:evergreen pieces (Mohammad, 9 Nov 2026, after the Elden Ring Arabic-support comment 'من زمان تدعم'): an evergreen piece never wears
#: جديد, رسمي or متوفر الآن. دليل (a guide) and, for Arabic-support stories, the country-style plate بالعربية.
EVERGREEN = ('دليل',)
#: The kind-of-news words added on 25 Dec 2026 (certainty.py): the chip's word is the kind, its colour how sure it is.
KIND_PICKS = ('موعد الإصدار', 'تحديث', 'أرقام', 'حوار', 'التقييمات', 'فعالية', 'في مثل هذا اليوم', 'رأي')
ALTERNATIVES = ('الآن', 'وصل للتو', 'حسب تقارير', 'إشاعة', 'أول نظرة',
                'متاح الآن', 'صدر', 'مؤجل', 'سعر', 'تجربة')

#: Card-lane chips (CLAUDE.md, 26 Sep 2026), for reference: not enforced by fast_ar. التقييمات is the review-scores chip
#: (adv-20261104-review-scores-template, 4 Nov 2026: the studio picked التقييمات over مراجعات, the card set's agreed pick).
CARD_PICKS = ('نظرة أولى', 'رأي', 'حوار', 'تحليل', 'أرقام', 'إنجاز', 'التقييمات', 'تحديث', 'فعالية', 'ملخص', 'مقارنة')

#: A regional story names its country, never "the Gulf".
COUNTRIES = ('الإمارات', 'السعودية', 'قطر', 'الكويت', 'البحرين', 'عُمان',
             'مصر', 'الأردن', 'المغرب', 'العراق', 'لبنان', 'تونس', 'الجزائر',
             'بالعربية')   # Arabic-support stories (advisor, 14 Oct 2026): same plate and placement as a country chip

MONTHS = ('يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو',
          'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر')
_EN = ('jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct',
       'nov', 'dec')


def arabic_date(date):
    """'26 Sep 2026' -> '26 سبتمبر 2026'. Western digits, as Gulf outlets use."""
    import re as _re
    m = _re.fullmatch(r'\s*(\d{4})-(\d{2})-(\d{2})(?:[T ].*)?', str(date))
    if m:                                    # «2026-12-16» from a slip (16 Dec 2026: Guardians and Squadron 42 crashed on it)
        return f'{int(m.group(3))} {MONTHS[int(m.group(2)) - 1]} {m.group(1)}'
    parts = date.split()
    if len(parts) == 2:                      # «14 Dec» from a slip (14 Dec 2026: the Xbox render crashed on it)
        import datetime as _dt
        parts.append(str(_dt.datetime.now(_dt.timezone(_dt.timedelta(hours=4))).year))
    day, month, year = parts[:3]
    return f'{int(day)} {MONTHS[_EN.index(month[:3].lower())]} {year}'


def F(weight, size):
    path = f'{FONTS}Dubai-{weight}.ttf'
    if not os.path.exists(path):
        raise FileNotFoundError(
            f'{path} is missing. Ask Mohammad to upload dubai.zip and unzip it '
            f'into {FONTS} (the font is not kept in the repo).')
    return ImageFont.truetype(path, size)


def _chip(d, text, x_right, fill, ink):
    f = F('Bold', 44)
    w = d.textlength(text, font=f, **AR)
    bw, bh = w + 56, 66
    x0, y0 = x_right - bw, fast.MH - 34 - bh
    d.rounded_rectangle([x0, y0, x_right, y0 + bh], radius=10, fill=fill)
    d.text((x_right - 28, y0 + bh / 2 + 2), text, font=f, fill=ink, anchor='rm', **AR)
    return x0


def _chips(d, label, country, fill=None):
    x = fast.W - fast.M
    if label:
        x = _chip(d, label, x, fill or AZURE, GROUND) - 16
    if country:
        _chip(d, country, x, INDIGO, INK)


def _waves(w, h, theme, seed, t=0.0):
    """Footer-sized cut of the banner lines. `seed` shifts the phase so no
    two cards share exactly the same footer; `t` in [0, 1) drifts it, and
    both terms move by whole turns so t = 1 lands back on t = 0."""
    left, right, freq, amp, gap = THEMES[theme]
    k = 3
    big = Image.new('RGB', (w * k, h * k), GROUND)
    d = ImageDraw.Draw(big)
    ph = (seed % 628) / 100
    turn = 2 * math.pi * t
    for j in range(-4, h // gap + 5):
        pts = []
        for x in range(0, w * k + 24, 12):
            u = x / (w * k)
            y = (j * gap + amp * math.sin(u * freq + j * 0.22 + ph + turn)
                 + amp * 0.5 * math.sin(u * freq * 2.3 + ph * 1.7 - 2 * turn)) * k
            pts.append((x, y))
        for a, b in zip(pts, pts[1:]):
            u = a[0] / (w * k)
            c = tuple(int(left[i] + (right[i] - left[i]) * u) for i in range(3))
            c = tuple(int(GROUND[i] + (c[i] - GROUND[i]) * STRENGTH) for i in range(3))
            d.line((a, b), fill=c, width=2 * k)
    return big.resize((w, h), Image.LANCZOS)


def _footer(im, source, date, theme, seed, t=0.0):
    W, H, M, MH, RULE = fast.W, fast.H, fast.M, fast.MH, fast.RULE
    im.paste(_waves(W, H - MH - RULE, theme, seed, t), (0, MH + RULE))
    d = ImageDraw.Draw(im)
    d.rectangle([0, MH, W, MH + RULE], fill=AZURE)
    base = MH + RULE + 62
    size = 60
    mark = Image.open(MARK).convert('RGB').resize((size * 4, size * 4), Image.LANCZOS)
    mask = Image.new('L', mark.size, 0)
    ImageDraw.Draw(mask).ellipse((0, 0, mark.width - 1, mark.height - 1), fill=255)
    mark, mask = mark.resize((size, size), Image.LANCZOS), mask.resize((size, size), Image.LANCZOS)
    im.paste(mark, (W - M - size, base - size // 2), mask)
    d = ImageDraw.Draw(im)
    d.text((W - M - size - 18, base), 'ديجيتال لاونج', font=F('Bold', 42),
           fill=INK, anchor='rm', **AR)
    f = F('Medium', 36)
    if d.textlength(source, font=f, **AR) > SOURCE_MAX and '(' in source:
        source = source.split('(')[0].strip()      # no room for both forms
    d.text((W / 2, base), source, font=f, fill=BODY, anchor='mm', **AR)
    d.text((M, base), arabic_date(date), font=F('Medium', 36), fill=BODY, anchor='lm', **AR)


#: Arabic subtitles on video cards: Dubai Bold on a dark band, centred low
#: on the media, above the chip row. Long lines wrap to two.
SUB_SIZE, SUB_MAX_W, SUB_BOTTOM = 50, 1300, fast.MH - 132


def _wrap(d, text, f):
    words, lines, cur = text.split(), [], ''
    for w in words:
        trial = (cur + ' ' + w).strip()
        if cur and d.textlength(trial, font=f, **AR) > SUB_MAX_W:
            lines.append(cur); cur = w
        else:
            cur = trial
    return lines + [cur] if cur else lines


def _subtitle_png(text, path, bottom=None):
    W, H = fast.W, fast.H
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = F('Bold', SUB_SIZE)
    lines = _wrap(d, text, f)
    step = int(SUB_SIZE * 1.45)
    y = (bottom or SUB_BOTTOM) - step * len(lines)
    for line in lines:
        w = d.textlength(line, font=f, **AR)
        d.rounded_rectangle([(W - w) / 2 - 22, y - 4, (W + w) / 2 + 22, y + step - 2],
                            radius=10, fill=GROUND + (205,))
        d.text((W / 2, y + step / 2 - 2), line, font=f, fill=INK, anchor='mm', **AR)
        y += step
    im.save(path)
    return path


def fast_ar(media, date, source, out, label=None, country=None, theme='cold',
            crop=False, video=None, clip_start=0, clip_seconds=8, audio=True,
            animate=0, subtitles=(), sub_bottom=None, chip_fill=None):
    """`chip_fill`: the label chip's colour (certainty.py), azure without it. `date` in the English form ('26 Sep 2026'); `source` in both forms,
    'فاميتسو (Famitsu)', which falls back to the Arabic when too wide; `theme` one of THEMES, chosen per story
    like DXB-KNIGHT's accent. `animate=6` writes a still card whose footer
    lines drift, as a seamless 6 second MP4 loop. `subtitles` is a list of
    (start, end, arabic_text) in seconds of the output video; raise
    `sub_bottom` (pixels from the top) when the clip has its own subtitles."""
    if theme not in THEMES:
        raise ValueError(f'theme is one of {", ".join(THEMES)}')
    seed = zlib.crc32(os.path.basename(out).encode())
    if animate:
        if video:
            raise ValueError('animate is for still cards; a clip already moves')
        return _animated(media, date, source, out, label, country, theme, crop,
                         seed, animate, chip_fill)
    if label and label not in PICKS + ALTERNATIVES + EVERGREEN + KIND_PICKS:
        raise ValueError(f'"{label}" is not an Arabic fast chip: {"، ".join(PICKS)}')
    if country and country not in COUNTRIES:
        raise ValueError(f'"{country}" is not a country chip: {"، ".join(COUNTRIES)}')
    if subtitles and not video:
        raise ValueError('subtitles need a video card')
    tmp = tempfile.mkdtemp(prefix='dlsubs-')
    timed = [(_subtitle_png(t, os.path.join(tmp, f'sub{i}.png'), sub_bottom), st, en)
             for i, (st, en, t) in enumerate(subtitles)]
    return fast.compose(media, out, GROUND,
                        lambda im: _footer(im, source, date, theme, seed),
                        lambda d: _chips(d, label, country, chip_fill),
                        crop, video, clip_start, clip_seconds, audio, timed)


def _animated(media, date, source, out, label, country, theme, crop, seed, seconds,
              chip_fill=None, fps=30):
    if not out.lower().endswith('.mp4'):
        raise ValueError('an animated card must be written to a .mp4 path')
    W, H = fast.W, fast.H
    base = Image.new('RGB', (W, H), GROUND)
    base.paste(fast._still(media, (0, 0, 0), crop), (0, 0))
    _chips(ImageDraw.Draw(base), label, country, chip_fill)
    n = int(seconds * fps)
    cmd = ['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
           '-s', f'{W}x{H}', '-r', str(fps), '-i', '-', '-c:v', 'libx264',
           '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p',
           '-movflags', '+faststart', out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    for f in range(n):
        frame = base.copy()
        _footer(frame, source, date, theme, seed, f / n)
        p.stdin.write(frame.tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise RuntimeError(f'ffmpeg failed:\n{p.stderr.read().decode()[-1200:]}')
    return out
