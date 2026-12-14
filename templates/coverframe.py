"""The one cover frame (advisor on Mohammad's delegation, 13 Dec 2026; replaces the 21:57 and 21:58 blocks).

The picture full screen, edge to edge; a character in focus in the lower two thirds; our chip top right with the hook
under it, the same position and size on every cover, two lines at most, a soft shadow behind the letters only. No band,
no blur, no dimming, no window, no logo or name on our ground, no headline at the bottom, no platform chips.

Four stations own their part, each records passed / fixed (with what) / fallback (with why) in job["cover_frame"]:
1 assets   the candidates in order: the story's own art, wide key art, trailer frames, official screenshots, frames
           of the Reel's own footage (exact game, official sources only), with at least one character candidate
           whenever one exists anywhere in that list.
2 picture  (a, Mohammad) the first candidate with a character in focus: a face or a whole figure, large, clear, facing
           us; a game with no characters may use its most recognisable object or scene, with the reason recorded.
           (b, Mohammad) no cut letters in the picture, at 9:16 and at the 3:4 grid crop. (c) the top third calm for
           our text, never past 2.15x. (d) none passes: the best one anyway, full screen.
3 text fit our text at its fixed place and size (opener.card_png), two lines; never on a logo in the picture; a hook
           that does not fit is shortened to its complete form by opener.cover_hook, never moved.
4 final    the finished first frame read at 9:16 and at the 3:4 grid crop: full screen, a character, our text in place,
           no cut letter, no text on a logo; a failure re-runs the cover on the next candidate, at most twice, then
           the best full-screen candidate. Never the window, never our ground while a picture exists.

Switch: ops/cadence.json "cover_one_frame" (off: opener as before).
"""
import json
import os
import shutil
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOP_CALM = 1 / 3            # our text's third: the character sits in the lower two thirds
FACE_MIN_H = 0.12      # (a) a face large and clear: 12% of the height (reel.FACE_MIN); pass 5 showed 7-8% 'faces'
#                         in scenery, statues and UI screenshots (Mortal Kombat, HUMANKIND II, Metro)
FIG_MIN_H = 0.45            # a whole figure in stylised art at least 45% of the height
STYLE, VEHICLE = [False], [False]   # set per job by build(): stylised art, a racing game
STEPS = 9                   # window positions tried across a candidate
FRAMES_PER_FILE = 20        # trailer moments per footage file (three files at most)
REEL_FRAMES = 8             # moments of the Reel's own finished file
LOW_TOP = 0.40              # option C (advisor ruling, 14 Dec 2026): the one fixed lower place for our text, its top at
#                             40% of the height, used only when the character's face sits in the top third; same size
FACE_TOP_THIRD = 1 / 3      # the whole head's centre above this line: the face is in the top third
LOW_MAX = 0.62              # the low text block ends above this line (inside the 3:4 grid crop)


def one_frame():
    try:
        with open(os.path.join(HERE, '..', 'ops', 'cadence.json')) as fh:
            return bool(json.load(fh).get('cover_one_frame'))
    except Exception:                           # noqa: BLE001
        return False


def _size(path):
    from PIL import Image
    with Image.open(path) as im:
        return im.size


# ---- station 1: assets -------------------------------------------------------------------------------------------

def _frames(path, n, tmp, tag, crop=None, t0=0.0):
    """n frames spread across a video (8% to 88%), as PNG paths; crop=(y0, y1) keeps only those rows."""
    try:
        r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path],
                           capture_output=True, text=True)
        d = float(r.stdout.strip() or 0)
    except Exception:                           # noqa: BLE001
        d = 0
    if d <= 1:
        return []
    out = []
    for k in range(n):
        t = t0 + (d - t0 - 2.5) * (0.08 + 0.80 * k / max(1, n - 1))
        f = os.path.join(tmp, f'{tag}-{k}.png')
        vf = ['-vf', f'crop=iw:{crop[1] - crop[0]}:0:{crop[0]}'] if crop else []
        subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-ss', f'{max(0.0, t):.2f}', '-i', path,
                        '-frames:v', '1', *vf, f])
        if os.path.exists(f):
            out.append((f, round(t, 2)))
    return out


