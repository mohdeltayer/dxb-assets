"""Templates never refuse (adv-20261118-templates-never-refuse A, Mohammad 18 Nov 2026, 18:06 Dubai).

Four hard stops are left on the slip lane and render-live; everything else is a warning in the log and qc.json, and the
Reel ships:
  fact        a wrong fact flagged by the brief ("fact_flag" in the job or its story file, non-empty)
  graphic     graphic content (the director's send-back reason, unchanged)
  text        unreadable text: a line outside the safe zone, or bidi-broken (a Latin, digit or bracket first on a visual
              line, an Arabic prefix glued to a Latin word, a flipping sign)
  decode      a video that does not decode (a source twice, or the finished Reel)

What used to refuse now falls down a ladder, logged per slot:
  picture  a crop (fill inside the 2x cap) > b band/showcase layout > c stills > d graphics card
  sound    a trailer's own sound > b its music stem > c our bed
  text     re-time or shrink a line, else extend the Reel (never refused for reading time)
A check that times out or errors is a warning; an unfinished shot read never reports "0 clean stretches".

The log lines `softgate: warning: {...}` and `softgate: ladder: {...}` are read by qc.py into `warnings` and `ladder`.
`"strict": true` in a job keeps the old refusals (tests only).

Regression rule (card A): a new check runs on the last 20 Reels before it goes live, and no new check is added for two
weeks from 18 Nov 2026 (until 2 Dec 2026).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
WARNINGS = []
LADDER = []
HARD = ('fact', 'graphic', 'text', 'decode')
TEXT_HARD = ('latin_first', 'glued', 'sign',       # bidi-broken
             'arabic_game_name',   # Burning Sword case, 19 Nov 2026; game_headline and name_unknown are fixed by
             'hook_names_subject', 'hook_complete')   # a cover hook that names no game or person stops at the text check (6 Dec 2026)
                                   # textrules.fix and only warn (names rule correction, 21 Nov 2026)
TEXT_HARD_WORDS = ('safe zone', 'not an Arabic word', 'glues an Arabic prefix', 'grid tile corner',
                   'touches the headline',   # a credit off the frame or on the headline (Mohammad, 21 Nov 2026)
                   'cover hook: unreadable text')   # a cover hook that would be cut (Mohammad, 5 Dec 2026)
FREEZE_UNTIL = '2026-12-02'


def soft(job):
    return not (isinstance(job, dict) and job.get('strict'))


def warn(stage, detail, **kw):
    row = {'stage': stage, 'detail': str(detail)[:600], **kw}
    WARNINGS.append(row)
    print('softgate: warning: ' + json.dumps(row, ensure_ascii=False), flush=True)
    return row


def ladder(kind, slot, step, why):
    """kind picture|sound|text; slot a shot index, a line, or 'reel'; step a|b|c|d."""
    row = {'kind': kind, 'slot': slot, 'step': step, 'why': str(why)[:300]}
    LADDER.append(row)
    print('softgate: ladder: ' + json.dumps(row, ensure_ascii=False), flush=True)
    return row


def guarded(stage, fn, *a, job=None, **kw):
    """Run a check; in soft mode any refusal, timeout or error becomes a warning and None comes back."""
    if job is not None and not soft(job):
        return fn(*a, **kw)
    try:
        return fn(*a, **kw)
    except (Exception, SystemExit) as e:   # noqa: BLE001
        if getattr(e, 'hard', False):     # a hard stop raised inside a guarded step still stops (a failing cover, 6 Dec)
            raise SystemExit(f'render_job: {e}')
        warn(stage, f'{type(e).__name__}: {e}')
        return None


def text_hard(finding):
    """A text finding that still stops: bidi-broken or outside the safe zone."""
    if finding.get('rule') in TEXT_HARD:
        return True
    d = ' '.join(str(finding.get(k) or '') for k in ('detail', 'text', 'fix'))
    return finding.get('rule') in ('font_check', 'card_line', 'error') and any(w in d for w in TEXT_HARD_WORDS)


def fact_flag(job):
    """The brief's wrong-fact flag, from the job or its story file; '' when none."""
    f = job.get('fact_flag')
    if f:
        return str(f)
    sid = job.get('story')
    if sid:
        p = os.path.join(os.path.dirname(HERE), 'newsroom', 'stories', f'{sid}.json')
        try:
            s = json.load(open(p, encoding='utf-8'))
            if s.get('fact_flag'):
                return str(s['fact_flag'])
        except (OSError, ValueError):
            pass
    return ''


