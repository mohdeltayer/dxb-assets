"""Station C of the factory line: text fit (Mohammad, 11 Dec 2026, Weekend rollout Block 1, C1 to C4).

The station sits before the existing text checks, on the render path (autofix.text, the "Text check" step of
render-live.yml) and on the slip lane (slip.autofix and slip.build), and hands them text that fits:

C1. A story line, cover hook or credit that does not fit the template's box or reading time is re-broken (whole clauses
    regrouped, a long clause cut at a comma or a conjunction), then shortened by rule (the bracketed Latin after its
    first mention, filler words, the source clause moved to the credit line), then set in the template's smaller text
    block (the next size down in linecut.SIZES, 44 px at least).
C2. A visual line that opens on a Latin word, a digit or a bracket is reordered at the station: the break moves, a line
    joins the clause before it, or «لعبة» goes before the game's name. The first Arabic word is never pulled out of
    the middle of a list (the Tales of the Abyss Reprise case below).
C3. A line is a whole sentence or a whole clause, never a fragment («في 2027.» alone joins its clause). A Latin run
    ("Xbox Series X|S", "Switch 2،") and an Arabic name with its brackets are never cut.
C4. Text fit never drops or empties a story. When nothing fits, the simplest block of the family is used (the clause
    whole on three rows at the smallest size, then a cut at a phrase boundary), recorded as "fallback".

Limits come from where the templates define them: linecut.SIZES / chars_at / ROOM (a story line, two visual lines),
textrules.LINES_MAX (three rows, the fixed layout's block), reel.read_secs (textrules.read_secs, same formula),
opener.HOOK_SIZE (two lines, about 23 characters a line with a long English name, 24 in Arabic only; CLAUDE.md "The
cover hook is never cut"). With the Dubai font installed (the server), linecut._px measures; without it the character
estimate decides, as linecut and textrules already estimate.

Case (11 Dec 2026, Tales of the Abyss Reprise, commit a35c70110): linecut.merge_job judged one line too wide with the
font, re-cut the whole run from the spoken sentences (full stops dropped, cut between «عن نسخة» and «جديدة»), a line then
opened on "Xbox Series X|S", and textrules.arabic_first moved «وإلى» in front of it («وإلى Xbox Series X|S Switch 2،»),
then _fit_lines set it at 46 px and the render was refused. With the station on, its fitted lines are marked
("text_fit": {"fitted": true}) and merge_job does not cut them again.

Switch: ops/cadence.json "stations": {"text_fit": false}. Off, nothing here runs and the line behaves as on main.

    python3 templates/textfit.py <job.json> [--write]     run the station on one job (prints the record)
"""
import copy
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import linecut as LC          # noqa: E402
import stations as ST         # noqa: E402
import textrules as TR        # noqa: E402

STATION = 'text_fit'
AR = re.compile('[ء-ي]')
LAT_TOKEN = re.compile(r'^[«"“(\[]*[A-Za-z0-9]')
SENT_END = ('.', '!', '؟', '?')
CLAUSE_END = SENT_END + ('،', ',', '؛', ';')
ORPHAN = 3                    # a piece of fewer words is a fragment (C3: «في 2027.»)
ROWS = 2                      # a story line: up to two visual lines (linecut rule 1)
ROWS_MAX = TR.LINES_MAX       # the fixed layout's three-row block, the station's fallback
MIN_SIZE = 44                 # linecut.cut reads 44 px as the smallest readable size
LINE_FLOOR = 40               # reel.LINE_FLOOR: the render steps a story line down to this size before it stops
LAT_W = 1.12                  # estimate: a Latin character is a little wider than an Arabic one at the same size
SLACK = 3                     # characters over chars_at a row may run (linecut._ok_line)
try:
    import opener as _OP
    HOOK_SIZE = _OP.HOOK_SIZE
except Exception:             # noqa: BLE001  opener needs PIL; the limits stay the documented ones
    _OP, HOOK_SIZE = None, 84
HOOK_CHARS = {'latin': 23, 'arabic': 24}    # CLAUDE.md "The cover hook is never cut" (5 Dec 2026)
HOOK_ROWS = 2
SKIP_TEMPLATES = ('list',)    # a list Reel is one item per shot (ops/exemplars): its lines are its items, never regrouped
# clause openers a long clause may be cut before (CLAUDE.md "Strip findings", 6: a comma or a conjunction first)
CONJ = ('كما', 'التي', 'الذي', 'الذين', 'حيث', 'بينما', 'لكن', 'ثم', 'فيما', 'إذ', 'وذلك', 'بعد أن', 'قبل أن')
# a piece may start on one of these after a break with no comma: a preposition, conjunction or relative opens a phrase
OPENERS = {'في', 'على', 'من', 'إلى', 'عن', 'مع', 'بعد', 'قبل', 'حتى', 'منذ', 'عبر', 'دون', 'بين', 'حول', 'لدى', 'عند',
           'خلال', 'ضمن', 'بسبب', 'رغم', 'مثل', 'أو', 'ثم', 'كما', 'التي', 'الذي', 'الذين', 'حيث', 'بينما', 'لكن', 'إذ',
           'فيما', 'وسط', 'قبيل', 'بحسب', 'حسب', 'وفق', 'لأن', 'إلا', 'أي', 'أن', 'أنّ', 'بأن', 'إن', 'إنّ', 'أنه',
           'إنه', 'أنها', 'إنها', 'بأنه', 'بأنها', 'فوق', 'تحت', 'أمام', 'خلف', 'داخل', 'خارج', 'ضد'}
# words the rules allow to drop when a line is too long (C1); never a word that carries a fact
FILLER = ('أيضًا', 'أيضاً', 'أيضا', 'كذلك', 'بالفعل', 'فعلًا', 'فعلا', 'تمامًا', 'جدًا', 'جدا')
# the source clause («حسب X»، «بحسب X»، «وفق X»، «نقلًا عن X») at the end of a line moves to the credit
SOURCE_TAIL = re.compile(r'\s*[،,]?\s*(?:حسب|بحسب|وفق|وفقًا ل|وفقا ل|نقلًا عن|نقلا عن)\s+([^\n،,.!؟]+?)\s*([.!؟]?)\s*$')
BRACKET = re.compile(r'\s*\(([A-Za-z0-9][^()]*)\)')


# ---------------------------------------------------------------------------------------------------------------
# the switch and the record
# ---------------------------------------------------------------------------------------------------------------
MIN_LONE = 44                               # the smallest size tried before a lone-word row is allowed


def enabled(cadence=None):
    return ST.enabled(STATION, cadence)


def _stamp(obj, result, what):
    ST.stamp(obj, STATION, result, what)


# ---------------------------------------------------------------------------------------------------------------
# words, units, widths
# ---------------------------------------------------------------------------------------------------------------
def _toks(t):
    return [w for w in str(t or '').split() if w]


def is_latin(w):
    """A token that is a Latin word or a digit run (no Arabic letter in it): «X|S», «2،», «(Bandai».)"""
    return bool(LAT_TOKEN.match(w)) and not AR.search(w)


def _bare(w):
    return w.strip('،,.:;؛!؟?«»"“”()[]')


