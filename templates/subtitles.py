"""Arabic subtitles under an English trailer (card prod-20261231-arabic-subtitle-samples, Mohammad's yes to a test branch
on 1 Jan 2027).

One switch, ops/cadence.json "subtitles" (env SUBTITLES=1/0 for tests), off: nothing here runs. On, a trailer Reel that
keeps its English speech shows what is said in Arabic: Dubai Medium 46, centred on a dark plate, directly under the
trailer. Our news lines stay bold, on the right, without a plate, and never share the screen with a subtitle.

The job carries them, in seconds of the trailer FILE, so they stay right when a shot's start moves:
    "subtitles": [[7.95, 10.65, "هذا العرض التشويقي ممل جدًا.", "This teaser is such a snoozefest."], ...]
                 from, to, the Arabic, the English as heard (for the copy reader)
    "subtitles": "off"       this Reel has none
Breaking Reels never have them. Speech that is shouted or unclear is left out, never guessed.

    python3 templates/subtitles.py draft <trailer file> <start> <seconds>    # the English with its times, twice read
"""
import difflib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = 1080
SIZE, STEP, PAD_X, PAD_Y, RADIUS = 46, 64, 28, 13, 16
PLATE, INK = (12, 10, 30, 200), (244, 243, 255, 255)
ROOM = 796                     # widest row of text, so the plate stays clear of both sides
UNDER = 26                     # from the trailer's lower edge to the plate
LEAD, TAIL, GAP = 0.08, 0.25, 0.04          # on a touch before the word, off a touch after it, a breath between two
CPS = 20                       # characters a second at most: the eye also follows the trailer
LEAST = 1.0                    # a shorter one is a flash
ARABIC = re.compile('[\u0621-\u064a]')


def on():
    env = os.environ.get('SUBTITLES')
    if env in ('0', '1'):
        return env == '1'
    try:
        with open(os.path.join(ROOT, 'ops', 'cadence.json'), encoding='utf-8') as f:
            return json.load(f).get('subtitles') is True
    except (OSError, ValueError):
        return False


def skips(job):
    """Why this Reel has no subtitles, or None."""
    if not on():
        return 'switch off'
    s = job.get('subtitles')
    if s in ('off', False):
        return 'the job says off'
    if not s:
        return 'the job has none'
    if job.get('profile') == 'breaking' or job.get('label') == 'عاجل' or job.get('kind') == 'breaking':
        return 'breaking: speed first'
    tr = job.get('track')
    if not isinstance(tr, (list, tuple)) or len(tr) < 2 or not isinstance(tr[0], str) or len(tr) > 2 and tr[2] == 'music':
        return "the trailer's own voices are not in this Reel"
    if job.get('audio_split') is not False and not (job.get('speech_ok') or job.get('speech_keep')):
        return 'the speech is taken out of this Reel (audio_split)'
    if job.get('layout') != 'showcase':
        return 'the trailer fills the frame: no room under it'
    return None


def words(job):
    """The Arabic a viewer reads, for the copy reader; [] when none is shown."""
    return [] if skips(job) else [str(r[2]) for r in job['subtitles'] if isinstance(r, (list, tuple)) and len(r) > 2]


def _font(size=SIZE):
    import quickmark as QM
    return QM.font('Medium', size)


def _wide(text, f):
    from PIL import Image, ImageDraw
    import quickmark as QM
    return ImageDraw.Draw(Image.new('L', (8, 8))).textlength(text, font=f, **QM.AR)


def rows(text, wide=None):
    """One row, or two balanced ones; neither opens on a Latin word while a choice exists. Raises when it needs three."""
    wide = wide or (lambda s, f=_font(): _wide(s, f))
    if '\n' in text:
        ls = [x.strip() for x in text.split('\n')]
        if len(ls) > 2 or max(map(wide, ls)) > ROOM:
            raise ValueError(f'more than two rows of {ROOM} px: {text!r}')
        return ls
    text = ' '.join(text.split())
    if wide(text) <= ROOM:
        return [text]
    w = text.split()
    cuts = [(' '.join(w[:k]), ' '.join(w[k:])) for k in range(1, len(w))]
    cuts = [c for c in cuts if max(map(wide, c)) <= ROOM]
    if not cuts:
        raise ValueError(f'needs three rows; split it into two subtitles: {text!r}')
    good = [c for c in cuts if re.match('[«"(]?[\u0621-\u064a]', c[1]) and not re.match('[وفبلك]{1,2}[A-Za-z]', c[1])] or cuts
    return list(min(good, key=lambda c: max(map(wide, c))))


