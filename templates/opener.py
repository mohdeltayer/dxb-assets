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
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

SECS = 2.5             # the opening, the length of its jingle (Mohammad, 5 Dec 2026: 2 to 3 s)
FREE = ('مجاني', 'مجانًا', 'مجانا')

# ---------------------------------------------------------------------------------------------------------------------
# One cover pattern (Mohammad, 12 Dec 2026), behind ops/cadence.json "cover_one_pattern" (false: today's covers exactly).
# 1 every Reel opens on a cover; 2 one official picture, full screen, edge to edge (no window, card, rounded box, band or
# blurred copy); 3 one clear subject (the thing the news is about, then a face or character, then the game's best-known
# scene); 4 cropped to the subject at 2x at most, the face and the art's own logo whole in the frame and in the 3:4 grid
# window, else the next picture; 5 the hook in the calmest area, a soft shade behind the text only when nothing reads;
# 6 platform chips one row under the hook; 7 the ladder: story art, the game's wide key or hero art, a trailer frame
# with a subject facing the camera, the logo on our ground (box art only cropped into its artwork); 8 no second logo;
# 9 the motion of 5 Dec unchanged.
# ---------------------------------------------------------------------------------------------------------------------
COVER_MAX_ZOOM = 2.15   # rule 4 (2.15x for covers only, Mohammad 13 Dec 2026, so portrait box art fills): enlarged at most to fill 9:16; past it, the next picture
CADENCE = os.path.join(os.path.dirname(HERE), 'ops', 'cadence.json')
OVER = set()            # picks (by number) that would need more than COVER_MAX_ZOOM to fill: never the cover


def one_pattern():
    """True when ops/cadence.json "cover_one_pattern" is on (env COVER_ONE_PATTERN=1/0 overrides, for tests)."""
    if TODAY[0]:                                # today's cover after the one pattern gave up (round 2, 13 Dec 2026)
        return False
    env = os.environ.get('COVER_ONE_PATTERN')
    if env in ('0', '1'):
        return env == '1'
    try:
        return bool(json.load(open(CADENCE, encoding='utf-8')).get('cover_one_pattern', False))
    except Exception:                           # noqa: BLE001  unreadable: the switch is off
        return False


def switch_on():
    """The cover_one_pattern switch itself, read even after the one pattern gave up for a story (TODAY): no profile and
    no fallback may draw a cover smaller than the frame while it is on (advisor order, 15 Dec 2026, b; the TGA viewers
    cover went out as a 16:9 band on our ground after the pattern gave up on the server render)."""
    env = os.environ.get('COVER_ONE_PATTERN')
    if env in ('0', '1'):
        return env == '1'
    try:
        return bool(json.load(open(CADENCE, encoding='utf-8')).get('cover_one_pattern', False))
    except Exception:                           # noqa: BLE001
        return False


def ladder_tier(kind):
    """The rung of the cover ladder a cover source sits on (rule 7): 0 the story's own official art (the person's
    photo, the DLC's or event's own art, the story's official picture); 1 the game's wide key art or hero art; 2 a
    portrait capsule or store box art (cropped into its artwork only)."""
    k = str(kind).lower()
    if k.startswith(('person photo', 'story image', 'event art')) or ('(official)' in k and not k.startswith('key art')):
        return 0
    if 'portrait' in k or 'store hero' in k:
        return 2
    return 1


RUNG_NAMES = {0: 'story art', 1: 'wide key art', 2: 'box art cropped', 3: 'trailer frame', 4: 'logo on our ground'}


def unbox(path):
    """Box art cropped into its artwork (rule 7): a platform banner or a plain strip along an edge (a near-uniform colour
    across most of the row or column, with a clear edge where the artwork starts) is cut away, at most 20% a side.
    A copy beside the file, else the path itself; never raises."""
    try:
        import numpy as np
        from PIL import Image
        im = Image.open(path).convert('RGB')
        w0, h0 = im.size
        sm = np.asarray(im.resize((200, max(2, round(h0 * 200 / w0)))), dtype=np.int16)
        h, w = sm.shape[:2]

        def strip(lines):                        # lines: rows (or columns) from the edge inwards, each [n, 3]
            n = 0
            ref = None
            for ln in lines[:int(len(lines) * 0.2)]:
                med = np.median(ln, axis=0)
                share = float((np.abs(ln - med).max(axis=1) <= 18).mean())
                if share < 0.75 or (ref is not None and np.abs(med - ref).max() > 24):
                    break
                ref = med if ref is None else ref
                n += 1
            if n < max(2, round(0.02 * len(lines))) or n >= len(lines) * 0.2:
                return 0
            nxt = np.median(lines[n], axis=0)    # a band, not sky: the artwork starts with a clear edge
            return n if np.abs(nxt - ref).mean() > 30 else 0
        t = strip([sm[y] for y in range(h)])
        b = strip([sm[y] for y in range(h - 1, -1, -1)])
        l = strip([sm[:, x] for x in range(w)])
        r = strip([sm[:, x] for x in range(w - 1, -1, -1)])
        if not (t or b or l or r):
            return path
        k = w0 / w
        box = (round(l * k), round(t * k), w0 - round(r * k), h0 - round(b * k))
        out = os.path.splitext(path)[0] + '-unbox.png'
        im.crop(box).save(out)
        print(f'opener: box art cropped into its artwork: {os.path.basename(path)} {box}', flush=True)
        return out
    except Exception:                            # noqa: BLE001
        return path


def fill_crop(im, focus, W, H, ytop=0.3):
    """The picture filling W x H at its own scale (no window, no band): (crop, scale)."""
    from PIL import Image
    k = max(W / im.width, H / im.height)
    im = im.resize((max(W, round(im.width * k)), max(H, round(im.height * k))), Image.LANCZOS)
    x, y = round((im.width - W) * focus), round((im.height - H) * ytop)
    return im.crop((x, y, x + W, y + H)), k


def place_one(im, focus, out, n):
    """Rule 2 (12 Dec 2026): the cover picture filling 9:16 edge to edge, cropped at `focus`: never whole in a window,
    a rounded box, a band or on a blurred copy of itself. Past COVER_MAX_ZOOM the pick goes into OVER (rule 4: the next
    picture). Writes `out`, returns it."""
    import reel
    crop, k = fill_crop(im, focus, reel.W, reel.H)
    SCALES[n] = round(k, 2)
    if k > COVER_MAX_ZOOM + 1e-6:
        OVER.add(n)
    crop.save(out)
    return out