def units(text):
    """linecut's hard units (a name with its brackets, a Latin run, a number with its unit), then a Latin run kept whole
    even where linecut's pattern stops («Xbox Series» + «X|S», «Switch» + «2،»)."""
    out, raw = [], []
    for u in LC.units(text, soft=False):         # linecut joins «2005.» to the next word as a number and its unit:
        cur, depth = [], 0                       # a sentence end or a comma inside a unit ends it (never inside
        ws = u.split()                           # brackets, never «Bros.» before another Latin word)
        for k, w in enumerate(ws):
            cur.append(w)
            depth += w.count('(') - w.count(')')
            nxt = ws[k + 1] if k + 1 < len(ws) else ''
            if depth <= 0 and w.endswith(CLAUSE_END) and nxt and not (is_latin(w) and is_latin(nxt)):
                raw.append(' '.join(cur))
                cur = []
        if cur:
            raw.append(' '.join(cur))
    raw = _name_words(raw)
    for u in raw:
        first = u.split()[0]
        if out and is_latin(first) and is_latin(out[-1].split()[-1]) and not out[-1].endswith(('،', ',', '.', '؛')):
            out[-1] += ' ' + u
        else:
            out.append(u)
    return out


def _name_words(us):
    """An «Arabic (Latin)» name keeps all its Arabic words: linecut takes as many Arabic words as the Latin has words
    («نوتبوك تشيك (Notebookcheck)» lost «نوتبوك»). A word before the unit joins it while the Latin's consonants have
    not all been matched yet (textrules.lat_skel / ar_skel lengths; a particle or a generic noun never joins)."""
    out = list(us)
    k = 0
    while k < len(out):
        u = out[k]
        m = re.search(r'\(([A-Za-z][^()]*)\)', u)
        if m and k > 0:
            lat = TR.lat_skel(m.group(1))
            ar_part = u[:m.start()].split()
            have = TR.ar_skel(''.join(ar_part)) if ar_part else ''
            prev = out[k - 1]
            ps = TR.ar_skel(prev)
            if (len(prev.split()) == 1 and AR.match(prev) and not prev.endswith(CLAUSE_END)
                    and _bare(prev) not in OPENERS and _bare(prev) not in LC.NO_BREAK_AFTER and ps
                    and len(have) < len(lat) - 1 and len(have) + len(ps) <= len(lat) + 1):
                out[k - 1:k + 1] = [prev + ' ' + u]
                k -= 1
                continue
        k += 1
    return out


def _est(text):
    return sum(LAT_W if (c.isascii() and (c.isalnum() or c in '|&')) else 1.0 for c in text)


def row_fits(text, size):
    px = LC._px(text, size)
    us = units(text)                        # one name unit alone (or with the one word that names it, «لعبة»)
    one = len(us) == 1 or (len(us) == 2 and len(us[0].split()) == 1 and is_latin(us[1].split()[0]))
    if px is not None:
        return px <= LC.ROOM or (one and px <= LC.ROOM * 1.4)
    if one and len(text) <= LC.chars_at(size) * 1.4:
        return True
    return len(text) <= LC.chars_at(size) + SLACK     # linecut._ok_line's estimate, so the station is no stricter


def wrap(text, size, rows=ROWS, lone=None):
    """The text as at most `rows` visual lines at `size`, broken only between units, every visual line after the first
    opening on an Arabic word, a break after a comma preferred and a break after a particle avoided. None when no
    such wrap exists. A row of one word alone (18 Dec 2026: «تضم» over «توسعة Starfield: Shattered Space», which the
    copy edit refuses) is used only when no size down to MIN_LONE sets the text without one."""
    t = ' '.join(_toks(text))
    if not t:
        return None
    us = units(t)
    if row_fits(t, size):
        return [t]
    best, score = None, None

    def cost(parts):
        c = max(_est(p) for p in parts) - min(_est(p) for p in parts)
        for p in parts[:-1]:
            last = p.split()[-1]
            c += (-20 if last.endswith(SENT_END) else -12 if last.endswith(('،', ',')) else
                  40 if _bare(last) in LC.NO_BREAK_AFTER or _bare(last) in OPENERS else 0)
        return c

    allow_lone = bool(lone)

    def ok(parts):
        return (all(row_fits(p, size) for p in parts) and
                all(AR.match(p.lstrip('«"“(')[:1] or 'a') for p in parts[1:]) and
                (allow_lone or all(len(p.split()) > 1 for p in parts)))
    n = len(us)

    def search():
        nonlocal best, score
        for i in range(1, n):
            p2 = [' '.join(us[:i]), ' '.join(us[i:])]
            if ok(p2):
                c = cost(p2)
                if score is None or c < score:
                    best, score = p2, c
        if best or rows < 3:
            return
        for i in range(1, n):
            for j in range(i + 1, n):
                p3 = [' '.join(us[:i]), ' '.join(us[i:j]), ' '.join(us[j:])]
                if ok(p3):
                    c = cost(p3)
                    if score is None or c < score:
                        best, score = p3, c
    search()
    if best is None and not allow_lone:
        smaller = [s for s in getattr(LC, 'SIZES', (44,)) if MIN_LONE <= s < size]
        if any(wrap(t, s, rows, lone=False) for s in smaller):
            return None                       # a smaller size sets it without a lone word: the caller steps down
        allow_lone = True
        search()
    return best


def fits(text, size, rows=ROWS):
    return wrap(text, size, rows) is not None


# ---------------------------------------------------------------------------------------------------------------
# clauses and boundaries (C3)
# ---------------------------------------------------------------------------------------------------------------
def clauses(text):
    """The text cut after each sentence end and comma (the mark stays with its clause), never inside a unit."""
    out, cur = [], []
    for u in units(text):
        cur.append(u)
        if u.endswith(CLAUSE_END):
            out.append(' '.join(cur))
            cur = []
    if cur:
        out.append(' '.join(cur))
    return out


def _opens_phrase(w):
    b = _bare(w)
    return (b in OPENERS or any(b.startswith(c.split()[0]) and b == c.split()[0] for c in CONJ)
            or (len(b) > 2 and b[0] in 'وف') or b.startswith(('بال', 'لل', 'وال', 'فال')))


def boundary_ok(a, b, strict=True):
    """A cut between two pieces falls at a clause or phrase boundary: after a sentence end or a comma, or before a word
    that opens a phrase (a preposition, a conjunction, a relative, a word on و or ف), never inside a name, a Latin run, a
    number with its unit, or after a particle. strict=False judges a cut the writer made: it stands unless it falls
    after a particle, inside a name, a Latin run or a number with its unit, or before a Latin word."""
    ta, tb = _toks(a), _toks(b)
    if not ta or not tb:
        return True
    if is_latin(tb[0]):
        return False
    if ta[-1].endswith(CLAUSE_END):         # before linecut's number test: «2005.» ends a sentence, it has no unit
        return True
    if _cuts_name(ta, tb) or _bare(ta[-1]) in OPENERS:
        return False
    return _opens_phrase(tb[0]) or not strict