def candidates(job, upath, tmp):
    """[(kind, path, note)] in the order of the frame: story art, wide key art, trailer frames, official screenshots,
    frames of the Reel's own footage."""
    import opener as OP
    import framepick as FP
    def sources():
        try:
            return OP.cover_sources(job, upath, tmp)
        except Exception as e:                  # noqa: BLE001
            print(f'coverframe: cover sources: {type(e).__name__}: {e}', flush=True)
            return []
    srcs = sources()
    if not srcs and not job.get('cover_repeat_ok'):   # the 14-day repeat rule never leaves a story with no picture
        job['cover_repeat_ok'] = True
        srcs = sources()
    for p in FP.keyart(job, upath) if not srcs else []:
        srcs.append(('key art', p, None))
    story = [s for s in srcs if s[0].startswith(('story', 'event', 'person', 'dlc', 'update', 'edition'))
             or ' art (official)' in s[0]]
    art = [s for s in srcs if s not in story and not s[0].startswith('screenshot')]
    screens = [s for s in srcs if s[0].startswith('screenshot')]
    out = [(k, p, u or '') for k, p, u in story + art]
    for it in job.get('footage') or []:         # the job's own official stills (a press image of the news itself)
        f = os.path.join(upath, str(it.get('file', '')))
        if isinstance(it, dict) and it.get('kind') in ('still', 'keyart') and os.path.exists(f) and \
                f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp')) and '-gfx-' not in f and \
                f not in [p for _, p, _ in out]:
            out.insert(len(story), ('official still', f, it.get('url') or ''))
    vids = [it for it in job.get('footage') or [] if isinstance(it, dict) and it.get('kind') not in ('voice',)
            and not it.get('stand_in') and str(it.get('file', '')).lower().endswith(('.mp4', '.mov', '.mkv', '.webm', '.m4v'))
            and os.path.exists(os.path.join(upath, it['file']))]
    other = OP.stand_in(job)
    gk = FP.game_key(job.get('game_short') or job.get('game') or '')
    own = lambda it: bool(gk) and gk.replace(' ', '-') in str(it.get('file', '')).lower()
    same = not other or (gk and gk in FP.game_key(other)) or any(own(it) for it in vids)
    if same:                                    # another game's footage is never this story's cover (exact game only)
        for i, it in enumerate(vids[:3]):
            for f, t in _frames(os.path.join(upath, it['file']), FRAMES_PER_FILE, tmp, f'tr{i}'):
                out.append(('trailer frame', f, f'{it["file"]} at {t} s'))
    out += [(k, p, u or '') for k, p, u in screens]
    out = [(k, FP.unbar(p), u) for k, p, u in out]   # a letterboxed frame is never used as it comes (black bars off)
    src = job.get('_reel_src')
    if src and os.path.exists(src):
        rows = OP._reel_picture_rows(src, float(job.get('_reel_t0') or 0))
        if rows:
            for f, t in _frames(src, REEL_FRAMES, tmp, 'reel', crop=rows, t0=float(job.get('_reel_t0') or 0)):
                out.append(('the Reel\'s own footage', f, f'finished Reel at {t} s'))
    return out


# ---- station 2: picture ------------------------------------------------------------------------------------------

def windows(path, cap):
    """The 9:16 windows of a picture (x0, y0, x1, y1 in 0..1), each with the enlargement it needs: the full-height
    window sliding across, and zoomed-in windows (up to `cap`) that may also move up or down, so a face near the top
    can come down out of our text's third (13 Dec 2026, pass 4). [] with the smallest enlargement when even the full
    window needs more than `cap`."""
    import reel
    iw, ih = _size(path)
    W, H = reel.W, reel.H
    k0 = max(W / iw, H / ih)
    if round(k0, 2) > cap:                      # 2.153x is 2.15x (Hitman's store hero, pass 9, 14 Dec 2026)
        return [], k0
    out = []
    scales = [1.0, 0.85, round(k0 / cap, 3)] if k0 / cap < 0.85 else [1.0, 0.85]   # the cap itself: the most room
    if k0 < cap / 1.25:                         # a big picture (portrait key art): tighter crops around the character,
        scales = [1.0, 0.85, 0.72, 0.62, 0.54]  # up to the cap (advisor, 14 Dec 2026)
    for s in scales:                            # the window's share of the full-size fit
        k = k0 / s
        if k > cap + 0.005:
            continue
        ww, wh = W / k / iw, H / k / ih          # the window's size as a share of the picture
        xs = [(1 - ww) * t / (STEPS - 1) for t in range(STEPS)] if ww < 1 else [0.0]
        ys = [(1 - wh) * t / 6 for t in range(7)] if wh < 0.999 else [0.0]
        for y in ys:
            for x in xs:
                out.append(((round(x, 4), round(y, 4), round(x + ww, 4), round(y + wh, 4)), round(k, 3)))
    return out, k0


