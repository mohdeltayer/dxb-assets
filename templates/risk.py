"""Risk on every story (Mohammad and the advisor, 14 Dec 2026, station line v2, stage 2 point 5). Switch: "risk_ping".

Commission sets the risk; the slip may name it ("risk": "routine" | "risky" | "exceptional"), else classify() reads the
story's words and source:
  ROUTINE      official dates, trailers, platform news, updates: posts after the final viewing approves it.
  RISKY        closures, layoffs, leaks, rumours, sales and money figures, accusations, disputes, deaths: an inbox card to
               Mohammad (kind approval, the Reel, the claims and the source, options Post and Hold) and a push. No answer
               in 30 minutes: it posts, labelled on the certainty ladder, never louder than its source, the source named.
  EXCEPTIONAL  could defame, touches privacy, evidence in dispute: held until he answers. No timer.

Record: newsroom/risk/<story>.json {"story", "level", "why", "card": {"id", "created_at"}, "answer": {"choice", "at"}}.

  python3 templates/risk.py classify <story>             # the level and why
  python3 templates/risk.py card <story> [--claims F]    # the inbox card JSON for a risky or exceptional story
  python3 templates/risk.py carded <story> <card id>     # the card was written (starts the 30 minutes)
  python3 templates/risk.py answer <story> post|hold     # his answer, from the inbox
  python3 templates/risk.py clear <story>                # exit 0 may post, 3 wait, 4 held
"""
import datetime as dt
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

UTC = dt.timezone.utc
WAIT_MIN = 30
LEVELS = ('routine', 'risky', 'exceptional')

EXCEPTIONAL = re.compile(
    r'\b(?:harass\w*|sexual(?:ly)? (?:assault|misconduct)|abuse[ds]?|arrest(?:ed)?|charged with|criminal|fraud|'
    r'defam\w*|libel|doxx\w*|(?<!health )privacy(?! (?:policy|notice|statement|settings|choices|act|center|centre|& cookies|and cookies|preferences))|(?<!my )personal (?:data|information|details)|home address|allegations? against|'
    r'accused of (?:rape|assault|abuse|harassment|fraud|theft))\b|تحرش|اعتداء|اعتقال|القبض على|احتيال|تشهير|'
    r'خصوصية|بيانات شخصية', re.I)
RISKY = [
    ('closure', re.compile(r'\bshut(?:ting|s)? down\b|\bshutter\w*|\bclos(?:e|es|ed|ing) (?:its|the|their) (?:doors|studio)'
                           r'|إغلاق|يغلق|سيغلق|أغلق', re.I)),
    ('layoffs', re.compile(r'\blay(?:s|ing)? off\b|\blayoffs?\b|\blaid off\b|\bjob cuts\b|تسريح', re.I)),
    ('leak', re.compile(r'\bleak\w*|\bdatamin\w*|تسريب|تسرب', re.I)),
    ('rumour', re.compile(r'\brumou?r\w*|(?<!halo )(?<!xbox )\binsider\b|\ballegedly\b|شائعة|إشاعة', re.I)),
    ('death', re.compile(r'\b(?:died|passed away|death of)\b|وفاة|توفي|رحيل', re.I)),
    ('accusation or dispute', re.compile(r'\blawsuit\w*|\bsue[ds]?\b|\bsuing\b|\baccus\w*|\ballegation\w*|\bdispute\w*|'
                                         r'\bcourt\b|\blegal action\b|دعوى|قضية|يتهم|اتهام|نزاع|محكمة', re.I)),
    ('sales or money figure', re.compile(r'(?:\d[\d,.]*\s*(?:مليون|ألف|مليار)?\s*(?:نسخة|نسخ|دولار|درهم|ريال|يورو))|'
                                         r'\bcopies sold\b|\bsold \d|\brevenue\b|\bsales\b|\$\s?\d|\d\s?(?:million|billion)'
                                         r' (?:dollars|usd)|مبيعات|إيرادات|أرباح|خسائر', re.I)),
]


def now():
    return dt.datetime.now(UTC)


def iso(t):
    return t.strftime('%Y-%m-%dT%H:%M:%SZ')


def parse(s):
    try:
        return dt.datetime.strptime(s, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=UTC)
    except Exception:                            # noqa: BLE001
        return None


def load(p, default=None):
    try:
        return json.load(open(p))
    except Exception:                            # noqa: BLE001
        return default


def switch(root=ROOT):
    return (load(os.path.join(root, 'ops', 'cadence.json'), {}) or {}).get('risk_ping') is True


def path(sid, root=ROOT):
    return os.path.join(root, 'newsroom', 'risk', f'{sid}.json')


def record(sid, root=ROOT):
    return load(path(sid, root), None) or {'story': sid}


def save(rec, root=ROOT):
    p = path(rec['story'], root)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(rec, open(p, 'w'), ensure_ascii=False, indent=1)