def grid_problems(frame):
    """Rule 4: every face the detectors find in the placed 9:16 cover whole inside the 3:4 grid window (the grid tile);
    [] when all are, or when the detectors cannot run."""
    import framepick as FP
    import reel
    try:
        det = FP.detect([frame])[0]
    except Exception:                            # noqa: BLE001
        return []
    faces = list(det.get('faces') or []) + ([tuple(det['face'][:4])] if det.get('face') and len(det['face']) == 4 else [])
    g0, g1 = reel.GRID_TOP / reel.H, (reel.GRID_TOP + reel.W * 4 // 3) / reel.H
    out = []
    for f in faces:
        if (f[3] - f[1]) < 0.03:                 # a face in a crowd, not the subject
            continue
        if f[0] < 0.004 or f[2] > 0.996 or f[1] < 0.004 or f[3] > 0.996:
            out.append('a face cut by the frame')
            break
        if f[1] < g0 - 0.002 or f[3] > g1 + 0.002:
            out.append('a face outside the 3:4 grid window')
            break
    return out


def logo_problems(boxes):
    """Rule 4: the art's own logo (text read on the art, in the crop's coordinates, unclipped) whole inside the frame
    and inside the 3:4 grid window, or wholly outside the frame. [] when it is."""
    import reel
    g0, g1 = reel.GRID_TOP / reel.H, (reel.GRID_TOP + reel.W * 4 // 3) / reel.H
    out = []
    for x0, y0, x1, y1 in boxes:
        if y1 - y0 < 0.012:                      # small print (a rating line, a legal line): not the logo
            continue
        inside = x0 >= -0.002 and x1 <= 1.002 and y0 >= -0.002 and y1 <= 1.002
        outside = x1 <= 0 or x0 >= 1 or y1 <= 0 or y0 >= 1
        if not inside and not outside:
            out.append('the art\'s logo cut by the frame')
            break
        if inside and (y0 < g0 or y1 > g1):
            out.append('the art\'s logo outside the 3:4 grid window')
            break
    return out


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
    """The Reel's flavour: a recorded-instrument mood while ops/cadence.json "theme_recorded" is on (themebeds.py), else
    today's (flavour_today)."""
    import themebeds as TB
    return TB.style_for(job, flavour_today(job))


def flavour_today(job):
    """The sonic.py flavour for the opening jingle and the end card (Mohammad, 2 Dec 2026), the same four-note motif in
    every one: عاجل breaking; تقرير / شائعة / تسريب the calm neon_c, so a report never sounds like a confirmed launch;
    retro and on-this-day retro; regional and Arabic-support guides hijaz; numbers, sales, Famitsu and records stats;
    recaps and lists digest; out now, release date, new trailer and reveal launch; رسمي, updates and anything unmapped
    the everyday neon."""
    import certainty as CT
    label = str(job.get('label') or '')
    kinds = {str(job.get(k) or '').lower() for k in ('kind', 'kind_news')}
    tpl = str(job.get('template') or '')
    if label == 'عاجل' or 'breaking' in kinds or job.get('profile') == 'breaking':
        return 'breaking'
    if label in REPORT_LABELS or job.get('tribute') or (CT.on() and CT.unsure(job)):   # a tribute opens as calmly as it ends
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
EDGE, EDGE_COL = 3, (12, 11, 30, 255)   # the hook's dark edge (advisor, 6 Dec 2026 evening)
HOOK_SIZE = 84          # the cover hook's one fixed size (Mohammad, 4 Dec 2026: type never shrinks or grows to fit);
                        # two lines, whole: a hook that does not fit gives way to hook_short, else the Reel stops
HOOK_SIZES = (HOOK_SIZE,)
HOOK_3 = ()            # two lines at most (4 Dec 2026, 5)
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


def layout_top(rows, shift=0):
    """The cover, top down (Mohammad, 4 Dec 2026, 20:30 Dubai, 1 and 3): the hook in the upper half straight under the news
    chip, the platform chips directly under it with at least half a line of clear space below the letter tails.
    Returns [(key, text, y)]: a hook line's y is its baseline, the chip row's y is its bottom."""
    import reel
    chip_bottom = reel.HEAD_TOP + 75
    out, y = [], chip_bottom + CHIP_GAP + int(shift)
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
CONNECT = {'و', 'في', 'على', 'إلى', 'من', 'عن', 'مع', 'بعد', 'قبل', 'أن', 'إن', 'التي', 'الذي', 'لـ', 'ب', 'عبر', 'حتى', 'منذ'}


def _tidy(v):
    """A hook as written, made drawable without losing a word: the news label («رسمي:», the chip says it) off the front,
    «لـ» before a Latin name written out, «لعبة» ahead of a hook that opens on a Latin name. The last word never changes."""
    t = '\n'.join(' '.join(ln.split()) for ln in str(v).split('\n') if ln.strip())
    t = re.sub(r'^[\u0621-\u064A]+\s*:\s*', '', t)
    t = re.sub(r'(^|\s)لـ\s*(?=[A-Za-z])', r'\1للعبة ', t)   # «لـ Marvel's» flips at a line end (5 Dec 2026)
    t = re.sub(r'(^|\s)([وفبك])ـ?(?=[A-Za-z])', r'\1\2 ', t)   # «وXbox» flips on screen: «و Xbox» (13 Dec 2026: a glued prefix crashed the Rayman cover)
    if re.match(r'[A-Za-z&]', t):
        t = 'لعبة ' + t
    return t


def hook_forms(job, opt):
    """The cover hook as the job writes it, then its shorter form (Mohammad, 5 Dec 2026, after the Crusader Kings 3 cover
    went out cut mid-sentence): [(field, text)]. "hook" is the opener's hook, the slip's job["opener_hook"], a string
    job["hook"], else the headline; "hook_short" is the opener's or the job's. A job written before hook_short existed
    offers its headline as the short form when it differs. Never a word cut: a form that does not fit is passed over whole."""
    full = next(((k, v) for k, v in (('opener.hook', opt.get('hook')), ('opener_hook', job.get('opener_hook')),
                                     ('hook', job.get('hook') if isinstance(job.get('hook'), str) else None),
                                     ('headline', job.get('headline'))) if v and str(v).strip()), None)
    short = next(((k, v) for k, v in (('opener.hook_short', opt.get('hook_short')), ('hook_short', job.get('hook_short')))
                  if v and str(v).strip()), None)
    if not short and full and full[0] != 'headline' and job.get('headline') and \
            ' '.join(str(job['headline']).split()) != ' '.join(str(full[1]).split()):
        short = ('headline', job['headline'])
    out = []
    for f in (full, short):
        if f:
            t = _tidy(f[1])
            if re.match(r'[0-9]', t):           # a hook opening on a number cannot open a right-to-left line
                print(f'opener: {f[0]} «{t[:60]}» opens on a number; passed over (write it to open on a word)', flush=True)
                continue
            out.append((f[0], t))
    if not out and job.get('headline') and full and full[0] != 'headline':
        t = _tidy(job['headline'])              # every form opened on a digit (14 Dec 2026: Silksong 253k, Path of Exile
        if not re.match(r'[0-9]', t):           # 2 958k went out with the bare kind word «أرقام»): the headline next
            print('opener: every hook form opens on a number; the headline takes the cover', flush=True)
            out.append(('headline', t))
    return out


def subject_names(job):
    """The names a cover hook may carry (advisor, 6 Dec 2026 evening: every cover hook names the game or the person):
    the game, its short form and aliases, the subject person's name in Latin and Arabic. [] for a story with no single
    subject (a list of games, an industry story with no game), which the rule does not judge."""
    out = []
    for v in (job.get('game'), job.get('game_short'), *(job.get('game_aliases') or []), *(job.get('hook_names') or [])):
        if v and str(v).strip():
            out.append(str(v).strip())
    for d in (job.get('subject_person'), job.get('person_window')):
        if isinstance(d, dict):
            for k in ('name', 'name_ar'):
                if d.get(k) and str(d[k]).strip():
                    out.append(str(d[k]).strip())
    if job.get('cover_subject'):
        out.append(str(job['cover_subject']).strip())
    try:                                        # a person's Arabic form from names-ar («هيديو كوجيما» for Hideo Kojima)
        import slip as _S
        tab = _S._names_table()
        out += [tab[n.lower()] for n in list(out) if n.lower() in tab]
    except Exception:                           # noqa: BLE001  the Latin names still count
        pass
    if job.get('kind') in ('list', 'roundup', 'famitsu', 'weekly', 'recap') or job.get('template') == 'list':
        return []
    return out


def _nm(t):
    t = re.sub(r"[\u064B-\u0652\u0640]", '', str(t)).lower()
    t = re.sub('[إأآ]', 'ا', t)
    return ' '.join(re.findall(r"[\w\u0600-\u06FF']+", t))


LEAD_STOP = {'final', 'super', 'grand', 'legend', 'dragon', 'phantom', 'the', 'marvel', 'marvels', 'world', 'star',
             'call', 'dead', 'red', 'tales', 'death', 'resident', 'metal', 'street', 'mortal', 'ghost', 'assassin',
             'assassins', 'battle', 'shadow', 'dark', 'black', 'silent', 'monster', 'little', 'kingdom', 'project'}


def names_subject(text, names):
    """True when `text` carries one of `names` (whole words, case and diacritics ignored); a name of several words also
    counts by its distinctive part after a possessive or a franchise word («Marvel's Iron Man»: «Iron Man»)."""
    t = ' ' + _nm(text) + ' '
    for n in names:
        k = _nm(n)
        if k and ' ' + k + ' ' in t:
            return True
        parts = [x for x in re.split(r'[:\-–]', str(n)) if len(_nm(x)) >= 4]   # «Spyro: A Realm Beyond»: «Spyro»;
        if len(parts) > 1 and any(' ' + _nm(x) + ' ' in t for x in parts):    # «Batman: Arkham»: «Arkham»
            return True
        w = _nm(n).split()
        if len(w) > 1 and len(w[0]) >= 5 and w[0] not in LEAD_STOP and ' ' + w[0] + ' ' in t:   # «Genshin»
            return True
        k2 = _nm(re.sub(r"^[\w.]+'s\s+", '', str(n)))
        if k2 and k2 != k and len(k2) >= 4 and ' ' + k2 + ' ' in t:
            return True
    return False


# character-led series: a story about one of these shows that character on the cover, so a footage frame is used only
# where the builder has looked and named it (`cover_at`); otherwise the key art, then the logo cover (advisor, 6 Dec)
CHARACTER_LED = ('batman', 'spyro', 'mario', 'luigi', 'sonic', 'kirby', 'donkey kong', 'crash bandicoot', 'rayman',
                 'spider-man', 'spiderman', 'iron man', 'wolverine', 'pikachu', 'pokemon', 'pokémon', 'mega man',
                 'pac-man', 'astro bot', 'ratchet', 'tomb raider', 'lara croft', 'god of war', 'kratos', 'halo',
                 'master chief', 'metroid', 'samus', 'zelda', 'yoshi', 'wario', 'bayonetta', 'hitman',
                 'deadpool', 'hulk', 'captain america', 'black panther', 'venom', 'superman')


def subject_lock(job, opt=None):
    """The subject the cover must show (a person or a named character), or None. `cover_subject` in the job or the
    opener names it; a people story locks on its person (the photo box covers it); a character-led series locks on its
    game. With a lock, footage frames count only at `cover_at` [[file, seconds], ...] (frames someone looked at)."""
    opt = opt or {}
    v = opt.get('cover_subject') or job.get('cover_subject')
    if v:
        return str(v)
    g = ' ' + _nm(job.get('game_short') or job.get('game') or '') + ' '
    for c in CHARACTER_LED:
        if ' ' + _nm(c) + ' ' in g:
            return c
    return None


def has_hook(job):
    """True for a job whose Reel opens on a cover with a hook: an "opener", or a slip-built job that carries only its
    hook texts (the opening card is added at render time; Taskbar & Dragons, 7 Dec 2026, passed the text check and
    stopped after the render)."""
    return bool(job.get('opener') or job.get('opener_hook') or isinstance(job.get('hook'), str) and job.get('hook'))


def _toks(t):
    return [re.sub(r'^[\s«»"\'(\[]+|[\s«»"\'):\]،؛.,!؟?]+$', '', w) for w in str(t).split()]


def _is_num(w):
    return bool(re.fullmatch(r'[0-9][0-9.,]*%?|[٠-٩][٠-٩٫,]*', w or ''))


def _year(w):
    return bool(re.fullmatch(r'(19|20)[0-9]{2}', w or ''))


def _strip_names(t, job):
    """The hook without the game's names, so a number in a title (STALKER 2, Persona 3) is not the hook's number."""
    for n in sorted(subject_names(job) or [str(job.get('game') or '')], key=len, reverse=True):
        if n:
            t = re.sub(re.escape(n), ' ', str(t), flags=re.I)
    # platform names carry digits too («على Switch 2», PS5): not the hook's number (9 Dec 2026, Riders Republic)
    plats = [str(p) for p in (job.get('platforms') or [])] + ['Switch 2', 'PS5', 'PS4', 'Xbox Series X|S', 'Xbox One']
    for n in sorted(set(plats), key=len, reverse=True):
        t = re.sub(re.escape(n), ' ', str(t), flags=re.I)
    return t


def form_problem(job, full, form):
    """Why `form` (field, text) is incomplete next to the full hook `full` (field, text), or None (7 Dec 2026, 4)."""
    f, t = form
    tk = [w for w in _toks(_strip_names(t, job)) if w]
    if tk and _is_num(tk[-1]) and not _year(tk[-1]):
        return f'{f} «{t}» ends on the number {tk[-1]} without its unit'
    if not full or f == full[0]:
        return None
    fk = [w for w in _toks(_strip_names(full[1], job)) if w]
    for i, w in enumerate(fk):
        if not _is_num(w) or _year(w):
            continue
        if w not in tk:
            return f'{f} «{t}» drops the number {w} of the full hook'
        unit = fk[i + 1] if i + 1 < len(fk) and not _is_num(fk[i + 1]) else None
        j = tk.index(w)
        if unit and (j + 1 >= len(tk) or tk[j + 1] != unit):
            return f'{f} «{t}» keeps {w} but drops its unit «{unit}»'
    return None


def hook_complete_problem(job, opt=None):
    """A cover hook that lost its unit, its number or its subject when shortened (Mohammad, 7 Dec 2026, 4: «لعبة
    Fortnite Crew: حتى 1600» dropped V-Bucks and meant nothing). Read without the font: the full hook never ends on a
    bare number (a year excepted), and a written hook_short keeps every number of the full hook with the word after it.
    cover_hook applies the same test to whichever form it draws."""
    opt = opt if opt is not None else (job['opener'] if isinstance(job.get('opener'), dict) else {})
    if not has_hook(job):
        return None
    forms = hook_forms(job, opt)
    if not forms:
        return None
    bad = [x for x in (form_problem(job, forms[0], fm) for fm in forms if fm == forms[0] or 'hook_short' in fm[0]) if x]
    if bad:
        return 'cover hook: incomplete; a hook keeps its subject, number and unit: ' + '; '.join(bad) + '; rewrite it'
    return None


def hook_names_problem(job, opt=None):
    """The text-check line for a cover hook that names no subject, or None. Every form (hook and hook_short) must name it."""
    opt = opt if opt is not None else (job['opener'] if isinstance(job.get('opener'), dict) else {})
    names = subject_names(job)
    if not names or not has_hook(job):
        return None
    bad = [f'{f} «{t}»' for f, t in hook_forms(job, opt) if not names_subject(t, names)]
    if bad:
        return ('cover hook: names no subject; every cover hook carries the game\'s or the person\'s name (' +
                ', '.join(names[:3]) + '); rewrite ' + ' and '.join(bad))
    return None


def hook_text(job, opt):
    """The hook the cover draws first (the whole sentence, never cut), else the news kind."""
    forms = hook_forms(job, opt)
    return forms[0][1].replace('\n', ' ') if forms else kind_text(job)


def last_word(t):
    w = re.findall(r'[\w\u0600-\u06FF]+', str(t))
    return w[-1] if w else ''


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
        if '\n' not in text and most >= 2:     # every two-line split whose second line opens on an Arabic word, the most
            w = text.split()                     # even first: the same words, never one dropped (5 Dec 2026)
            tw = lambda x: probe.textlength(x, font=f, **G.AR)
            fits = [(max(tw(' '.join(w[:k])), tw(' '.join(w[k:]))), k) for k in range(1, len(w))
                    if not latin(w[k]) and tw(' '.join(w[:k])) <= room and tw(' '.join(w[k:])) <= room]
            if fits:
                k = min(fits)[1]
                return [' '.join(w[:k]), ' '.join(w[k:])]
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


LIMIT_SAMPLES = (                                   # the two-line limit as characters a line, for the desk board
    ('with a long game name', 'تكشف Final Fantasy VII Rebirth عن موعد صدورها على أجهزة الجيل الجديد قريبًا جدًا'),
    ('Arabic only', 'تكشف الشركة اليابانية عن موعد صدور لعبتها الجديدة على أجهزة الجيل الحالي قريبًا جدًا'),
)


def chars_per_line(probe=None, room=None):
    """{sample: characters (spaces included) of the longest run of whole words that fits one hook line at HOOK_SIZE}."""
    import reel
    from PIL import Image, ImageDraw
    A, G = reel.A, reel.G
    probe = probe or ImageDraw.Draw(Image.new('L', (reel.W, reel.H)))
    room = room or reel.W - reel.L - reel.R
    f = A.F('Bold', HOOK_SIZE)
    out = {}
    for name, t in LIMIT_SAMPLES:                   # the room over the sample's mean width per character
        out[name] = int(room / (probe.textlength(t, font=f, **G.AR) / len(t)))
    return out


class HookUnreadable(ValueError):
    """The cover hook and its short form both fail two lines at HOOK_SIZE: unreadable text, the Reel stops."""


def cover_hook(job, opt=None, probe=None, room=None):
    """(lines, text): the first of the job's hook forms that fits two lines at the fixed HOOK_SIZE with every line opening
    on an Arabic word, whole. Raises HookUnreadable naming both (Mohammad, 5 Dec 2026: a cut sentence is unreadable
    text; the Reel goes back for a rewrite). The drawn lines end on the text's own last word, or it stops too."""
    import reel
    from PIL import Image, ImageDraw
    opt = opt if opt is not None else (job['opener'] if isinstance(job.get('opener'), dict) else {})
    probe = probe or ImageDraw.Draw(Image.new('L', (reel.W, reel.H)))
    room = room or reel.W - reel.L - reel.R
    forms = hook_forms(job, opt)
    bad = hook_names_problem(job, opt)
    if bad:                                     # the hook names the subject (advisor, 6 Dec 2026 evening): a stop as
        raise HookUnreadable(bad)               # unreadable text, rewritten before the render
    bad = hook_complete_problem(job, opt)
    if bad:                                     # a short hook keeps its unit, number and subject (7 Dec 2026, 4)
        raise HookUnreadable(bad)
    if not forms:
        return hook_lines(kind_text(job), probe, room)[0], kind_text(job)
    tried = []
    for field, t in forms:
        try:
            hl, _ = hook_lines(t, probe, room)
            reel.rtl_starts(hl, 'opener')
        except ValueError as e:
            tried.append(f'{field} «{t.replace(chr(10), " ")}»: {str(e).split(";")[0]}')
            print(f'opener: {field} does not fit two lines at {HOOK_SIZE} px whole; passed over', flush=True)
            continue
        if last_word(' '.join(hl)) != last_word(t) or len(' '.join(hl).split()) != len(t.split()):
            tried.append(f'{field} «{t}»: drawn as «{" / ".join(hl)}», words lost')
            continue
        bad = form_problem(job, forms[0], (field, t))
        if bad:                                 # the drawn form keeps its unit, number and subject (7 Dec 2026, 4)
            tried.append(bad)
            continue
        if field != forms[0][0]:
            print(f'opener: the cover takes {field}: «{t}»', flush=True)
        return hl, t
    raise HookUnreadable('cover hook: unreadable text, the hook does not fit two lines at '
                         f'{HOOK_SIZE} px and is never cut; write a shorter "hook_short" (' + ' | '.join(tried) + ')')


def card_png(job, opt, path, strength=1.0, shift=0, shade=False):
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
    hl, hook = cover_hook(job, opt, probe, room)
    hsz = HOOK_SIZE
    g = game_text(job)                              # the hook exactly as the story supplies it, nothing joined to it
    if g and g.lower() not in hook.lower() and (job.get('game') or '').lower() not in hook.lower():   # (Mohammad, 3 Dec)
        print(f'opener: the hook does not name the game ({g}); shown as supplied', flush=True)
    texts = {}                                      # no source line on the cover (Mohammad, 4 Dec 2026, 20:30 Dubai, 4):
    reel.rtl_starts(hl, 'opener')                   # it stays inside the Reel during the clip
    rows = {f'hook{i}': (t, hsz, 'Bold') for i, t in enumerate(hl[:3])}
    import platchips as PC                          # platform chips under the hook (Mohammad, 4 Dec 2026): from the job's
    plats = PC.cover(PC.names(job))                 # "platforms" only, never guessed; four at most, one row (20:30 Dubai, 2)
    if one_pattern():                               # chips on every cover or on none (Mohammad, 13 Dec 2026): most jobs
        plats = []                                  # carry no platform list, so none on the cover; the body keeps them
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
    placed = layout_top(rows, shift)
    top = placed[0][2] - rows[placed[0][0]][1] - 30
    acc = G.ACCENTS.get(theme, A.AZURE)
    col = {'kind': acc, 'hook0': A.INK, 'hook1': A.INK, 'hook2': A.INK, 'game': A.INK, 'fact': A.INK, 'src': A.BODY}   # the hook is ink with a dark edge on every theme; the theme colour is the chip's only (advisor, 6 Dec 2026)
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
            md.text((W - R, y), t, font=A.F(rows[k][2], rows[k][1]), anchor='rs', fill=255,
                    **(dict(stroke_width=EDGE, stroke_fill=255) if k.startswith('hook') else {}), **G.AR)
    if shade:                                      # rule 5 (12 Dec 2026, one cover pattern): no calm area reads, so a soft
        sm_ = mask.resize((W // 4, H // 4)).filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(12))
        sh_ = Image.new('RGBA', (W, H), (0, 0, 0, 255))   # shade behind the text only, never across the whole picture
        sh_.putalpha(sm_.resize((W, H), Image.BILINEAR).point(lambda v: int(min(150, v * 0.9))))
        im.alpha_composite(sh_)
    strength = 1.0                                 # one soft shadow on the letters, as agreed on 1 Dec 2026
    soft = mask.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(int(10 + 6 * strength)))
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 255)); sh.putalpha(soft.point(lambda v: int(min(255, v * (0.8 + 0.4 * strength)))))
    im.alpha_composite(sh)
    d = ImageDraw.Draw(im)
    for k, t, y in placed:
        if k == 'plat':
            PC.draw(d, plats, W - R, y)
            continue
        d.text((W - R, y), t, font=A.F(rows[k][2], rows[k][1]), anchor='rs', fill=col[k] + (255,),
               **(dict(stroke_width=EDGE, stroke_fill=EDGE_COL) if k.startswith('hook') else {}), **G.AR)
    label = str(job.get('label') or '')
    import certainty as CT
    if label:                                              # the news kind lives in the chip only (3 Dec 2026)
        G._chip(d, label, W - R, reel.HEAD_TOP + 75, CT.colour(job, acc), A.GROUND, size=reel.CHIP_SIZE)   # the body's chip colour (4 Dec)
    m = Image.open(reel.mark_layer(path + '.mark.png')).convert('RGBA')
    im.alpha_composite(m)
    reel.grid_corner_clear(im, 'opener')
    if placed[-1][2] > reel.GRID_TOP + W * 4 // 3 or top < reel.GRID_TOP:
        raise ValueError('opener: text outside the 3:4 grid window')
    im.save(path)
    x0_ = L
    if one_pattern():                              # rule 5 (12 Dec 2026): the text's own width, right-aligned, so a face on
        wid = [probe.textlength(t, font=A.F(rows[k][2], rows[k][1]), **G.AR) for k, t, _ in placed if k != 'plat']
        if plats and 'plat' in rows:               # the left of a short hook is not counted as under it
            fc_ = A.F('Bold', PC.CHIP)
            wid += [sum(probe.textlength(nm, font=fc_) + 36 for nm in row) + PC.GAP * (len(row) - 1)
                    for row in PC._rows(plats)]
        x0_ = max(L, int(W - R - max(wid + [0]) - 24))
    return path, (x0_, top, W - R, placed[-1][2] + 20)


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
        return [g for g in out if g[1]]       # the builder named the games: as written
    by = {}
    for it in job.get('footage') or []:
        f = it.get('file') if isinstance(it, dict) else None
        g = (it.get('game') or job.get('game')) if isinstance(it, dict) else None   # the story's own footage is its game
        if f and g and str(f).lower().endswith(VIDEO_EXT) and os.path.exists(os.path.join(upath, f)):
            by.setdefault(g, []).append(f)
    if len(by) < 2:
        return []
    names = list(by)
    if any(same_game(a, b, job) for i, a in enumerate(names) for b in names[i + 1:]):
        print(f'opener: one game, not a split cover ({", ".join(names)})', flush=True)   # 7 Dec 2026
        return []
    text = ' '.join(str(job.get(k) or '') for k in ('headline', 'spoken')).lower()
    return sorted(by.items(), key=lambda g: (text.find(g[0].lower()) if g[0].lower() in text else 10 ** 6))


def _gray(im, w=48, h=96):
    import numpy as np
    return np.asarray(im.convert('L').resize((w, h)), dtype=np.float32)


def _corr(a, b):
    import numpy as np
    a, b = a - a.mean(), b - b.mean()
    d = float(np.sqrt((a * a).sum() * (b * b).sum()))
    return float((a * b).sum() / d) if d > 1e-6 else 0.0


REPEAT_MAX = 0.80        # two parts of a cover this alike are the same picture twice (Galactic Racer, 7 Dec 2026)
SEAM_RATIO = 6.0         # a column edge this much stronger than the picture's typical one, top to bottom, is a seam


def cover_defects(path, split=False):
    """What makes a cover broken (Mohammad, 7 Dec 2026, 3): a repeated copy of itself (the left and right halves, or
    two shifted strips, alike), or a hard vertical seam (one column edge far stronger than the rest, top to bottom).
    A two-game split cover is checked for the repeat only: its divider is the design. Returns a list of reasons."""
    import numpy as np
    from PIL import Image
    im = Image.open(path).convert('RGB')
    W_, H_ = im.size
    out = []
    left, right = im.crop((0, 0, W_ // 2, H_)), im.crop((W_ - W_ // 2, 0, W_, H_))
    g = _gray(im, 192, 96)                       # the right half against the left one, shifted sideways: a copy of
    half = g.shape[1] // 2                       # the picture placed twice reads alike at some shift
    L_, R_ = g[:, :half], g[:, half:half * 2]
    best = -1.0
    for sh in range(0, half // 2, 2):
        best = max(best, _corr(L_[:, sh:], R_[:, :half - sh]), _corr(L_[:, :half - sh], R_[:, sh:]))
    if best > REPEAT_MAX:
        out.append(f'repeated copy of itself (halves alike {best:.2f})')
    if not split:
        ga = np.asarray(im.convert('L').resize((W_ // 2, H_ // 4)), dtype=np.float32)
        dx = np.abs(np.diff(ga, axis=1))
        strong = (dx > 40).mean(axis=0)          # the share of rows where each column edge is hard
        typ = float(np.median(dx.mean(axis=0))) + 1e-3
        for c in range(4, dx.shape[1] - 4):
            if strong[c] > 0.85 and dx[:, c].mean() > SEAM_RATIO * typ:
                out.append(f'hard vertical seam at x {c * 2} px')
                break
    return out


def logo_safe_focus(art, ww, focus):
    """The window's focus moved so the art's own text (its logo) is either whole inside the 9:16 window or fully
    outside it (Mohammad, 7 Dec 2026, 2): the nearest focus that cuts no text box; the focus as given when none can."""
    import framepick as FP
    if ww >= 1.0:
        return focus
    try:
        boxes = [w[1:5] for w in FP.words(art)]
    except Exception:                            # noqa: BLE001
        boxes = []
    if not boxes:
        return focus
    def cuts(f):
        x0 = (1 - ww) * f
        x1 = x0 + ww
        return sum(1 for b in boxes if b[0] < x0 < b[2] or b[0] < x1 < b[2])
    if not cuts(focus):
        return focus
    for d in [k / 100 for k in range(1, 101)]:
        for f in (focus - d, focus + d):
            if 0 <= f <= 1 and not cuts(f):
                print(f'opener: key art focus {focus:.2f} -> {f:.2f}: the logo whole or outside the frame', flush=True)
                return round(f, 3)
    return focus


def same_game(a, b, job):
    """True when two footage 'games' are one game (a demo, an update or a mode of the story's game): one name inside
    the other, or the story's text naming only one of them (Galactic Racer and its Speed Legends demo, 7 Dec 2026)."""
    na, nb = _nm(a), _nm(b)
    if not na or not nb or na in nb or nb in na:
        return True
    text = _nm(' '.join(str(job.get(k) or '') for k in ('headline', 'opener_hook', 'hook', 'hook_short')))
    return not (na in text and nb in text)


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
    cap = assets_cap()
    for side, (game, full, fo, v, sh) in enumerate(chosen):
        im = Image.open(full).convert('RGB')
        iw, ih = im.size
        k = max(hw / iw, H / ih)
        if cap and sh and sh[1] is not None and k > cap:   # B7 (assets station): a footage half past 2x is never
            print(f'opener: split cover: {game} would need {k:.2f}x; the single cover follows (2x cap)', flush=True)
            return None                         # cropped: the single cover (rule 10's band frame) follows
        im = im.resize((max(hw, round(iw * k)), max(H, round(ih * k))), Image.LANCZOS)
        x, y = round((im.width - hw) * fo), round((im.height - H) * 0.3)
        out.paste(im.crop((x, y, x + hw, y + H)), (W - hw if side == 0 else 0, 0))
    fr = f'{tmp}/f300.png'
    out.save(fr)
    if len({os.path.abspath(c[1]) for c in chosen}) < 2 or cover_defects(fr, split=True):
        print('opener: split cover: both halves show the same picture; the single cover follows', flush=True)
        return None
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


HOOK_HALF = 0.56        # the hook block ends in the upper half of the frame (7 Dec 2026, 2)
MAX_ENLARGE = 1.5       # a cover picture is never enlarged past 1.5x (Mohammad, 8 Dec 2026): above it, whole and smaller
SCALES, WHOLE = {}, set()
FORCE_WHOLE = False     # job["cover_whole_art"]: the key art always whole in its own frame (Persona orchestra, 8 Dec 2026)


MAX_FOOTAGE_FILL = 2.0  # a footage frame needing more than 2x to fill 9:16 is never cropped (Mohammad, 10 Dec 2026, KOTOR v1:
                        # a letterboxed 720p frame went to cover at 3.6x): it is shown whole in the band layout


def assets_cap():
    """The assets station's 2x cap (B7, 11 Dec 2026) when ops/cadence.json "stations": {"assets": true}; else None."""
    try:
        import stations as ST_
        return MAX_FOOTAGE_FILL if ST_.enabled('assets') else None
    except Exception:                           # noqa: BLE001
        return None


def band_frame(im, out):
    """The frame whole at full width (at most 1.5x) on the template ground with its wave lines, in the band layout's
    picture place, never a blur of itself (Mohammad, 10 Dec 2026, rule 10)."""
    from PIL import Image
    import fast_ar as A
    import reel
    W, H = reel.W, reel.H                       # the module had no W/H: NameError, the Reel went out with no cover
    g = A._waves(W, H, 'stylized', seed=7).convert('RGB')   # (007, Humankind II, Lords of the Fallen II, Game Pass,
    k = min(W / im.width, 1.5)                              # The Witcher 4 wishlists; fixed 13 Dec 2026)
    fw, fh = round(im.width * k), round(im.height * k)
    fr = im.resize((fw, fh), Image.LANCZOS)
    g.paste(fr, ((W - fw) // 2, 580 if fh <= 620 else max(520, (H - fh) // 2)))
    g.save(out)
    return round(k, 2)


def whole_art(im, out, focus=0.5):
    """The art whole, at most 1.5x, in a rounded frame on its own blurred and dimmed copy, in the lower part of the cover
    so the hook and chips sit above it on the blur (Mohammad, 8 Dec 2026; the frame samples' whole-art cover)."""
    from PIL import Image, ImageDraw, ImageFilter, ImageEnhance
    import reel
    W, H = reel.W, reel.H
    if im.width / im.height > 1.3:              # wide art: a 4:5 section at the cover's focus, never enlarged, so the
        cw = round(im.height * 0.8)             # picture fills the frame instead of a thin strip (Onimusha, 8 Dec)
        x0 = max(0, min(im.width - cw, round((im.width - cw) * focus)))
        im = im.crop((x0, 0, x0 + cw, im.height))
    iw, ih = im.size
    k = max(W / iw, H / ih)
    bg = im.resize((max(W, round(iw * k)) + 1, max(H, round(ih * k)) + 1), Image.BILINEAR)
    l, t = (bg.width - W) // 2, (bg.height - H) // 2
    bg = ImageEnhance.Brightness(bg.crop((l, t, l + W, t + H)).filter(ImageFilter.GaussianBlur(36))).enhance(0.55)
    s = min(MAX_ENLARGE, 1000 / iw, 1050 / ih)
    fw, fh = round(iw * s), round(ih * s)
    fg = im.resize((fw, fh), Image.LANCZOS)
    m = Image.new('L', (fw, fh), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, fw - 1, fh - 1), 34, fill=255)
    x, y = (W - fw) // 2, max(760, H - 380 - fh)
    sh = Image.new('L', (W, H), 0)
    ImageDraw.Draw(sh).rounded_rectangle((x - 6, y + 4, x + fw + 6, y + fh + 14), 40, fill=150)
    bg.paste((0, 0, 0), (0, 0), sh.filter(ImageFilter.GaussianBlur(16)))
    bg.paste(fg, (x, y), m)
    bg.save(out)


KEYART_HOLD = 1.0       # the key art cover holds about a second, then cuts into the trailer (Mohammad, 7 Dec 2026, 3)
STEAM_SEARCH = 'https://store.steampowered.com/api/storesearch/?term={q}&l=english&cc=US'
_STEAM = {}


def steam_app(game):
    """The Steam app id whose name is this game (store search, exact or leading match), or None. Cached per run."""
    import urllib.parse, urllib.request
    g = str(game or '').strip()
    if not g:
        return None
    if g in _STEAM:
        return _STEAM[g]
    app = None
    try:
        req = urllib.request.Request(STEAM_SEARCH.format(q=urllib.parse.quote(g)), headers={'User-Agent': 'Mozilla/5.0'})
        items = json.load(urllib.request.urlopen(req, timeout=15)).get('items') or []
        key = _nm(g)
        for it in items:
            n = _nm(it.get('name') or '')
            # the exact game, or the base game of a DLC or edition named after it ("<game> - <DLC>"); never a longer
            # name that only contains it (exact game rule, 11 Dec 2026: «Ace Attorney» is not «Ace Attorney
            # Investigations Collection»). Off switch footage_exact_game: the old leading match comes back.
            longer = n.startswith(key + ' ')
            try:
                import exactgame as EG_
                longer = longer and not EG_.enabled()
            except Exception:                   # noqa: BLE001
                pass
            if n == key or longer or key.startswith(n + ' ') and len(n) >= 6:
                app = int(it['id'])
                break
    except Exception as e:                      # noqa: BLE001  never a hold: the other sources
        print(f'opener: steam search for {g}: {type(e).__name__}', flush=True)
    _STEAM[g] = app
    return app


STEAM_ASSETS = 'https://api.steampowered.com/IStoreBrowseService/GetItems/v1/'
STEAM_CDN = 'https://shared.akamai.steamstatic.com/store_item_assets/'


def steam_art(app):
    """{'portrait': url, 'hero': url} for a Steam app from the store's own asset list (newer apps keep their art under
    hashed paths, so library_600x900_2x.jpg at the old address is missing: Spyro, 7 Dec 2026); the old addresses when
    the list cannot be read."""
    import urllib.parse, urllib.request
    old = {'portrait': f'https://cdn.akamai.steamstatic.com/steam/apps/{app}/library_600x900_2x.jpg',
           'hero': f'https://cdn.akamai.steamstatic.com/steam/apps/{app}/library_hero.jpg'}
    try:
        q = json.dumps({'ids': [{'appid': int(app)}], 'context': {'language': 'english', 'country_code': 'US'},
                        'data_request': {'include_assets': True}})
        req = urllib.request.Request(STEAM_ASSETS + '?' + urllib.parse.urlencode({'input_json': q}),
                                     headers={'User-Agent': 'Mozilla/5.0'})
        a = (json.load(urllib.request.urlopen(req, timeout=15))['response']['store_items'][0].get('assets') or {})
        fmt = a.get('asset_url_format')
        if not fmt:
            return old
        url = lambda k: STEAM_CDN + fmt.replace('${FILENAME}', a[k]) if a.get(k) else None
        return {'portrait': url('library_capsule_2x') or url('library_capsule') or old['portrait'],
                'hero': url('library_hero_2x') or url('library_hero') or old['hero']}
    except Exception as e:                      # noqa: BLE001
        print(f'opener: steam assets for {app}: {type(e).__name__}', flush=True)
        return old


SUBJECT_WORDS = {                                # the kind of item a story is about, from its own words (7 Dec 2026)
    'dlc': ('توسعة', 'حزمة التوسعة', 'الموجة الثانية', 'الموجة الأولى', 'الموجة الثالثة', 'محتوى إضافي', 'DLC',
            'Expansion Pass', 'expansion'),
    'update': ('تحديث',),
    'edition': ('إصدار خاص', 'نسخة خاصة', 'نسخة فاخرة', 'نسخة المجمع', 'Edition'),
    'event': ('فعالية', 'بطولة', 'حفل', 'مهرجان'),
}


def art_subject(job):
    """'dlc' | 'update' | 'edition' | 'event' | None: the item the story is about when it is not the base game. The job
    may name it ("art_subject"); otherwise the headline and the hook are read (the spoken text names updates in passing,
    so it is not read)."""
    v = job.get('art_subject')
    if v is not None:
        return str(v) or None
    text = ' '.join(str(job.get(k) or '') for k in ('headline', 'opener_hook', 'hook', 'hook_short'))
    for kind, words in SUBJECT_WORDS.items():
        if any(w.lower() in text.lower() for w in words):
            return kind
    return None


STAND_IN_RE = re.compile(r'(?:اللقطات|لقطات|الصور)\s*:?\s*(?:المعروضة\s+)?(?:في الفيديو\s+)?(?:من\s+)?لعبة\s+'
                         r'([A-Za-z][^\n،,.·]*)')


def stand_in(job):
    """The other game's name when the job's pictures come from a different game than the one in the headline (the
    credit or the spoken text says «اللقطات من لعبة X», or "stand_in": "X"), else ''. Such art never puts X's logo on the
    cover (Mohammad, 9 Dec 2026: Injustice 2 and Fallout 76 logos on covers about Injustice 3 and a Fallout TV show)."""
    v = job.get('stand_in')
    if isinstance(v, str) and v.strip():
        return v.strip()
    head = str(job.get('headline') or '')
    texts = [str(job.get('spoken') or '')] + [str(c[2]) for c in job.get('credits') or [] if isinstance(c, list) and len(c) > 2]
    for t in texts:
        m = STAND_IN_RE.search(t)
        if m:
            other = m.group(1).strip()
            if other and other.split()[0] and other not in head:
                return other
    return ''


def cover_sources(job, upath, tmp):
    """[(kind, local path, url)] in Mohammad's cover order (7 Dec 2026, 1): a people story's credited photo; an event's
    official art; the game's official key art: the key art kept for this game (game-art file), Steam's portrait capsule
    (library_600x900_2x, for the job's Steam apps or the app the store search names), the store hero art of the
    official PlayStation, Nintendo or Xbox page (og:image), the press kit's key art in the job; Steam's landscape hero
    last. [] when none exists: then a trailer frame under the cover rules."""
    import framepick as FP
    out, seen = [], set()

    def add(kind, path, url=None):
        if path and path not in seen and os.path.exists(path):
            seen.add(path)
            out.append((kind, path, url))
    pw = job.get('person_window') or {}
    if pw.get('photo_file'):
        add('person photo', os.path.join(upath, pw['photo_file']))
        if out:
            return out
    art_dir = os.path.join(upath, 'art')
    if one_pattern() and is_people(job):         # round 2, 3e (13 Dec 2026): a people story looks for the person's
        for u, f in person_page_photos(job, art_dir):   # official photo on its primary page before the game art
            add('person photo (primary page)', f, u)
        if out:
            return with_screens(job, fresh_only(job, out))
    kind_ = art_subject(job)                    # the image comes from the thing the story is about (Mohammad, 7 Dec
    if kind_:                                   # 2026): a DLC, update, edition or event uses its own official art first
        for it in job.get('footage') or []:
            if isinstance(it, dict) and it.get('kind') == 'keyart' and it.get('subject') and it.get('file'):
                add(f'{kind_} art (official)', os.path.join(upath, it['file']), it.get('url'))
        if out:
            job['cover_art_subject'] = kind_
            print(f"opener: cover art from the {kind_} itself ({len(out)} official image(s)); the base game's art is "
                  'not used', flush=True)
            return out
        job['cover_base_art'] = (f"base game art for a {kind_} story: no official art for the {kind_} itself in the job "
                                 '(footage items with "kind": "keyart", "subject": true)')
        print(f"opener: {job['cover_base_art']}", flush=True)
    for url in story_images(job):               # the story's own official picture first (Mohammad, 9 Dec 2026: the
        add('story image (official)', FP.fetch(url, art_dir), url)   # PlayStation Wrap-Up card read better than key art)
    ev = job.get('event_art')
    if ev:
        add('event art', FP.fetch(ev, art_dir) if str(ev).startswith('http') else os.path.join(upath, ev),
            ev if str(ev).startswith('http') else None)
    items = [it for it in job.get('footage') or [] if isinstance(it, dict)]
    for it in items:
        if it.get('kind') == 'event' and it.get('file'):
            add('event art', os.path.join(upath, it['file']), it.get('url'))
    game = job.get('game')
    standin = stand_in(job)                     # the art is another game's (Mohammad, 9 Dec 2026): never its logo on the
    if standin:                                 # cover; Steam's logo-free hero art in place of the portrait capsule
        print(f'opener: stand-in art ({standin}): logo-free art only on the cover', flush=True)
    for r in ([] if standin else FP.recall(game, ['keyart'])[:2]):
        if r.get('url'):
            add('key art (kept)', FP.fetch(r['url'], art_dir), r['url'])
    apps = []
    for it in items:
        if it.get('steam') and int(it['steam']) not in apps:
            apps.append(int(it['steam']))
    if not apps:
        a = steam_app(job.get('game_short') or game) or steam_app(game)
        if a:
            apps.append(a)
    arts = {app: steam_art(app) for app in apps[:2]}
    for app in apps[:2]:
        u = arts[app]['hero' if standin else 'portrait']
        add('key art (Steam hero, no logo)' if standin else 'key art (Steam portrait)', FP.fetch(u, art_dir), u)
    pages = [job.get('footage_source')] + [it.get('page') for it in items if it.get('page')]
    for nm in dict.fromkeys(x for x in (job.get('game_short'), game) if x):   # the PlayStation store page by the game's
        slug = re.sub(r'[^a-z0-9]+', '-', re.sub(r"[™®©':]", '', str(nm).lower()).replace('&', 'and')).strip('-')
        if slug:                                # name (Fortnite and Spyro, 7 Dec 2026: no Steam art with the character)
            pages.append(f'https://www.playstation.com/en-us/games/{slug}/')
    for pg in ([] if standin else pages):       # store hero art carries the game's logo
        if pg and any(h in pg for h in ('playstation.com', 'nintendo.com', 'xbox.com')):
            img = FP._og_image(pg)
            if img:
                add('key art (store hero)', FP.fetch(img, art_dir), img)
    for it in items:
        if it.get('kind') == 'keyart' and it.get('file'):
            add('key art (press kit)', os.path.join(upath, it['file']), it.get('url'))
    for app in apps[:1]:
        u = arts[app]['hero']
        add('key art (Steam hero)', FP.fetch(u, art_dir), u)
    if one_pattern():                           # rule 7 (12 Dec 2026): story art, then the wide key or hero art, then box
        out = sorted(out, key=lambda c: ladder_tier(c[0]))   # art (cropped into its artwork); the order inside a rung kept
        return with_screens(job, fresh_only(job, out))
    return fresh_only(job, out)


def with_screens(job, out):
    """Round 2 (13 Dec 2026, 3b and 3c): after the art, the game's official Steam screenshots, so a cover whose art fails
    (a cut logo, no subject the detectors find, a face under the hook) tries another official picture of the same game
    before it falls back. Never ahead of the art; a screenshot already in the list is not added twice."""
    have = {u for _, _, u in out if u}
    try:
        extra = [c for c in steam_screens(job) if c[2] not in have]
    except Exception as e:                       # noqa: BLE001
        print(f'opener: steam screenshots: {type(e).__name__}', flush=True)
        extra = []
    if extra:
        print(f'opener: {len(extra)} official Steam screenshot(s) after the art', flush=True)
    return list(out) + extra


def is_people(job):
    """A story about a person (people kind, a person on the job, or a person window)."""
    return bool(job.get('subject_person') or job.get('person') or (job.get('person_window') or {}).get('name')
                or str(job.get('story_class') or job.get('template') or '').lower() in ('people', 'person'))


def person_page_photos(job, art_dir, limit=10):
    """[(url, path)] pictures on the story's official primary pages that show one clear face, 600 px wide or more
    (round 2, 13 Dec 2026, 3e). Only official pages (publisher, platform, store, the studio's own site in the job's
    "person_pages"); never another outlet's photography."""
    import urllib.parse
    import urllib.request
    import framepick as FP
    pages = list(job.get('person_pages') or [])
    sid = job.get('story')
    p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'newsroom', 'stories', f'{sid}.json')
    try:
        story = json.load(open(p, encoding='utf-8')) if sid and os.path.exists(p) else {}
    except ValueError:
        story = {}
    official = tuple(FP.OFFICIAL_PAGES) + STORY_PAGES
    for src in story.get('sources') or []:
        u = src.get('url') if isinstance(src, dict) else None
        if u and src.get('role') in (None, 'primary') and any(h in u for h in official):
            pages.append(u)
    out = []
    for pg in dict.fromkeys(pages):
        try:
            req = urllib.request.Request(pg, headers={'User-Agent': 'Mozilla/5.0 (DigitalLounge render)'})
            html = urllib.request.urlopen(req, timeout=8).read(800000).decode('utf-8', 'ignore')
        except Exception:                        # noqa: BLE001
            continue
        srcs = re.findall(r'<img[^>]+src=["\']([^"\']+\.(?:jpe?g|png|webp)[^"\']*)', html, re.I)
        for u in list(dict.fromkeys(urllib.parse.urljoin(pg, x.replace('&amp;', '&')) for x in srcs))[:limit]:
            f = FP.fetch(u, art_dir)
            try:
                from PIL import Image
                if not f or Image.open(f).size[0] < 600:
                    continue
                det = FP.detect([f])[0]
            except Exception:                    # noqa: BLE001
                continue
            if det.get('face'):
                out.append((u, f))
        if out:
            break
    if out:
        print(f'opener: {len(out)} official photo(s) of the person on the story\'s primary page', flush=True)
    return out[:3]

STORY_IMAGE_MIN_W = 1000     # a story picture narrower than this reads soft on the 1080-wide cover
STORY_PAGES = ('blog.playstation.com', 'news.xbox.com', 'nintendo.com', 'store.steampowered.com',
               'playstation.com', 'xbox.com')


def story_images(job):
    """Official pictures of this story (9 Dec 2026): the job's "story_image" (a url or a list), then the og:image of
    the story file's primary sources when the page is an official one (a publisher, platform or store page), 1000 px
    wide or more. Another outlet's picture is never used (its logo and its photography are its own)."""
    import framepick as FP
    urls = job.get('story_image') or []
    urls = [urls] if isinstance(urls, str) else list(urls)
    story = {}
    sid = job.get('story')
    p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'newsroom', 'stories', f'{sid}.json')
    try:
        story = json.load(open(p, encoding='utf-8')) if sid and os.path.exists(p) else {}
    except ValueError:
        story = {}
    official = tuple(FP.OFFICIAL_PAGES) + STORY_PAGES
    for src in story.get('sources') or []:
        u = src.get('url') if isinstance(src, dict) else None
        if not u or (isinstance(src, dict) and src.get('role') not in (None, 'primary')):
            continue
        if any(h in u for h in official):
            img = FP._og_image(u)
            if img:
                urls.append(img)
    out = []
    for u in dict.fromkeys(urls):
        f = FP.fetch(u, os.path.join(tempfile.gettempdir(), 'story-art'))
        try:
            from PIL import Image
            w = Image.open(f).size[0] if f else 0
        except Exception:                       # noqa: BLE001
            w = 0
        if w >= STORY_IMAGE_MIN_W:
            out.append(u)
        elif f:
            print(f'opener: story image {u[:80]} is {w} px wide (under {STORY_IMAGE_MIN_W}); not used', flush=True)
    return out


def fresh_only(job, out, days=14, bits=10):
    """Cover candidates minus the art this game's covers used in the last `days` days (Mohammad, 9 Dec 2026: three GTA
    VI covers on the grid were the same Ultimate Edition box art). Same url, or a picture within `bits` of 64 of a used
    one, is left out; with every candidate used, [] (the cover then comes from a clean trailer frame)."""
    import framepick as FP
    used = FP.recent_covers(job.get('game'), days) if job.get('game') else []
    if used:                                    # a rebuild of the same story keeps its own art; only other stories' covers
        used = [u for u in used if not job.get('name') or u.get('name') != job.get('name')]   # count (13 Dec 2026)
    other = [] if job.get('cover_repeat_ok') else FP.recent_covers_all(1, skip_game=job.get('game'))
    if other:                                   # guard 3 (order 9 Dec 2026): never the same art on two covers within 24 hours,
        def _taken(path, url):                  # whatever the game; with no other official art, reuse is allowed
            h = FP.dhash(path)
            return any((url and u.get('url') == url) or (h is not None and u.get('hash') is not None and
                       bin(int(u['hash']) ^ h).count('1') <= bits) for u in other)
        fresh = [c for c in out if not _taken(c[1], c[2])]
        if fresh and len(fresh) < len(out):
            print('opener: cover art another Reel used in the last 24 hours left out: '
                  + '; '.join(k for k, p, u in out if (k, p, u) not in fresh), flush=True)
            out = fresh
    if not used or job.get('cover_repeat_ok'):
        return out
    keep, gone = [], []
    t_now = time.time()                         # a game's key art is often one collage in several crops (GTA VI): after a
    ka_recent = any(str(u.get('kind_used', 'key art')).startswith('key art') and   # key art cover, the next 3 days
                    t_now - time.mktime(time.strptime(u.get('at', '1970-01-01'), '%Y-%m-%d')) <= 4 * 86400
                    for u in used)              # skip key art altogether (Mohammad, 9 Dec 2026: the replay's two GTA
    for kind, path, url in out:                 # covers were two crops of the same art)
        h = FP.dhash(path)
        same = any((url and u.get('url') == url) or (h is not None and u.get('hash') is not None and
                   bin(int(u['hash']) ^ h).count('1') <= bits) for u in used)
        same = same or (ka_recent and kind.startswith('key art'))
        (gone if same else keep).append((kind, path, url))
    if gone:
        names = sorted({str(u.get('name') or '') for u in used if u.get('name')})
        print(f"opener: cover art used in the last {days} days for {job.get('game')} ({', '.join(names)[:120]}): "
              + '; '.join(k for k, _, _ in gone) + (' left out' if keep else ' left out; the cover comes from a trailer frame'),
              flush=True)
        job['cover_repeat_skipped'] = [k for k, _, _ in gone]
    if gone and not keep and one_pattern():     # round 2, 3c (Mohammad, 13 Dec 2026): the repeat rule never bars a game's
        shots = steam_screens(job)               # only official art: a different official picture of the same game first
        if shots:                                # (Steam screenshots, the store's own), else the art itself again
            print(f'opener: key art used lately; {len(shots)} official screenshot(s) of the game instead', flush=True)
            return shots
        print('opener: key art used lately and no other official picture; the art is used again (never the logo)',
              flush=True)
        job['cover_repeat_reuse'] = True
        return gone
    return keep


def logo_box(art, logo, focus, min_inliers=12):
    """Where the game's own logo sits in `art`, by its shape (round 2, 13 Dec 2026, 3d: a stylised METRO logo was cut at
    the edge and the text reader did not see it): ORB features of the official logo picture (transparent PNG, put on
    grey) matched into the art, a RANSAC homography, the logo's corners mapped. Returns (x0, y0, x1, y1) in the cover
    crop's coordinates (0..1, unclipped: below 0 or above 1 is outside the frame), or None when it is not found."""
    if not logo or not os.path.exists(logo):
        return None
    try:
        import cv2
        import numpy as np
        import reel
        from PIL import Image
        lg = Image.open(logo).convert('RGBA')
        g = Image.new('RGBA', lg.size, (128, 128, 128, 255))
        g.alpha_composite(lg)
        im = Image.open(art).convert('RGB')
        iw, ih = im.size
        q = 1200 / max(iw, ih) if max(iw, ih) > 1200 else 1.0
        a_ = cv2.cvtColor(np.asarray(im.resize((round(iw * q), round(ih * q)))), cv2.COLOR_RGB2GRAY)
        l0 = np.asarray(g.convert('L'))
        best = None
        for frac in (0.25, 0.45, 0.7):           # the logo at a few sizes against the art (ORB covers about 4x each)
            lw = max(60, round(a_.shape[1] * frac))
            lgs = cv2.resize(l0, (lw, max(12, round(l0.shape[0] * lw / l0.shape[1]))))
            orb = cv2.ORB_create(nfeatures=1500)
            k1, d1 = orb.detectAndCompute(lgs, None)
            k2, d2 = orb.detectAndCompute(a_, None)
            if d1 is None or d2 is None or len(k1) < 8 or len(k2) < 8:
                continue
            m = sorted(cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(d1, d2), key=lambda x: x.distance)[:300]
            if len(m) < min_inliers:
                continue
            src = np.float32([k1[x.queryIdx].pt for x in m]).reshape(-1, 1, 2)
            dst = np.float32([k2[x.trainIdx].pt for x in m]).reshape(-1, 1, 2)
            Hm, msk = cv2.findHomography(src, dst, cv2.RANSAC, 6.0)
            n_in = int(msk.sum()) if msk is not None else 0
            if Hm is None or n_in < min_inliers or (best and n_in <= best[0]):
                continue
            h_, w_ = lgs.shape
            c = cv2.perspectiveTransform(np.float32([[0, 0], [w_, 0], [w_, h_], [0, h_]]).reshape(-1, 1, 2), Hm)
            xs, ys = c[:, 0, 0] / q / iw, c[:, 0, 1] / q / ih
            bw, bh = xs.max() - xs.min(), ys.max() - ys.min()
            if not (0.03 < bw < 1.2 and 0.01 < bh < 1.0):   # a degenerate fit is not a logo
                continue
            best = (n_in, (float(xs.min()), float(ys.min()), float(xs.max()), float(ys.max())))
        if not best:
            return None
        W, H = reel.W, reel.H
        k = max(W / iw, H / ih)
        sw, sh = max(W, round(iw * k)), max(H, round(ih * k))
        x_, y_ = round((sw - W) * focus), round((sh - H) * 0.3)
        a0, b0, a1, b1 = best[1]
        return ((a0 * sw - x_) / W, (b0 * sh - y_) / H, (a1 * sw - x_) / W, (b1 * sh - y_) / H)
    except Exception as e:                       # noqa: BLE001  no reading: the other checks stand
        print(f'opener: logo shape match: {type(e).__name__}: {e}', flush=True)
        return None


def logo_blobs(path, side=600):
    """Bright, near-white lettering blobs (a logo's lettering is most often white or pale on the art): connected areas of
    bright, unsaturated pixels joined horizontally, between 3% and 25% of the picture's height, at least 8% of its width,
    with edges inside (letters, not a cloud). (x0, y0, x1, y1) in 0..1. Round 2, 13 Dec 2026, 3d."""
    import cv2
    import numpy as np
    from PIL import Image
    im = Image.open(path).convert('RGB')
    q = side / max(im.size)
    a = np.asarray(im.resize((max(1, round(im.width * q)), max(1, round(im.height * q)))))
    H, W = a.shape[:2]
    hsv = cv2.cvtColor(a, cv2.COLOR_RGB2HSV)
    m = ((hsv[..., 2] > 205) & (hsv[..., 1] < 60)).astype('uint8') * 255
    edges = cv2.Canny(cv2.cvtColor(a, cv2.COLOR_RGB2GRAY), 80, 200)
    k = cv2.getStructuringElement(cv2.MORPH_RECT, (max(3, W // 60), 3))
    mj = cv2.morphologyEx(m, cv2.MORPH_CLOSE, k)
    n, lab, st, _ = cv2.connectedComponentsWithStats(mj)
    out = []
    for i in range(1, n):
        x, y, w, h, area = st[i]
        if not (0.03 * H <= h <= 0.25 * H and w >= 0.15 * W and w >= 1.5 * h):
            continue
        fill = m[y:y + h, x:x + w].mean() / 255
        edens = edges[y:y + h, x:x + w].mean() / 255
        if 0.2 <= fill <= 0.8 and edens >= 0.08:
            out.append((x / W, y / H, (x + w) / W, (y + h) / H))
    return out


def lettering_safe_focus(art, ww, focus):
    """The nearest crop position (0..1 across the art) whose 9:16 window `ww` wide cuts none of the art's lettering
    blobs (logo_blobs): each one whole inside the window or wholly outside it. The focus unchanged when it already is,
    or when no position is clean (the check after the crop then turns the picture down)."""
    try:
        rows = logo_blobs(art)
    except Exception:                            # noqa: BLE001
        return focus
    if not rows:
        return focus

    def clean(f):
        x0 = f * (1 - ww)
        x1 = x0 + ww
        return all(b[2] <= x0 or b[0] >= x1 or (b[0] >= x0 and b[2] <= x1) for b in rows)
    if clean(focus):
        return focus
    steps = [i / 40 for i in range(41)]
    ok = [f for f in steps if clean(f)]
    if not ok:
        return focus
    f2 = min(ok, key=lambda f: abs(f - focus))
    print(f'opener: crop moved from {focus:.2f} to {f2:.2f} so the art\'s lettering is whole or out of the frame',
          flush=True)
    return f2

def blobs_in_crop(art, focus):
    """logo_blobs of `art` mapped into the cover crop's coordinates (unclipped), as the crop place_one makes."""
    try:
        import reel
        from PIL import Image
        iw, ih = Image.open(art).size
        W, H = reel.W, reel.H
        k = max(W / iw, H / ih)
        sw, sh = max(W, round(iw * k)), max(H, round(ih * k))
        x_, y_ = round((sw - W) * focus), round((sh - H) * 0.3)
        return [((a0 * sw - x_) / W, (b0 * sh - y_) / H, (a1 * sw - x_) / W, (b1 * sh - y_) / H)
                for a0, b0, a1, b1 in logo_blobs(art)]
    except Exception as e:                       # noqa: BLE001
        print(f'opener: lettering check: {type(e).__name__}: {e}', flush=True)
        return []


def steam_screens(job, n=4):
    """[(kind, path, url)] the game's official Steam screenshots (1920 wide), for the cover when its key art was used
    lately (round 2, 13 Dec 2026, 3c). [] when the store cannot be read."""
    import urllib.request
    import framepick as FP
    apps = [int(it['steam']) for it in job.get('footage') or [] if isinstance(it, dict) and it.get('steam')]
    if not apps:
        a = steam_app(job.get('game_short') or job.get('game')) or steam_app(job.get('game'))
        apps = [int(a)] if a else []
    out = []
    for app in apps[:1]:
        try:
            req = urllib.request.Request(f'https://store.steampowered.com/api/appdetails?appids={app}&filters=screenshots',
                                         headers={'User-Agent': 'Mozilla/5.0'})
            d = json.load(urllib.request.urlopen(req, timeout=15)).get(str(app), {})
            shots = (d.get('data') or {}).get('screenshots') or []
        except Exception as e:                   # noqa: BLE001
            print(f'opener: steam screenshots for {app}: {type(e).__name__}', flush=True)
            shots = []
        art_dir = os.path.join(tempfile.gettempdir(), 'cover-screens')
        for sh in shots[:n]:
            u = sh.get('path_full')
            f = FP.fetch(u, art_dir) if u else None
            if f and os.path.exists(f):
                out.append(('screenshot (Steam, official)', f, u))
    return out


def art_rank(v, shift):
    """How a key art ranks for the cover (7 Dec 2026): a clean place for the hook first, then art that shows its
    subject (a character or a face, not a logo on an empty ground), then the cover rules. Ties keep the source order."""
    return (shift is not None, bool(v.get('ok')) and str(v.get('note', '')).startswith('story image'),
            not any(str(w).startswith('no clear subject') for w in v.get('why') or []),
            v.get('subject') in ('face', 'figure'), bool(v.get('ok')))


def hook_shift(frame, box, verify=None, logos=(), low=False):
    """Pixels to move the hook block down (7 Dec 2026, 2): the calmest band in the upper half, never across a face or
    read text. Detail is measured as edge strength under the block (a logo, a face, a busy figure all score high);
    0 keeps the hook under the chip. None when every place in the upper half crosses a face."""
    import framepick as FP
    import reel
    from PIL import Image, ImageFilter, ImageStat
    W, H = reel.W, reel.H
    obs = []
    try:
        det = FP.detect([frame])[0]
        obs = [tuple(f[:4]) for f in (det.get('faces') or [])] + ([tuple(det['face'][:4])] if det.get('face') else [])
        for b in det.get('boxes') or []:        # every person's head: the top fifth of the figure (stylised art)
            if len(b) > 4 and b[4] == 0 and b[3] - b[1] >= 0.2:
                obs.append((b[0], b[1], b[2], b[1] + (b[3] - b[1]) * 0.22))
        hard = []                               # a face box is the face only: the hook keeps off the whole head
        for o in obs:                           # around it (Galactic Racer, 7 Dec 2026: the hook sat on the alien's head)
            w_, h_ = o[2] - o[0], o[3] - o[1]
            hard.append((o[0] - 0.35 * w_, o[1] - 0.6 * h_, o[2] + 0.35 * w_, o[3] + 0.6 * h_))
        read = [tuple(w[1:5]) for w in FP.words(frame)]
        for x0_, y0_, x1_, y1_ in read + [tuple(b) for b in logos]:   # logos read on the source art (the enlarged
                                                                       # crop reads nothing there, Galactic Racer)         # the art's own logo, never under our hook (Galactic Racer, 7 Dec 2026:
            hh = y1_ - y0_                      # off the faces, the hook went onto «GALACTIC RACER»); a read word is
            if hh >= 0.015:                     # one line of a logo block: its lines above and below count too
                hard.append((max(0.0, x0_ - 0.06), max(0.0, y0_ - hh), min(1.0, x1_ + 0.06), min(1.0, y1_ + 1.6 * hh)))
        obs += [tuple(t[:4]) for t in det.get('text') or []] + read
    except Exception as e:                      # noqa: BLE001
        print(f'opener: hook placement read failed ({type(e).__name__}); detail only', flush=True)
        hard = []
    edges = Image.open(frame).convert('L').resize((W // 4, H // 4)).filter(ImageFilter.FIND_EDGES)
    x0, y0, x1, y1 = box
    limit = min(int(H * HOOK_HALF), reel.GRID_TOP + W * 4 // 3) - 10
    if low:                                     # rule 5 (12 Dec 2026, one cover pattern): the calmest area anywhere in the
        limit = reel.GRID_TOP + W * 4 // 3 - 10 # 3:4 grid window, the lower part too when the face fills the upper part
    cands = []
    for s in range(0, max(1, limit - int(y1)) + 1, 20):
        hit = lambda os_: [o for o in os_ if o[0] * W < x1 and o[2] * W > x0 and o[1] * H < y1 + s and o[3] * H > y0 + s]
        if hit(hard):
            continue                            # never across a face
        det_ = ImageStat.Stat(edges.crop((int(x0 / 4), int((y0 + s) / 4), int(x1 / 4), int((y1 + s) / 4)))).mean[0]
        cost = det_ + 40 * len(hit(obs)) + s * 0.01   # read text is as bad as a busy band; a little bias to the top
        cands.append((cost, s))
    for _, s in sorted(cands):                  # the cover judge has the last word (7 Dec 2026, Galactic Racer: the
        if verify is None or verify(s):         # placement missed the alien's face the judge found under the hook)
            return s
    return None


def salient_focus(path, ww):
    """The 9:16 window (left edge share, 0 to 1) over the most colourful and detailed part of a wide art, for art the
    detectors do not read (a dragon, a stylised hero): column sums of saturation times edge strength."""
    from PIL import Image, ImageFilter
    import numpy as np
    im = Image.open(path).convert('RGB')
    im = im.resize((256, max(1, round(im.height * 256 / im.width))))
    hsv = np.asarray(im.convert('HSV'), dtype=np.float32)
    ed = np.asarray(im.convert('L').filter(ImageFilter.FIND_EDGES), dtype=np.float32)
    score = (hsv[..., 1] / 255.0) * (0.3 + hsv[..., 2] / 255.0) * (8 + ed)
    col = score.sum(axis=0)
    w = max(1, int(round(ww * len(col))))
    sums = np.convolve(col, np.ones(w), 'valid')
    i = int(sums.argmax())
    return round(i / max(1, len(col) - w), 3) if len(col) > w else 0.5


def cover_still(job, upath, out):
    """The cover alone, as an image (the proof of Mohammad's 7 Dec 2026 order, 6): the first source in the cover order,
    cropped by the cover rules, the hook placed clear of faces and logos, the text layer on top. Returns a note, or
    None when no key art, photo or event art exists (the Reel would then take a trailer frame)."""
    import hookfirst as HF
    if HF.on():                                 # 25 Dec 2026: every Reel opens hook-first; the old cover only after an undo
        import hookpick as HP
        return HP.still(job, upath, out)
    import framepick as FP
    import reel
    from PIL import Image
    opt = job['opener'] if isinstance(job.get('opener'), dict) else {}
    W, H = reel.W, reel.H
    tmp = tempfile.mkdtemp(prefix='cover-')
    try:
        png, box = card_png(job, opt, f'{tmp}/card.png')
        mask = FP.mask_from(png)
        src = cover_sources(job, upath, tmp)
        if not src:
            return None
        best = None
        for k, (kind, art, url) in enumerate(src[:5]):
            art = FP.unbar(art) if kind != 'person photo' else art
            iw, ih = Image.open(art).size
            ww = min(1.0, ih * W / H / iw)
            focus, v = (FP.best_window(art, ww, mask, 0.5, steps=11, text=False, cover=True) if ww < 1.0
                        else (0.5, FP.judge(art, (0, 0, 1, 1), mask, text=False, cover=True)))
            if ww < 1.0 and v.get('subject') not in ('face', 'figure'):
                focus = salient_focus(art, ww)
            im = Image.open(art).convert('RGB')
            k_ = max(W / im.width, H / im.height)
            im = im.resize((max(W, round(im.width * k_)), max(H, round(im.height * k_))), Image.LANCZOS)
            x, y = round((im.width - W) * focus), round((im.height - H) * 0.3)
            frame_k = f'{tmp}/frame{k}.png'
            im.crop((x, y, x + W, y + H)).save(frame_k)
            sft_ = hook_shift(frame_k, box)
            print(f'opener: cover source {kind}: rules {"pass" if v["ok"] else "fail"}, hook place '
                  f'{"none clear" if sft_ is None else sft_}', flush=True)
            if best is None or art_rank(v, sft_) > art_rank(best[3], best[5]):
                best = (kind, art, focus, v, frame_k, sft_)
        kind, art, focus, v, frame, sft = best
        if sft:
            png, box = card_png(job, opt, f'{tmp}/card.png', shift=sft)
        base = Image.open(frame).convert('RGBA')
        base.alpha_composite(Image.open(png).convert('RGBA'))
        base.convert('RGB').save(out, quality=92)
        return (f'{kind}, focus {focus:.2f}, rules {"pass" if v["ok"] else "; ".join(v["why"][:3])}'
                + (f', hook moved down {sft} px' if sft else '') + (', no clear hook position' if sft is None else ''))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


class CoverFail(Exception):
    """Kept for callers that still name it; never raised since the fallback covers (Mohammad, 6 Dec 2026 evening: a
    cover that fails the check never stops the Reel)."""


def logo_file(job, upath, tmp):
    """The game's official logo on disk, or None: the job's own logo footage item, then Steam's logo.png for every Steam
    app in the job (transparent PNG)."""
    import framepick as FP
    for it in job.get('footage') or []:
        if isinstance(it, dict) and it.get('kind') == 'logo' and it.get('file'):
            p = os.path.join(upath, it['file'])
            if os.path.exists(p):
                return p
    apps = []
    for it in job.get('footage') or []:
        if isinstance(it, dict) and it.get('steam') and int(it['steam']) not in apps:
            apps.append(int(it['steam']))
    m = re.match(r'steam:(\d+)', str(job.get('footage_source') or ''))
    if m and int(m.group(1)) not in apps:
        apps.append(int(m.group(1)))
    if not apps and one_pattern():              # rung 4 (12 Dec 2026): the game's own logo, from the app the store names
        a_ = steam_app(job.get('game_short') or job.get('game')) or steam_app(job.get('game'))
        if a_:
            apps.append(int(a_))
    for app in apps[:2]:
        for k_, url in enumerate(FP.steam_assets(app)['logo']):   # the store's own asset list first (hashed paths)
            try:
                import urllib.request
                dst = os.path.join(tmp, f'logo-{app}-{k_}.png')
                with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=20) as r:
                    open(dst, 'wb').write(r.read())
                from PIL import Image
                Image.open(dst).verify()
                return dst
            except Exception:                       # noqa: BLE001  the next address, then no logo
                continue
    return None


def designed_cover(job, upath, box, tmp, ground=None, logo=None):
    """The last cover fallback (Mohammad, 6 Dec 2026 evening): the game's official logo on the house ground, clear of the
    hook's text box, with the theme's soft glow behind it; with no logo on disk, the game's name in Dubai Bold. The hook
    itself is drawn over it by the card layer, as on every cover. Returns the 1080x1920 PNG path."""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    import reel
    A = reel.A
    W, H = reel.W, reel.H
    im = Image.new('RGB', (W, H), A.GROUND)
    if ground and os.path.exists(ground):     # never the plain house ground (Mohammad, 7 Dec 2026: the GT7 and Taskbar
        g = Image.open(ground).convert('RGB')    # covers went out as a name on flat indigo): the game's own picture,
        k = max(W / g.width, H / g.height)       # filling 9:16, softened and dimmed behind the logo
        g = g.resize((max(W, round(g.width * k)), max(H, round(g.height * k))), Image.LANCZOS)
        l, t = (g.width - W) // 2, (g.height - H) // 2
        g = g.crop((l, t, l + W, t + H)).filter(ImageFilter.GaussianBlur(14))
        im = Image.blend(im, g, 0.55)
    acc = A.THEMES.get(job.get('theme') or 'cold', A.THEMES['cold'])[0] if hasattr(A, 'THEMES') else A.AZURE
    acc = tuple(acc) if isinstance(acc, (tuple, list)) and len(acc) >= 3 else A.AZURE
    x0, y0, x1, y1 = [int(v) for v in box] if box else (0, int(H * 0.55), W, int(H * 0.8))
    top_room = y0 - 300                         # under the chip row
    bot_room = 1480 - y1
    if top_room >= bot_room:
        area = (120, 300, W - 220, max(300 + 200, y0 - 40))
    else:
        area = (120, y1 + 40, W - 220, 1480)
    glow = Image.new('L', (W, H), 0)
    cx, cy = (area[0] + area[2]) // 2, (area[1] + area[3]) // 2
    ImageDraw.Draw(glow).ellipse((cx - 420, cy - 300, cx + 420, cy + 300), fill=120)
    glow = glow.filter(ImageFilter.GaussianBlur(120))
    im = Image.composite(Image.new('RGB', (W, H), acc), im, glow.point(lambda v: v // 2))
    logo = logo or logo_file(job, upath, tmp)
    aw, ah = area[2] - area[0], area[3] - area[1]
    if logo:
        lg = Image.open(logo).convert('RGBA')
        k = min(aw * 0.92 / lg.width, ah * 0.8 / lg.height, 3.0)
        lg = lg.resize((max(1, round(lg.width * k)), max(1, round(lg.height * k))), Image.LANCZOS)
        im.paste(lg, (cx - lg.width // 2, cy - lg.height // 2), lg)
        what = 'official logo'
    else:
        name = str(job.get('game_short') or job.get('game') or '').strip() or 'Digital Lounge'
        d = ImageDraw.Draw(im)
        size = 120
        while size > 48:
            try:
                f = A.F('Bold', size)
            except OSError:                         # no Dubai font on this machine: the plain face, never a stop
                f = ImageFont.load_default(size=size)
            b = d.textbbox((0, 0), name, font=f)
            if b[2] - b[0] <= aw:
                break
            size -= 6
        b = d.textbbox((0, 0), name, font=f)
        d.text((cx - (b[2] - b[0]) // 2, cy - (b[3] - b[1]) // 2), name, font=f, fill=A.INK)
        what = 'game name (no logo found)'
    out = os.path.join(tmp, 'designed-cover.png')
    im.save(out)
    print(f'opener: designed cover: {what} on the house ground', flush=True)
    return out


class TodayCover(Exception):
    """Round 2, 2 (Mohammad, 13 Dec 2026): no official picture met the full-screen rule; the cover is today's."""


TODAY = [False]          # True while today's cover is built after the one pattern gave up (one_pattern() reads False)


def build(job, upath, video, resolved=None):
    """Join the opening card ahead of the finished Reel `video` (in place). Returns a note for the log. With the one
    pattern on and no picture meeting it, today's cover for that story (never the name on our ground while an official
    picture exists; round 2, 13 Dec 2026)."""
    import hookfirst as HF
    if HF.on():                                 # 25 Dec 2026: every Reel opens hook-first; the old cover only after an undo
        import hookpick as HP
        return HP.build(job, upath, video, resolved)
    try:
        return _build(job, upath, video, resolved)
    except TodayCover as e:
        print(f'opener: no picture met the full-screen rule ({str(e)[:300]}); today\'s cover for this story', flush=True)
        TODAY[0] = True
        try:
            note = _build(job, upath, video, resolved)
        finally:
            TODAY[0] = False
        job['cover_rung'] = "today's cover (fallback)"
        job['cover_rule4'] = 'not met: ' + str(e)[:300]
        job['cover_fallback'] = 'today'
        return note


def _build(job, upath, video, resolved=None):
    """One cover build (see build)."""
    import reel
    global FORCE_WHOLE
    SCALES.clear()
    WHOLE.clear()
    FORCE_WHOLE = bool(job.get('cover_whole_art'))
    if isinstance(job.get('game_short'), (list, tuple)):   # a slip may give game_short as a list (10 Dec 2026: TypeError, no cover)
        job['game_short'] = next((str(x) for x in job['game_short'] if x), '') or None
    opt = job['opener'] if isinstance(job.get('opener'), dict) else {}
    secs = float(opt.get('secs') or SECS)
    import hookfirst as HF                          # samples only (22 Dec 2026): nothing without job["hook_first"]
    hf = HF.spec(job)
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
        png, box = HF.card(job, f'{tmp}/card.png') if hf else card_png(job, opt, f'{tmp}/card.png')
        picks = []                                  # the cover frame: framed by the frame rules, then readable
        import framepick as FP                      # (image and scene selection, Mohammad, 3 Dec 2026)
        from PIL import Image
        mask = FP.mask_from(HF.mask_card(job, f'{tmp}/hf-mask.png') if hf else png)
        cands = []                                  # frames from the footage, only when no key art exists (7 Dec 2026)
        ka_src = [] if opt.get('cover_footage') else cover_sources(job, upath, tmp)
        ka_first = bool(ka_src)
        if ka_first:
            print('opener: cover sources: ' + '; '.join(f'{k} ({os.path.basename(p)})' for k, p, _ in ka_src), flush=True)
        one = one_pattern()                         # the one cover pattern (Mohammad, 12 Dec 2026)
        OVER.clear()
        logo_png = [None]                           # the game's logo picture, read once when a crop needs it (3d)
        rejected = []                               # (source, why) of every picture rule 4 turned down
        def place(src, focus, n_):                  # the 9:16 frame of `src` at `focus`, written as f{n_}.png
            fr_ = f'{tmp}/f{n_}.png'
            im_ = Image.open(src).convert('RGB')
            iw_, ih_ = im_.size
            k_ = max(W / iw_, H / ih_)
            SCALES[n_] = round(k_, 2)               # the enlargement, read by the quality step (Mohammad, 8 Dec 2026)
            if one:                                 # rule 2 (12 Dec 2026): the picture fills the cover edge to edge
                return place_one(im_, focus, fr_, n_)
            if switch_on():                         # (15 Dec 2026, b) the switch on: full screen on every path, the
                return place_one(im_, focus, fr_, n_)   # today fallback included; past 2.15x the pick goes to OVER (the
                                                    # next picture), never a band, a box or a window
            if n_ >= 200 and (k_ > MAX_ENLARGE or FORCE_WHOLE):   # key art past 1.5x (or the job asks) is shown whole and
                whole_art(im_, fr_, focus)          # smaller in its own frame on its blurred copy (8 Dec 2026)
                cw_ = round(ih_ * 0.8) if iw_ / ih_ > 1.3 else iw_
                SCALES[n_] = round(min(MAX_ENLARGE, 1000 / cw_, 1050 / ih_), 2)
                WHOLE.add(n_)
                return fr_
            if n_ < 200 and k_ > MAX_FOOTAGE_FILL:   # rule 10 (10 Dec 2026): never a footage crop past 2x
                SCALES[n_] = band_frame(im_, fr_)
                WHOLE.add(n_)
                print(f'opener: frame {n_} would need {k_:.2f}x to fill 9:16: shown whole in the band layout', flush=True)
                return fr_
            im_ = im_.resize((max(W, round(iw_ * k_)), max(H, round(ih_ * k_))), Image.LANCZOS)
            x_, y_ = round((im_.width - W) * focus), round((im_.height - H) * 0.3)
            im_.crop((x_, y_, x_ + W, y_ + H)).save(fr_)
            return fr_

        def clear_of(src, focus, mask_):            # the judge on the same crop with our text moved down by s px
            iw_, ih_ = Image.open(src).size
            k_ = max(W / iw_, H / ih_)
            if not one and (k_ > MAX_ENLARGE or FORCE_WHOLE):   # shown whole below the hook (whole_art): only blur under our text
                return lambda s: True               # (a footage frame past 2x is shown whole too: band_frame)
            sw, shh = max(W, round(iw_ * k_)), max(H, round(ih_ * k_))
            x_, y_ = round((sw - W) * focus), round((shh - H) * 0.3)
            win_ = (x_ / sw, y_ / shh, (x_ + W) / sw, (y_ + H) / shh)
            def ok(s):
                m = Image.new('L', mask_.size, 0)
                m.paste(mask_.crop((0, 0, mask_.width, mask_.height - s)), (0, s))
                why = FP.judge(src, win_, m, text=False, cover=True)['why']
                return not any(w in ('face under our text', 'figure under our text') for w in why)
            return ok

        def art_logos(src, focus, raw=False):       # the words read on the art itself, in the crop's coordinates
            iw_, ih_ = Image.open(src).size
            k_ = max(W / iw_, H / ih_)
            if k_ > MAX_ENLARGE and not one:        # shown whole below the hook (whole_art): only blur under our text
                return lambda s: True
            sw, shh = max(W, round(iw_ * k_)), max(H, round(ih_ * k_))
            x_, y_ = round((sw - W) * focus), round((shh - H) * 0.3)
            out_ = []
            try:
                read_ = FP.words(src)
            except Exception:                       # noqa: BLE001
                read_ = []
            for _, a0, b0, a1, b1 in read_:
                c = ((a0 * sw - x_) / W, (b0 * shh - y_) / H, (a1 * sw - x_) / W, (b1 * shh - y_) / H)
                if raw:
                    out_.append(c)
                    continue
                if c[2] > 0 and c[0] < 1 and c[3] > 0 and c[1] < 1:
                    out_.append(tuple(min(1.0, max(0.0, v)) for v in c))
            return out_

        ka_pick = None
        for k_, (kind_, art, url_) in enumerate(ka_src[:6 if one else 5]):   # key art first (Mohammad, 7 Dec 2026, 1): judged by the
            art = FP.unbar(art) if kind_ != 'person photo' else art   # cover rules for its crop, never replaced by a frame
            if one and kind_ != 'person photo':     # rule 7: box art only cropped into its artwork (banner and strips off)
                art = unbox(art)
            iw, ih = Image.open(art).size
            ww = min(1.0, ih * W / H / iw)          # a landscape one is cropped around its main character
            focus, v = (FP.best_window(art, ww, mask, 0.5, steps=11, text=False, cover=True) if ww < 1.0
                        else (0.5, FP.judge(art, (0, 0, 1, 1), mask, text=False, cover=True)))
            if ww < 1.0 and v.get('subject') not in ('face', 'figure'):   # a subject the detectors do not read
                focus = salient_focus(art, ww)
            focus = logo_safe_focus(art, ww, focus)   # its logo whole or outside (Mohammad, 7 Dec 2026, 2)
            if one and ww < 1.0:                    # round 2, 3d (13 Dec 2026): lettering found by shape (a stylised
                focus = lettering_safe_focus(art, ww, focus)   # logo the reader misses) whole or out: move the crop
            n = 400 + k_
            fr = place(art, focus, n)
            mean, spread = frame_score(fr, box)
            v = dict(v, rules_ok=v['ok'], note=kind_, motion=(False, 0.0, kind_), url=url_, src=art)
            sft_ = (0 if clear_of(art, focus, mask)(0) else None) if hf else hook_shift(   # the hook-first block never moves
                fr, box, verify=clear_of(art, focus, mask), logos=art_logos(art, focus), low=one)   # a clean place for the hook in the upper
                                                    # half (7 Dec 2026, 2), confirmed by the cover judge itself
            v['shift'] = sft_
            if sft_ is not None:                    # the judge read the crop with the hook moved: under-text is cleared
                why_ = [w for w in v['why'] if w not in ('face under our text', 'figure under our text')]
                v = dict(v, why=why_, ok=not why_, rules_ok=not why_, shift=sft_)
            pk = (n, [art, None, secs, focus], focus, mean, spread, v, art, ww)
            picks.append(pk)
            bad = cover_defects(fr)
            if bad:
                print(f'opener: key art {kind_} refused: ' + '; '.join(bad), flush=True)
                continue
            if sft_ is None:                        # every place for the hook crosses a face: not this art (7 Dec, 2)
                print(f'opener: key art {kind_}: the hook would sit on a face everywhere; not used', flush=True)
                rejected.append((kind_, 'the hook would sit on a face everywhere'))
                continue
            if one:                                 # rules 3 and 4 (12 Dec 2026): one clear subject, 2x at most, the face
                why4 = ([f'needs {SCALES.get(n, 0):.2f}x to fill (over {COVER_MAX_ZOOM:.2f}x)'] if n in OVER else [])
                why4 += [w for w in v['why'] if w.startswith(('no clear subject', 'mostly empty', 'soft or blurred',
                                                             'black'))]   # the face is judged on the crop itself below:
                                                    # the face whole, the hair or body may run off (RE Veronica, 11 Dec)
                if not why4 and ww < 0.8 and ladder_tier(kind_) > 0 and v.get('subject') not in ('face', 'figure'):
                    why4 = ['no subject seen in the crop (a slice of wide art)']   # rule 3: one clear subject, never a
                                                    # fragment of a wide picture the detectors cannot read (Silksong hero)
                if not why4:                        # and the art's logo whole, in the frame and in the 3:4 grid window
                    why4 = logo_problems(art_logos(art, focus, raw=True)) + grid_problems(fr)
                if not why4:                        # round 2, 3d (13 Dec 2026): the game's own logo found in the art by
                    if logo_png[0] is None:         # its shape, not by reading it (a stylised METRO was cut at the edge)
                        logo_png[0] = logo_file(job, upath, tmp) or ''
                    why4 = logo_problems([b for b in [logo_box(art, logo_png[0], focus)] if b] +
                                         [b for b in blobs_in_crop(art, focus) if b[0] < 0 < b[2] or b[0] < 1 < b[2]])
                if why4:
                    print(f'opener: {kind_}: rule 4 not met ({"; ".join(why4)}); the next picture', flush=True)
                    rejected.append((kind_, '; '.join(why4)))
                    continue
                v['tier'] = ladder_tier(kind_)
                if ka_pick is None or (-v['tier'], art_rank(v, sft_)) > (-ka_pick[5]['tier'],
                                                                         art_rank(ka_pick[5], ka_pick[5].get('shift'))):
                    ka_pick = pk
                continue
            if ka_pick is None or art_rank(v, sft_) > art_rank(ka_pick[5], ka_pick[5].get('shift')):
                ka_pick = pk                        # in order, unless a later one ranks higher (art_rank)
        if one:                                     # rule 7: trailer frames are the third rung, read when no art passed
            ka_first = bool(ka_pick)
        hero = job.get('hero_at')                   # the hero moment render_job opened the body on (5 Dec 2026)
        if not ka_first and isinstance(hero, list) and len(hero) >= 2 and os.path.exists(os.path.join(upath, hero[0])):
            full = f'{tmp}/hero.png'
            subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-ss', f'{float(hero[1]):.2f}', '-i',
                            os.path.join(upath, hero[0]), '-frames:v', '1', full], capture_output=True)
            if os.path.exists(full):
                cands.append((-10, [hero[0], float(hero[1]), secs, 0.5], full))
        try:                                        # the prepared catalogue's face and figure scenes (5 Dec 2026)
            import catalogue as CAT
            for k_, (cf, ct) in enumerate(([] if ka_first else CAT.cover_moments(job, limit=4))):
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
        for v_i, vf in enumerate([] if ka_first else vids):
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
        for i, sh in enumerate([] if ka_first else shots[:6]):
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
        lock = subject_lock(job, opt)               # the cover shows the story's subject (advisor, 6 Dec 2026 evening)
        if lock and not pw.get('photo_file') and not ka_first:
            marks = [c for c in (opt.get('cover_at') or job.get('cover_at') or []) if isinstance(c, (list, tuple))
                     and len(c) >= 2 and os.path.exists(os.path.join(upath, c[0]))]
            if marks or not one:                # round 2, 3b (13 Dec 2026): with no frame named, the trailer frames with a
                cands = []                      # clear subject are still tried before the cover gives up
            for k_, (cf, ct) in enumerate((c[0], float(c[1])) for c in marks):
                full = f'{tmp}/at{k_}.png'
                subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-ss', f'{ct:.2f}', '-i',
                                os.path.join(upath, cf), '-frames:v', '1', full], capture_output=True)
                if os.path.exists(full):
                    cands.append((-20 - k_, [cf, ct, secs, 0.5], full))
            print(f'opener: the cover must show {lock}: ' + (f'{len(cands)} frame(s) named in cover_at' if cands else
                  'no cover_at frame named; the official key art, then the logo cover'), flush=True)
        if not cands and not lock and not ka_first and not one:   # with the switch on: the logo on our ground (rung 4)
            raise ValueError('opener: no frame could be read')
        try:
            if cands:
                FP.detect([c[2] for c in cands])
        except Exception:                           # noqa: BLE001  the rules fall back to text and empty area
            pass
        games = cover_games(job, upath)             # rule 5 (5 Dec 2026): a story about two games shows both; tried
        split = (split_cover(job, games[:2], picks, cands, mask, box, upath, tmp, place, None, secs)   # first, so a
                 if len(games) >= 2 and not lock and not one else None)      # split never pays for the single-cover search too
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
            if one and not ours:                    # rule 4 (12 Dec 2026): 2x at most, every face inside the grid window
                why4 = ([f'needs {SCALES.get(n, 0):.2f}x to fill (over {COVER_MAX_ZOOM:.2f}x)'] if n in OVER else [])
                if v['ok'] and not why4:
                    why4 = grid_problems(fr)
                if why4:
                    v = dict(v, ok=False, why=list(v['why']) + why4)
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
        if one and not ka_pick and not any(p[5]['ok'] and p[0] < 200 for p in picks) and (
                ka_src or any(p[0] < 200 for p in picks) or FP.keyart(job, upath)):   # round 2, 2 (13 Dec 2026): never
            why = sorted({w for p in picks if p[0] < 200 for w in p[5]['why']})[:4]   # worse than today: with an official
            raise TodayCover('art: ' + ('; '.join(f'{k}: {w}' for k, w in rejected[:4]) or 'none passed') +   # picture
                             ' | frames: ' + ('; '.join(why) or 'none passed'))   # that misses the rule, today's cover
        if one and not ka_pick and not any(p[5]['ok'] and p[0] < 200 for p in picks):   # rung 4 (12 Dec 2026): no art and
            lg = logo_file(job, upath, tmp)         # no frame meets rules 3 and 4: the logo on our ground, never a weak picture
            why = sorted({w for p in picks if p[0] < 200 for w in p[5]['why']})[:6]
            art = designed_cover(job, upath, box, tmp, ground=None, logo=lg)
            place(art, 0.5, 299)
            mean, spread = frame_score(art, box)
            v = {'ok': True, 'why': [], 'subject': 'design', 'score': 0.0, 'sharp': 12, 'rules_ok': True,
                 'note': 'logo on our ground' if lg else 'game name on our ground', 'motion': (False, 0.0, 'designed cover')}
            picks.append((299, [art, None, secs, 0.5], 0.5, mean, spread, v, art, 1.0))
            job['cover_fallback'] = 'designed'
            job['cover_reason'] = ('art: ' + ('; '.join(f'{k}: {w}' for k, w in rejected[:4]) or 'none found') +
                                   ' | frames: ' + ('; '.join(why[:4]) or 'none read'))
            print('opener: cover fallback: designed (the logo on our ground, rung 4)', flush=True)
        elif not split and not ka_pick and not any(p[5]['ok'] for p in picks):   # rule 6: no frame passes, the official key art
            named = [os.path.join(upath, c[0]) for c in (opt.get('cover_at') or []) if hf and os.path.exists(os.path.join(upath, c[0]))
                     and c[0].lower().endswith(('.png', '.jpg'))]      # hook first: the picture the job names, never another
            for k_, art in enumerate((named or FP.keyart(job, upath))[:3]):
                art = FP.unbar(art)
                iw, ih = Image.open(art).size
                ww = min(1.0, ih * W / H / iw)      # a logo is part of key art: no text rule, the subject whole
                focus, v = (FP.best_window(art, ww, mask, 0.5, steps=11, text=False, cover=True) if ww < 1.0
                            else (0.5, FP.judge(art, (0, 0, 1, 1), mask, text=False, cover=True)))
                n = 200 + k_
                fr = place(art, focus, n)
                mean, spread = frame_score(fr, box)
                hard = [w for w in v['why'] if w.startswith(('soft or blurred', 'face cut by the edge', 'too dark', 'black'))
                        or 'under our text' in w]
                v = dict(v, ok=not hard, why=hard, rules_ok=not hard, note='official key art',   # official art needs no
                         motion=(False, 0.0, 'key art'))   # character (a car, a desk toy): only sharp and the hook off faces (7 Dec)
                # key art passes
                # the cover rules like any frame (6 Dec 2026: the GTA VI key art went out in panels, the hook on faces)
                picks.append((n, [art, None, secs, focus], focus, mean, spread, v, art, ww))
            frames = None
            if any(p[0] >= 200 and p[5]['ok'] for p in picks):
                print('opener: no frame passes the cover rules; the official key art is the cover', flush=True)
                print('opener: cover fallback: key art', flush=True)
                job['cover_fallback'] = 'key art'
                job['cover_reason'] = 'frames: ' + '; '.join(sorted({w for p in picks if p[0] < 200 for w in p[5]['why']})[:4])
            else:                                   # never a stop (Mohammad, 6 Dec 2026 evening): the designed cover,
                why = sorted({w for p in picks for w in p[5]['why']})[:8]   # the official logo on the game's picture
                print('opener: no frame and no key art passes the cover rules (' + '; '.join(why) + ')', flush=True)
                frames = sorted([p for p in picks if p[0] < 200], key=rank, reverse=True)
                ka = [p for p in picks if p[0] >= 200]
                lg = logo_file(job, upath, tmp)
                job['cover_reason'] = ('frames: ' + '; '.join(why[:4]) + ' | key art: ' +
                                       (f'{len(ka)} found, none sharp with the hook off faces' if ka else 'none found') +
                                       ' | logo: ' + ('found' if lg else 'none found'))
                if lg and not frames and ka:        # the logo over the dimmed key art when there is no footage frame
                    frames = sorted(ka, key=rank, reverse=True)
                if not lg and frames:               # no logo: the best frame of the game itself, never a name on flat
                    print('opener: no official logo: the best frame of the footage is the cover (7 Dec 2026)', flush=True)
                    print('opener: cover fallback: best frame', flush=True)    # indigo (Mohammad, 7 Dec 2026)
                    job['cover_fallback'] = 'best frame'
                    picks = frames
                    frames = None
            if frames is not None and not frames and not lg and picks:    # nothing at all to show: the best still there is
                frames = None                       # (a picture of anything official), never text on an empty ground
                print('opener: no frame, key art or logo at all; the best candidate picture is used', flush=True)
                job['cover_fallback'] = 'best frame'
            if frames is not None and not any(p[0] >= 200 and p[5]['ok'] for p in picks):
                art = designed_cover(job, upath, box, tmp, ground=(frames[0][6] if frames else None), logo=lg)
                place(art, 0.5, 299)                # the frame the card is laid on is f{n}.png, as for every pick
                mean, spread = frame_score(art, box)
                v = {'ok': True, 'why': [], 'subject': 'design', 'score': 0.0, 'sharp': 12, 'rules_ok': True,
                     'note': 'designed cover', 'motion': (False, 0.0, 'designed cover')}
                picks = [p for p in picks if p[0] < 200] + [(299, [art, None, secs, 0.5], 0.5, mean, spread, v, art, 1.0)]
                print('opener: cover fallback: designed', flush=True)
                job['cover_fallback'] = 'designed'
        if split:
            n, sh, focus, mean, spread, v, full, ww = split
        elif ka_pick:
            n, sh, focus, mean, spread, v, full, ww = ka_pick
            print(f"opener: the cover is the {v['note']} (focus {focus:.2f})", flush=True)
            if v.get('url') and v['note'].startswith('key art'):   # kept for the game: the next story reuses it
                FP.remember(job.get('game'), {'kind': 'keyart', 'url': v['url'], 'focus': round(focus, 3)})
            if v.get('url'):                        # the art this cover used: the next covers of the game skip it
                FP.remember(job.get('game'), {'kind': 'cover', 'url': v['url'], 'hash': FP.dhash(full),
                                              'name': job.get('name'), 'kind_used': v.get('note', '')})
            secs = float(opt.get('hold') or KEYART_HOLD)   # holds about a second, then cuts into the trailer (3)
        elif one:                                   # rung 3, a passing trailer frame; else rung 4, the logo on our ground
            okf = [p for p in picks if p[0] < 200 and p[5]['ok']]
            n, sh, focus, mean, spread, v, full, ww = max(okf, key=rank) if okf else next(p for p in picks if p[0] == 299)
        else:
            n, sh, focus, mean, spread, v, full, ww = max(
                [p for p in picks if p[0] < 200] if any(p[5]['ok'] and p[0] < 200 for p in picks) else
                [p for p in picks if p[0] >= 200 and p[5]['ok']] or [p for p in picks if p[0] >= 200] or picks, key=rank)
        bad = cover_defects(f'{tmp}/f{n}.png', split=bool(split)) if os.path.exists(f'{tmp}/f{n}.png') else []
        if bad:                                     # never a broken cover (Mohammad, 7 Dec 2026, 3): the next clean one
            print('opener: cover refused: ' + '; '.join(bad), flush=True)
            job['cover_defect'] = '; '.join(bad)
            alt = [p for p in picks if p[0] != n and os.path.exists(f'{tmp}/f{p[0]}.png') and
                   not cover_defects(f'{tmp}/f{p[0]}.png', split=p[0] == 300)]
            if one:                                 # only pictures that met rules 3 and 4, or our logo ground
                alt = [p for p in alt if p[0] == 299 or (p[0] < 200 and p[5]['ok'])]
            if alt:
                n, sh, focus, mean, spread, v, full, ww = max(alt, key=rank)
                split, ka_pick = (split if n == 300 else None), (ka_pick if ka_pick and n == ka_pick[0] else None)
        job['cover_scale'] = SCALES.get(n)          # the cover's enlargement (quality step, 8 Dec 2026)
        if n in WHOLE:
            job['cover_whole'] = True
            print(f'opener: key art shown whole in its own frame (enlargement capped at {SCALES.get(n)}x)', flush=True)
        job['cover_source'] = ('split' if split else 'designed (logo on our ground)' if n == 299 and one else
                               'designed (logo on a dimmed picture)' if n == 299 else
                               'key art' if n >= 200 else 'passing frame' if v['ok'] else 'best frame (fails the rules)')
        if one:                                     # the one cover pattern's record (12 Dec 2026)
            rung = (ladder_tier(v.get('note', '')) if n >= 400 else 4 if n == 299 else 3)
            job['cover_rung'] = (f'{rung + 1}: {RUNG_NAMES[rung]}' if not str(v.get('note', '')).startswith('screenshot')
                                 else '3: official screenshot')
            job['cover_art'] = (str(v.get('note') or '') + (f" {v['url']}" if v.get('url') else '') if n >= 400 else
                                f'{os.path.basename(str(sh[0]))} at {float(sh[1] or 0):.2f} s' if n < 200 else
                                str(v.get('note') or 'designed'))
            job['cover_rule4'] = ('met' if n != 299 else 'not met: ' + str(job.get('cover_reason') or '')[:300])
            job['cover_rejected'] = [f'{k}: {w}' for k, w in rejected][:8]
            print(f"opener: cover rung {job['cover_rung']} ({job['cover_art']}); rule 4 {job['cover_rule4'][:200]}",
                  flush=True)
        if job['cover_source'] == 'best frame (fails the rules)':
            job['cover_fallback'] = 'best frame'
            job.setdefault('cover_reason', 'frames: ' + '; '.join(v['why'][:4]))
        print(f"opener: cover source: {job['cover_source']}", flush=True)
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
        sft = (0 if hf else v['shift'] if ka_pick and 'shift' in v else   # the place the key art was chosen with (7 Dec 2026)
               hook_shift(frame, box, low=one))     # the hook clear of faces and the art's own logo (7 Dec 2026, 2)
        shade = False
        if one and n != 299 and not hf:             # rule 5: read the place the hook takes; a soft shade behind the text
            png_, box_ = card_png(job, opt, f'{tmp}/card-probe.png', shift=sft or 0)   # only when it does not read
            m_, s_ = frame_score(frame, box_)
            shade = not readable(m_, s_)
            if shade:
                job['cover_shade'] = True
                print(f'opener: the hook place does not read (luma {m_:.0f}, spread {s_:.0f}): a soft shade behind the '
                      'text only', flush=True)
        if sft or shade:
            png, box = card_png(job, opt, f'{tmp}/card.png', shift=sft or 0, shade=shade)
            if sft:
                print(f'opener: hook moved down {sft} px, clear of a face or the art\'s logo', flush=True)
        elif sft is None:
            print('opener: no hook position clears every face and logo in the upper part; hook at its place', flush=True)
        if hf:
            secs = HF.HOLD                          # settled at 0.8 s, then held to be read
        ar = int(a['sample_rate']) if a else 48000
        ch = int(a.get('channels') or 2) if a else 2
        style = job.get('jingle') or flavour(job)   # the opening jingle by news kind (Mohammad, 2 Dec 2026)
        a_src, a_at = (None if job.get('voice_open') else jingle_wav(style, secs, tmp)), 0.0   # his voice in place of the jingle (5 Dec)
        n_f = max(1, int(round(secs * fps)))
        mv = v.get('motion') or (False, 0.0, 'a still')
        alive = not hf and bool(mv[0]) and sh[1] is not None and sh[0] != '__reel__'
        if alive:                                   # the opening comes alive (Mohammad, 5 Dec 2026): the clip continues
            src_v = os.path.join(upath, sh[0])      # from the cover frame, one continuous silent shot under the jingle,
            vf = (f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,"   # the text still over it
                  f"crop={W}:{H}:(iw-{W})*{focus:.4f}:(ih-{H})*0.3,fps={fps:.3f},"
                  f"tpad=stop_mode=clone:stop_duration=1,trim=duration={secs:.3f},setpts=PTS-STARTPTS,setsar=1,"
                  f"format=yuv420p[bg];[bg][1:v]overlay=0:0[v]")
            vin = ['-ss', f'{float(sh[1]):.3f}', '-t', f'{secs + 0.5:.3f}', '-an', '-i', src_v]
            print(f'opener: the opening comes alive: {sh[0]} from {float(sh[1]):.2f} s, {secs:.1f} s, {mv[2]} '
                  f'(average change {mv[1]:.1f})', flush=True)
        elif ka_pick and not split and not hf:                 # the key art holds still, then a cut (7 Dec 2026, 3)
            vf = f"[0:v]scale={W}:{H}:flags=lanczos,fps={fps:.3f},setsar=1,format=yuv420p[bg];[bg][1:v]overlay=0:0[v]"
            vin = ['-loop', '1', '-framerate', f'{fps:.3f}', '-t', f'{secs:.3f}', '-i', frame]
            print(f'opener: the opening holds the {v.get("note")} {secs:.1f} s, then cuts into the trailer', flush=True)
        else:                                       # key art, a still, or no calm motion after the best still (rule 6):
            vf = (f"[0:v]scale={W * 4}:{H * 4}:flags=lanczos,zoompan=z='1+0.03*on/{n_f}':x='iw/2-(iw/zoom/2)':"   # one
                  f"y='ih/2-(ih/zoom/2)':d=1:s={W * 4}x{H * 4}:fps={fps:.3f},scale={W}:{H}:flags=lanczos,setsar=1,"   # slow
                  f"format=yuv420p[bg];[bg][1:v]overlay=0:0[v]")   # 3% push-in, one direction, at 4x then down
            vin = ['-loop', '1', '-framerate', f'{fps:.3f}', '-t', f'{secs:.3f}', '-i', frame]
            print(f"opener: the opening is the still with a slow push-in ({mv[2]})", flush=True)
        af = f"[2:a]aresample={ar},aformat=channel_layouts={'stereo' if ch == 2 else 'mono'}[a]"
        ain = (['-ss', f'{a_at:.3f}', '-t', f'{secs:.3f}', '-i', a_src] if a_src else
               ['-f', 'lavfi', '-t', f'{secs:.3f}', '-i', f'anullsrc=r={ar}:cl=stereo'])
        ov = (['-framerate', f'{fps:.3f}', '-i', HF.frames(job, tmp, fps)] if hf else
              ['-loop', '1', '-t', f'{secs:.3f}', '-i', png])
        cmd = ['ffmpeg', '-nostdin', '-y', '-v', 'error', *vin, *ov, *ain,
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


def fallback_cover(job, upath, video):
    """Rule 1 (Mohammad, 12 Dec 2026, one cover pattern): when the cover could not be built, the Reel still opens on a
    cover, never on its body: the game's logo (or its name) on our ground with the hook, held as the key art is, with the
    jingle, joined ahead of the finished Reel `video` (in place). Only with the switch on. Returns a note."""
    import hookfirst as HF
    if HF.on():                                 # 25 Dec 2026: every Reel opens hook-first; the old cover only after an undo
        import hookpick as HP
        return HP.build(job, upath, video)
    import reel
    if not one_pattern():
        return None
    opt = job['opener'] if isinstance(job.get('opener'), dict) else {}
    secs = float(opt.get('hold') or KEYART_HOLD)
    v, a = _probe(video)
    num, den = (v.get('r_frame_rate') or '30/1').split('/')
    fps = float(num) / float(den or 1)
    W, H = reel.W, reel.H
    tmp = tempfile.mkdtemp(prefix='cover-fallback-')
    try:
        try:
            png, box = card_png(job, opt, f'{tmp}/card.png')
        except Exception as e:                  # noqa: BLE001  the picture alone is still a cover
            print(f'opener: fallback cover without its text layer ({type(e).__name__}: {e})', flush=True)
            png, box = None, None
        lg = logo_file(job, upath, tmp)
        art = designed_cover(job, upath, box, tmp, ground=None, logo=lg)
        ar = int(a['sample_rate']) if a else 48000
        ch = int(a.get('channels') or 2) if a else 2
        style = job.get('jingle') or flavour(job)
        a_src = None if job.get('voice_open') else jingle_wav(style, secs, tmp)
        vin = ['-loop', '1', '-framerate', f'{fps:.3f}', '-t', f'{secs:.3f}', '-i', art]
        if png:
            vin += ['-loop', '1', '-t', f'{secs:.3f}', '-i', png]
            vf = f"[0:v]scale={W}:{H},fps={fps:.3f},setsar=1,format=yuv420p[bg];[bg][1:v]overlay=0:0[v]"
            ai = 2
        else:
            vf = f"[0:v]scale={W}:{H},fps={fps:.3f},setsar=1,format=yuv420p[v]"
            ai = 1
        ain = (['-t', f'{secs:.3f}', '-i', a_src] if a_src else
               ['-f', 'lavfi', '-t', f'{secs:.3f}', '-i', f'anullsrc=r={ar}:cl=stereo'])
        af = f"[{ai}:a]aresample={ar},aformat=channel_layouts={'stereo' if ch == 2 else 'mono'}[a]"
        subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', *vin, *ain, '-filter_complex', vf + ';' + af,
                        '-map', '[v]', '-map', '[a]', '-t', f'{secs:.3f}', '-c:v', 'libx264', *reel.FINAL_ENC,
                        '-pix_fmt', 'yuv420p', '-r', f'{fps:.3f}', '-c:a', 'aac', '-b:a', '192k', '-ar', str(ar),
                        '-ac', str(ch), f'{tmp}/opener.mp4'], check=True)
        subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-i', f'{tmp}/opener.mp4', '-i', os.path.abspath(video),
                        '-filter_complex', f'[0:v]fps={fps:.3f},setsar=1[v0];[1:v]fps={fps:.3f},setsar=1[v1];'
                        f'[0:a]aresample={ar}[a0];[1:a]aresample={ar}[a1];[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]',
                        '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', *reel.FINAL_ENC, '-pix_fmt', 'yuv420p',
                        '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', f'{tmp}/joined.mp4'], check=True)
        shutil.move(f'{tmp}/joined.mp4', video)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    job['cover_source'] = 'designed (fallback after a failed cover)'
    job['cover_fallback'] = 'designed'
    job['cover_rung'] = f'5: {RUNG_NAMES[4]}'
    job['cover_rule4'] = 'not met: the cover build failed; the logo on our ground'
    print('opener: cover fallback: designed (the cover build failed; the Reel still opens on a cover)', flush=True)
    return f'fallback cover: {"logo" if lg else "game name"} on our ground, {secs:.1f} s, jingle {style}'


def safe_cover(job, upath, video):
    """The last-resort cover (Mohammad, 13 Dec 2026, round 2 item 1: a Reel never goes out without a cover). Runs only
    when build() failed. The story's own official picture (a still in its footage, else a frame of its first footage
    clip) whole on the template ground (band_frame), the cover text layer over it when it draws, the jingle, joined
    ahead of the Reel. Every step has a plainer fallback; the picture is never a frame of our own Reel."""
    import hookfirst as HF
    if HF.on():                                 # 25 Dec 2026: every Reel opens hook-first; the old cover only after an undo
        import hookpick as HP
        return HP.build(job, upath, video)
    import reel
    from PIL import Image
    W, H = reel.W, reel.H
    tmp = tempfile.mkdtemp(prefix='safecover-')
    try:
        v, a = _probe(video)
        num, den = (v.get('r_frame_rate') or '30/1').split('/')
        fps = float(num) / float(den or 1)
        secs = SECS
        src, how = None, ''
        foot = [f for f in job.get('footage') or [] if isinstance(f, dict) and f.get('file')
                and os.path.exists(os.path.join(upath, f['file']))]
        stills = [f for f in foot if str(f['file']).lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))
                  and '-gfx-' not in f['file'] and f.get('kind') != 'voice']
        stills.sort(key=lambda f: 0 if f.get('kind') == 'keyart' else 1)
        for f in stills:
            try:
                src = Image.open(os.path.join(upath, f['file'])).convert('RGB')
                how = f"still {f['file']}"
                break
            except Exception:                   # noqa: BLE001
                src = None
        if src is None:
            clips = [f for f in foot if str(f['file']).lower().endswith(('.mp4', '.mov', '.mkv', '.webm', '.m4v'))]
            shots = [s for s in job.get('shots') or [] if isinstance(s, (list, tuple)) and len(s) > 1
                     and isinstance(s[1], (int, float)) and any(c['file'] == s[0] for c in clips)]
            tries = ([(s[0], float(s[1]) + 1.0) for s in shots[:3]] + [(c['file'], 8.0) for c in clips[:2]])
            for fn, t in tries:
                fr = f'{tmp}/grab.png'
                r = subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-ss', f'{t:.3f}', '-i',
                                    os.path.join(upath, fn), '-frames:v', '1', fr])
                if r.returncode == 0 and os.path.exists(fr):
                    src, how = Image.open(fr).convert('RGB'), f'frame of {fn} at {t:.1f} s'
                    break
        if src is None:
            raise RuntimeError('no official picture on disk for the last-resort cover')
        frame = f'{tmp}/frame.png'
        k_sc = max(W / src.width, H / src.height)
        if switch_on() and k_sc <= COVER_MAX_ZOOM + 1e-6:   # (15 Dec 2026, b) full screen, never the band, while the
            fill_crop(src, 0.5, W, H)[0].save(frame)       # one cover pattern is on
            how += ', full screen'
        else:
            band_frame(src, frame)
        layers = []
        try:
            opt = job['opener'] if isinstance(job.get('opener'), dict) else {}
            png, _ = card_png(job, opt, f'{tmp}/card.png')
            layers = ['-loop', '1', '-t', f'{secs:.3f}', '-i', png]
        except HookUnreadable:
            raise
        except Exception as e:                  # noqa: BLE001
            print(f'opener: last-resort cover without its text layer ({type(e).__name__}: {e})', flush=True)
        ar = int(a['sample_rate']) if a else 48000
        ch = int(a.get('channels') or 2) if a else 2
        try:
            a_src = None if job.get('voice_open') else jingle_wav(job.get('jingle') or flavour(job), secs, tmp)
        except Exception:                       # noqa: BLE001
            a_src = None
        vin = ['-loop', '1', '-framerate', f'{fps:.3f}', '-t', f'{secs:.3f}', '-i', frame]
        ain = (['-t', f'{secs:.3f}', '-i', a_src] if a_src else
               ['-f', 'lavfi', '-t', f'{secs:.3f}', '-i', f'anullsrc=r={ar}:cl=stereo'])
        ai = 2 if layers else 1
        vf = (f"[0:v]scale={W}:{H}:flags=lanczos,fps={fps:.3f},setsar=1,format=yuv420p[bg];"
              + ("[bg][1:v]overlay=0:0[v]" if layers else "[bg]null[v]"))
        af = f"[{ai}:a]aresample={ar},aformat=channel_layouts={'stereo' if ch == 2 else 'mono'}[a]"
        subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', *vin, *layers, *ain,
                        '-filter_complex', vf + ';' + af, '-map', '[v]', '-map', '[a]', '-t', f'{secs:.3f}',
                        '-c:v', 'libx264', *reel.FINAL_ENC, '-pix_fmt', 'yuv420p', '-r', f'{fps:.3f}',
                        '-c:a', 'aac', '-b:a', '192k', '-ar', str(ar), '-ac', str(ch), f'{tmp}/opener.mp4'], check=True)
        subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-i', f'{tmp}/opener.mp4', '-i', os.path.abspath(video),
                        '-filter_complex', f'[0:v]fps={fps:.3f},setsar=1[v0];[1:v]fps={fps:.3f},setsar=1[v1];'
                        f'[0:a]aresample={ar}[a0];[1:a]aresample={ar}[a1];[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]',
                        '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', *reel.FINAL_ENC, '-pix_fmt', 'yuv420p',
                        '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', f'{tmp}/joined.mp4'], check=True)
        shutil.move(f'{tmp}/joined.mp4', video)
        job['cover_fallback'] = 'last-resort'
        job['cover_reason'] = f'the cover step failed; last-resort cover on {how}'
        return f'last-resort cover on {how}' + ('' if layers else ' (no text layer)')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


RUNG_RANK = {'none': 0, 'name': 1, 'picture': 2}   # a cover-only rebuild never goes down this order (Mohammad, 13 Dec 2026)


def name_on_ground(job):
    """True when the cover just built is the game's name or logo on our ground (rung 5, or the designed fallback with
    no picture under it). Such a cover is never a silent pass (Mohammad, 13 Dec 2026, DokeV)."""
    src = str(job.get('cover_source') or '')
    return (str(job.get('cover_rung') or '').startswith('5') or src.startswith('designed (logo on our ground)')
            or src.startswith('designed (fallback'))


def _reel_picture_rows(video, t0=0.0, n=8):
    """The rows of a finished Reel that carry the trailer (they change from frame to frame; our bands and text hold
    still): (y0, y1) of the tallest run, else None."""
    import numpy as np
    from PIL import Image
    tmp = tempfile.mkdtemp(prefix='reelrows-')
    try:
        dur = float(_probe(video)[0].get('duration') or 0) or 15.0
        fr = []
        for k in range(n):
            t = t0 + (dur - t0 - 3.0) * (0.08 + 0.84 * k / max(1, n - 1))
            out = f'{tmp}/r{k}.png'
            subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-ss', f'{max(0.0, t):.2f}', '-i', video,
                            '-frames:v', '1', '-vf', 'scale=270:480', out])
            if os.path.exists(out):
                fr.append(np.asarray(Image.open(out).convert('L'), dtype='float32'))
        if len(fr) < 3:
            return None
        sd = np.stack(fr).std(axis=0).mean(axis=1)
        live = sd > max(8.0, float(np.percentile(sd, 30)) * 2)
        best, cur = None, None
        for y, on in enumerate(list(live) + [False]):
            if on and cur is None:
                cur = y
            elif not on and cur is not None:
                if best is None or y - cur > best[1] - best[0]:
                    best = (cur, y)
                cur = None
        if not best or best[1] - best[0] < 100:    # under about 400 px of 1920: no trailer box found
            return None
        return best[0] * 4, best[1] * 4
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def own_frame_cover(job, upath, video, reel_src=None, reel_t0=0.0):
    """Rule 1 of the 13 Dec 2026 cover fix (DokeV): before the name or logo on our ground, a frame of the Reel's own
    trailer (its footage on disk), else of its finished file (`reel_src`, the trailer rows only), that passes the cover
    judge (a face or a whole figure, no readable text, the hook off the subject), full screen at most COVER_MAX_ZOOM,
    with the hook layer and the jingle, joined ahead of `video` (in place). Returns a note, or None when no frame passes
    (the caller then keeps the old cover)."""
    import hookfirst as HF
    if HF.on():                                 # one look (25 Dec 2026): never the old cover
        return None
    import reel
    import framepick as FP
    from PIL import Image
    W, H = reel.W, reel.H
    tmp = tempfile.mkdtemp(prefix='ownframe-')
    try:
        opt = job['opener'] if isinstance(job.get('opener'), dict) else {}
        png, _ = card_png(job, opt, f'{tmp}/card.png')
        mask = FP.mask_from(png)
        cands = []
        for it in job.get('footage') or []:
            f = os.path.join(upath, str(it.get('file', '')))
            if it.get('kind') in ('voice',) or not f.lower().endswith(('.mp4', '.mov', '.mkv', '.webm', '.m4v')) \
                    or not os.path.exists(f):
                continue
            try:
                d = float(_probe(f)[0].get('duration') or 0) or 60.0
            except Exception:                   # noqa: BLE001
                continue
            cands += [(f, d * (0.06 + 0.84 * k / 13), None, os.path.basename(f)) for k in range(14)]
        rows = _reel_picture_rows(reel_src, reel_t0) if reel_src and os.path.exists(reel_src) else None
        if rows:
            d = float(_probe(reel_src)[0].get('duration') or 0) or 15.0
            cands += [(reel_src, reel_t0 + (d - reel_t0 - 3.0) * (0.05 + 0.85 * k / 11), rows, 'the finished Reel')
                      for k in range(12)]
        best = None
        for i, (f, t, rws, name) in enumerate(cands):
            if not FP.budget_left():
                break
            fr = f'{tmp}/c{i}.png'
            vf = [] if not rws else ['-vf', f'crop=iw:{rws[1] - rws[0]}:0:{rws[0]}']
            subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-ss', f'{max(0.0, t):.2f}', '-i', f,
                            '-frames:v', '1', *vf, fr])
            if not os.path.exists(fr):
                continue
            fr = FP.unbar(fr)
            iw, ih = Image.open(fr).size
            k = max(W / iw, H / ih)
            if k > COVER_MAX_ZOOM:              # the 2.15x cover cap holds; the finished file's trailer rows are 1080 wide
                continue
            ww = min(1.0, ih * W / H / iw)
            focus, v = FP.best_window(fr, ww, mask, 0.5, steps=11, text=True, strict=True, cover=True)
            if v['ok'] and v.get('subject') in ('face', 'figure'):
                key = (v.get('subject') == 'face', v['score'])
                if best is None or key > best[0]:
                    best = (key, fr, focus, ww, f'{name} at {t:.1f} s', v)
                if v.get('subject') == 'face':
                    break
        if not best:
            return None
        _, fr, focus, ww, how, v = best
        im = Image.open(fr).convert('RGB')
        iw, ih = im.size
        cw = round(iw * ww)
        x0 = round((iw - cw) * focus)
        im.crop((x0, 0, x0 + cw, ih)).resize((W, H), Image.LANCZOS).save(f'{tmp}/frame.png')
        vv, a = _probe(video)
        num, den = (vv.get('r_frame_rate') or '30/1').split('/')
        fps = float(num) / float(den or 1)
        secs = float(opt.get('hold') or KEYART_HOLD)
        ar = int(a['sample_rate']) if a else 48000
        ch = int(a.get('channels') or 2) if a else 2
        a_src = None if job.get('voice_open') else jingle_wav(job.get('jingle') or flavour(job), secs, tmp)
        ain = (['-t', f'{secs:.3f}', '-i', a_src] if a_src else
               ['-f', 'lavfi', '-t', f'{secs:.3f}', '-i', f'anullsrc=r={ar}:cl=stereo'])
        subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-loop', '1', '-framerate', f'{fps:.3f}', '-t',
                        f'{secs:.3f}', '-i', f'{tmp}/frame.png', '-loop', '1', '-t', f'{secs:.3f}', '-i', png, *ain,
                        '-filter_complex', f"[0:v]scale={W}:{H},fps={fps:.3f},setsar=1,format=yuv420p[bg];"
                        f"[bg][1:v]overlay=0:0[v];[2:a]aresample={ar},aformat=channel_layouts="
                        f"{'stereo' if ch == 2 else 'mono'}[a]", '-map', '[v]', '-map', '[a]', '-t', f'{secs:.3f}',
                        '-c:v', 'libx264', *reel.FINAL_ENC, '-pix_fmt', 'yuv420p', '-r', f'{fps:.3f}', '-c:a', 'aac',
                        '-b:a', '192k', '-ar', str(ar), '-ac', str(ch), f'{tmp}/opener.mp4'], check=True)
        subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-i', f'{tmp}/opener.mp4', '-i', os.path.abspath(video),
                        '-filter_complex', f'[0:v]fps={fps:.3f},setsar=1[v0];[1:v]fps={fps:.3f},setsar=1[v1];'
                        f'[0:a]aresample={ar}[a0];[1:a]aresample={ar}[a1];[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]',
                        '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', *reel.FINAL_ENC, '-pix_fmt', 'yuv420p',
                        '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', f'{tmp}/joined.mp4'], check=True)
        shutil.move(f'{tmp}/joined.mp4', video)
        job['cover_source'] = 'own frame'
        job['cover_rung'] = f'4: {RUNG_NAMES[3]} (own frame)'
        job['cover_art'] = how
        job['cover_rule4'] = 'met'
        job['cover_fallback'] = 'own frame'
        job['cover_reason'] = f"the ladder reached the name on our ground; a {v.get('subject')} frame of {how} passed"
        print(f"opener: own frame cover: {how} ({v.get('subject')}, focus {focus:.2f})", flush=True)
        return f'own frame cover: {how}'
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__' and sys.argv[1:2] == ['limit']:   # opener.py limit (needs the Dubai font)
    print('HOOK_LIMIT_JSON: ' + json.dumps(chars_per_line(), ensure_ascii=False))
    sys.exit(0)
if __name__ == '__main__':
    j = json.load(open(sys.argv[1], encoding='utf-8'))
    o = j['opener'] if isinstance(j.get('opener'), dict) else {}
    print(kind_text(j), '|', game_line(j, o), '|', fact_line(j, o), '|', source_line(j))
