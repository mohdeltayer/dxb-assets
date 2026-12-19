"""cover_hook step of the writing station (cover kit v1.3, step 5): fit the two cover lines before any artwork.

1. Two approved lines come from the story: the slip's/job's cover hook ("hook", "opener_hook"; a "\\n" splits it),
   else the headline. One line is broken into two at the word boundary that balances the measured ink, never inside
   a Latin run, a number with its unit or an «Arabic (Latin)» name.
2. kit fit.py measures them: two lines, Arabic word first on each, no opening question, the largest shared size from
   112 down to 96 (ladder 112/108/104/100/96) inside 952 x 164 each.
3. On failure the writer gets per-line feedback (overflow in px and roughly how many characters to cut at the size
   measured) for ONE rewrite. A rewrite whose numbers or Latin names differ from the approved lines changes a fact
   and goes back to copy edit (`fact_change`); a rewrite counts as a correction attempt (corrections.py).
No size below 96, no third line, no squashing, no truncated titles (kit README A).
"""
import json
import re
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1] / 'kit'
sys.path.insert(0, str(KIT))
from fit import Type, deskfit, copy_errors  # noqa: E402

LATIN = re.compile(r'[A-Za-z0-9][A-Za-z0-9:&!\'’.+\-/]*')
NUM = re.compile(r'\d+(?:[.,]\d+)?')


def story_lines(job):
    """The approved cover text for a story, as two lines when it already has them."""
    op = job.get('opener') if isinstance(job.get('opener'), dict) else {}
    for t in (job.get('opener_hook'), job.get('hook'), op.get('hook'), job.get('headline')):
        if isinstance(t, str) and t.strip():
            t = t.replace('\u200e', '').replace('\u200f', '')   # our LRM/RLM marks; the kit takes U+2066/2069 only
            parts = [p.strip() for p in t.replace('\r', '').split('\n') if p.strip()]
            return parts, t
    return [], ''


def _units(text):
    """Words, with Latin runs, numbers+unit and «X (Y)» names glued so no break falls inside them."""
    w = text.split()
    out = []
    i = 0
    while i < len(w):
        cur = w[i]
        if '(' in cur and ')' not in cur:
            while i + 1 < len(w) and ')' not in cur:
                i += 1
                cur += ' ' + w[i]
        elif LATIN.fullmatch(cur.strip('،.:')) and not NUM.fullmatch(cur):
            while i + 1 < len(w) and LATIN.fullmatch(w[i + 1].strip('،.:')) and not NUM.fullmatch(w[i + 1]):
                i += 1
                cur += ' ' + w[i]
        elif NUM.fullmatch(cur.strip('،.:')) and i + 1 < len(w):
            i += 1
            cur += ' ' + w[i]
        out.append(cur)
        i += 1
    return out


def two_lines(text, font):
    """Break one line into two at the boundary with the smallest larger-line ink width, Arabic first on each."""
    u = _units(text)
    best = None
    for k in range(1, len(u)):
        a, b = ' '.join(u[:k]), ' '.join(u[k:])
        if copy_errors([a, b]):
            continue
        try:
            wid = max(font.ink(a, 112).width, font.ink(b, 112).width)
        except ValueError:
            continue
        if best is None or wid < best[0]:
            best = (wid, [a, b])
    return best[1] if best else None