def fix_reading(job, starts_fn, place_fn, read_secs, rounds=6):
    """Text ladder: a line on screen for less than its reading time gets the deficit added to the last shot under it
    (the Reel grows). Returns the number of shots lengthened."""
    n = 0
    for _ in range(rounds):
        st, end = starts_fn(job)
        lines = place_fn(job)(st, end)
        moved = False
        for k, (text, a, z, _) in enumerate(lines):
            z = min(z, end, lines[k + 1][1] if k + 1 < len(lines) else end)
            need = read_secs(text)
            if z - a >= need - 0.05:
                continue
            # the shot the line ends on: the latest shot starting before z
            idx = max([i for i, s in enumerate(st) if s < z - 0.01] or [len(st) - 1])
            sh = job['shots'][idx]
            add = round(need - (z - a) + 0.1, 2)
            sh[2] = round(float(sh[2]) + add, 2)
            ladder('text', f'line {k + 1}', 'a', f'{z - a:.1f} s of {need:.1f} s: shot {idx} lengthened by {add} s')
            n += 1
            moved = True
            break
        if not moved:
            break
    return n


def summary():
    return {'warnings': WARNINGS, 'ladder': LADDER}


def from_log(lines):
    """qc.py: the warnings and ladder steps of a render log."""
    w, l = [], []
    for ln in lines:
        s = ln.strip()
        for tag, dst in (('softgate: warning: ', w), ('softgate: ladder: ', l)):
            if s.startswith(tag):
                try:
                    dst.append(json.loads(s[len(tag):]))
                except ValueError:
                    pass
    return w, l


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == 'log':
        w, l = from_log(open(sys.argv[2], encoding='utf-8', errors='replace'))
        print(json.dumps({'warnings': w, 'ladder': l}, ensure_ascii=False, indent=1))
    else:
        print(__doc__)


# The 16:9 fallback (Mohammad, 20 Nov 2026, after Witch on the Holy Night took eight dispatches over the trailer's own
# subtitles, a staff credit card, a letterboxed start and a face under the headline): when what is in the footage clashes
# with our text in a 9:16 crop, the Reel goes to the showcase layout, the trailer at its own width with the headline, the
# lines and the facts in the empty bands above and below it, instead of being re-rendered or sent back.
SHOWCASE_BLOCKERS = ('gfx', 'person', 'products', 'page_motion', 'frame', 'kit', 'tribute', 'insert')
SHOWCASE_OUT = ('storybeat', 'numbers', 'list', 'explainer', 'quote', 'edition', 'reviewscores')


def showcase_ok(job):
    """True when a job may take the showcase layout as a fallback: footage-led, no layout yet, nothing the showcase
    cannot draw (cards, person windows, products, the storybook page, the design pass, tribute, inserts), not breaking,
    and not opted out with "showcase_fallback": false."""
    if not isinstance(job, dict) or job.get('layout') or job.get('showcase_fallback') is False:
        return False
    if job.get('kind') == 'breaking' or job.get('series') or job.get('intro'):   # breaking profile: same ladder (15 Dec)
        return False
    if job.get('template') in SHOWCASE_OUT or any(job.get(k) for k in SHOWCASE_BLOCKERS):
        return False
    return bool(job.get('shots'))


def showcase_fallback(job, why, slot='reel'):
    """Move a job to the showcase layout (picture ladder step b) when showcase_ok; the reason names the clash, so
    reel.showcase_reason accepts it. Returns True when the job was moved."""
    if not showcase_ok(job):
        return False
    job['layout'] = 'showcase'
    job['showcase_reason'] = ('the trailer clashes with our text in a 9:16 crop: ' + str(why)
                              + ' (16:9 fallback, Mohammad 20 Nov 2026)')
    ladder('picture', slot, 'b', 'showcase layout, 16:9 fallback: ' + str(why))
    return True