def times(job, end, strict=True):
    """[(from, to, Arabic)] in seconds of the Reel's body, as shown on screen. Raises ValueError on a faulty row. Not
    `strict` (the render, after the server may have moved the trailer's start): a row outside the stretch is left out."""
    t0, bad, raw = float(job['track'][1]), [], []
    for i, r in enumerate(job['subtitles'], 1):
        if not (isinstance(r, (list, tuple)) and len(r) in (3, 4) and isinstance(r[2], str)):
            bad.append(f'subtitle {i}: [from, to, "Arabic", "English"]')
            continue
        a, b, t = float(r[0]) - t0, float(r[1]) - t0, r[2].strip()
        if not ARABIC.search(t):
            bad.append(f'subtitle {i}: no Arabic in {t!r}')
        elif '—' in t or '–' in t:
            bad.append(f'subtitle {i}: no dashes: {t!r}')
        elif not a < b:
            bad.append(f'subtitle {i}: it ends before it starts')
        elif raw and a < raw[-1][1] - 0.05:
            bad.append(f'subtitle {i}: it starts before subtitle {i - 1} ends')
        elif (a < -0.05 or b > end + 0.05) and not strict:
            if -0.3 <= a and b <= end + 0.3:
                raw.append((max(a, 0), min(b, end), t))
            else:
                print(f'subtitles: {r[0]} to {r[1]} s is no longer in the Reel; left out', flush=True)
        elif a < -0.05 or b > end + 0.05:
            bad.append(f'subtitle {i}: {r[0]} to {r[1]} s is outside the stretch this Reel plays ({t0:g} to {t0 + end:.1f} s)')
        else:
            raw.append((max(a, 0), min(b, end), t))
    if bad:
        raise ValueError('; '.join(bad))
    out = []
    for i, (a, b, t) in enumerate(raw):
        last = raw[i + 1][0] - LEAD - GAP if i + 1 < len(raw) else end
        a = max(0.0, a - LEAD)
        need = max(LEAST, len(t.replace('\n', ' ')) / CPS)
        z = min(last, max(b + TAIL, a + need))             # a fast speaker: it stays into the pause that follows
        if z - a < need - 0.15:
            bad.append(f'subtitle {i + 1}: {len(t)} characters in {z - a:.1f} s is too fast to read; shorten it')
        out.append((round(a, 3), round(z, 3), t))
    if bad:
        raise ValueError('; '.join(bad))
    return out


def clear_lines(lines, subs, end, need):
    """Our news lines moved into the pauses between subtitles: [(text, from, to, kw)], in their own order. `need(text)`
    is a line's reading time. Raises with the free pauses named when a line has no place."""
    free, t = [], 0.0
    for a, z, _ in subs:
        if a - t > 0.3:
            free.append([t, a - GAP])
        t = max(t, z + GAP)
    if end - t > 0.3:
        free.append([t, end])
    said = ', '.join(f'{a:.1f} to {z:.1f} s' for a, z in free) or 'none'
    out, k, real = [], 0, [x for x in lines if str(x[0]).strip()]
    for text, a, z, kw in real:
        n = need(text)
        while k < len(free) and free[k][1] - free[k][0] < n:
            k += 1
        if k == len(free):
            raise ValueError(f'the line {text!r} needs {n:.1f} s without a subtitle; the pauses are {said}. Shorten it, or '
                             'leave it to the headline and the caption')
        out.append([text, free[k][0], free[k][1], kw])
        free[k][0] += n + 0.2
    for p, q in zip(out, out[1:]):              # a line leaves when the next one comes in the same pause
        p[2] = min(p[2], q[1])
    return [tuple(x) for x in out]