def _cuts_name(ta, tb):
    """True when the cut between ta and tb falls inside a unit (an «Arabic (Latin)» name, a Latin run, a number with
    its unit; units()) or right after a particle. Reads the units of the two sides together, so «Genshin Impact 7.3» |
    «بعنوان» and «Bytten Studio» | «وناشرها ريف فيوري (Raw Fury)» are not cuts inside a name."""
    tail, head = ta[-4:], tb[:6]
    pos, cut = 0, len(tail)
    for u in units(' '.join(tail + head)):
        n = len(u.split())
        if pos < cut < pos + n:
            return True
        pos += n
    return _bare(ta[-1]) in LC.NO_BREAK_AFTER and not ta[-1].endswith(('،', ','))


def orphan(piece):
    return len(_toks(piece)) < ORPHAN


def _lines_ok(piece, size):
    w = wrap(piece, size)
    return bool(w) and all(AR.match(x.lstrip('«"“(')[:1] or 'a') for x in w)


# ---------------------------------------------------------------------------------------------------------------
# C1 shortening by rule
# ---------------------------------------------------------------------------------------------------------------
def shorten(piece, seen_latin=(), credit=''):
    """[(text, what, moved_source)] the rule's shorter forms of a piece, mildest first: the bracketed Latin of a name the
    Reel already showed, filler words, the source clause (moved to the credit). Never a number, a name or a fact."""
    out, t = [], piece
    def drop_br(m):
        lat = m.group(1).strip()
        return '' if lat.lower() in {s.lower() for s in seen_latin} else m.group(0)
    t2 = BRACKET.sub(drop_br, t)
    if t2 != t:
        t = ' '.join(t2.split())
        out.append((t, 'bracketed Latin dropped after its first mention', None))
    t2 = ' '.join(w for w in _toks(t) if w not in FILLER)     # a filler word carrying a mark stays (it ends a clause)
    if t2 != t and len(_toks(t2)) >= ORPHAN:
        t = t2
        out.append((t, 'filler word dropped', None))
    m = SOURCE_TAIL.search(t)
    if m:
        src = m.group(1).strip()
        rest = (t[:m.start()].rstrip(' ،,') + (m.group(2) or '')).strip()
        if len(_toks(rest)) >= ORPHAN:
            out.append((rest, f'source «{src}» moved to the credit line', src))
    return out


# ---------------------------------------------------------------------------------------------------------------
# one run of story lines
# ---------------------------------------------------------------------------------------------------------------
def _with_spoken(texts, spoken):
    """The run's words with the spoken paragraph's own punctuation (a cut that dropped a full stop gets it back); the
    pieces keep their own boundaries. Falls back to the texts as they are."""
    src = LC._from_spoken(spoken, texts) if spoken else None
    if not src:
        return texts
    st = _toks(src)
    out, k = [], 0
    for t in texts:
        piece = []
        for w in _toks(t):
            while k < len(st) and not LC._norm(st[k]) and LC._norm(w):
                k += 1
            if k < len(st) and LC._norm(st[k]) == LC._norm(w):
                piece.append(st[k])
                k += 1
            else:
                piece.append(w)
        out.append(' '.join(piece))
    return out


def _tier(a, b):
    """How good a cut between a and b is inside one clause: 0 before a conjunction (CONJ), 1 before a word on و, 2
    before another phrase opener; None when the cut is not at a phrase boundary."""
    if not boundary_ok(a, b):
        return None
    first, two = _bare(b.split()[0]), _bare(' '.join(b.split()[:2]))
    if first in CONJ or two in CONJ:
        return 0
    if len(first) > 2 and first.startswith('و'):
        return 1
    return 2


_REBREAK = {}


def rebreak(clause, z, depth=0):
    """A clause too long for one line, cut at its best phrase boundaries (a conjunction first, then a word on و, then
    a preposition) into pieces that each fit and are not fragments. None when no such cut exists."""
    if fits(clause, z):
        return [clause]
    if depth > 4:
        return None
    key = (clause, z)
    if key in _REBREAK:
        return _REBREAK[key]
    _REBREAK[key] = None
    us = units(clause)
    best = None
    for i in range(1, len(us)):
        a, b = ' '.join(us[:i]), ' '.join(us[i:])
        t = _tier(a, b)
        if t is None or len(_toks(a)) < ORPHAN + 1 or len(_toks(b)) < ORPHAN + 1:
            continue
        pa, pb = rebreak(a, z, depth + 1), rebreak(b, z, depth + 1)
        if not pa or not pb:
            continue
        rank = (len(pa) + len(pb), t, abs(_est(a) - _est(b)))
        if best is None or rank < best[0]:
            best = (rank, pa + pb)
    _REBREAK[key] = best[1] if best else None
    return _REBREAK[key]


def _split_long(clause, size, seen, credit, notes):
    """A clause too long for one line: re-broken at phrase boundaries, shortened by rule, set smaller, then the
    fallbacks. Returns [(text, size)] and appends what was done to notes."""
    z0 = size
    parts = rebreak(clause, z0)
    if parts:
        notes.append('a long clause re-broken at a phrase boundary')
        return [(p, z0) for p in parts]
    cur = clause
    for txt, what, src in shorten(clause, seen, credit):
        cur = txt
        notes.append(what)
        if src:
            notes.append({'source': src})
        parts = rebreak(cur, z0)
        if parts:
            return [(p, z0) for p in parts]
    for z in [s for s in LC.SIZES if MIN_SIZE <= s < z0]:
        parts = rebreak(cur, z)
        if parts:
            notes.append(f'smaller text block: {z} px')
            return [(p, z) for p in parts]
    z = min([s for s in LC.SIZES if s >= MIN_SIZE] or [z0])
    if fits(cur, z, ROWS_MAX):
        notes.append(f'fallback: the clause whole on {ROWS_MAX} rows at {z} px')
        return [(cur, z)]
    us = LC.units(cur)                 # soft units: a particle stays with its word; never inside a name or a Latin run
    best = None
    for i in range(1, len(us)):
        a, b = ' '.join(us[:i]), ' '.join(us[i:])
        if is_latin(b.split()[0]) or len(_toks(a)) < ORPHAN or len(_toks(b)) < ORPHAN:
            continue
        r = abs(_est(a) - _est(b)) + (0 if boundary_ok(a, b) else 20)
        if best is None or r < best[0]:
            best = (r, a, b)
    if best:
        notes.append('fallback: a clause too long for the block cut at a phrase boundary')
        out = []
        for p in (best[1], best[2]):
            out += _split_long(p, z, seen, credit, notes) if not fits(p, z, ROWS_MAX) else [(p, z)]
        return out
    notes.append('fallback: the clause kept whole, the render steps its type down')
    return [(cur, z)]


def _pack(cls, size):
    """Whole clauses packed into the fewest pieces that fit two visual lines, no piece a fragment (C3)."""
    n = len(cls)
    INF = (10 ** 9, 0)
    best, back = [INF] * (n + 1), [None] * (n + 1)
    best[0] = (0, 0)
    for j in range(1, n + 1):
        for i in range(j):
            if best[i] == INF:
                continue
            piece = ' '.join(cls[i:j])
            if j - i > 1 and not fits(piece, size):
                continue
            pen = 200 if orphan(piece) else 0
            pen += 0 if fits(piece, size) else 500          # a single clause too long: split later
            cand = (best[i][0] + 1 + pen, -len(piece))
            if cand < best[j]:
                best[j], back[j] = cand, i
    out, j = [], n
    while j > 0:
        i = back[j]
        out.append(' '.join(cls[i:j]))
        j = i
    return out[::-1]