def classify(sid, root=ROOT):
    """(level, why) from the slip's own "risk", else the story's Arabic and its source text."""
    import copyedit as CE
    import sourcetext as ST
    _, job_p, st_p, job, story, t = CE.gather(sid, root)
    slip = load(os.path.join(root, 'newsroom', 'slips', f'{CE.resolve(sid, root)[0]}.json'), {}) or {}
    named = str(slip.get('risk') or (story or {}).get('risk') or (job or {}).get('risk') or '').lower()
    rec = ST.get(CE.resolve(sid, root)[0], root=root) or {}
    # each page's article, not its comment thread: the first 4000 characters of every page (15 Dec 2026, a reader's
    # «harassment» under the Push Square article held Until Dawn 2 as exceptional)
    src = ST.text_of({**rec, 'pages': [{**pg, 'text': (pg.get('text') or '')[:4000]} for pg in rec.get('pages') or []]})
    # page furniture (nav, footer links: «Privacy», «Privacy & Cookies», «Halo Insider») is never a claim: lines of three
    # words or fewer are left out of the source text before the risk words are read (15 Dec 2026, Halo and Metroid)
    src = '\n'.join(l for l in src.splitlines() if len(l.split()) > 3)
    words = '\n'.join(t.values())
    if named in LEVELS:
        return named, 'set at commission'
    m = EXCEPTIONAL.search(words) or EXCEPTIONAL.search(src)
    if m:
        return 'exceptional', f'«{m.group(0)}»: could defame, privacy or evidence in dispute'
    lab = (t.get('label_on_screen') or t.get('label') or '')
    if lab in ('تسريب', 'شائعة'):
        return 'risky', f'label «{lab}»'
    for why, pat in RISKY:
        m = pat.search(words) or pat.search(src[:6000])
        if m:
            return 'risky', f'{why} («{m.group(0).strip()}»)'
    return 'routine', 'official dates, trailers, platform news or updates'


def set_level(sid, root=ROOT):
    rec = record(sid, root)
    if not rec.get('level'):
        rec['level'], rec['why'] = classify(sid, root)
        rec['at'] = iso(now())
        save(rec, root)
    return rec


def card(sid, claims=None, video_url='', root=ROOT):
    """The inbox card for a risky or exceptional story: kind approval, options Post and Hold, the claims and the source."""
    import copyedit as CE
    import sourcetext as ST
    rec = set_level(sid, root)
    if rec['level'] == 'routine':
        return None
    _, job_p, st_p, job, story, t = CE.gather(sid, root)
    srcs = [f"{p.get('role') or 'source'}: {p.get('url')}" for p in (ST.get(sid, root=root).get('pages') or [])]
    lines = [f"Risk: {rec['level']} ({rec['why']}).",
             'Exceptional: held until you answer; no timer.' if rec['level'] == 'exceptional' else
             f'No answer in {WAIT_MIN} minutes: it posts, labelled «{t.get("label_on_screen") or t.get("label", "")}», '
             'never louder than its source, the source named.',
             '', 'What a viewer will take from it:']
    for c in (claims or [])[:8]:
        lines.append(f"- {c.get('claim')}" + (f"  (source: {str(c.get('evidence'))[:140]})" if c.get('evidence') else ''))
    lines += ['', 'Headline: ' + t.get('headline', '').replace('\n', ' '), 'Source:'] + srcs
    d = {'title': f"{'Hold until you answer' if rec['level'] == 'exceptional' else 'Post or hold'}: "
                  f"{(story or {}).get('title') or t.get('headline', '').replace(chr(10), ' ')}"[:140],
         'kind': 'approval', 'lane': 'production', 'from': 'production', 'status': 'open',
         'options': ['Post', 'Hold'], 'created_at': iso(now()), 'updated_at': iso(now()),
         'summary': f"{rec['level']}: {rec['why']}"[:200], 'body': '\n'.join(lines)}
    if rec['level'] == 'risky':
        d['deadline'] = iso(now() + dt.timedelta(minutes=WAIT_MIN))
    if video_url:
        d['link'] = video_url
    return d


def clear(sid, root=ROOT, at=None):
    """(code, why): 0 may post, 3 wait for his answer or the 30 minutes, 4 held by his answer."""
    if not switch(root):
        return 0, 'risk_ping off'
    rec = set_level(sid, root)
    lvl = rec['level']
    ans = (rec.get('answer') or {}).get('choice')
    if ans == 'hold':
        return 4, 'held: Mohammad answered Hold'
    if ans == 'post' or lvl == 'routine':
        return 0, f'{lvl}' + (': Mohammad answered Post' if ans == 'post' else '')
    c = rec.get('card') or {}
    if not c.get('created_at'):
        return 3, f'{lvl}: the approval card is not written yet'
    if lvl == 'exceptional':
        return 3, 'exceptional: held until Mohammad answers (no timer)'
    t = parse(c['created_at'])
    left = WAIT_MIN - ((at or now()) - t).total_seconds() / 60 if t else WAIT_MIN
    if left <= 0:
        return 0, f'risky: no answer in {WAIT_MIN} minutes: posts on the certainty ladder, the source named'
    return 3, f'risky: waiting for Mohammad, {left:.0f} min left'


def main(argv):
    if len(argv) >= 2 and argv[0] == 'classify':
        lvl, why = classify(argv[1])
        print(f'{lvl}: {why}')
        return 0
    if len(argv) >= 2 and argv[0] == 'card':
        claims = []
        if '--claims' in argv:
            claims = load(argv[argv.index('--claims') + 1], []) or []
        url = argv[argv.index('--video') + 1] if '--video' in argv else ''
        d = card(argv[1], claims, url)
        print(json.dumps(d, ensure_ascii=False, indent=1) if d else 'routine: no card')
        return 0
    if len(argv) >= 3 and argv[0] == 'carded':
        rec = set_level(argv[1])
        rec['card'] = {'id': argv[2], 'created_at': iso(now())}
        save(rec)
        return 0
    if len(argv) >= 3 and argv[0] == 'answer':
        rec = set_level(argv[1])
        rec['answer'] = {'choice': argv[2].lower(), 'at': iso(now())}
        save(rec)
        return 0
    if len(argv) >= 2 and argv[0] == 'clear':
        code, why = clear(argv[1])
        print(f'risk: {why}')
        return code
    print(__doc__)
    return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