def feedback(fit, lines):
    """Per-line overflow for the one rewrite: px over and characters to cut, at the size measured."""
    rows = []
    for s, r in zip(lines, fit.get('lines') or []):
        over = r.get('overflowX', 0)
        per = (r['width'] / max(len(s), 1)) if r.get('width') else 0
        rows.append({'line': s, 'overflowX': over, 'overflowY': r.get('overflowY', 0),
                     'cutChars': int(-(-over // per)) if over and per else 0})
    for e in fit.get('copyErrors', []):
        rows.append({'copyError': e})
    return rows


def fact_change(before, after):
    """True when a rewrite changes a number or a Latin name: the rewrite goes back to copy edit."""
    def facts(ls):
        t = ' '.join(ls)
        return sorted(NUM.findall(t)), sorted(m.group(0).strip('.,:').lower() for m in LATIN.finditer(t) if not NUM.fullmatch(m.group(0)))
    return facts(before) != facts(after)


def run(job, font=None):
    """First try only: what the writer would get back. Returns status PASS/BLOCK, fit size, lines and feedback."""
    font = font or Type()
    lines, raw = story_lines(job)
    out = {'source_text': raw, 'input_lines': len(lines)}
    if not lines:
        return dict(out, status='BLOCK', reason='NO_COVER_TEXT')
    if len(lines) == 1:
        lines = two_lines(lines[0], font)
        out['broken_from_one_line'] = True
        if not lines:
            return dict(out, status='BLOCK', reason='NO_ARABIC_FIRST_BREAK')
    elif len(lines) > 2:
        return dict(out, status='BLOCK', reason='MORE_THAN_TWO_LINES', lines=lines)
    try:
        f = deskfit(font, lines)
    except ValueError as e:
        return dict(out, status='BLOCK', reason='INPUT: ' + str(e)[:80], lines=lines)
    out.update(lines=lines, status=f['status'], fitSize=f['fitSize'], copyErrors=f['copyErrors'])
    if f['status'] != 'PASS':
        out['reason'] = 'ARABIC_FIRST' if f['copyErrors'] else 'SIZE'
        out['feedback'] = feedback(f, lines)
    return out


# Blocker C (17 Dec 2026): the cover hook is written short and Arabic-first before any art is loaded.
LABEL = re.compile(r'^\s*(?:رسمي|رسميًا|تقرير|تسريب|شائعة|عاجل|جديد|تحديث|حصري)\s*[:：]\s*')
BRACKET = re.compile(r'\s*\([^)]*[A-Za-z][^)]*\)')


def normalise(text):
    """Our marks out, a leading chip word with a colon out (the chip carries it), «Arabic (Latin)» to the Arabic."""
    t = text.replace('\u200e', '').replace('\u200f', '').replace('\r', '')
    t = '\n'.join(LABEL.sub('', ln).strip() for ln in t.split('\n'))
    t = '\n'.join(unglue(BRACKET.sub('', ln).strip()) for ln in t.split('\n') if ln.strip())
    return '\n'.join(ln for ln in t.split('\n') if ln)


def unglue(line):
    """House rule: no Arabic prefix glued to a Latin name on screen. «لـ Helldivers 2» (its «لـ» drew as a stray J at a
    line end, replay 6) becomes «للعبة Helldivers 2»; «بـ»/«وـ» lose the tatweel; «وHalo» becomes «و Halo»; a stray
    leading colon or dash goes."""
    import re
    s = re.sub(r'(^|\s)لـ\s*(?=[A-Za-z0-9])', r'\1للعبة ', line)
    s = re.sub(r'(^|\s)([وبف])ـ\s*(?=[A-Za-z0-9])', r'\1\2 ', s)
    s = re.sub(r'(^|\s)([وبفل])(?=[A-Za-z0-9])', r'\1\2 ', s)
    return line_end(re.sub(r'^[\s:：\-–]+', '', s).strip())


def line_end(line):
    """No colon, comma or dash at a line's end: after a Latin name it draws at the line's start in right-to-left text
    («:Roadwarden», replay 7); the line break already separates the two halves."""
    return line.rstrip().rstrip(':：،,;؛-–').rstrip()


def _names(job):
    out = [job.get('game'), job.get('game_short')] + list(job.get('game_aliases') or [])
    return sorted({n.strip() for n in out if isinstance(n, str) and n.strip()}, key=len, reverse=True)


def arabic_first(line, job):
    """A line that opens on a Latin game name gets «لعبة» before it; any other Latin or digit opening is left to the
    break or the writer."""
    s = line.strip()
    if not s or not copy_errors([s]):
        return s
    for n in _names(job):
        if s.lower().startswith(n.lower()):
            return 'لعبة ' + s
    if LATIN.match(s):
        return 'لعبة ' + s if job.get('game') and s.split()[0].lower() in job['game'].lower() else s
    return s


def clauses(text):
    """Shorter forms of a line by whole clauses: up to the first «،» or «:», then before « و» / « بعد » / « مع »."""
    out = []
    for sep in ('،', ':', ' بعد ', ' مع ', ' و'):
        if sep in text:
            head = text.split(sep, 1)[0].strip()
            if len(head.split()) >= 3:
                out.append(head)
    return out


def candidates(job):
    """The cover text a writer approved, in order: the written cover hook, the hook, hook_short, the headline, then
    whole-clause shortenings of each. Every candidate is a story text; nothing new is written here."""
    op = job.get('opener') if isinstance(job.get('opener'), dict) else {}
    seen, out = set(), []
    for key, t in (('cover_hook', job.get('cover_hook')), ('opener_hook', job.get('opener_hook')), ('hook', job.get('hook')),
                   ('opener.hook', op.get('hook')), ('hook_short', job.get('hook_short')), ('headline', job.get('headline'))):
        if isinstance(t, list):
            t = '\n'.join(t)
        if not isinstance(t, str) or not t.strip():
            continue
        t = normalise(t)
        for form, tag in [(t, key)] + [(c, key + ':clause') for c in clauses(t.replace('\n', ' '))]:
            if form not in seen:
                seen.add(form)
                out.append((tag, form))
    return out


def _latin_runs(text):
    out, cur = [], []
    for w in text.split():
        if LATIN.fullmatch(w.strip('،.:')):
            cur.append(w.strip('،.:'))
        else:
            if cur:
                out.append(' '.join(cur))
            cur = []
    if cur:
        out.append(' '.join(cur))
    return out


def cut_titles(lines, job):
    """Latin runs that are a cut piece of the game's name (several words of it, not the whole name, not a listed short
    form or alias): «Stranger Than» for Stranger Than Heaven. A single distinctive word («Layton») is a short form."""
    names = _names(job)
    full = [n for n in names if len(n.split()) >= 2]
    ok = {n.lower() for n in names}
    bad = []
    for run in _latin_runs(' '.join(lines)):
        r = run.lower()
        if r in ok or len(run.split()) < 2:
            continue
        if any(r != f.lower() and set(r.split()) <= set(f.lower().split()) for f in full):
            bad.append(run)                       # «Stranger Than», «Lords II»: words of the name, not the name
    return bad


def restore_titles(lines, job):
    """Put the full game name back where a writer cut it (the fit is then measured at the real size)."""
    out = []
    for ln in lines:
        for run in cut_titles([ln], job):
            full = next(f for f in _names(job) if set(run.lower().split()) <= set(f.lower().split()))
            ln = ln.replace(run, full, 1)
        out.append(ln)
    return out


EDGE_MARKS = '.!?:\'’-+/'
RUN = re.compile(r'[A-Za-z0-9][A-Za-z0-9:&!\'’.+\-/]*(?: [A-Za-z0-9][A-Za-z0-9:&!\'’.+\-/]*)*')


def isolate_marks(line, job=None):
    """A Latin run with a mark at its edge inside a right-to-left line goes in U+2066/U+2069, so the mark stays on its
    side: «لعبة skate. تتخلى» drew as «.skate» (replay 8, tile 45). Runs that are the game's name are isolated wherever
    they stand; any other run only when its mark is followed by more text on the line (a sentence-final mark at the
    line's end already draws on the correct side). Lines that already carry an isolate are left as written."""
    if '\u2066' in line:
        return line
    names = {n.lower() for n in _names(job or {}) if n[-1] in EDGE_MARKS or n[0] in EDGE_MARKS}

    def wrap(m):
        r = m.group(0)
        if r.lower() in names or (r[-1] in EDGE_MARKS and line[m.end():].strip()):
            return '\u2066' + r + '\u2069'
        return r
    return RUN.sub(wrap, line)


def lone_words(lines, job):
    """Single Latin words that are one word of a longer game name and not a listed short form («Requiem» for Resident
    Evil Requiem, «Vampire» for Vampire Survivors; replay 10 viewers). Returns [(word, full name)]."""
    ok = {n.lower() for n in _names(job)}
    full = [n for n in _names(job) if len(n.split()) >= 2]
    out = []
    for run in _latin_runs(' '.join(lines)):
        if len(run.split()) != 1 or run.lower() in ok:
            continue
        for f in full:
            if run.lower() in f.lower().split():
                out.append((run, f))
                break
    return out


def with_full_names(lines, job):
    """The same lines with each lone word of the game's name put back as the full name."""
    import re as _re
    out = []
    for ln in lines:
        for word, f in lone_words([ln], job):
            if f.lower() not in ln.lower():
                ln = _re.sub(r'(?<![A-Za-z])' + _re.escape(word) + r'(?![A-Za-z])', f, ln, count=1)
        out.append(ln)
    return out


def write(job, font=None):
    """Pre-art cover hook: the first candidate that fits two lines at 96 px or more, Arabic word first on each.
    Returns {status, lines, fitSize, from, tried}; BLOCK with per-line feedback for the writer when none fits."""
    font = font or Type()
    tried, first, reserve = [], None, None
    for tag, text in candidates(job):
        parts = [p.strip() for p in text.split('\n') if p.strip()]
        lines = parts if len(parts) == 2 else two_lines(' '.join(parts), font)
        if lines:
            lines = [line_end(arabic_first(x, job)) for x in lines]
        if not lines or len(lines) != 2:
            tried.append({'from': tag, 'why': 'NO_ARABIC_FIRST_BREAK'})
            continue
        if cut_titles(lines, job):                # no truncated titles (kit README A)
            tried.append({'from': tag, 'why': 'TRUNCATED_TITLE', 'runs': cut_titles(lines, job)})
            continue
        if lone_words(lines, job):                # replay 10: «Requiem» alone reads as another game; the full name when it fits
            fuller = [isolate_marks(x, job) for x in with_full_names(lines, job)]
            try:
                ff = deskfit(font, fuller)
            except ValueError:
                ff = None
            if ff and ff['status'] == 'PASS':
                return {'status': 'PASS', 'lines': fuller, 'fitSize': ff['fitSize'], 'from': tag + ':full-name', 'tried': tried}
            short_name = [w for w, _ in lone_words(lines, job)]
        else:
            short_name = None
        lines = [isolate_marks(x, job) for x in lines]   # after the title checks, which read bare Latin runs
        try:
            f = deskfit(font, lines)
        except ValueError as e:
            tried.append({'from': tag, 'why': 'INPUT: ' + str(e)[:60]})
            continue
        if f['status'] == 'PASS' and short_name:     # fits only with a lone word: kept in reserve, later candidates first
            tried.append({'from': tag, 'why': 'SHORT_NAME', 'runs': short_name})
            if reserve is None:
                reserve = {'status': 'PASS', 'lines': lines, 'fitSize': f['fitSize'], 'from': tag + ':short-name'}
            continue
        if f['status'] == 'PASS':
            return {'status': 'PASS', 'lines': lines, 'fitSize': f['fitSize'], 'from': tag, 'tried': tried}
        why = 'ARABIC_FIRST' if f['copyErrors'] else 'SIZE'
        tried.append({'from': tag, 'why': why, 'lines': lines})
        if first is None:
            first = {'lines': lines, 'feedback': feedback(f, lines)}
    if reserve:                                   # no candidate with the whole name fits: the short name stands
        return dict(reserve, tried=tried)
    return {'status': 'BLOCK', 'reason': 'NO_CANDIDATE_FITS', 'tried': tried, **(first or {})}


if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('jobs', nargs='+')
    p.add_argument('--font')
    a = p.parse_args()
    font = Type(a.font) if a.font else Type()
    for j in a.jobs:
        print(json.dumps(dict(job=Path(j).stem, **run(json.loads(Path(j).read_text()), font)), ensure_ascii=False))