def _seen_latin(job, upto_text):
    """Latin names in brackets the Reel showed before this text (headline, earlier lines)."""
    seen = set()
    for t in [job.get('headline') or ''] + upto_text:
        seen |= {m.group(1).strip() for m in BRACKET.finditer(str(t))}
    return seen


def _rows_ok(rows, size):
    """The writer's own rows stand when there are no more than the template's three (textrules.LINES_MAX), each fits
    and none opens on a Latin word."""
    return bool(rows) and len(rows) <= ROWS_MAX and all(row_fits(r.strip(), size) and r.strip() and
                                                        not is_latin(_toks(r)[0]) for r in rows)


def fit_run(texts, size, spoken='', job=None, credit='', names=(), rows=None):
    """(pieces [(text, size)], what [str], moved sources [str], fallback bool) for one run of story lines. The pieces
    are whole clauses, fit the block, open on Arabic words; nothing is added or reordered except the rules' «لعبة»."""
    job = job or {}
    orig = [' '.join(_toks(t)) for t in texts]
    texts = _with_spoken(orig, spoken)        # the spoken paragraph's punctuation, to read the clauses
    notes, moved = [], []
    rows_in = [str(t).split('\n') for t in (rows or [])] if rows and len(rows) == len(texts) else [None] * len(texts)
    good = (all(_lines_ok(t, size) or _rows_ok(r, size) for t, r in zip(texts, rows_in)) and
            not any(orphan(t) for t in texts if len(texts) > 1) and
            all(boundary_ok(texts[k], texts[k + 1], strict=False) for k in range(len(texts) - 1)))
    if good:
        return [(t, size) for t in orig], [], [], False
    whole = ' '.join(texts)
    cls = clauses(whole)
    # an orphan clause («في 2027.») joins the clause it belongs to: the one before, unless it opens the run
    k = 1
    while k < len(cls):                       # a clause that opens on a Latin word or a digit («10 ديسمبر،») stays
        if is_latin(_toks(cls[k])[0]) and not cls[k - 1].rstrip().endswith(SENT_END):   # with the clause before it
            cls[k - 1:k + 1] = [cls[k - 1] + ' ' + cls[k]]
            continue
        k += 1
    k = 0
    while k < len(cls):                       # «برأيك،» and «في المقابل،» open the clause after them
        if orphan(cls[k]) and len(cls) > 1:
            fwd = k + 1 < len(cls) and (k == 0 or not cls[k].rstrip().endswith(SENT_END))
            if fwd:
                cls[k:k + 2] = [cls[k] + ' ' + cls[k + 1]]
            else:
                cls[k - 1:k + 1] = [cls[k - 1] + ' ' + cls[k]]
                k -= 1
            continue
        k += 1
    out, fb, block = [], False, []
    seen = _seen_latin(job, [])

    def flush():
        if block:
            out.extend((p, size) for p in _pack(block, size))
            block.clear()
    for c in cls:
        if fits(c, size):
            block.append(c)
        else:
            sub = []
            got = _split_long(c, size, seen, credit, sub)
            for x in sub:
                if isinstance(x, dict):
                    moved.append(x['source'])
                else:
                    notes.append(x)
                    fb = fb or x.startswith('fallback')
            for t, z in got:
                if z == size and fits(t, size):
                    block.append(t)
                else:
                    flush()
                    out.append((t, z))
        seen |= {m.group(1).strip() for m in BRACKET.finditer(c)}
    flush()
    # a piece left a fragment after the splits joins its neighbour when the two still fit
    k = 0
    while k < len(out) and len(out) > 1:
        t, z = out[k]
        if orphan(t):
            j = k - 1 if k > 0 else k + 1
            a, b = (out[j], out[k]) if j < k else (out[k], out[j])
            joined = a[0] + ' ' + b[0]
            zz = min(a[1], b[1])
            if fits(joined, zz) or fits(joined, zz, ROWS_MAX):
                out[min(j, k):max(j, k) + 1] = [(joined, zz)]
                notes.append('a fragment joined its clause')
                k = max(0, min(j, k))
                continue
        k += 1
    out, w2 = latin_first(out, names)
    notes += w2
    if notes or [t for t, _ in out] != texts:
        notes.insert(0, 're-broken at whole clauses')
    return out, _uniq(notes), moved, fb


def _uniq(xs):
    seen, out = set(), []
    for x in xs:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out


def latin_first(pieces, names=()):
    """C2 at the station: a piece that opens on a Latin word joins the clause before it when the two fit, else takes
    «لعبة» before the game's name; never moves a word out of the middle of the line."""
    out, what = list(pieces), []
    k = 0
    while k < len(out):
        t, z = out[k]
        tk = _toks(t)
        if not tk or not is_latin(tk[0]):
            k += 1
            continue
        nm = next((n for n in sorted(names, key=len, reverse=True) if n and t.lstrip('«"“(').startswith(n)), None)
        if k > 0 and not out[k - 1][0].rstrip().endswith(SENT_END) and fits(out[k - 1][0] + ' ' + t, min(z, out[k - 1][1])):
            out[k - 1:k + 1] = [(out[k - 1][0] + ' ' + t, min(z, out[k - 1][1]))]
            what.append('a line that opened on a Latin word joined the clause before it')
            continue
        if nm:
            out[k] = ('لعبة ' + t, z)
            what.append('«لعبة» put before the game name')
        elif k > 0 and fits(out[k - 1][0] + ' ' + t, min(z, out[k - 1][1]), ROWS_MAX):
            out[k - 1:k + 1] = [(out[k - 1][0] + ' ' + t, min(z, out[k - 1][1]))]
            what.append('fallback: a line that opened on a Latin word joined the line before on three rows')
            continue
        k += 1
    return out, what


# ---------------------------------------------------------------------------------------------------------------
# the job
# ---------------------------------------------------------------------------------------------------------------
def _group_text(grp):
    return LC._group_text(grp)


def _runs(job):
    """The runs of consecutive one-item line groups in the same place with no card between them (linecut.merge_job's
    runs), as (i, j) index pairs."""
    lines, shots = job.get('lines') or [], job.get('shots') or []
    runs, i = [], 0
    while i < len(lines):
        g = _group_text(lines[i])
        if not g:
            i += 1
            continue
        j = i
        while j + 1 < len(lines):
            h = _group_text(lines[j + 1])
            if not h or not LC._same_place(g[1], h[1]):
                break
            try:
                if any(LC._is_card(shots[k]) for k in range(lines[j][1] + 1, lines[j + 1][0]) if 0 <= k < len(shots)):
                    break
            except (TypeError, IndexError):
                break
            j += 1
        runs.append((i, j))
        i = j + 1
    return runs


def _names(job):
    out = []
    for k in ('game', 'game_short'):
        if isinstance(job.get(k), str) and job[k].strip():
            out.append(job[k].strip())
    try:
        out += [n for n in TR.game_short_of(job) if n]
    except Exception:            # noqa: BLE001
        pass
    return _uniq(out)


def _credit_text(job):
    for c in job.get('credits') or []:
        if isinstance(c, list) and len(c) > 2 and isinstance(c[2], str):
            return c[2]
    return ''