def lettering(path):
    """Text and lettering boxes in the picture (0..1): read words, the detector's text boxes, bright logo blobs."""
    import framepick as FP
    import opener as OP
    boxes = []
    try:
        boxes += [tuple(b) for _, *b in FP.words(path)]
    except Exception:                           # noqa: BLE001
        pass
    try:
        boxes += [tuple(b[:4]) for b in FP.detect([path])[0].get('text', [])]
    except Exception:                           # noqa: BLE001
        pass
    try:
        boxes += OP.logo_blobs(path)
    except Exception:                           # noqa: BLE001
        pass
    return [b for b in boxes if b[2] > b[0] and b[3] > b[1]]


def _rel(b, win):
    """A box in picture coordinates as a box in the window's coordinates (0..1 of the window)."""
    w, h = win[2] - win[0], win[3] - win[1]
    return ((b[0] - win[0]) / w, (b[1] - win[1]) / h, (b[2] - win[0]) / w, (b[3] - win[1]) / h)


def letter_problems(boxes, win, text_rect):
    """(b, Mohammad) a logo or any lettering whole or wholly out, at 9:16 and at the 3:4 grid crop; our text never on
    top of it."""
    import reel
    g0, g1 = reel.GRID_TOP / reel.H, (reel.GRID_TOP + reel.W * 4 // 3) / reel.H
    out = []
    for b in boxes:
        x0, y0, x1, y1 = _rel(b, win)
        if x1 <= 0 or x0 >= 1 or y1 <= 0 or y0 >= 1:
            continue                            # wholly out of the 9:16 frame
        if x0 < -0.003 or x1 > 1.003 or y0 < -0.003 or y1 > 1.003:
            out.append('letters cut by the 9:16 edge')
        elif (y0 < g0 < y1) or (y0 < g1 < y1):
            out.append('letters cut by the 3:4 grid crop')
        elif not (x1 < text_rect[0] or x0 > text_rect[2] or y1 < text_rect[1] or y0 > text_rect[3]):
            out.append('our text on lettering in the picture')
    return sorted(set(out))


SLATE = ('esrb', 'pegi', 'cero', 'usk', 'rated', 'rating', 'pending', 'pre-order', 'preorder', 'wishlist',
         'copyright', 'reserved', 'presents', 'available', 'trademark')


def slate_problems(path, win):
    """A rating card, a pre-order or wishlist slate, a copyright line or a publisher slate inside the window is never a
    cover (Minecraft, pass 4: an ESRB card)."""
    import framepick as FP
    try:
        ws = FP.words(path)
    except Exception:                           # noqa: BLE001
        return []
    for w, *b in ws:
        x0, y0, x1, y1 = _rel(b, win)
        if x1 <= 0 or x0 >= 1 or y1 <= 0 or y0 >= 1:
            continue
        t = ''.join(c for c in w.lower() if c.isalnum() or c == '-')
        if len(t) >= 3 and any(t.startswith(k) for k in SLATE):
            return [f'a slate or rating card in the picture ("{w}")']
    return []


def judge(path, win, mask, text_rect, boxes):
    """The verdict on one window: the cover judge (a face or a whole figure facing us, sharp, not cut) plus the frame's
    own rules: the character in the lower two thirds, no cut letters, our text clear of lettering."""
    import framepick as FP
    v = FP.judge(path, win, mask, sides='lr' if win[1] == 0.0 else 'tb', text=False, strict=True, cover=True)
    why = [w for w in v['why'] if not w.startswith('text cut by the edge')]   # lettering is judged below, both crops
    if v.get('subject') == 'figure' and v.get('box') and text_rect[1] < 0.3:
        b = _rel(v['box'], win)                 # a figure without a face: kept out of the top text's third
        if (b[1] + b[3]) / 2 < TOP_CALM:
            why.append('the character sits in our text\'s third')
    why += letter_problems(boxes, win, text_rect)
    why += slate_problems(path, win)
    if v.get('subject') == 'face' and v.get('box'):  # the whole head, not the detector's eyes-to-chin box: half its
        b = _rel(v['box'], win)                     # height again above for forehead and hair, a fifth each side
        hh, hw = b[3] - b[1], b[2] - b[0]          # (advisor, 14 Dec 2026: our headline sat on Hitman's head)
        head = (b[0] - 0.2 * hw, b[1] - 0.5 * hh, b[2] + 0.2 * hw, b[3])
        # "eyes in the lower 60%" (pass 9) withdrawn by the advisor's ruling of 14 Dec 2026 (option C): it cannot be
        # met at 2.15x. A face in the top third takes our text at the one fixed lower place instead (pick, LOW_TOP).
        if not (head[2] < text_rect[0] or head[0] > text_rect[2] or head[3] < text_rect[1] or head[1] > text_rect[3]):
            why.append('face under our text')
    if v.get('subject') == 'face' and not STYLE[0] and not _face_confirmed(path):
        v = dict(v, subject=None, box=None)     # a 'face' in fire, rock or foliage (Path of Exile 2, ARK, pass 9)
        why.append('no character (a face the person detector does not confirm)')
    char = False
    if v.get('box'):
        b = _rel(v['box'], win)
        hgt = b[3] - b[1]
        if v.get('subject') == 'face':          # (a, Mohammad) a face large and clear: at least 7% of the frame's height
            char = hgt >= FACE_MIN_H
            if not char:
                why.append(f'face too small ({hgt:.0%} of the height, 12% at least)')
        elif v.get('subject') == 'figure' and STYLE[0]:   # stylised art, where the face model sees no face: a whole
            char = hgt >= FIG_MIN_H                       # figure, large
            if not char:
                why.append(f'figure too small ({hgt:.0%} of the height)')
            why = [w for w in why if not w.startswith('no face toward')]
        elif v.get('subject') == 'figure' and VEHICLE[0]:  # a racing game's car is its character
            char = hgt >= 0.25
    if not char and not any(w.startswith(('no character', 'face too small', 'figure too small')) for w in why):
        why.append('no character in focus (a face toward us, or a whole figure in stylised art)')
    return {'ok': not why, 'why': why, 'character': char, 'subject': v.get('subject'),
            'score': v['score'] - 1.5 * len(why) + (1.0 if char else 0.0), 'box': v.get('box'),
            'head_mid': head_mid(v, win)}


def head_mid(v, win):
    """The whole head's vertical centre in the window (0..1), or None without a face."""
    if v.get('subject') != 'face' or not v.get('box'):
        return None
    b = _rel(v['box'], win)
    hh = b[3] - b[1]
    return ((b[1] - 0.5 * hh) + b[3]) / 2


def _face_confirmed(path):
    """A face counts when YuNet is sure of it (0.85) or a person box holds its centre (14 Dec 2026, pass 9: the face
    model found faces in Path of Exile 2's fire and in ARK's rocks)."""
    import framepick as FP
    d = FP.detect([path])[0]
    f = d.get('face')
    if not f or len(f) > 4:
        return False
    if (d.get('face_sc') or 0) >= 0.85:
        return True
    cx, cy = (f[0] + f[2]) / 2, (f[1] + f[3]) / 2
    return any(int(b[4]) == 0 and b[0] <= cx <= b[2] and b[1] <= cy <= b[3] for b in d.get('boxes', []) if len(b) > 4)


OFFICIAL_ART = ('story image', 'event art', 'person photo', 'key art', 'official still')


def fallback_rank(c):
    """The order among candidates none of which passes (advisor, 14 Dec 2026, on the replay grid): never our text on a
    face, never an empty or soft frame, a whole face before a cut one, then official art before a trailer frame when
    neither has a character, then the judge's own score."""
    why = c['verdict']['why']
    has = lambda *k: any(w.startswith(k) or any(x in w for x in k) for w in why)
    text_on_face = has('face under our text', "the character sits in our text's third")
    soft = has('soft or blurred', 'too dark')
    empty = not c['verdict']['character'] and c['verdict'].get('subject') is None
    official = c['kind'].startswith(OFFICIAL_ART)
    char = c['verdict']['character']
    clean_char = char and not text_on_face and not has('eyes in the top', 'face cut')
    return (not has('letters', 'lettering', 'slate'), clean_char, char and official, char, not text_on_face,
            not (soft or empty), not has('face cut', 'figure cut'), official, -len(why), c['verdict']['score'])


def judge2(path, win, layers, boxes):
    """Option C (advisor ruling, 14 Dec 2026): our text at the top by default; when the character's face is in the
    top third, at the one fixed lower place under it, same size. Two places only, never free; never on a face."""
    top, low = layers['top'], layers.get('low')
    v = judge(path, win, top[1], top[2], boxes)
    v['pos'] = 'top'
    hm = v.get('head_mid')
    if low and hm is not None and hm < FACE_TOP_THIRD:
        v2 = judge(path, win, low[1], low[2], boxes)
        v2['pos'] = 'low'
        return v2
    return v


def pick(cands, layers, cap, deadline):
    """(a) the first candidate where a character passes, (d) else the best one, full screen. Returns (choice, tried)
    with choice = dict(kind, path, note, win, zoom, verdict) or None when no candidate can fill the frame."""
    import time
    tried, best = [], None
    for kind, path, note in cands:
        if time.time() > deadline:
            tried.append({'kind': kind, 'note': note, 'why': ['time budget spent']})
            break
        try:
            wins, k = windows(path, cap)
        except Exception as e:                  # noqa: BLE001
            tried.append({'kind': kind, 'note': note, 'why': [f'unreadable ({type(e).__name__})']})
            continue
        if not wins:
            tried.append({'kind': kind, 'note': note, 'why': [f'needs {k:.2f}x, over {cap:.2f}x']})
            continue
        boxes = lettering(path)
        top = None
        full = [x for x in wins if abs(x[1] - k) < 1e-3]
        zoomed = [x for x in wins if abs(x[1] - k) >= 1e-3]
        for group in (full, zoomed):            # full-height windows first; zoomed ones only when they can help
            if group is zoomed and top and (top[1]['ok'] or not top[1]['character'] and
                                            not any(w_.startswith(('face', 'figure', 'the character', 'eyes'))
                                                    for w_ in top[1]['why'])):
                break
            for w, kz in group:
                v = judge2(path, w, layers, boxes)
                clean = v['character'] and not any(w_.startswith(('face under', 'eyes in', 'face cut', 'the character'))
                                                    for w_ in v['why'])
                key = (v['ok'] and v['character'], clean, v['ok'], v['character'], v['score'] - 0.3 * (kz - k))
                if top is None or key > top[2]:
                    top = (w, v, key, kz)
                if time.time() > deadline:
                    break
        w, v, _, kz = top
        c = {'kind': kind, 'path': path, 'note': note, 'win': w, 'zoom': round(kz, 2), 'verdict': v}
        tried.append({'kind': kind, 'note': note, 'why': v['why'] or ['passed'], 'subject': v['subject']})
        if v['ok'] and v['character']:
            return c, tried
        rank = fallback_rank
        if best is None or rank(c) > rank(best):
            best = c
    if best is None:                            # nothing fills inside the cap: the first picture anyway, full screen,
        for kind, path, note in cands:          # never a window or our ground (d)
            try:
                wins, k = windows(path, 3.0)
            except Exception:                   # noqa: BLE001
                continue
            if wins:
                w, kz = wins[len(wins) // 2]
                best = {'kind': kind, 'path': path, 'note': note, 'win': w, 'zoom': round(kz, 2),
                        'verdict': {'ok': False, 'why': [f'every picture over the {cap:.2f}x cap'], 'character': False,
                                    'subject': None, 'score': -9, 'box': None}}
                break
    print(f'coverframe: picture: {len(cands)} candidates, {len(tried)} judged, '
          f'choice {best["kind"] if best else None}', flush=True)
    return best, tried


def place(choice, out):
    """The chosen window, full screen 1080x1920."""
    from PIL import Image
    import reel
    im = Image.open(choice['path']).convert('RGB')
    iw, ih = im.size
    x0, y0, x1, y1 = choice['win']
    im.crop((round(x0 * iw), round(y0 * ih), round(x1 * iw), round(y1 * ih))).resize((reel.W, reel.H), Image.LANCZOS).save(out)
    return out


# ---- station 3: text fit -----------------------------------------------------------------------------------------

def fit_hook(job):
    """Station 3 (text fit): our hook at the fixed size, two lines; one that does not fit is shortened to a complete
    form that still names the game (a clause of the hook or headline, the game's short name), never moved or cut.
    Returns the form used, or None when none fits (the hook check then stops it as before)."""
    import re
    import opener as OP
    game, short = str(job.get('game') or ''), str(job.get('game_short') or '')
    try:
        _, t0 = OP.cover_hook(job)
        if len(str(t0).split()) >= 2:           # a one-word hook («أرقام») is never the cover's hook (advisor, 14 Dec)
            return None
        print(f'coverframe: text fit: the hook «{t0}» is one word; a complete form is written', flush=True)
        job.pop('opener_hook', None)
        if isinstance(job.get('hook'), str) and len(job['hook'].split()) < 2:
            job.pop('hook')
    except OP.HookUnreadable:
        pass
    base = [str(job.get(k) or '') for k in ('opener_hook', 'hook', 'hook_short', 'headline')]
    for sent in re.split(r'[.!؟]\s*', str(job.get('spoken') or '')):  # the story's own sentences, and what follows
        sent = sent.strip()                                          # «أن» in them (Crimson Desert: every hook
        if sent:                                                     # opened on a number, the cover said «أرقام»)
            base.append(sent)
            if ' أن ' in sent:
                base.append(sent.split(' أن ', 1)[1])
    forms = []
    for t in base:
        t = t.replace('\n', ' ').strip()
        if not t:
            continue
        parts = [t] + [x.strip() for x in re.split(r'[،,:؛]\s+| - ', t) if x.strip()]
        w = t.split()
        for i in range(len(w) - 1, 2, -1):      # the hook up to a trailing phrase (في، على، إلى، مع، من، بعد، عبر)
            if w[i] in ('في', 'على', 'إلى', 'مع', 'من', 'بعد', 'عبر', 'خلال', 'حول', 'بحسب', 'حسب'):
                parts.append(' '.join(w[:i]))
        for x in parts:
            forms.append(x)
            if short and game and game in x and short != game:
                forms.append(x.replace(game, short))
            if game and game in x:              # a long Latin name leaves a line opening on Latin: its main word alone
                for mw in re.findall(r'[A-Za-z0-9]{5,}', game)[::-1][:1]:   # its last main word, the one that tells
                    forms.append(x.replace(game, mw))                         # it apart (Veronica, not Resident)
    names = [n for n in (game, short, *(job.get('game_aliases') or []), *(job.get('hook_names') or [])) if n]
    names += [w for n in list(names) for w in re.findall(r'[A-Za-z0-9]{5,}', n)]   # a name's main word counts too
    keep = job.get('hook_short')
    broken = []
    for f in dict.fromkeys(forms):              # each form also with its break before an Arabic word (a line never opens
        broken.append(f)                        # on Latin; the wrap alone may break it elsewhere: RE Veronica, pass 6)
        if '\n' in f:
            continue
        w = f.split()
        for i in range(1, len(w)):
            if re.match(r'[\u0600-\u06FF]', w[i]):
                broken.append(' '.join(w[:i]) + '\n' + ' '.join(w[i:]))
    forms = broken
    for f in dict.fromkeys(forms):
        if re.search(r'(?:ألف|آلاف|مليون|ملايين|مليار)\s+\d', f):   # «ملايين 7»: a unit before its number is a
            continue                                                   # broken line, never a hook (Crimson Desert)
        if not any(n and n in f for n in names) or len(f.split()) < 2 or not re.match(r'[\u0600-\u06FF]', f):
            continue
        job['hook_short'] = f
        hn = job.get('hook_names')
        extra = [w for w in re.findall(r'[A-Za-z0-9]{5,}', game) if w in f and game not in f]
        if extra:                               # the game's distinguishing word names it (Veronica): the hook names check
            job['hook_names'] = list(hn or []) + extra    # takes it as the job's own hook name
        try:
            OP.cover_hook(job)
            print(f'coverframe: text fit: the hook shortened to «{f}»', flush=True)
            return f
        except OP.HookUnreadable:
            if hn is None:
                job.pop('hook_names', None)
            else:
                job['hook_names'] = hn
            continue
    job['hook_short'] = keep
    return None


def _layer(job, opt, path, shift=0):
    import numpy as np
    from PIL import Image
    import framepick as FP
    import opener as OP
    png, _ = OP.card_png(job, opt, path, shift=shift)
    mask = FP.mask_from(png)
    a = np.asarray(Image.open(png).split()[3]) > 40
    ys, xs = np.where(a)
    W, H = a.shape[1], a.shape[0]
    rect = ((xs.min() / W, ys.min() / H, xs.max() / W, ys.max() / H) if len(xs) else (0.1, 0.1, 0.9, 0.3))
    return png, mask, rect


def text_layers(job, tmp):
    """Our chip and hook at their two fixed places (option C): {"top": (png, mask, rect), "low": (...)}; the low place
    is the top one moved down so its block starts at LOW_TOP, same size. "low" is left out when it would not fit
    inside the grid crop."""
    import reel
    opt = job['opener'] if isinstance(job.get('opener'), dict) else {}
    top = _layer(job, opt, os.path.join(tmp, 'card.png'))
    out = {'top': top}
    shift = int(round((LOW_TOP - top[2][1]) * reel.H))
    if shift > 0 and top[2][3] + shift / reel.H <= LOW_MAX:
        out['low'] = _layer(job, opt, os.path.join(tmp, 'card-low.png'), shift=shift)
    return out


def text_layer(job, tmp):
    """The top place only (png, mask, text_rect in 0..1): kept for callers of the single place."""
    return text_layers(job, tmp)['top']


# ---- station 4: final file ---------------------------------------------------------------------------------------

def final_problems(still, picture, text_rect, png, pos='top'):
    """The finished first frame read at 9:16 and at the 3:4 grid crop: full screen (no flat band at any edge), a
    character, our text in its fixed place, no cut letter, no text on a logo."""
    import numpy as np
    from PIL import Image
    import framepick as FP
    import reel
    out = []
    a = np.asarray(Image.open(picture).convert('L'), dtype='float32')
    for name, band in (('top', a[:40]), ('bottom', a[-40:]), ('left', a[:, :30]), ('right', a[:, -30:])):
        if band.std() < 2.0 and band.mean() < 14:   # a black bar, not a dark scene
            out.append(f'a flat band at the {name} (not full screen)')
            break
    v = FP.judge(picture, (0, 0, 1, 1), FP.mask_from(png), text=False, strict=False, cover=True)
    if v.get('subject') not in ('face', 'figure'):
        out.append('no character in the first frame')
    if v.get('subject') == 'face' and v.get('box'):   # (4) no text on a face, on the finished frame: the whole head
        b = v['box']
        hh, hw = b[3] - b[1], b[2] - b[0]
        head = (b[0] - 0.2 * hw, b[1] - 0.5 * hh, b[2] + 0.2 * hw, b[3])
        if not (head[2] < text_rect[0] or head[0] > text_rect[2] or head[3] < text_rect[1] or head[1] > text_rect[3]):
            out.append('our text on a face')
    out += letter_problems(lettering(picture), (0.0, 0.0, 1.0, 1.0), text_rect)
    al = np.asarray(Image.open(png).split()[3]) > 40
    ys = np.where(al.any(axis=1))[0]
    g0 = reel.GRID_TOP
    lim = reel.H * (LOW_MAX + 0.005 if pos == 'low' else 0.5)
    if len(ys) and (ys.min() < g0 or ys.max() > lim):
        out.append('our text outside its place (inside the grid crop, ' +
                   ('the fixed lower place)' if pos == 'low' else 'upper half)'))
    return sorted(set(out))


# ---- the cover ---------------------------------------------------------------------------------------------------

def build(job, upath, video=None, proof=None, budget=480):
    """The cover under the one frame. With `video`: joined ahead of it (in place), returns a note. With `proof`: the
    cover still written to `proof` (+ .json), returns the record. None when no official picture or frame exists at
    all (then the caller's last rung, our ground, recorded as a fallback)."""
    import time
    import opener as OP
    import reel
    tmp = tempfile.mkdtemp(prefix='coverframe-')
    rec = {'stations': {}}
    try:
        try:
            import shotgate as SGT
            STYLE[0] = bool(SGT.stylised(job))
        except Exception:                       # noqa: BLE001
            STYLE[0] = False
        VEHICLE[0] = any(g in str(job.get('genre') or '').lower() for g in ('racing', 'driving', 'motorsport'))
        short = fit_hook(job)
        layers = text_layers(job, tmp)
        rec['stations']['text_fit'] = {'result': 'fixed' if short else 'pass',
                                       'what': (f'hook shortened to «{short}»; ' if short else '') +
                                               'chip top right, hook under it, fixed size; two places (top, or under a '
                                               'face in the top third)' + ('' if 'low' in layers else
                                                                            '; the lower place does not fit: top only')}
        cands = candidates(job, upath, tmp)
        kinds = {}
        for k, _, _ in cands:
            kinds[k] = kinds.get(k, 0) + 1
        rec['stations']['assets'] = {'result': 'pass' if cands else 'fallback',
                                     'what': (', '.join(f'{v} {k}' for k, v in kinds.items()) or
                                              'no official picture and no footage')}
        if not cands:
            return None
        cap = getattr(OP, 'COVER_MAX_ZOOM', 2.15)
        deadline = time.time() + budget
        order = list(cands)
        tries, choice, final = 0, None, []
        while order and tries < 3:
            choice, tried = pick(order, layers, cap, deadline)
            rec.setdefault('tried', []).extend(tried)
            if not choice:
                break
            pic = place(choice, os.path.join(tmp, f'pic{tries}.png'))
            pos = choice['verdict'].get('pos', 'top')
            png, mask, rect = layers[pos]
            final = final_problems(None, pic, rect, png, pos)
            if not final:
                break
            rec.setdefault('final_retries', []).append({'candidate': choice['kind'], 'why': final})
            tries += 1
            order = [c for c in order if c[1] != choice['path']]
        if not choice:
            return None
        v = choice['verdict']
        pos = v.get('pos', 'top')
        png, mask, rect = layers[pos]
        pic = place(choice, os.path.join(tmp, 'picture.png'))
        final = final_problems(None, pic, rect, png, pos)
        try:                                    # (4) the finished frame's hook is a complete phrase naming the game
            _, ht = OP.cover_hook(job)
            if len(str(ht).split()) < 2:
                final.append(f'a one-word hook («{ht}»)')
        except OP.HookUnreadable:
            final.append('the hook does not fit whole')
        rec['stations']['picture'] = {
            'result': 'pass' if v['ok'] and v['character'] else 'fallback',
            'what': (f"{choice['kind']} ({choice['note'] or os.path.basename(choice['path'])}), {choice['zoom']}x, "
                     f"subject {v['subject'] or 'none'}" + ('' if v['ok'] else '; best available: ' + '; '.join(v['why'][:3])))}
        rec['stations']['final'] = {'result': 'pass' if not final else 'fallback',
                                    'what': 'first frame clean at 9:16 and 3:4' if not final else '; '.join(final)}
        from PIL import Image
        still = os.path.join(tmp, 'still.png')
        base = Image.open(pic).convert('RGBA')
        base.alpha_composite(Image.open(png).convert('RGBA').resize(base.size))
        base.convert('RGB').save(still)
        rec.update({'kind': choice['kind'], 'note': choice['note'], 'zoom': choice['zoom'], 'subject': v['subject'],
                    'why': v['why'], 'text_place': pos})
        job['cover_source'] = f"one frame: {choice['kind']}"
        job['cover_rung'] = f"one frame: {choice['kind']}"
        job['cover_art'] = choice['note'] or os.path.basename(choice['path'])
        job['cover_scale'] = choice['zoom']
        job['cover_frame'] = rec
        if v['ok'] and v['character'] and not final:
            job.pop('cover_fallback', None)
        else:
            job['cover_fallback'] = 'best full-screen candidate'
            job['cover_reason'] = '; '.join((v['why'] or []) + final)[:300]
        if proof:
            os.makedirs(os.path.dirname(proof) or '.', exist_ok=True)
            Image.open(still).convert('RGB').save(proof, quality=92)
            with open(os.path.splitext(proof)[0] + '.json', 'w') as fh:
                json.dump(dict(rec, name=job.get('name')), fh, ensure_ascii=False, indent=1)
            print('coverframe: proof ' + json.dumps(rec['stations'], ensure_ascii=False), flush=True)
            return rec
        vv, a = OP._probe(video)
        num, den = (vv.get('r_frame_rate') or '30/1').split('/')
        fps = float(num) / float(den or 1)
        opt = job['opener'] if isinstance(job.get('opener'), dict) else {}
        secs = float(opt.get('hold') or OP.KEYART_HOLD)
        ar = int(a['sample_rate']) if a else 48000
        ch = int(a.get('channels') or 2) if a else 2
        a_src = None if job.get('voice_open') else OP.jingle_wav(job.get('jingle') or OP.flavour(job), secs, tmp)
        ain = (['-t', f'{secs:.3f}', '-i', a_src] if a_src else
               ['-f', 'lavfi', '-t', f'{secs:.3f}', '-i', f'anullsrc=r={ar}:cl=stereo'])
        subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-loop', '1', '-framerate', f'{fps:.3f}', '-t',
                        f'{secs:.3f}', '-i', still, *ain, '-filter_complex',
                        f"[0:v]scale={reel.W}:{reel.H},fps={fps:.3f},setsar=1,format=yuv420p[v];[1:a]aresample={ar},"
                        f"aformat=channel_layouts={'stereo' if ch == 2 else 'mono'}[a]", '-map', '[v]', '-map', '[a]',
                        '-t', f'{secs:.3f}', '-c:v', 'libx264', *reel.FINAL_ENC, '-pix_fmt', 'yuv420p', '-r', f'{fps:.3f}',
                        '-c:a', 'aac', '-b:a', '192k', '-ar', str(ar), '-ac', str(ch), os.path.join(tmp, 'opener.mp4')],
                       check=True)
        subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-i', os.path.join(tmp, 'opener.mp4'), '-i',
                        os.path.abspath(video), '-filter_complex',
                        f'[0:v]fps={fps:.3f},setsar=1[v0];[1:v]fps={fps:.3f},setsar=1[v1];'
                        f'[0:a]aresample={ar}[a0];[1:a]aresample={ar}[a1];[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]',
                        '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', *reel.FINAL_ENC, '-pix_fmt', 'yuv420p',
                        '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', os.path.join(tmp, 'joined.mp4')],
                       check=True)
        shutil.move(os.path.join(tmp, 'joined.mp4'), video)
        print('coverframe: ' + json.dumps(rec['stations'], ensure_ascii=False), flush=True)
        return f"one frame cover: {choice['kind']} ({rec['stations']['picture']['result']})"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