def layer(text, path, under):
    """The subtitle on its plate, on a transparent full frame; `under` is the trailer's lower edge."""
    from PIL import Image, ImageDraw
    import quickmark as QM
    f = _font()
    ls = rows(text)
    w, h = round(max(_wide(x, f) for x in ls)) + 2 * PAD_X, STEP * len(ls) + 2 * PAD_Y
    im = Image.new('RGBA', (W, 1920), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x, y = (W - w) // 2, under + UNDER
    d.rounded_rectangle([x, y, x + w - 1, y + h - 1], radius=RADIUS, fill=PLATE)
    for i, t in enumerate(ls):
        d.text((W / 2, y + PAD_Y + STEP * i + STEP / 2), t, font=f, fill=INK, anchor='mm', **QM.AR)
    im.save(path)
    return path


def check(job, end, lines=(), need=None, strict=True):
    """Every fault in one list, before the render (the text check)."""
    if skips(job):
        return []
    out = []
    try:
        subs = times(job, end, strict)
        for _, _, t in subs:
            try:
                rows(t)
            except ValueError as e:
                out.append(str(e))
        if need:
            clear_lines(lines, subs, end, need)
    except ValueError as e:
        out.append(str(e))
    return out


# ------------------------------------------------------------------------------------------------ the draft
def agree(segs, other):
    """[(from, to, text)] with a word-level second reading [(from, to, word)]: adds 'clear' or 'UNCLEAR'."""
    norm = lambda s: re.sub(r"[^a-z0-9' ]", '', s.lower()).split()
    out = []
    for a, b, t in segs:
        two = norm(' '.join(w for x, y, w in other if a - 0.3 <= (x + y) / 2 <= b + 0.3))
        out.append((a, b, t, 'clear' if difflib.SequenceMatcher(None, norm(t), two).ratio() >= 0.8 else 'UNCLEAR'))
    cur = []                                    # what only the second reading heard is shown too, never dropped in silence
    for w in [w for w in other if not any(a - 0.3 <= (w[0] + w[1]) / 2 <= b + 0.3 for a, b, _ in segs)] + [None]:
        if cur and (w is None or w[0] - cur[-1][1] > 0.6 or w[1] - cur[0][0] > 5.5):
            if len(cur) > 1:
                out.append((cur[0][0], cur[-1][1], ' '.join(x[2].strip() for x in cur), 'UNCLEAR'))
            cur = []
        if w:
            cur.append(w)
    return sorted(out)


def draft(path, start, secs):
    """The English of a stretch, one row a sentence, in file seconds, read twice."""
    import subprocess
    import numpy as np
    from speechcheck import _model, _path
    raw = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-ss', str(start), '-t', str(secs), '-i', _path(path), '-vn', '-f',
                          'f32le', '-ar', '16000', '-ac', '1', '-'], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, '<f4')
    one, info = _model().transcribe(x, word_timestamps=True, vad_filter=True, beam_size=5)
    if info.language != 'en':
        return info.language, []
    w1 = [w for s in one for w in (s.words or [])]
    two, _ = _model().transcribe(x, word_timestamps=True, vad_filter=False, beam_size=1, language='en',
                                 condition_on_previous_text=False)
    w2 = [(w.start, w.end, w.word) for s in two for w in (s.words or [])]
    segs, cur = [], []
    for w in w1:
        if cur and (w.start - cur[-1].end > 0.6 or re.search(r'[.?!]$', cur[-1].word.strip()) or w.end - cur[0].start > 5.5):
            segs.append(cur)
            cur = []
        cur.append(w)
    segs += [cur] if cur else []
    return 'en', [(round(start + a, 2), round(start + b, 2), t, v) for a, b, t, v in
                  agree([(c[0].start, c[-1].end, ''.join(w.word for w in c).strip()) for c in segs], w2)]


if __name__ == '__main__':
    if len(sys.argv) == 5 and sys.argv[1] == 'draft':
        lang, got = draft(sys.argv[2], float(sys.argv[3]), float(sys.argv[4]))
        if lang != 'en':
            sys.exit(f'the speech is not English ({lang}): no subtitles')
        for a, b, t, v in got:
            print(f'{v:8}{json.dumps([a, b, "", t], ensure_ascii=False)}')
        print('UNCLEAR rows are left out unless a repeat reading or the official transcript settles them; never a guess. '
              'Correct names from the game\'s own site, write the Arabic, run the grammar check.')
    else:
        sys.exit(__doc__)