def _add_source_to_credit(job, src):
    """The source clause a line gave up goes to the credit line (C1); a credit that already names it is left alone."""
    for c in job.get('credits') or []:
        if isinstance(c, list) and len(c) > 2 and isinstance(c[2], str):
            if _bare(src) and _bare(src) in c[2]:
                return 'already in the credit'
            c[2] = c[2].rstrip() + ' · المصدر: ' + src if 'المصدر' not in c[2] else c[2].rstrip() + '، ' + src
            return 'added to the credit'
    job.setdefault('credits', []).append([0, max(0, len(job.get('shots') or []) - 1), 'المصدر: ' + src,
                                          {'size': 40, 'band': True}])
    return 'a credit line added'


def _span_time(job, a, z):
    """Seconds a group over shots a..z is on screen, as textrules._placed reads it (reel.by_shot); None when the job
    has no timeline or its reading is waived."""
    if job.get('read_ok') or job.get('voice'):
        return None
    try:
        starts, end = TR._timeline(job)
        a, z = int(a), int(z)
    except (TypeError, ValueError, IndexError):
        return None
    if not starts or a >= len(starts):
        return None
    t0 = starts[a] + (0.25 if a else (0.0 if job.get('layout') == 'showcase' else 3.6))
    t1 = starts[z + 1] if z + 1 < len(starts) else end
    return max(0.0, t1 - t0)


def _short_lines(pieces, job, a, z):
    """Indexes of pieces that would be up for less than their reading time once spread over shots a..z (None when
    there are more pieces than shots)."""
    shots = job.get('shots') or []
    z = min(int(z), len(shots) - 1)
    if z < int(a):
        return []
    spans = LC._spread([t for t, _ in pieces], shots, a, z) if len(pieces) <= z - a + 1 else None
    if spans is None:
        return None
    out = []
    for k, ((t, _), (s0, s1)) in enumerate(zip(pieces, spans)):
        avail = _span_time(job, s0, s1)
        if avail is not None and avail < TR.read_secs(t) - 0.05:
            out.append(k)
    return out


def _ends_sentence(t, job):
    p = _with_spoken([' '.join(_toks(t))], job.get('spoken') or '')[0] if job.get('spoken') else t
    return p.rstrip().endswith(SENT_END)


def fit_reading(pieces, job, a, z, seen=(), credit=''):
    """C1 for reading time (reel.read_secs, about 14 characters a second plus half a second, 2.2 s at least): a line
    that would be up for less than it needs shares its line with the whole clause beside it where the two fit (a line
    less gives each the time of more shots), then the shortening rules. What is still short is left to the render,
    which lengthens the shot under it (textrules.fix: reading time is the render's). Returns (pieces, what, moved)."""
    out, what, moved = list(pieces), [], []
    if _span_time(job, a, z) is None:
        return out, what, moved
    for _ in range(12):
        short = _short_lines(out, job, a, z)
        if short == [] or len(out) < 2:
            break
        cands = range(len(out) - 1) if short is None else sorted(
            {x for k in short for x in (k - 1, k) if 0 <= x < len(out) - 1})
        best = None
        for k in cands:
            j = out[k][0] + ' ' + out[k + 1][0]
            zz = min(out[k][1], out[k + 1][1])
            if fits(j, zz):
                r = (0 if not _ends_sentence(out[k][0], job) else 1, len(j))
                if best is None or r < best[0]:
                    best = (r, k, j, zz)
        if not best:                    # the fixed layout's three-row block (textrules.LINES_MAX)
            for k in cands:
                j = out[k][0] + ' ' + out[k + 1][0]
                zz = min(out[k][1], out[k + 1][1])
                if fits(j, zz, ROWS_MAX):
                    r = (0 if not _ends_sentence(out[k][0], job) else 1, len(j))
                    if best is None or r < best[0]:
                        best = (r, k, j, zz)
        if not best:
            break
        _, k, j, zz = best
        if job.get('spoken'):                   # two sentences on one line keep the full stop between them
            jp = _with_spoken([j], job['spoken'])[0]
            j = jp if fits(jp, zz, ROWS_MAX) else j
        out[k:k + 2] = [(j, zz)]
        what.append('reading time: two whole clauses share one line')
    short = _short_lines(out, job, a, z)
    if short:
        for k in short:
            t, zz = out[k]
            for txt, why, src in shorten(t, seen, credit):
                if fits(txt, zz) and len(_toks(txt)) >= ORPHAN:
                    out[k] = (txt, zz)
                    what.append('reading time: ' + why)
                    if src:
                        moved.append(src)
        if _short_lines(out, job, a, z):
            what.append('reading time: a line is still short of its shots; the render lengthens the shot under it')
    return out, _uniq(what), _uniq(moved)


def _own_short(run, job):
    """How many groups of a run are up for less than their reading time on their own shots, as written."""
    n = 0
    for g in run:
        t = _group_text(g)
        avail = _span_time(job, g[0], g[1]) if t else None
        if avail is not None and avail < TR.read_secs(t[0]) - 0.05:
            n += 1
    return n


def _sound(pieces, spoken=''):
    """True when a run's lines break no rule but width: no fragment, every cut at a clause or phrase boundary, no row
    or line opening on a Latin word."""
    texts = _with_spoken([t for t, _ in pieces], spoken)
    return (not any(orphan(t) for t in texts if len(texts) > 1)
            and all(boundary_ok(texts[k], texts[k + 1], strict=False) for k in range(len(texts) - 1))
            and all(not is_latin(_toks(t)[0]) for t in texts if _toks(t)))


def _key(t):
    return ' '.join(LC._norm(w) for w in _toks(t) if LC._norm(w))


