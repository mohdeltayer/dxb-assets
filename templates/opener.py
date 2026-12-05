"""The opening card of the new default layout (Mohammad, 1 Dec 2026; sample stage, the job opts in with "opener").

About 2 s, full screen 9:16, joined ahead of the finished Reel: it says what the news IS in large type, the news kind
(«عرض جديد»، «موعد الإصدار»، «تحديث مجاني»، «تأجيل»، «متوفر الآن»، «تقرير») over the game's name, on a frame of the news
itself (the Reel's first footage shot: the new trailer or the item the story is about), cropped 9:16 to its subject.
This first frame is the grid cover. The crop checks (half face, cut text, subject) apply here only: the Reel after it
shows the trailer at 16:9, uncropped.

Sound: the trailer's own sound from the two seconds before the Reel's track starts, so the sound runs on into the Reel;
when the track starts under 2 s in, the opening shot's own sound, faded in. Encoded to the Reel's own settings and
joined with the concat demuxer (no re-encode of the Reel).

Job key: "opener": true, or {"text": "<kind words>", "game": "<name>", "secs": 2.0, "focus": 0.5}.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

SECS = 2.5             # the opening, the length of its jingle (Mohammad, 5 Dec 2026: 2 to 3 s)
FREE = ('مجاني', 'مجانًا', 'مجانا')


def kind_text(job):
    """The news kind in a few words, from the label and the story kind."""
    label = str(job.get('label') or '')
    kind = str(job.get('kind_news') or '').lower()
    text = ' '.join(str(job.get(k) or '') for k in ('headline', 'spoken'))
    tpl = str(job.get('template') or '')
    kinds = {str(job.get(k) or '').lower() for k in ('kind', 'kind_news')}
    if label == 'حوار':                              # the interview chip; the card says «مقابلة» (Mohammad, 2 Dec 2026)
        return 'مقابلة'
    if label in ('متوفر الآن', 'تأجيل', 'تقرير', 'تسريب', 'شائعة', 'التقييمات', 'في مثل هذا اليوم', 'عاجل'):
        return label
    if tpl == 'reviewscores' or 'reviews' in kinds:   # the new layout on every template (2 Dec 2026)
        return 'التقييمات'
    if tpl == 'numbers' or label in ('أرقام', 'إحصائيات') or kinds & {'sales', 'results', 'numbers', 'famitsu', 'players',
                                                                        'charts', 'record', 'records', 'milestone'}:
        return 'أرقام'
    if tpl in ('people', 'quote') or kinds & {'interview', 'quote', 'cast'}:
        return 'مقابلة' if kinds & {'interview', 'quote'} or tpl == 'quote' else (label or 'خبر جديد')
    if tpl == 'list' or kinds & {'recap', 'list', 'weekly', 'leaving', 'awards', 'roundup'}:
        return 'قائمة'
    if kind in ('delay',):
        return 'تأجيل'
    if kind in ('release', 'launch', 'out_now'):
        return 'متوفر الآن'
    if kind in ('date',):
        return 'موعد الإصدار'
    if kind in ('update', 'dlc', 'expansion', 'season'):
        return 'تحديث مجاني' if any(w in text for w in FREE) else 'تحديث جديد'
    if kind in ('reveal', 'trailer', 'teaser', 'announcement'):
        return 'عرض جديد'
    if kind in ('free',):
        return 'مجانًا'
    return label or 'خبر جديد'


REPORT_LABELS = ('تقرير', 'شائعة', 'تسريب')
STATS_KINDS = ('sales', 'results', 'numbers', 'famitsu', 'record', 'records', 'milestone', 'players', 'charts')
DIGEST_KINDS = ('recap', 'list', 'weekly', 'leaving', 'awards', 'roundup', 'digest')
LAUNCH_KINDS = ('release', 'launch', 'out_now', 'date', 'reveal', 'trailer', 'teaser')
REGIONAL_KINDS = ('arabic', 'regional', 'guide')


def flavour(job):
    """The sonic.py flavour for the opening jingle and the end card (Mohammad, 2 Dec 2026), the same four-note motif in
    every one: عاجل breaking; تقرير / شائعة / تسريب the calm neon_c, so a report never sounds like a confirmed launch;
    retro and on-this-day retro; regional and Arabic-support guides hijaz; numbers, sales, Famitsu and records stats;
    recaps and lists digest; out now, release date, new trailer and reveal launch; رسمي, updates and anything unmapped
    the everyday neon."""
    label = str(job.get('label') or '')
    kinds = {str(job.get(k) or '').lower() for k in ('kind', 'kind_news')}
    tpl = str(job.get('template') or '')
    if label == 'عاجل' or 'breaking' in kinds or job.get('profile') == 'breaking':
        return 'breaking'
    if label in REPORT_LABELS or job.get('tribute'):   # a tribute opens as calmly as it ends
        return 'neon_c'
    if label == 'في مثل هذا اليوم' or tpl == 'retro' or job.get('sound') == 'retro' or kinds & {'retro', 'anniversary'}:
        return 'retro'
    if label == 'بالعربية' or job.get('arabic') or kinds & set(REGIONAL_KINDS):
        return 'hijaz'
    if label in ('أرقام', 'إحصائيات', 'إنجاز', 'التقييمات') or tpl in ('numbers', 'reviewscores') or \
            kinds & set(STATS_KINDS):
        return 'stats'
    if tpl == 'list' or kinds & set(DIGEST_KINDS):
        return 'digest'
    if label in ('متوفر الآن', 'متاح الآن', 'صدر') or kinds & set(LAUNCH_KINDS) or \
            kind_text(job) in ('متوفر الآن', 'موعد الإصدار', 'عرض جديد'):
        return 'launch'
    return 'neon'


def jingle_wav(style, secs, tmp):
    """The flavour's jingle cut to the card's length with a short fade, so it ends with the card."""
    import sonic
    full = os.path.join(tmp, f'jingle-{style}.wav')
    sonic.jingle(style, full)
    cut = os.path.join(tmp, f'jingle-{style}-{secs:.2f}.wav')
    subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-i', full, '-t', f'{secs:.3f}',
                    '-af', f'afade=t=out:st={max(0.0, secs - 0.3):.3f}:d=0.3', cut], check=True)
    return cut


def game_text(job):
    return str(job.get('game_short') or job.get('game') or '').strip()


def _focus(job, sh, opt):
    if isinstance(opt.get('focus'), (int, float)):
        return float(opt['focus'])
    f = sh[3] if len(sh) > 3 else None
    if isinstance(f, (int, float)):
        return float(f)
    if isinstance(f, list) and f and isinstance(f[0], (list, tuple)) and len(f[0]) > 1:
        return float(f[0][1])
    try:                                          # the crop aims at the subject (the crop checks apply here)
        import reel
        k = reel.autofocus(sh[0], float(sh[1] or 0), SECS)
        if k:
            return float(k[0][1])
    except Exception:                             # noqa: BLE001
        pass
    return 0.5


MONTHS = 'يناير|فبراير|مارس|أبريل|مايو|يونيو|يوليو|أغسطس|سبتمبر|أكتوبر|نوفمبر|ديسمبر'
SIZES = {'kind': (132, 120, 108, 96, 86), 'game': (80, 74, 68, 62, 56, 50, 44, 40, 36), 'fact': (62, 58, 54, 50, 46), 'src': (34, 32, 30)}
HOOK_SIZE = 84          # the cover hook's one fixed size (Mohammad, 4 Dec 2026: type never shrinks or grows to fit);
                        # two lines, then three at the same size; a hook that needs more gives way to the headline
HOOK_SIZES = (HOOK_SIZE,)
HOOK_3 = ()            # two lines at most (4 Dec 2026, 5)
HOOK_LAST = (86, 78, 70, 64, 60)   # only when neither hook nor headline fits three lines at HOOK_SIZE: never no cover
HOOK_GAP = 14                                  # between the hook's two lines
SRC_Y = 1466                  # the source line's baseline, just above the safe floor (1480)
STEP = {'kind': 34, 'game': 22, 'fact': 26, 'hook0': HOOK_GAP, 'hook1': HOOK_GAP, 'hook2': 30, 'plat': 30}   # gap under each row
LUMA_OK, BUSY_OK, LUMA_SWAP = 150, 62, 190    # behind the text: mean luma and its spread; over LUMA_SWAP try another frame
LUMA_DARK = 28                                # a frame darker than this (a black scene, a fade) is not the cover: try another


def readable(mean, spread):
    """The text reads on the frame with its own shadow alone: not too bright or busy behind it, not black."""
    return LUMA_DARK <= mean <= LUMA_OK and spread <= BUSY_OK + 10


def game_line(job, opt):
    """«للعبة X» / «من X»: the game row always opens on an Arabic word."""
    g = opt.get('game') or game_text(job)
    if not g:
        return ''
    if re.match(r'[\u0600-\u06FF]', g):
        return g
    return ('من ' if kind_text(job) in ('عرض جديد',) else 'للعبة ') + g


def fact_line(job, opt):
    """The key fact under the game: the job's own, else a date from the headline or the story for date, delay, update
    and out-now news; '' when there is none."""
    if opt.get('fact') is not None:
        return str(opt['fact'])
    text = ' '.join(str(job.get(k) or '') for k in ('headline', 'spoken')).replace('\n', ' ')
    m = re.search(r'(?:في|يوم)\s+(\d{1,2}\s+(?:' + MONTHS + r')(?:\s+20\d\d)?)', text)
    if m and kind_text(job) not in ('تقرير', 'عرض جديد'):
        return 'في ' + m.group(1)
    return ''


def source_line(job):
    src = re.split('[،\n]', str(job.get('source') or ''))[0].strip()
    src = re.sub(r'^(?:المصدر|موقع|مجلة)\s*:?\s*', '', src)
    return f'المصدر: {src}' if src else ''


def layout(rows):
    """Baselines bottom-up from the source line: [(key, text, y)]."""
    order = [k for k in ('hook0', 'hook1', 'hook2', 'plat', 'kind', 'game', 'fact', 'src') if rows.get(k)]
    out, y = [], SRC_Y
    for k in reversed(order):
        if out:
            y -= STEP.get(k, 24) + rows[out[-1][0]][1]
        out.append((k, rows[k][0], y))
    return list(reversed(out))


CHIP_GAP = 34           # between the news chip and the hook's first line (top of the letters)
DESCENT = 0.32          # the hook's letter tails below the baseline, as a share of its size
PLAT_GAP = 0.5          # clear space between the tails and the platform chips: half the hook's size (20:30 Dubai, 1)


def layout_top(rows):
    """The cover, top down (Mohammad, 4 Dec 2026, 20:30 Dubai, 1 and 3): the hook in the upper half straight under the news
    chip, the platform chips directly under it with at least half a line of clear space below the letter tails.
    Returns [(key, text, y)]: a hook line's y is its baseline, the chip row's y is its bottom."""
    import reel
    chip_bottom = reel.HEAD_TOP + 75
    out, y = [], chip_bottom + CHIP_GAP
    hooks = [k for k in ('hook0', 'hook1', 'hook2') if rows.get(k)]
    for n, k in enumerate(hooks):
        t, sz = rows[k][0], rows[k][1]
        y += sz if n == 0 else sz + HOOK_GAP
        out.append((k, t, y))
    if rows.get('plat'):
        sz = rows[hooks[-1]][1] if hooks else 0
        top = y + round(sz * (DESCENT + PLAT_GAP))
        out.append(('plat', '', top + rows['plat'][1]))
    return out


SPREAD = 8              # cover candidates spread over each footage file (4 Dec 2026 evening)
HOOK_WORDS = 6          # the cover is a hook, never the news sentence: about six words, two lines (Mohammad, 4 Dec 2026)
CONNECT = {'و', 'في', 'على', 'إلى', 'من', 'عن', 'مع', 'بعد', 'قبل', 'أن', 'إن', 'التي', 'الذي', 'لـ', 'ب', 'عبر', 'حتى', 'منذ'}


def short_hook(text, most=HOOK_WORDS):
    """`text` cut to a hook of about `most` words: a news label («رسمي:») dropped, cut at a comma or colon inside the
    first most+1 words when there is one, else after the word `most`, never inside a Latin name and never on a
    connector (و، في، على...). Text already short comes back as it is."""
    t = ' '.join(str(text).replace('\n', ' ').split())
    t = re.sub(r'^[\u0621-\u064A]+\s*:\s*', '', t)          # «رسمي: ...» / «تقرير: ...»: the chip says it
    if re.match(r'[A-Za-z&]', t):                             # a line opens on an Arabic word: «لعبة» before a game name,
        t = 'لعبة ' + t                                       # never before a number (STALKER 2, 4 Dec: «لعبة 270 مليون»)
    w = t.split()
    if len(w) <= most + 1:
        return t
    latin = lambda x: bool(re.match(r'[A-Za-z0-9&]', x))
    for k in range(min(len(w), most + 1), 2, -1):                 # a clause boundary first
        if re.search(r'[،:؛,]$', w[k - 1]) and not latin(w[k - 1]):   # never the colon inside a Latin name
            return ' '.join(w[:k]).rstrip('،:؛,')
    for k in range(min(len(w) - 1, most + 3), 2, -1):           # then a phrase end: before a connector or a date
        if (w[k] in CONNECT or re.match(r'\d', w[k])) and w[k - 1] not in CONNECT and not latin(w[k - 1]) \
                and not w[k - 1].endswith('ـ') and w[k - 1] not in ('لعبة', 'للعبة', 'بلعبة', 'سلسلة', 'لسلسلة'):
            if any(not latin(x) for x in w[1:k]) and k >= 4:
                return ' '.join(w[:k]).rstrip('،:؛,.')
    k = most
    while k < len(w) and k < most + 4 and latin(w[k]) and latin(w[k - 1]):   # finish a Latin name
        k += 1
    while k > 3 and (w[k - 1] in CONNECT or w[k - 1].endswith('ـ')):
        k -= 1
    return ' '.join(w[:k]).rstrip('،:؛,.')


def hook_text(job, opt):
    """The opening card's large line (Mohammad, 3 Dec 2026): a free hook sentence from the story (the opener's "hook",
    the slip's hook as job["opener_hook"], a string job["hook"]), else the headline, cut to a hook of about six words
    (4 Dec 2026: the full news goes in the lines under the trailer, never on the cover). The news kind is only in the chip."""
    digit_first = None
    for v in (opt.get('hook'), job.get('opener_hook'), job.get('hook') if isinstance(job.get('hook'), str) else None,
              job.get('headline')):
        if v and str(v).strip():
            if re.match(r'[0-9]', str(v).strip()):  # a hook opening on a number cannot open a right-to-left line
                digit_first = digit_first or str(v).strip()
                continue
            v = re.sub(r'(^|\s)لـ\s*(?=[A-Za-z])', r'\1للعبة ', str(v))   # «لـ Marvel's» flips at a line end (5 Dec 2026)
            h = short_hook(v)
            g = str(job.get('game_short') or game_text(job) or '').strip()
            if g and g.lower() in str(v).lower() and g.lower() not in h.lower() and len(str(v).split()) <= HOOK_WORDS + 3:
                h = ' '.join(str(v).split())    # the cut would drop the game's name: the whole hook, if it fits two lines
            if h != ' '.join(str(v).split()):
                print(f'opener: hook cut to «{h}» (from «{" ".join(str(v).split())[:90]}»)', flush=True)
            return h
    g = str(job.get('game_short') or game_text(job) or '').strip()
    if digit_first and g:                       # every source opens on a number: the game's name leads it (4 Dec 2026)
        t = re.sub(r'\s+(?:في|على|لـ|ل)\s*(?:لعبة\s+)?' + re.escape(g) + r'\s*$', '', ' '.join(digit_first.split()), flags=re.I)
        h = f'لعبة {g}: {t}'
        print(f'opener: hook «{digit_first[:60]}» opens on a number; set as «{h}»', flush=True)
        return h
    return kind_text(job)


def hook_lines(text, probe, room):
    """(lines, size): the hook in two lines at most at the largest size that fits, each line opening on an Arabic word
    (a Latin word or digit at a line start pulls the word before it down); a break the story set is kept. At the
    smallest size a third line is allowed rather than no card."""
    import reel
    A, G = reel.A, reel.G
    latin = lambda w: bool(re.match(r'[A-Za-z0-9(«"]', w.lstrip('«"')))
    def attempt(sz, most):
        f = A.F('Bold', sz)
        if '\n' in text:
            lines = [ln.split() for ln in text.split('\n') if ln.strip()]
        else:
            lines = [ln.split() for ln in G._wrap(probe, text, f, room)]
        for i in range(1, len(lines)):
            while lines[i] and latin(lines[i][0]) and len(lines[i - 1]) > 1:
                lines[i].insert(0, lines[i - 1].pop())
        out = [' '.join(x) for x in lines if x]
        if len(out) <= most and all(probe.textlength(x, font=f, **G.AR) <= room for x in out):
            return out
        return None
    for t in ([text, ' '.join(text.split())] if '\n' in text else [text]):   # the story's break first, then re-wrapped
        text = t
        for sz in HOOK_SIZES:
            out = attempt(sz, 2)
            if out:
                return out, sz
        for sz in HOOK_3:
            out = attempt(sz, 3)
            if out:
                return out, sz
    raise ValueError(f'opener: the hook «{text}» does not fit {3 if HOOK_3 else 2} lines at {(HOOK_3 or HOOK_SIZES)[-1]} px; shorten it')


def hook_lines_last(text, probe, room):
    """The last resort for a cover with neither hook nor headline fitting at HOOK_SIZE: the old steps down."""
    global HOOK_SIZES, HOOK_3
    keep = HOOK_SIZES, HOOK_3
    HOOK_SIZES, HOOK_3 = HOOK_LAST, HOOK_LAST
    try:
        return hook_lines(text, probe, room)
    finally:
        HOOK_SIZES, HOOK_3 = keep


def card_png(job, opt, path, strength=1.0):
    """The text layer straight on the picture: the kind line large in the theme accent, the game and the key fact in
    ink, the source in body grey, the azure chip and the play mark at the top; a soft shadow under each row and a light
    gradient behind the block only. Everything inside the 3:4 grid window and clear of the Reels icon corner.
    Returns (path, text box) for the contrast check."""
    from PIL import Image, ImageDraw, ImageFilter
    import reel
    A, G = reel.A, reel.G                 # fast_ar (fonts, palette) and ig_ar (safe zone, accents, shaping)
    W, H, L, R = reel.W, reel.H, reel.L, reel.R
    room = W - L - R
    theme = job.get('theme') or 'cold'
    probe = ImageDraw.Draw(Image.new('L', (W, H)))
    hook = hook_text(job, opt)
    try:
        hook_lines(hook, probe, room)
    except ValueError:                              # a «Name: Subtitle» title too wide: its short form (Dragon Quest
        for m in re.finditer(r"[A-Za-z][A-Za-z0-9&'’.\-!? ]*:\s+[A-Za-z0-9&][A-Za-z0-9&'’.\-!? ]*", hook):   # Monsters,
            head_, tail_ = [x.strip() for x in m.group(0).split(':', 1)]   # 5 Dec 2026: no cover at all)
            for short in (job.get('game_short'), head_, tail_):
                if not short:
                    continue
                cand = hook.replace(m.group(0), str(short))
                try:
                    hook_lines(cand, probe, room)
                    print(f'opener: the long title takes its short form: «{cand}»', flush=True)
                    hook = cand
                    break
                except ValueError:
                    continue
            break
    for most in (HOOK_WORDS - 1, HOOK_WORDS - 2):  # too long for two lines: a shorter cut first, never the whole headline
        try:
            hook_lines(hook, probe, room)
            break
        except ValueError:
            shorter = short_hook(hook, most)
            if shorter == hook:
                break
            print(f'opener: hook too long for two lines; cut to «{shorter}»', flush=True)
            hook = shorter
    try:
        hl, hsz = hook_lines(hook, probe, room)
    except ValueError as e:                         # a hook that cannot fit: the headline (it fits the same width)
        if not job.get('headline') or hook == str(job['headline']).strip():
            hl, hsz = hook_lines_last(hook, probe, room)
            print(f'opener: {e}; set at {hsz} px (write it shorter)', flush=True)
        else:
            print(f'opener: {e}; the headline takes its place', flush=True)
            short_h, hook = hook, str(job['headline']).strip()
            try:
                hl, hsz = hook_lines(hook, probe, room)
            except ValueError:
                try:                                # the shorter hook a size down before the long headline (Dragon
                    hl, hsz = hook_lines_last(short_h, probe, room)   # Quest Monsters, 5 Dec 2026: no cover at all)
                    hook = short_h
                    print(f'opener: the headline does not fit either; the hook set at {hsz} px', flush=True)
                except ValueError:
                    hl, hsz = hook_lines_last(hook, probe, room)
                    print(f'opener: the headline does not fit three lines at {HOOK_SIZE} px either; set at {hsz} px', flush=True)
    try:                                            # a hook line opening on a Latin word or digit: the headline
        reel.rtl_starts(hl, 'opener')              # (Marathon, 3 Dec 2026: «Marathon مجانية للجميع» left no card)
    except ValueError as e:
        if not job.get('headline') or hook == str(job['headline']).strip():
            raise
        print(f'opener: {e}; the headline takes its place', flush=True)
        hook = str(job['headline']).strip()
        try:
            hl, hsz = hook_lines(hook, probe, room)
        except ValueError:
            hl, hsz = hook_lines_last(hook, probe, room)
            print(f'opener: the headline does not fit three lines at {HOOK_SIZE} px either; set at {hsz} px', flush=True)
    g = game_text(job)                              # the hook exactly as the story supplies it, nothing joined to it
    if g and g.lower() not in hook.lower() and (job.get('game') or '').lower() not in hook.lower():   # (Mohammad, 3 Dec)
        print(f'opener: the hook does not name the game ({g}); shown as supplied', flush=True)
    texts = {}                                      # no source line on the cover (Mohammad, 4 Dec 2026, 20:30 Dubai, 4):
    reel.rtl_starts(hl, 'opener')                   # it stays inside the Reel during the clip
    rows = {f'hook{i}': (t, hsz, 'Bold') for i, t in enumerate(hl[:3])}
    import platchips as PC                          # platform chips under the hook (Mohammad, 4 Dec 2026): from the job's
    plats = PC.cover(PC.names(job))                 # "platforms" only, never guessed; four at most, one row (20:30 Dubai, 2)
    if plats and PC.fits(plats, room):
        rows['plat'] = ('', PC.row_height(plats), 'chips')
    for k, t in texts.items():
        if not t:
            continue
        w8 = 'Medium' if k == 'src' else 'Bold'
        for sz in SIZES[k]:
            if probe.textlength(t, font=A.F(w8, sz), **G.AR) <= room:
                rows[k] = (t, sz, w8)
                break
        else:
            if k == 'game':                         # never costs the card: the hook or the headline names the game
                print(f'opener: the game line «{t}» does not fit at {SIZES[k][-1]} px; left out', flush=True)
                continue
            raise ValueError(f'opener: «{t}» does not fit the safe zone at {SIZES[k][-1]} px; shorten it')
    placed = layout_top(rows)
    top = placed[0][2] - rows[placed[0][0]][1] - 30
    acc = G.ACCENTS.get(theme, A.AZURE)
    col = {'kind': acc, 'hook0': acc, 'hook1': acc, 'hook2': acc, 'game': A.INK, 'fact': A.INK, 'src': A.BODY}
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    grad = Image.new('L', (W, H), 0)                        # a light gradient behind the block only, never a band
    gd = ImageDraw.Draw(grad)
    g0, g1 = top - 160, G.SAFE_BOTTOM + 40
    peak = 0                                       # no band or dimmed strip behind the cover text (Mohammad, 4 Dec 2026, 6):
                                                   # the letters' own soft shadow only; a frame that does not read is replaced
    for y in range(max(0, g0), min(H, g1)):
        gd.line((0, y, W, y), fill=int(peak * min(1.0, (y - g0) / max(1, top - g0 + 60))))
    shade = Image.new('RGBA', (W, H), (0, 0, 0, 255)); shade.putalpha(grad); im.alpha_composite(shade)
    mask = Image.new('L', (W, H), 0)
    md = ImageDraw.Draw(mask)
    for k, t, y in placed:
        if k != 'plat':
            md.text((W - R, y), t, font=A.F(rows[k][2], rows[k][1]), anchor='rs', fill=255, **G.AR)
    strength = 1.0                                 # one soft shadow on the letters, as agreed on 1 Dec 2026
    soft = mask.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(int(10 + 6 * strength)))
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 255)); sh.putalpha(soft.point(lambda v: int(min(255, v * (0.8 + 0.4 * strength)))))
    im.alpha_composite(sh)
    d = ImageDraw.Draw(im)
    for k, t, y in placed:
        if k == 'plat':
            PC.draw(d, plats, W - R, y)
            continue
        d.text((W - R, y), t, font=A.F(rows[k][2], rows[k][1]), anchor='rs', fill=col[k] + (255,), **G.AR)
    label = str(job.get('label') or '')
    if label:                                              # the news kind lives in the chip only (3 Dec 2026)
        G._chip(d, label, W - R, reel.HEAD_TOP + 75, acc, A.GROUND, size=reel.CHIP_SIZE)   # the body's chip colour (4 Dec)
    m = Image.open(reel.mark_layer(path + '.mark.png')).convert('RGBA')
    im.alpha_composite(m)
    reel.grid_corner_clear(im, 'opener')
    if placed[-1][2] > reel.GRID_TOP + W * 4 // 3 or top < reel.GRID_TOP:
        raise ValueError('opener: text outside the 3:4 grid window')
    im.save(path)
    return path, (L, top, W - R, placed[-1][2] + 20)


MOTION_FPS = 8
MOTION_CUT = 26.0        # mean absolute change between two frames 1/8 s apart (0-255, at 96x54) that reads as a cut
MOTION_FLASH = 30.0      # a jump in mean brightness that reads as a flash
MOTION_FAST = 8.0        # average change above this: shaking or a fast pan
MOTION_LIVE = 0.6        # below this the picture barely moves: the still's push-in reads better


def motion(src, t, secs):
    """How the `secs` after `t` move (Mohammad, 5 Dec 2026, the opening comes alive): (calm, average change, why). Calm is
    one continuous shot with readable motion: no cut, no flash, no shaking or fast pan, and not frozen."""
    import numpy as np
    r = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-ss', f'{t:.3f}', '-i', src, '-t', f'{secs:.2f}', '-an',
                        '-vf', f'fps={MOTION_FPS},scale=96:54,format=gray', '-f', 'rawvideo', '-'], capture_output=True)
    a = np.frombuffer(r.stdout, np.uint8)
    n = a.size // (96 * 54)
    if n < max(4, int(secs * MOTION_FPS * 0.8)):
        return False, 0.0, 'the file ends before the opening does'
    fr = a[:n * 96 * 54].reshape(n, 54, 96).astype(np.float32)
    diff = np.abs(np.diff(fr, axis=0)).mean(axis=(1, 2))
    lum = np.abs(np.diff(fr.mean(axis=(1, 2))))
    avg = float(diff.mean())
    if diff.max() > MOTION_CUT:
        return False, avg, f'a cut ({diff.max():.0f})'
    if lum.max() > MOTION_FLASH:
        return False, avg, f'a flash ({lum.max():.0f})'
    if avg > MOTION_FAST:
        return False, avg, f'fast motion ({avg:.1f})'
    if avg < MOTION_LIVE:
        return False, avg, f'barely moves ({avg:.1f})'
    return True, avg, 'calm'


def frame_score(frame, box):
    """(mean luma, spread) of the picture behind the text box."""
    from PIL import Image, ImageStat
    im = Image.open(frame).convert('L').crop(box)
    st = ImageStat.Stat(im)
    return st.mean[0], st.stddev[0]


def _probe(video):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-of', 'json', video], capture_output=True, text=True,
                       check=True)
    st = json.loads(r.stdout)['streams']
    v = next(s for s in st if s['codec_type'] == 'video')
    a = next((s for s in st if s['codec_type'] == 'audio'), None)
    return v, a


SPLIT_CANDS = 6         # frames judged per game for a split half (hero, catalogue and spread frames come first)
SPLIT_GAP = 8           # the divider between the two halves of a split cover, in the ground colour (5 Dec 2026, rule 5)
VIDEO_EXT = ('.mp4', '.mov', '.mkv', '.webm', '.m4v')


def cover_games(job, upath):
    """The games a story's cover should show, in the order the story names them: [(game, [footage files])]. Footage items
    carry their game (`"game"`, set by the multi-game footage step or the builder); `"cover_games"` in the job
    overrides. One game (or none known): []."""
    if job.get('cover_games'):
        out = [(g['game'], [f for f in g.get('files') or [] if os.path.exists(os.path.join(upath, f))])
               for g in job['cover_games'] if isinstance(g, dict) and g.get('game')]
        return [g for g in out if g[1]]
    by = {}
    for it in job.get('footage') or []:
        f = it.get('file') if isinstance(it, dict) else None
        g = (it.get('game') or job.get('game')) if isinstance(it, dict) else None   # the story's own footage is its game
        if f and g and str(f).lower().endswith(VIDEO_EXT) and os.path.exists(os.path.join(upath, f)):
            by.setdefault(g, []).append(f)
    if len(by) < 2:
        return []
    text = ' '.join(str(job.get(k) or '') for k in ('headline', 'spoken')).lower()
    return sorted(by.items(), key=lambda g: (text.find(g[0].lower()) if g[0].lower() in text else 10 ** 6))


def split_cover(job, games, picks, cands, mask, box, upath, tmp, place, rank, secs):
    """Rule 5 (Mohammad, 5 Dec 2026): a story about two games shows both, one hero shot from each, side by side. The
    first game named takes the right half (read first, right to left). Each half is judged as the half it is (the cover
    rules, the hook's own half of the mask); a game with no frame that passes takes its official key art. Returns the
    pick tuple, or None when one of the games has nothing to show (the single cover follows)."""
    import framepick as FP
    import reel
    from PIL import Image
    W, H = reel.W, reel.H
    hw = (W - SPLIT_GAP) // 2
    halves = {0: mask.crop((W - hw, 0, W, H)) if mask is not None else None,
              1: mask.crop((0, 0, hw, H)) if mask is not None else None}
    chosen = []
    for side, (game, files) in enumerate(games):
        best = None
        mine = [c for c in cands if c[1][0] in files][:SPLIT_CANDS]   # render time: the first few of each game's frames
        for _, sh, full in mine:
            full = FP.unbar(full)
            iw, ih = Image.open(full).size
            ww = min(1.0, ih * hw / H / iw)
            fo, v = (FP.best_window(full, ww, halves[side], 0.5, steps=7, strict=True, cover='half') if ww < 1.0 else
                     (0.5, FP.judge(full, (0, 0, 1, 1), halves[side], strict=True, cover='half')))
            key = (v['ok'], {'face': 2, 'figure': 1}.get(v.get('subject'), 0), min(v.get('sharp', 0), 12), v['score'])
            if best is None or key > best[0]:
                best = (key, full, fo, v, sh)
        if not best or not best[0][0]:          # no frame passes for this game: its key art
            kbest = None
            for art in FP.keyart(job, upath, game)[:3]:
                art = FP.unbar(art)
                iw, ih = Image.open(art).size
                ww = min(1.0, ih * hw / H / iw)
                fo, v = (FP.best_window(art, ww, halves[side], 0.5, steps=21, text=False, cover='half') if ww < 1.0 else
                         (0.5, FP.judge(art, (0, 0, 1, 1), halves[side], text=False, cover='half')))
                k = (v['ok'], {'face': 2, 'figure': 1}.get(v.get('subject'), 0), v['score'])
                if kbest is None or k > kbest[0]:
                    kbest = (k, ((True, 1, 0, v['score']), art, fo, dict(v, ok=True, note='key art'), [art, None, secs, fo]))
            if kbest:
                best = kbest[1]
        if not best:
            print(f'opener: split cover: nothing to show for {game}; the single cover follows', flush=True)
            return None
        chosen.append((game,) + best[1:])
    out = Image.new('RGB', (W, H), (20, 19, 50))
    for side, (game, full, fo, v, sh) in enumerate(chosen):
        im = Image.open(full).convert('RGB')
        iw, ih = im.size
        k = max(hw / iw, H / ih)
        im = im.resize((max(hw, round(iw * k)), max(H, round(ih * k))), Image.LANCZOS)
        x, y = round((im.width - hw) * fo), round((im.height - H) * 0.3)
        out.paste(im.crop((x, y, x + hw, y + H)), (W - hw if side == 0 else 0, 0))
    fr = f'{tmp}/f300.png'
    out.save(fr)
    mean, spread = frame_score(fr, box)
    vs = [c[3] for c in chosen]
    v = {'ok': all(x['ok'] for x in vs), 'why': [w for x in vs for w in x['why']],
         'subject': 'face' if all(x.get('subject') == 'face' for x in vs) else 'figure',
         'score': round(sum(x['score'] for x in vs) / 2, 3), 'sharp': min(x.get('sharp', 0) for x in vs),
         'note': 'split cover: ' + ' | '.join(f"{c[0]} ({'key art' if c[4][1] is None else f'{float(c[4][1]):.2f} s'})"
                                              for c in chosen),
         'motion': (False, 0.0, 'a split cover')}
    print(f"opener: {v['note']}", flush=True)
    return (300, [fr, None, secs, 0.5], 0.5, mean, spread, v, fr, 1.0)


def build(job, upath, video, resolved=None):
    """Join the opening card ahead of the finished Reel `video` (in place). Returns a note for the log."""
    import reel
    opt = job['opener'] if isinstance(job.get('opener'), dict) else {}
    secs = float(opt.get('secs') or SECS)
    shots = [list(s) for s in (resolved or job.get('shots') or []) if isinstance(s, (list, tuple)) and len(s) > 2
             and not str(s[0]).startswith(('showcards/', 'numbers/'))   # never one of our cards (2 Dec 2026)
             and (str(s[0]).lower().endswith(('.mp4', '.mov', '.mkv', '.webm', '.m4v')) and isinstance(s[1], (int, float))
                  or str(s[0]).lower().endswith(('.jpg', '.jpeg', '.png', '.webp')) and '-gfx-' not in str(s[0]))]
    pw = job.get('person_window') or {}
    if pw.get('photo_file'):                        # a people story opens on the person's photo (2 Dec 2026)
        shots.insert(0, [pw['photo_file'], None, secs, pw.get('focus_x', 0.5)])
    if not shots:                                   # a designed piece with no footage shots (Famitsu, the breaking card):
        shots = [['__reel__', t, secs, 0.5] for t in (2.5, 5.0, 8.0)]   # a still of the Reel itself (2 Dec 2026)
    v, a = _probe(video)
    num, den = (v.get('r_frame_rate') or '30/1').split('/')
    fps = float(num) / float(den or 1)
    W, H = reel.W, reel.H
    tmp = tempfile.mkdtemp(prefix='opener-')
    try:
        png, box = card_png(job, opt, f'{tmp}/card.png')
        picks = []                                  # the cover frame: framed by the frame rules, then readable
        import framepick as FP                      # (image and scene selection, Mohammad, 3 Dec 2026)
        from PIL import Image
        mask = FP.mask_from(png)
        cands = []                                  # frames from the footage; official key art is the fallback (rule 6)
        hero = job.get('hero_at')                   # the hero moment render_job opened the body on (5 Dec 2026)
        if isinstance(hero, list) and len(hero) >= 2 and os.path.exists(os.path.join(upath, hero[0])):
            full = f'{tmp}/hero.png'
            subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-ss', f'{float(hero[1]):.2f}', '-i',
                            os.path.join(upath, hero[0]), '-frames:v', '1', full], capture_output=True)
            if os.path.exists(full):
                cands.append((-10, [hero[0], float(hero[1]), secs, 0.5], full))
        try:                                        # the prepared catalogue's face and figure scenes (5 Dec 2026)
            import catalogue as CAT
            for k_, (cf, ct) in enumerate(CAT.cover_moments(job, limit=4)):
                if not os.path.exists(os.path.join(upath, cf)):
                    continue
                full = f'{tmp}/cat{k_}.png'
                subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-ss', f'{ct:.2f}', '-i',
                                os.path.join(upath, cf), '-frames:v', '1', full], capture_output=True)
                if os.path.exists(full):
                    cands.append((50 + k_, [cf, ct, secs, 0.5], full))
        except Exception as e:                      # never a failure: the cover works as before without it
            print(f'opener: catalogue: {e}', flush=True)
        # the whole trailer, not its opening seconds (Mohammad, 4 Dec 2026 evening: Wild Wild Eden's trailer shows a red
        # dinosaur, a giant bird and a rider; its cover was an empty cave): frames spread over every footage file
        vids = [it['file'] for it in job.get('footage') or [] if str(it.get('file', '')).lower().endswith(
            ('.mp4', '.mov', '.mkv', '.webm', '.m4v')) and os.path.exists(os.path.join(upath, it['file']))][:2]
        for v_i, vf in enumerate(vids):
            src = os.path.join(upath, vf)
            try:
                dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0',
                                            src], capture_output=True, text=True).stdout.strip() or 0)
            except ValueError:
                dur = 0.0
            if dur < 8:
                continue
            for k_ in range(SPREAD):
                t = dur * (0.06 + 0.80 * k_ / max(1, SPREAD - 1))
                full = f'{tmp}/spread{v_i}-{k_}.png'
                subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-ss', f'{t:.2f}', '-i', src, '-frames:v', '1',
                                full], capture_output=True)
                if os.path.exists(full):
                    cands.append((100 + 10 * v_i + k_, [vf, round(t, 2), secs, 0.5], full))
        for i, sh in enumerate(shots[:6]):
            src = os.path.abspath(video) if sh[0] == '__reel__' else os.path.join(upath, sh[0])
            still = src.lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))
            if len(cands) >= 14 + 2 * SPREAD:       # the shots' own frames and the spread across the trailer
                break
            for dt in ((0.0,) if still else (0.5, 1.5, 3.0) if sh[0] != '__reel__' else (0.0,)):
                if not still and sh[1] is not None and len(sh) > 2 and dt > float(sh[2] or 0) - 0.2:
                    continue
                full = f'{tmp}/full{len(cands)}.png'
                subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y'] + ([] if still else
                               ['-ss', f'{float(sh[1] or 0) + dt:.2f}']) + ['-i', src, '-frames:v', '1', full],
                               capture_output=True)
                if os.path.exists(full):
                    cands.append((i, sh, full))
        if not cands:
            raise ValueError('opener: no frame could be read')
        try:
            FP.detect([c[2] for c in cands])
        except Exception:                           # noqa: BLE001  the rules fall back to text and empty area
            pass
        def place(src, focus, n_):                  # the 9:16 frame of `src` at `focus`, written as f{n_}.png
            fr_ = f'{tmp}/f{n_}.png'
            im_ = Image.open(src).convert('RGB')
            iw_, ih_ = im_.size
            k_ = max(W / iw_, H / ih_)
            im_ = im_.resize((max(W, round(iw_ * k_)), max(H, round(ih_ * k_))), Image.LANCZOS)
            x_, y_ = round((im_.width - W) * focus), round((im_.height - H) * 0.3)
            im_.crop((x_, y_, x_ + W, y_ + H)).save(fr_)
            return fr_

        games = cover_games(job, upath)             # rule 5 (5 Dec 2026): a story about two games shows both; tried
        split = (split_cover(job, games[:2], picks, cands, mask, box, upath, tmp, place, None, secs)   # first, so a
                 if len(games) >= 2 else None)      # split never pays for the single-cover search too
        for n, (i, sh, full) in enumerate([] if split else cands):
            ours = sh[0] == '__reel__'             # a still of our own Reel: our text in it is not source text
            if not ours:
                full = FP.unbar(full)               # rule 4 (5 Dec 2026): black bars off before scoring
            iw, ih = Image.open(full).size
            ww = min(1.0, ih * W / H / iw)
            prefer = 0.5 if ours else _focus(job, sh, opt)
            if ww < 1.0:                            # the cover rules (Mohammad, 5 Dec 2026): a character, whole, clear
                focus, v = FP.best_window(full, ww, mask, prefer, steps=11, text=not ours, strict=not ours, cover=not ours)
            else:
                focus, v = 0.5, FP.judge(full, (0.0, 0.0, 1.0, 1.0), mask, text=not ours, strict=not ours, cover=not ours)
            fr = place(full, focus, n)
            mean, spread = frame_score(fr, box)
            mv = (False, 0.0, 'a still')
            if sh[1] is not None and sh[0] != '__reel__' and v['ok']:   # the 2 to 3 s after it (5 Dec 2026)
                try:
                    mv = motion(os.path.join(upath, sh[0]), float(sh[1]), secs)
                except Exception as e:              # noqa: BLE001  never a hold: the still's push-in
                    mv = (False, 0.0, f'{type(e).__name__}')
            v = dict(v, motion=mv)
            picks.append((n, sh, focus, mean, spread, v, full, ww))
            if not FP.budget_left():
                break
            if v['ok'] and v.get('subject') == 'face' and mv[0] and readable(mean, spread):
                break                               # a front face that reads and starts a calm shot: nothing ranks higher
        rank = lambda p: (p[5].get('rules_ok', p[5]['ok']),   # key art whose face clears the hook ranks first
                          not any(w.startswith('soft or blurred') for w in p[5]['why']),   # never blurred (5 Dec)
                          not any(w.startswith(('source text', 'text cut', 'a publisher')) for w in p[5]['why']),
                          not any('under our text' in w for w in p[5]['why']),
                          {'face': 2, 'figure': 1}.get(p[5].get('subject'), 0),   # a character first (20:30, 5)
                          bool(p[5].get('motion', (False,))[0]),   # and the start of a calm shot (5 Dec, 7)
                          readable(p[3], p[4]), min(p[5].get('sharp', 0), 12), p[5]['score'], -abs(p[3] - 90))
        if split:
            picks.append(split)
        if not split and not any(p[5]['ok'] for p in picks):   # rule 6: no frame passes, the official key art
            for k_, art in enumerate(FP.keyart(job, upath)[:3]):
                art = FP.unbar(art)
                iw, ih = Image.open(art).size
                ww = min(1.0, ih * W / H / iw)      # a logo is part of key art: no text rule, the subject whole
                focus, v = (FP.best_window(art, ww, mask, 0.5, steps=11, text=False, cover=True) if ww < 1.0
                            else (0.5, FP.judge(art, (0, 0, 1, 1), mask, text=False, cover=True)))
                n = 200 + k_
                fr = place(art, focus, n)
                mean, spread = frame_score(fr, box)
                v = dict(v, rules_ok=v['ok'], ok=True, note='official key art', motion=(False, 0.0, 'key art'))
                picks.append((n, [art, None, secs, focus], focus, mean, spread, v, art, ww))
            if any(p[0] >= 200 for p in picks):
                print('opener: no frame passes the cover rules; the official key art is the cover', flush=True)
            else:
                print('opener: no frame passes the cover rules and no key art was found; the best frame is used', flush=True)
        if split:
            n, sh, focus, mean, spread, v, full, ww = split
        else:
            n, sh, focus, mean, spread, v, full, ww = max(
                [p for p in picks if p[0] < 200] if any(p[5]['ok'] and p[0] < 200 for p in picks) else
                [p for p in picks if p[0] >= 200] or picks, key=rank)
        print(f'opener: hook contrast: luma {mean:.0f}, spread {spread:.0f} behind the text', flush=True)
        i = n
        if v['ok'] and sh[1] is None:              # rule 6: a clean still is remembered for the game
            url = next((it.get('url') for it in job.get('footage') or [] if os.path.join(upath, it.get('file', '')) == sh[0]), None)
            if url:
                FP.remember(job.get('game'), {'kind': 'keyart' if any(it.get('kind') == 'keyart' and it.get('url') == url
                            for it in job.get('footage') or []) else 'screenshot', 'url': url, 'focus': round(focus, 3)})
        if not v['ok']:
            print(f"opener: no cover frame passes the frame rules ({'; '.join(v['why'])}); the best one is used", flush=True)
        FP.ENTRIES.insert(0, ('opening card', FP.tile(full, ((1 - ww) * focus, 0.0, (1 - ww) * focus + ww, 1.0), mask), v))
        strength = 1.0                              # never darken the picture (4 Dec 2026, 6): a frame that does not read
        if not readable(mean, spread):              # was replaced above when another one could; say so when none could
            print(f'opener: no candidate frame reads cleanly behind the text (luma {mean:.0f}, spread {spread:.0f}); '
                  'the most readable one is used', flush=True)
        frame = f'{tmp}/f{i}.png'                   # the opening card is a still frame of the news (2 Dec 2026)
        ar = int(a['sample_rate']) if a else 48000
        ch = int(a.get('channels') or 2) if a else 2
        style = job.get('jingle') or flavour(job)   # the opening jingle by news kind (Mohammad, 2 Dec 2026)
        a_src, a_at = (None if job.get('voice_open') else jingle_wav(style, secs, tmp)), 0.0   # his voice in place of the jingle (5 Dec)
        n_f = max(1, int(round(secs * fps)))
        mv = v.get('motion') or (False, 0.0, 'a still')
        alive = bool(mv[0]) and sh[1] is not None and sh[0] != '__reel__'
        if alive:                                   # the opening comes alive (Mohammad, 5 Dec 2026): the clip continues
            src_v = os.path.join(upath, sh[0])      # from the cover frame, one continuous silent shot under the jingle,
            vf = (f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,"   # the text still over it
                  f"crop={W}:{H}:(iw-{W})*{focus:.4f}:(ih-{H})*0.3,fps={fps:.3f},"
                  f"tpad=stop_mode=clone:stop_duration=1,trim=duration={secs:.3f},setpts=PTS-STARTPTS,setsar=1,"
                  f"format=yuv420p[bg];[bg][1:v]overlay=0:0[v]")
            vin = ['-ss', f'{float(sh[1]):.3f}', '-t', f'{secs + 0.5:.3f}', '-an', '-i', src_v]
            print(f'opener: the opening comes alive: {sh[0]} from {float(sh[1]):.2f} s, {secs:.1f} s, {mv[2]} '
                  f'(average change {mv[1]:.1f})', flush=True)
        else:                                       # key art, a still, or no calm motion after the best still (rule 6):
            vf = (f"[0:v]scale={W * 4}:{H * 4}:flags=lanczos,zoompan=z='1+0.03*on/{n_f}':x='iw/2-(iw/zoom/2)':"   # one
                  f"y='ih/2-(ih/zoom/2)':d=1:s={W * 4}x{H * 4}:fps={fps:.3f},scale={W}:{H}:flags=lanczos,setsar=1,"   # slow
                  f"format=yuv420p[bg];[bg][1:v]overlay=0:0[v]")   # 3% push-in, one direction, at 4x then down
            vin = ['-loop', '1', '-framerate', f'{fps:.3f}', '-t', f'{secs:.3f}', '-i', frame]
            print(f"opener: the opening is the still with a slow push-in ({mv[2]})", flush=True)
        af = f"[2:a]aresample={ar},aformat=channel_layouts={'stereo' if ch == 2 else 'mono'}[a]"
        ain = (['-ss', f'{a_at:.3f}', '-t', f'{secs:.3f}', '-i', a_src] if a_src else
               ['-f', 'lavfi', '-t', f'{secs:.3f}', '-i', f'anullsrc=r={ar}:cl=stereo'])
        cmd = ['ffmpeg', '-nostdin', '-y', '-v', 'error', *vin,
               '-loop', '1', '-t', f'{secs:.3f}', '-i', png, *ain,
               '-filter_complex', vf + ';' + af, '-map', '[v]', '-map', '[a]', '-t', f'{secs:.3f}',
               '-c:v', 'libx264', *reel.FINAL_ENC, '-pix_fmt', v.get('pix_fmt') or 'yuv420p', '-r', f'{fps:.3f}',
               '-video_track_timescale', str(int(v.get('time_base', '1/15360').split('/')[1])),
               '-c:a', 'aac', '-b:a', '192k', '-ar', str(ar), '-ac', str(ch), f'{tmp}/opener.mp4']
        subprocess.run(cmd, check=True)
        # joined with the concat filter, one encode: a stream-copy join wrote non-monotonic timestamps (Dead Ride, 1 Dec)
        subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-i', f'{tmp}/opener.mp4', '-i', os.path.abspath(video),
                        '-filter_complex', f'[0:v]fps={fps:.3f},setsar=1[v0];[1:v]fps={fps:.3f},setsar=1[v1];'
                        f'[0:a]aresample={ar}[a0];[1:a]aresample={ar}[a1];[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]',
                        '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', *reel.FINAL_ENC, '-pix_fmt', 'yuv420p',
                        '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', f'{tmp}/joined.mp4'], check=True)
        shutil.move(f'{tmp}/joined.mp4', video)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    tried = ', '.join(f'shot {p[0]} luma {p[3]:.0f}/{p[4]:.0f}' for p in picks)
    return (f'opening card «{kind_text(job) if not opt.get("text") else opt["text"]}», jingle {style}, on {sh[0]} at {float(sh[1] or 0):.2f} s, '
            f'focus {focus:.2f}; behind the text luma {mean:.0f}, spread {spread:.0f}, shadow x{min(strength, 1.9):.2f} '
            f'(tried {tried})')


if __name__ == '__main__':
    j = json.load(open(sys.argv[1], encoding='utf-8'))
    o = j['opener'] if isinstance(j.get('opener'), dict) else {}
    print(kind_text(j), '|', game_line(j, o), '|', fact_line(j, o), '|', source_line(j))