def fit_lines(job):
    """The story lines of a job, fitted in place. Returns (changed, [what], fallback)."""
    lines, shots = job.get('lines'), job.get('shots') or []
    if not isinstance(lines, list) or not lines or job.get('kind') == 'famitsu' or job.get('voice') \
            or job.get('narration') or job.get('reveal') or job.get('template') in SKIP_TEMPLATES:
        return False, [], False
    names, credit, spoken = _names(job), _credit_text(job), job.get('spoken') or ''
    what, fb, changed = [], False, False
    new_lines, last = [], 0
    for i, j in _runs(job):
        new_lines += lines[last:i]
        run = lines[i:j + 1]
        g0 = _group_text(run[0])
        texts = [_group_text(x)[0] for x in run]
        size = int(g0[1].get('size') or LC.BASE_SIZE)
        pieces, w, moved, f = fit_run([t.replace('\n', ' ') for t in texts], size, spoken, job, credit, names,
                                      rows=texts)
        orig = [(' '.join(_toks(t)), size) for t in texts]
        own_short = _own_short(run, job)
        unchanged = [_key(t) for t, _ in pieces] == [_key(t) for t, _ in orig]
        if pieces and shots and (own_short or not unchanged):
            pieces, rw, rmoved = fit_reading(pieces, job, run[0][0], run[-1][1], _seen_latin(job, []), credit)
            w += rw
            moved += rmoved
            # without the font a row judged too wide is only an estimate: a re-cut made for width alone that leaves
            # more lines short of their reading time than the writer's own lines is not kept (the server measures)
            if LC._px('ا', size) is None and _sound(orig, spoken) and \
                    len(_short_lines(pieces, job, run[0][0], run[-1][1]) or []) > own_short:
                pieces, w, moved, f = orig, [], [], False
        for src in moved:
            w.append(f'source «{src}»: ' + _add_source_to_credit(job, src))
        drawn = []
        own = {_key(t): t for t in texts}
        for t, z in pieces:
            mine = own.get(_key(t))
            rows = mine.split('\n') if mine else []
            if mine and _rows_ok(rows, z):
                drawn.append(('\n'.join(r.strip() for r in rows), z))      # the writer's own rows and words, kept
                continue
            vis = wrap(t, z) or wrap(t, z, ROWS_MAX) or [t]
            drawn.append(('\n'.join(vis), z))
        same = [(d, z) for d, z in drawn] == [(t, int(_group_text(x)[1].get('size') or LC.BASE_SIZE))
                                              for t, x in zip(texts, run)] and len(drawn) == len(run)
        if same or not pieces:
            new_lines += run
            last = j + 1
            continue
        a, z_ = run[0][0], run[-1][1]
        if len(drawn) == len(run) and not w:
            spans = [(x[0], x[1]) for x in run]          # a rewrap only: the shots stay as they were
        else:
            zz = min(int(z_), len(shots) - 1)
            spans = LC._spread([d for d, _ in drawn], shots, a, zz) if shots and zz >= int(a) else None
            if spans and zz < z_:              # a group that ran past the last shot keeps its own end
                spans[-1] = (spans[-1][0], z_)
        groups = []
        if spans:
            for (d, z), (s0, s1) in zip(drawn, spans):
                o = dict(g0[1])
                o['size'] = z
                groups.append([s0, s1, [[d, o]]] + list(run[0][3:]))
        else:                                           # more pieces than shots: one group, the clauses in turn
            o = dict(g0[1])
            groups.append([a, z_, [[d, dict(o, size=z)] for d, z in drawn]] + list(run[0][3:]))
            w.append('fallback: more clauses than shots, shown in turn on the same shots')
            f = True
        new_lines += groups
        last = j + 1
        changed = True
        what += [f'lines {i + 1}-{j + 1}: {x}' for x in w] or [f'lines {i + 1}-{j + 1}: rewrapped']
        fb = fb or f
    new_lines += lines[last:]
    if changed:
        job['lines'] = new_lines
    return changed, what, fb


def hook_fits(text):
    """Two lines at the hook's fixed size by the estimate: about 23 characters a line with a Latin name, 24 in Arabic
    (characters as written; a hook opening on a Latin name is drawn with «لعبة» before it, as opener._tidy does)."""
    t = ' '.join(_toks(text))
    if not t:
        return False
    if is_latin(t.split()[0]):
        t = 'لعبة ' + t
    if _hook_row_ok(t):
        return True
    us = units(t)
    for i in range(1, len(us)):
        a, b = ' '.join(us[:i]), ' '.join(us[i:])
        if _hook_row_ok(a) and _hook_row_ok(b) and AR.match(b[:1] or 'a'):
            return True
    return False


# Latin letters run wider than the character count suggests at 84 px Dubai Bold (13 Dec 2026, Wandering Sword: the
# estimate passed «تأجلت Wandering Sword» (21 characters) and the server's font check refused it; «لعبة Wandering Sword»
# passed). Each Latin letter counts 1.3; a row with Latin fits at 24.5 weighted, calibrated on four server checks:
# «تُتم سلسلة Mega Man» and «لعبة The Witcher 4» pass, «لعبة Wandering Sword» passes, «تأجلت Wandering Sword» fails.
LATIN_WEIGHT = 0.3
LATIN_ROW_MAX = 24.5


def _hook_row_ok(row):
    latin = len(re.findall('[A-Za-z]', row))
    if latin:
        return len(row) + LATIN_WEIGHT * latin <= LATIN_ROW_MAX
    return len(row) <= HOOK_CHARS['arabic'] + 1


def fit_hook(job):
    """C1 for the cover hook: when neither the hook nor hook_short fits two lines, the hook shortened by rule (or the
    headline) is offered as hook_short, only when it keeps the subject, every number and its unit. The hook itself is
    never rewritten. Returns (changed, [what], fallback)."""
    full = next((job.get(k) for k in ('opener_hook', 'hook') if isinstance(job.get(k), str) and job[k].strip()), None)
    if isinstance(job.get('opener'), dict) and job['opener'].get('hook'):
        full = job['opener']['hook']
    if not full:
        return False, [], False
    short = job.get('hook_short') if isinstance(job.get('hook_short'), str) else None
    if short and _OP is not None:                   # a hook never ends a story (Mohammad, 13 Dec 2026, item 1: Halo,
        try:                                        # Skull and Bones and Wandering Sword stopped on a hook_short that
            bad = _OP.hook_complete_problem(job) or _OP.hook_names_problem(job)   # dropped the full hook's number)
        except Exception:                           # noqa: BLE001
            bad = None
        if bad:
            fixed = complete_hook(job, full, short)
            if fixed:
                return True, [fixed], False
    if hook_fits(full) or (short and hook_fits(short)):
        return False, [], False
    cands = [t for t, _, _ in shorten(full, _seen_latin(job, []) | {m.group(1) for m in BRACKET.finditer(full)})]
    cands += [' '.join(str(job.get('headline') or '').split())]
    for c in cands:
        if not c or not hook_fits(c) or c == full:
            continue
        trial = dict(job, hook_short=c)
        if _OP is not None:
            try:
                if _OP.hook_complete_problem(trial) or _OP.hook_names_problem(trial):
                    continue
            except Exception:                            # noqa: BLE001
                continue
        job['hook_short'] = c
        return True, [f'cover hook: hook_short «{c}» (shortened by rule; the hook is drawn first when it fits)'], False
    return False, ['cover hook: no form fits two lines by the estimate; the cover\'s own font check decides'], False


def complete_hook(job, full, short):
    """A hook_short that drops the full hook's number, unit or subject is replaced, never refused (Mohammad, 13 Dec 2026,
    item 1): first the full hook itself (hook_short removed) when it fits two lines, then a rule-shortened form or the
    headline that keeps every number and the subject, and last the plain headline as the whole hook. Returns the note."""
    def ok(trial):
        try:
            return not (_OP.hook_complete_problem(trial) or _OP.hook_names_problem(trial))
        except Exception:                            # noqa: BLE001
            return False
    if hook_fits(full):
        trial = {k: v for k, v in job.items() if k != 'hook_short'}
        if ok(trial):
            job.pop('hook_short', None)
            return f'cover hook: hook_short «{short}» dropped a number or the subject; the full hook is used'
    head = ' '.join(str(job.get('headline') or '').split())
    cands = [t for t, _, _ in shorten(full, _seen_latin(job, []) | {m.group(1) for m in BRACKET.finditer(full)})] + [head]
    for c in cands:
        if c and c != full and hook_fits(c) and ok(dict(job, hook_short=c)):
            job['hook_short'] = c
            return f'cover hook: hook_short «{short}» dropped a number or the subject; «{c}» in its place'
    if head:                                         # the plain headline as the hook: it names the game and its number
        for k in ('opener_hook', 'hook'):
            if isinstance(job.get(k), str):
                job[k] = str(job.get('headline'))
        if isinstance(job.get('opener'), dict) and job['opener'].get('hook'):
            job['opener']['hook'] = str(job.get('headline'))
        job.pop('hook_short', None)
        return 'cover hook: no complete short form; the plain headline is the hook'
    return None


def fit_credits(job):
    """C2 for credit lines: a credit that opens on a Latin word or digit takes «المصدر:» before it."""
    what = []
    for i, c in enumerate(job.get('credits') or [], 1):
        if isinstance(c, list) and len(c) > 2 and isinstance(c[2], str) and c[2].strip():
            t = c[2].strip()
            if is_latin(t.split()[0]) and 'المصدر' not in t:
                c[2] = 'المصدر: ' + t
                what.append(f'credit {i}: «المصدر:» put before a credit that opened on a Latin word')
    return bool(what), what, False



def fit_words(job):
    """The house word list (templates/wordlist.py, rows of arabic/house-glossary.md; Mohammad, 12 Dec 2026): refused
    forms rewritten to the glossary's form in the headline, hooks, lines, spoken paragraph and post texts; a term with
    no glossary row is reported, not rewritten. Returns (changed, [what], fallback)."""
    import wordlist as WL
    whats, flagged = [], []
    def fix(t, state):
        n, w = WL.apply(t, state)
        whats.extend(w)
        flagged.extend(WL.flags(n))
        return n
    for k in ('headline', 'opener_hook', 'hook', 'hook_short', 'spoken'):
        if isinstance(job.get(k), str):
            job[k] = fix(job[k], {})
    if isinstance(job.get('opener'), dict) and isinstance(job['opener'].get('hook'), str):
        job['opener']['hook'] = fix(job['opener']['hook'], {})
    st = {}
    for grp in job.get('lines') or []:
        for t in (grp[2] if len(grp) > 2 and isinstance(grp[2], list) else []):
            if isinstance(t, list) and t and isinstance(t[0], str):
                t[0] = fix(t[0], st)
    for k, v in list((job.get('texts') or {}).items()):
        if isinstance(v, str):
            job['texts'][k] = fix(v, {})
    if flagged:
        whats.append('word list, no glossary row: ' + '; '.join(dict.fromkeys(flagged)))
    return bool(whats), list(dict.fromkeys(whats)), False

def fit_job(job, stamp=True):
    """Station C on a job, in place. Returns the record entry {result, what}. Never raises, never empties a line."""
    try:
        before = copy.deepcopy(job)
        whats, fb = [], False
        for fn in (fit_words, fit_lines, fit_hook, fit_credits):
            ch, w, f = fn(job)
            whats += w
            fb = fb or f
        if _emptied(before, job):                        # C4: the station never empties a story; undo
            job.clear()
            job.update(before)
            whats, fb = ['fallback: the fit left a line empty; the lines kept as written'], True
        changed = json.dumps(before, sort_keys=True, ensure_ascii=False) != json.dumps(job, sort_keys=True,
                                                                                      ensure_ascii=False)
        result = 'fallback' if fb else ('fixed' if changed else 'pass')
    except Exception as e:                               # noqa: BLE001  a station never stops a story
        result, whats = 'fallback', [f'station error {type(e).__name__}: {e}; the text kept as written']
    what = '; '.join(whats)[:240]
    if result != 'pass' or not job.get('text_fit'):
        job['text_fit'] = {'fitted': True, 'result': result}
    if stamp:
        _stamp(job, result, what)
    return {'result': result, 'what': what}


def _emptied(before, after):
    def words(j):
        out = []
        for g in j.get('lines') or []:
            if isinstance(g, list) and len(g) >= 3 and isinstance(g[2], list):
                for x in g[2]:
                    t = x if isinstance(x, str) else (x[0] if isinstance(x, list) and x else '')
                    out.append(str(t))
        return out
    a, b = words(before), words(after)
    return bool(a) and (not b or any(not str(t).strip() for t in b))


def fitted(job):
    """True when the station has fitted this job's lines (linecut.merge_job leaves them alone)."""
    return isinstance(job.get('text_fit'), dict) and bool(job['text_fit'].get('fitted'))


# ---------------------------------------------------------------------------------------------------------------
# the slip lane
# ---------------------------------------------------------------------------------------------------------------
def fit_slip(slip):
    """Station C on a slip's texts, before slip.autofix's own pass: the hook (hook_short by rule) and every spoken or
    headline paragraph whose line opens on a Latin word (C2: «لعبة» before the game's name, never a word moved out of
    the middle). Returns (slip, [what])."""
    s, what = copy.deepcopy(slip), []
    _, w, _ = fit_words(s)                    # the house word list first (12 Dec 2026)
    what += w
    names = [n for n in (s.get('game'), s.get('game_short')) if isinstance(n, str) and n]
    for field in ('headline', 'spoken'):
        t = s.get(field)
        if not isinstance(t, str):
            continue
        paras = t.split('\n')
        for i, p in enumerate(paras):
            tk = _toks(p)
            if tk and is_latin(tk[0]):
                nm = next((n for n in sorted(names, key=len, reverse=True) if p.strip().startswith(n)), None)
                if nm:
                    paras[i] = 'لعبة ' + p.strip()
                    what.append(f'{field}: «لعبة» put before the game name')
        if '\n'.join(paras) != t:
            s[field] = '\n'.join(paras)
    if s.get('hook'):
        j = {'opener_hook': s['hook'], 'hook_short': s.get('hook_short'), 'headline': s.get('headline'),
             'game': s.get('game'), 'game_short': s.get('game_short')}
        ch, w, _ = fit_hook(j)
        if ch:
            s['hook_short'] = j['hook_short']
        what += w
    return s, what


# ---------------------------------------------------------------------------------------------------------------
# replay (ops/replay/run.py text_fit)
# ---------------------------------------------------------------------------------------------------------------
def _job_lines(job):
    out = []
    for g in job.get('lines') or []:
        if isinstance(g, list) and len(g) >= 3 and isinstance(g[2], list):
            for x in g[2]:
                t = x if isinstance(x, str) else (x[0] if isinstance(x, list) and x else None)
                z = (x[1].get('size') if isinstance(x, list) and len(x) > 1 and isinstance(x[1], dict) else None) \
                    or LC.BASE_SIZE
                if isinstance(t, str):
                    out.append((t, z))
    return out


def problems(job):
    """What the station's own rules still find in a job's lines: a row too wide, more rows than the block, a line
    opening on a Latin word, a fragment, a cut inside a clause, a name or a Latin run."""
    out, ls = [], _job_lines(job)
    if job.get('template') in SKIP_TEMPLATES:
        return out
    for k, (t, z) in enumerate(ls, 1):
        rows = t.split('\n')
        if len(rows) > ROWS_MAX:
            out.append(f'line {k}: {len(rows)} rows')
        for r in rows:
            if not row_fits(r.strip(), z) and not row_fits(r.strip(), LINE_FLOOR):
                out.append(f'line {k}: a row too wide even at {LINE_FLOOR} px')
            tk = _toks(r)
            if tk and is_latin(tk[0]):
                out.append(f'line {k}: a row opens on a Latin word')
        if orphan(t) and len(ls) > 1:
            out.append(f'line {k}: a fragment')
    flat = _with_spoken([' '.join(_toks(t)) for t, _ in ls], job.get('spoken') or '')
    for k in range(len(ls) - 1):
        if not boundary_ok(flat[k], flat[k + 1], strict=False):
            out.append(f'lines {k + 1}-{k + 2}: cut inside a clause')
    return out


def _reading_count(job):
    try:
        return sum(1 for f in TR.check(job) if f['rule'] == 'reading')
    except Exception:                                  # noqa: BLE001
        return 0


def _wordbag(job):
    return [LC._norm(w) for t, _ in _job_lines(job) for w in _toks(t) if LC._norm(w)]


def replay_case(case, job, story):
    """ops/replay/run.py: run the station offline on the job as it was rendered (or on a fixture's input) with the switch
    treated as on. expect_met: the station's rules find nothing left, no word added except «لعبة» and «المصدر», no word
    dropped except by the shortening rules, the order kept. drops: the station would refuse or empty a job (never)."""
    if case.get('missing') and not case.get('input') and not job:   # "the 11 word-list sentences": the fixture
        fx = os.path.join(os.path.dirname(HERE), 'ops', 'replay', 'textfit-fixture.json')
        try:
            cases = json.load(open(fx, encoding='utf-8')).get('cases', [])
        except (OSError, ValueError):
            cases = []
        rs = [replay_case(c, {}, {}) for c in cases]
        bad = [c.get('case') for c, r in zip(cases, rs) if r.get('expect_met') is False]
        return {'result': 'fixed' if rs else 'pass', 'applies': bool(rs), 'drops': any(r.get('drops') for r in rs),
                'expect_met': (not bad) if rs else None,
                'what': f'covered by ops/replay/textfit-fixture.json: {len(rs) - len(bad)} of {len(rs)} met'
                        + (f'; not met: {bad}' if bad else '')}
    if case.get('kind') == 'wordlist':                # a word-list case: the refused form gone, the glossary form in
        j = copy.deepcopy(case['input'])
        rec = fit_job(j, stamp=False)
        flat = ' | '.join([t.replace('\n', ' ') for t, _ in _job_lines(j)] + [j.get(k) or '' for k in
                          ('headline', 'opener_hook', 'spoken')] + list((j.get('texts') or {}).values()))
        bad = [x for x in case.get('not_substrings') or [] if x in flat]
        miss = [x for x in case.get('must_substrings') or [] if x not in flat]
        flagged = 'no glossary row' in rec['what']
        met = (not bad and not miss) if not case.get('expect_flag') else flagged
        return {'result': rec['result'], 'what': rec['what'] + (f' | left: {bad}' if bad else '') +
                (f' | missing: {miss}' if miss else ''), 'expect_met': met, 'applies': True, 'drops': False,
                'lines': [t for t, _ in _job_lines(j)]}
    if str(case.get('case', '')).startswith('Until Dawn 2 music'):   # 12 Dec 2026: the body header lost the game
        import reel as RL                       # the cut is made at render with the real font (reel.headline_cuts):
        names = [n for n in [(job or {}).get('game'), (job or {}).get('game_short')]
                 + list((job or {}).get('game_aliases') or []) if n]
        cuts = RL.headline_cuts((job or {}).get('headline') or '', names)
        bad = [c for c in cuts if not any(n.lower() in c.lower() for n in names)]
        return {'result': 'fixed', 'applies': True, 'drops': False, 'expect_met': not bad,
                'what': f'header cuts offered {len(cuts)}, without the game {len(bad)} (v1 cut: «يؤلف Blanck Mass موسيقى»)'}
    j = copy.deepcopy(job or {})
    if case.get('input'):
        j = copy.deepcopy(case['input'])
    if case.get('font_estimate'):                      # the server's measure, simulated: px per character of the size
        fe = case['font_estimate']
        saved = LC._px
        LC._px = lambda t, z: sum((fe.get('latin', 0.65) if (c.isascii() and c.isalnum() or c == '|') else
                                   fe.get('space', 0.25) if c == ' ' else fe.get('arabic', 0.55)) * z for c in t)
        try:
            return replay_case(dict(case, font_estimate=None), j, story)
        finally:
            LC._px = saved
    has_text = bool(_job_lines(j) or j.get('opener_hook') or j.get('hook') or j.get('credits'))
    if not has_text:
        return {'result': 'pass', 'what': 'no text in the job', 'expect_met': None, 'applies': False, 'drops': False}
    before = copy.deepcopy(j)
    rd_before = _reading_count(before)
    rec = fit_job(j, stamp=False)
    rd_after = _reading_count(j)
    left = problems(j)
    wa, wb = _wordbag(before), _wordbag(j)
    added = [w for w in wb if w not in wa and w not in ('لعبة', 'المصدر')]
    dropped = [w for w in wa if w not in wb]
    allowed = set()
    for t, _ in _job_lines(before):
        for s_ in shorten(t.replace('\n', ' '), {m.group(1) for m in BRACKET.finditer(t)} | _seen_latin(before, [])):
            allowed |= {LC._norm(w) for w in _toks(t)} - {LC._norm(w) for w in _toks(s_[0])}
    bad_drop = [w for w in dropped if w not in allowed]
    it = iter(wa)
    order_ok = all(any(w == x for x in it) for w in [w for w in wb if w in wa])    # a subsequence: order kept
    emptied = _emptied(before, j)
    met = not left and not added and not bad_drop and order_ok and not emptied
    if rd_after > rd_before:
        met = False
        left.append(f'reading findings {rd_before} -> {rd_after}')
    if not (case.get('expect') or case.get('input') or case.get('expect_lines')):
        met = None                                     # a published Reel: only "drops" (a regression) is judged
    ex = case.get('expect_lines')
    if ex is not None:
        got = [t.replace('\n', ' ') for t, _ in _job_lines(j)]
        met = met and got == [' '.join(_toks(x)) for x in ex]
    ns = case.get('not_substrings') or []
    flat = ' | '.join(t.replace('\n', ' ') for t, _ in _job_lines(j))
    if any(x in flat for x in ns):
        met = False
        left.append('a refused form is back: ' + ', '.join(x for x in ns if x in flat))
    ms = [x for x in case.get('must_substrings') or [] if x not in flat]
    if ms:
        met = False
        left.append('missing: ' + ', '.join(ms))
    why = '; '.join(left + ([f'added {added}'] if added else []) + ([f'dropped {bad_drop}'] if bad_drop else [])
                    + ([] if order_ok else ['word order changed']))
    return {'result': rec['result'], 'what': rec['what'] + (f' | left: {why}' if why else ''),
            'expect_met': met, 'applies': True, 'drops': emptied, 'lines': [t for t, _ in _job_lines(j)],
            'reading': [rd_before, rd_after]}


def main(argv):
    if not argv or argv[0] in ('-h', '--help'):
        print(__doc__)
        return 0
    job = json.load(open(argv[0], encoding='utf-8'))
    rec = fit_job(job)
    print(json.dumps(rec, ensure_ascii=False))
    for t, z in _job_lines(job):
        print(f'  [{z}] ' + t.replace('\n', ' / '))
    if '--write' in argv:
        json.dump(job, open(argv[0], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
