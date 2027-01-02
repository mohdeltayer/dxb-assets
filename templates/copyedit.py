"""Copy and fact edit: a station after the words are final and fitted, before any build (Mohammad and the advisor,
14 Dec 2026, "Digital Lounge station line" v2, stage 1). Switch: ops/cadence.json "copy_edit".

Who reads: a fresh helper that did not write the story. It receives ONLY the original source text (sourcetext.py) and
the finished Arabic: hook, headline, label (chip), on-screen lines, caption, X and Threads text (texts()). Never the
writer's notes, the slip's reasoning or the record.

1. Server part, in code, first (check()): every number, date, Latin name and currency in the Arabic is looked for in the
   source text; the label is checked against the event type with a fixed table of allowed pairs (LABELS: «حوار» only for
   an interview; a closure, layoffs or shutdown takes «تقرير» or «رسمي», or «عاجل» as breaking news), and «رسمي» needs a
   primary source page that was read. A label fault is hard. A number, date, name or currency not found is a flag the
   reader confirms or clears (a source can say "two days" where we say 48 ساعة).
2. Reader's part (packet() -> the helper -> ingest()): every claim a viewer would take from the Arabic, checked against
   the source; unsupported claims, changed quantities, wrong attribution, wrong certainty, a label that does not fit.
3. Two kinds of fix. Mechanical (grammar, spelling, glossary wording): applied on the spot to the exact words, in the job
   and the story file. Editorial (number, date, name, attribution, certainty, label, meaning): sent back to the writer
   with the exact fault (`copyedit.py faults <story>`); the writer rewrites; a NEW helper reads again. The reader never
   writes or approves its own rewrite. Two send-backs at most; a third read with an editorial fault is HELD with the
   reason, never passed.
4. Approval is bound to the exact words: approval.hash is the sha256 of every text field (texts()). Any later change
   to a word voids it. The build refuses to start without a current approval (gate(): line.Build.start, slip.yml and
   the render-live route step).

Record: newsroom/copyedit/<story>.json {"story", "state": pending|sent_back|approved|held, "rounds": [...],
"approval": {"id", "hash", "at", "by", "round"}, "held": {"at", "reason"}}; timings in newsroom/stations/copy_edit.jsonl.

  python3 templates/copyedit.py check <story|job>          # the server part on the current words
  python3 templates/copyedit.py packet <story|job> [--out F] # what the reader receives (source + Arabic + code flags)
  python3 templates/copyedit.py ingest <story|job> <reader.json> --by <helper>
  python3 templates/copyedit.py faults <story|job>           # what the writer must fix
  python3 templates/copyedit.py gate <story|job>             # exit 0 approved for these words (or switch off), 3 not, 4 held
  python3 templates/copyedit.py pending                       # built jobs in jobs/live waiting for a copy edit
"""
import datetime as dt
import hashlib
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import certainty as CT                           # noqa: E402  colour = how sure, label = kind of news (25 Dec 2026)
import sourcetext as ST                          # noqa: E402

UTC = dt.timezone.utc
MAX_SENDBACKS = 2
MECHANICAL = {'grammar', 'spelling', 'glossary', 'punctuation'}
EDITORIAL = {'unsupported', 'quantity', 'number', 'date', 'name', 'attribution', 'certainty', 'label', 'meaning'}

# The fixed table of labels (chips) and the event types they may carry. An event type not listed allows every label
# except «حوار». «عاجل» on a closure is breaking news (closures and deaths are T0 in the house rules).
CHIPS = ('عاجل', 'رسمي', 'جديد', 'تقرير', 'تسريب', 'شائعة', 'حوار', 'التقييمات', 'تحديث', 'دليل', 'متوفر الآن')
LABELS = {
    'interview': {'حوار', 'تقرير', 'رسمي', 'جديد'},
    'closure': {'تقرير', 'رسمي', 'عاجل'},
    'layoffs': {'تقرير', 'رسمي', 'عاجل'},
    'death': {'رسمي', 'تقرير', 'عاجل'},
}
EVENTS = [   # (event, pattern on the source text and the Arabic); the first that matches is the event type
    ('closure', re.compile(r'\bshut(?:ting|s)? down\b|\bshutter(?:s|ed|ing)?\b|\bclos(?:e|es|ed|ing) (?:its|the|their) '
                           r'(?:doors|studio)\b|\bstudio closure\b|إغلاق (?:ال)?استوديو|سيغلق استوديو|يغلق استوديو|'
                           r'أغلق استوديو|يغلق أبوابه|سيغلق أبوابه|أغلق أبوابه', re.I)),
    ('layoffs', re.compile(r'\blay(?:s|ing)? off\b|\blayoffs?\b|\blaid off\b|\bjob cuts\b|تسريح', re.I)),
    ('death', re.compile(r'\b(?:died|passed away|has died|death of)\b|وفاة|توفي|رحيل', re.I)),
    ('interview', re.compile(r'\binterview(?:ed)?\b|\bin conversation with\b|\bspeaking (?:to|with) [A-Z]|\btold '
                             r'(?:IGN|GameSpot|Eurogamer|VGC|Famitsu|Kotaku|Polygon|GamesRadar|PC Gamer|[A-Z][a-z]+ in)|'
                             r'في مقابلة|في حوار|لموقع|لمجلة|لصحيفة|لقناة|لبودكاست', re.I)),
]

AR_MONTHS = {'يناير': 'jan', 'فبراير': 'feb', 'مارس': 'mar', 'أبريل': 'apr', 'إبريل': 'apr', 'مايو': 'may',
             'يونيو': 'jun', 'يوليو': 'jul', 'أغسطس': 'aug', 'سبتمبر': 'sep', 'أكتوبر': 'oct', 'نوفمبر': 'nov',
             'ديسمبر': 'dec'}
EN_MONTHS = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec']
SCALES_AR = {'ألف': 1e3, 'آلاف': 1e3, 'مليون': 1e6, 'ملايين': 1e6, 'مليار': 1e9}
SCALES_EN = {'k': 1e3, 'thousand': 1e3, 'm': 1e6, 'million': 1e6, 'mil': 1e6, 'b': 1e9, 'bn': 1e9, 'billion': 1e9,
             'ألف': 1e3, 'مليون': 1e6, 'مليار': 1e9}
# Latin words that need no source: platforms, stores, our own names, common game words
LATIN_OK = {'ps5', 'ps4', 'playstation', 'xbox', 'series', 'x|s', 'x', 's', 'one', 'switch', 'pc', 'steam', 'epic',
            'games', 'store', 'ios', 'android', 'nintendo', 'game', 'pass', 'dlc', 'online', 'the', 'of', 'and', 'a',
            'mac', 'linux', 'vr', 'psvr', 'psvr2', 'plus', 'ps', 'xbox360', 'gtavi', 'the_digilounge', 'digilounge',
            'sony', 'microsoft', 'trailer', 'edition', 'remake', 'remastered'}
NUM_RE = re.compile(r'(\d[\d,]*(?:\.\d+)?)\s*(ألف|آلاف|مليون|ملايين|مليار|%|بالمئة)?')
TIME_RE = re.compile(r'\d{1,2}[:.]\d{2}|\d{1,2}\s*(?:مساءً|مساء|صباحًا|صباحا|ظهرًا|ظهرا|م\b|ص\b)')
LATIN_RUN = re.compile(r"[A-Za-z][A-Za-z0-9'’&:.\-|]*(?:\s+[A-Za-z0-9][A-Za-z0-9'’&:.\-|]*)*")


def now():
    return dt.datetime.now(UTC).strftime('%Y-%m-%dT%H:%M:%SZ')


def load(p, default=None):
    try:
        return json.load(open(p))
    except Exception:                            # noqa: BLE001
        return default


def switch(name, root=ROOT):
    c = load(os.path.join(root, 'ops', 'cadence.json'), {}) or {}
    return c.get(name) is True


def resolve(ref, root=ROOT):
    """(story id, job path or None, story file path or None) from a story id, a job name or a job path."""
    base = os.path.basename(str(ref)).replace('.json', '')
    job_p = None
    for d in ('live', 'render', 'done'):
        p = os.path.join(root, 'jobs', d, f'{base}.json')
        if os.path.exists(p):
            job_p = p
            break
    if not job_p:                                 # a story id: its job carries the name without the date
        stripped = re.sub(r'^\d{4}-\d{2}-\d{2}-', '', base)
        for d in ('live', 'render', 'done'):
            p = os.path.join(root, 'jobs', d, f'{stripped}.json')
            if os.path.exists(p) and (load(p, {}) or {}).get('story') in (None, base):
                job_p = p
                break
    sid = ((load(job_p, {}) or {}).get('story') if job_p else None) or base
    st_p = os.path.join(root, 'newsroom', 'stories', f'{sid}.json')
    return sid, job_p, (st_p if os.path.exists(st_p) else None)


def _lines(job):
    out = []
    for row in job.get('lines') or []:
        try:
            for item in row[2]:
                t = item[0] if isinstance(item, (list, tuple)) else item
                if isinstance(t, str) and t.strip():
                    out.append(t)
        except Exception:                        # noqa: BLE001
            if isinstance(row, str):
                out.append(row)
    return out


def texts(job, story):
    """Every word a viewer reads: the Reel's words from the job, the posts' words from the story file."""
    t = {}
    for k in ('headline', 'opener_hook', 'hook', 'hook_short', 'label'):
        v = job.get(k) if job else None
        if isinstance(v, str) and v.strip():
            t[k] = v
    op = (job or {}).get('opener') if isinstance((job or {}).get('opener'), dict) else {}
    if isinstance(op.get('hook'), str) and 'opener_hook' not in t:
        t['opener_hook'] = op['hook']
    hf = (job or {}).get('hook_first')              # the hook-first opening's two texts (24 Dec 2026)
    for k in ('block', 'line'):
        if isinstance(hf, dict) and isinstance(hf.get(k), str) and hf[k].strip():
            t[f'hook_first_{k}'] = hf[k]
    for i, line in enumerate(_lines(job or {})):
        t[f'line{i + 1}'] = line
    import subtitles as SUB
    for i, line in enumerate(SUB.words(job or {})):   # the Arabic under an English trailer (switch "subtitles")
        t[f'subtitle{i + 1}'] = line
    for k in ('spoken', 'source'):                 # the Reel's lines are cut from spoken at render, and the source line
        v = (job or {}).get(k)                     # is on screen: both are read (advisor review, 15 Dec 2026, KOTOR)
        if isinstance(v, str) and v.strip():
            t[k] = v
    st = (story or {}).get('texts') or {}
    jt = (job or {}).get('texts') or {}
    reel_txt = any((st.get(k) or jt.get(k)) for k in ('reel_x', 'reel_threads'))
    for k in ('instagram', 'x', 'threads', 'reel_x', 'reel_threads', 'quick_x', 'quick_threads'):
        if reel_txt and k in ('x', 'threads', 'quick_x', 'quick_threads'):
            continue                               # the quick posts are live already; the Reel's own texts are read
        v = st.get(k) or jt.get(k)
        if isinstance(v, str) and v.strip():
            t[f'post_{k}'] = v
    sc = (story or {}).get('story_card') or {}       # the Instagram Story card's own words (15 Dec 2026)
    for k in ('headline', 'support'):
        if isinstance(sc.get(k), str) and sc[k].strip():
            t[f'story_{k}'] = sc[k].replace('\n', ' ')
    if 'label' not in t and (story or {}).get('label'):
        t['label'] = story['label']
    sure = CT.stated(job, story) if CT.on() else None   # only when written: older approvals keep their hash
    if sure:
        t['certainty'] = sure
    shown = shown_label(job) if job else None      # the chip the render will draw (render_job.piece_label)
    if shown and shown != t.get('label'):
        t['label_on_screen'] = shown
    return t


def shown_label(job):
    """The chip the render will draw: render_job.piece_label on a copy of the job (it may turn a report into «حوار»
    or «التقييمات»). None when render_job cannot be read."""
    try:
        import contextlib
        import copy
        import io
        import render_job as R
        j = copy.deepcopy(job)
        with contextlib.redirect_stdout(io.StringIO()):
            R.piece_label(j)
        return j.get('label')
    except Exception:                            # noqa: BLE001
        return None


def text_hash(t):
    """The approval's binding: every written word (label_on_screen is derived from them, so it is left out)."""
    words = {k: v for k, v in t.items() if k != 'label_on_screen'}
    return hashlib.sha256(json.dumps(words, ensure_ascii=False, sort_keys=True).encode('utf-8')).hexdigest()


def gather(ref, root=ROOT):
    sid, job_p, st_p = resolve(ref, root)
    job = load(job_p, {}) if job_p else {}
    story = load(st_p, {}) if st_p else {}
    return sid, job_p, st_p, job, story, texts(job, story)


# ---------- the server part ----------

def _norm(s):
    return re.sub(r'\s+', ' ', re.sub(r'[^\w\s|]', ' ', s.lower())).strip()


def source_values(src):
    vals, raw = set(), set()
    for m in re.finditer(r'(?<!\d)(\d[\d,]*(?:\.\d+)?)\s*(k|thousand|million|mil|m|bn|billion|b|ألف|مليون|مليار)?'
                         r'(?![A-Za-z])', src, re.I):
        n = m.group(1).replace(',', '')
        try:
            v = float(n)
        except ValueError:
            continue
        raw.add(n.rstrip('0').rstrip('.') if '.' in n else n)
        vals.add(v)
        sc = (m.group(2) or '').lower()
        if sc in SCALES_EN:
            vals.add(v * SCALES_EN[sc])
    return vals, raw


def _strip_names(text, names):
    t = text
    for n in sorted(names, key=len, reverse=True):
        if n:
            t = t.replace(n, ' ')
    return t


def number_flags(t, src, names):
    vals, raw = source_values(src)
    flags = []
    for field, text in t.items():
        if field == 'label':
            continue
        body = TIME_RE.sub(' ', _strip_names(text, names))
        body = LATIN_RUN.sub(lambda m: ' ' if re.search(r'[A-Za-z]', m.group(0)) else m.group(0), body)
        for m in NUM_RE.finditer(body):
            n = m.group(1).replace(',', '').rstrip('.')
            if not n:
                continue
            try:
                v = float(n)
            except ValueError:
                continue
            scale = SCALES_AR.get(m.group(2) or '', 1)
            full = v * scale
            ok = n in raw or full in vals or v in vals
            if not ok and scale > 1:                     # 253 ألف for 253,276: rounded down to the unit
                ok = any(full <= s < full + scale for s in vals) or any(abs(s - full) < scale / 2 for s in vals)
            if not ok and m.group(2) in ('%', 'بالمئة'):
                ok = v in vals
            if not ok:
                flags.append({'kind': 'number', 'field': field, 'text': m.group(0).strip(),
                              'why': 'not found in the source text'})
    return flags


def date_flags(t, src):
    s = src.lower()
    flags = []
    for field, text in t.items():
        for m in re.finditer(r'(\d{1,2})\s+(' + '|'.join(AR_MONTHS) + r')', text):
            d, mon = m.group(1), AR_MONTHS[m.group(2)]
            pat = re.compile(rf'\b{mon}[a-z]*\.?\s+{d}\b|\b{d}(?:st|nd|rd|th)?\s+(?:of\s+)?{mon}[a-z]*\b|'
                             rf'\b{d}/{EN_MONTHS.index(mon) + 1}\b|\b{EN_MONTHS.index(mon) + 1}/{d}\b|'
                             rf'{d}\s+{m.group(2)}|(?<!\d){EN_MONTHS.index(mon) + 1}\s*月\s*{d}\s*日', re.I)
            if not pat.search(s) and not pat.search(src):
                flags.append({'kind': 'date', 'field': field, 'text': m.group(0), 'why': 'this day and month are not '
                              'in the source text'})
    return flags


def name_flags(t, src, story):
    hay = _norm(src)
    known = ' '.join(_norm(str(x.get('name', ''))) for x in (story or {}).get('sources') or [] if isinstance(x, dict))
    flags, seen = [], set()
    for field, text in t.items():
        for m in LATIN_RUN.finditer(re.sub(r'#\S+', ' ', text)):
            run = m.group(0).strip(" .:-|'’")
            if not run or run in seen:
                continue
            seen.add(run)
            words = [w for w in _norm(run).split() if w]
            if not words or all(w in LATIN_OK or w.isdigit() for w in words):
                continue
            if _norm(run) in hay or _norm(run) in known:
                continue
            core = [w for w in words if w not in LATIN_OK and not w.isdigit()]
            if core and all(w in hay or w in known for w in core):
                continue
            flags.append({'kind': 'name', 'field': field, 'text': run, 'why': 'this name is not in the source text'})
    return flags


def currency_flags(t, src):
    flags = []
    s = src.lower()
    pairs = [('دولار', ('$', 'usd', 'dollar')), ('درهم', ('aed', 'درهم', 'dirham')), ('ريال', ('sar', 'riyal', 'ريال')),
             ('يورو', ('€', 'eur', 'euro')), ('ين', ('¥', 'yen', 'jpy', '円'))]
    for field, text in t.items():
        for ar, en in pairs:
            if re.search(rf'\d[\d,.]*\s*{ar}\b', text) and not any(e in s for e in en):
                flags.append({'kind': 'currency', 'field': field, 'text': ar,
                              'why': f'a price in {ar} but the source shows no such currency'})
    return flags


def event_type(src, t, story):
    kinds = {str((story or {}).get(k) or '').lower() for k in ('kind_news', 'kind')}
    if 'interview' in kinds:
        return 'interview'
    text = src + '\n' + '\n'.join(t.values())
    for ev, pat in EVENTS:
        if pat.search(text):
            return ev
    return 'other'


def label_of(t):
    return (t.get('label_on_screen') or t.get('label') or '').strip()


def caption_labels(t):
    """The label word a post opens with («رسمي: ...»), per post field."""
    out = {}
    reel = any(k in t for k in ('post_reel_x', 'post_reel_threads'))
    for k, v in t.items():
        if reel and k in ('post_x', 'post_threads', 'post_quick_x', 'post_quick_threads'):
            continue                               # the quick posts are already live with their own label
        if k.startswith('post_'):
            m = CT.OPENING.match(v) if CT.on() else re.match(r'\s*([^\s:]+(?:\s+الآن)?)\s*:', v)
            if m and (CT.on() or m.group(1) in CHIPS):
                out[k] = m.group(1)
    return out


def label_faults(t, src, story, rec_pages, job=None):
    faults = []
    sure = CT.derive(dict(job or {}, label=label_of(t), label_was=t.get('label')), story or {}) if CT.on() else None
    ev = event_type(src, t, story)
    lab = label_of(t)
    if lab:
        allowed = LABELS.get(ev)
        if sure and ev == 'interview' and lab in CT.KIND_WORDS:   # a delay told to an outlet is still «تأجيل»
            allowed = None
        if lab == 'حوار' and ev != 'interview':
            faults.append({'kind': 'label', 'field': 'label_on_screen' if t.get('label_on_screen') else 'label',
                           'text': lab, 'why': f'«حوار» is for an interview only; this story is a {ev} story'
                                  + (' (allowed: ' + ', '.join(sorted(allowed)) + ')' if allowed else '')})
        elif allowed and lab not in allowed:
            faults.append({'kind': 'label', 'field': 'label', 'text': lab,
                           'why': f'a {ev} story takes {" or ".join(sorted(allowed))}'})
        bad = CT.label_problem(lab, job, story) if ev not in ('closure', 'layoffs', 'death') else None
        if bad:
            faults.append({'kind': 'label', 'field': 'label', 'text': lab, 'why': bad})
        if sure and lab != 'رسمي' and t.get('certainty') in ('confirmed', 'breaking') and \
                not any(p.get('role') == 'primary' and p.get('text') for p in rec_pages):
            faults.append({'kind': 'certainty', 'field': 'certainty', 'text': t['certainty'],
                           'why': f'"certainty": "{t["certainty"]}" needs a primary source that was read; only outlets '
                                  'were read: "reported"'})
        if lab == 'رسمي' and not any(p.get('role') == 'primary' and p.get('text') for p in rec_pages):
            faults.append({'kind': 'certainty', 'field': 'label', 'text': lab,
                           'why': '«رسمي» needs a primary source (the company, platform or store) that was read; only '
                                  'outlets were read: «تقرير» with the outlet named'})
    if lab == 'رسمي':                          # the chip matches who is named on screen (15 Dec 2026, KOTOR review)
        on_screen = ' '.join(str(t.get(k) or '') for k in ('source',))
        prim, outl = [], []
        for sp in (story or {}).get('sources') or []:
            nm = re.split(r'[:,(]', str(sp.get('name') or ''))[0].strip()
            if nm:
                (prim if sp.get('role') == 'primary' else outl).append(nm)
        named_out = [o for o in outl if o and o.lower() in on_screen.lower()]
        named_prim = [q for q in prim if q and q.lower() in on_screen.lower()]
        if on_screen and named_out and not named_prim:
            faults.append({'kind': 'label', 'field': 'label', 'text': lab,
                           'why': f'«رسمي» while the source on screen is an outlet ({", ".join(named_out)}): «رسمي» only '
                                  'when the studio or publisher published it itself; otherwise «تقرير», or «حوار» with '
                                  'the speaker named by role'})
    for field, cl in caption_labels(t).items():
        if lab and cl != lab and not (cl in ('جديد', 'رسمي') and lab in ('جديد', 'رسمي')) and \
                not (sure and CT.opens_right(cl, lab, sure)):
            faults.append({'kind': 'label', 'field': field, 'text': cl,
                           'why': f'the post opens on «{cl}» while the Reel\'s label is «{lab}»'})
    return faults, ev


def _words(s):
    out = []
    for w in re.findall(r'[\w\u0600-\u06FF]+', str(s or '')):
        w = re.sub(r'^(?:وال|بال|لل|ال)(?=\w{2,})', '', w)    # «القتال» and «قتال» are one word here
        if len(w) > 2:
            out.append(w)
    return out


def repeat_faults(t):
    """One fact, one place (advisor review, 15 Dec 2026, KOTOR): the first story line never repeats the headline, and
    no line is a single word. The first line is the first sentence of `spoken` (the render cuts the lines from it),
    else line1."""
    out = []
    head = _words(t.get('headline'))
    first = re.split(r'(?<=[.!؟])\s+', str(t.get('spoken') or t.get('line1') or '').strip())[0]
    if head and first:
        fw = set(_words(first))
        same = [w for w in head if w in fw]
        if len(same) / len(head) >= 0.5:
            out.append({'kind': 'repeat', 'field': 'spoken' if t.get('spoken') else 'line1', 'text': first,
                        'why': 'the first line repeats the headline (' + ' '.join(same) + '): it gives the next fact '
                               '(who said it, what changes, what is not confirmed)'})
    for k, v in t.items():
        if k.startswith('line') and isinstance(v, str):
            for row in v.split('\n'):
                if len(row.split()) == 1:
                    out.append({'kind': 'repeat', 'field': k, 'text': row, 'why': 'a row with a single word'})
    return out


def check(ref, root=ROOT):
    """The server part on the current words: hard faults (label, certainty) and flags for the reader."""
    sid, job_p, st_p, job, story, t = gather(ref, root)
    rec = ST.get(sid, root=root)
    src = ST.text_of(rec)
    names = [x for x in [(job or {}).get('game'), (story or {}).get('game'), (job or {}).get('game_short')]
             + list((job or {}).get('game_aliases') or []) if isinstance(x, str)]
    hard, ev = label_faults(t, src, story, rec.get('pages') or [], job)
    hard += repeat_faults(t)
    if (job or {}).get('hook_first') is not None:   # a name too long for the block is caught here, before any render
        import hookfirst as HF
        hard += [{'kind': 'hook_first', 'field': f, 'text': x, 'why': w} for f, x, w in HF.problems(job)]
    flags = []
    if src:
        flags = number_flags(t, src, names) + date_flags(t, src) + name_flags(t, src, story) + currency_flags(t, src)
    else:
        flags = [{'kind': 'source', 'field': '', 'text': '', 'why': 'no source page could be read: the reader must '
                  'read the source itself (sourcetext.py add) before judging'}]
    return {'story': sid, 'event': ev, 'hash': text_hash(t), 'texts': t, 'hard': hard, 'flags': flags,
            'source_chars': len(src)}


# ---------- the reader ----------

READER_BRIEF = """You are the copy and fact editor of Digital Lounge, an Arabic games news outlet. You did not write this
story. You receive ONLY the original source text and the finished Arabic texts. Judge the Arabic against the SOURCE.

1. List every claim an ordinary Arabic reader would take from the Arabic (each fact: who, what, how many, when, how
   sure). For each, say whether the source supports it, and quote the source words that do.
2. Report every fault:
   - unsupported: a claim the source does not make (e.g. "its highest ever" when the source does not say so)
   - quantity: a number, date or amount that differs from the source
   - attribution: who said or reported it is wrong or missing
   - certainty: louder or surer than the source (a report presented as official, a rumour as fact)
   - label: the chip/label does not fit the story («حوار» only for an interview; a closure, layoffs or shutdown take
     «تقرير» or «رسمي»; «رسمي» only when the company, platform or store itself confirms it). The label says the kind of
     news; how sure it is shows in its colour and in "certainty" (confirmed, reported, unverified, ours, breaking)
     when given: a certainty surer than the source is a certainty fault
   - meaning: the Arabic says something other than the source
   - grammar, spelling or glossary (one word as the kind): a language error (tense, agreement, a house word); give the
     exact corrected words in "fix"
   - note: anything worth saying that is not a fault (never blocks)
3. Confirm or clear each CODE FLAG below (a number, date, name or currency the code did not find in the source):
   cleared when the source supports it in other words.
Out of scope (other stations fix them; never a fault): line breaks and where a line is cut, a visual line opening on a
Latin word or a digit, an Arabic prefix glued to a Latin name, text length. A footage credit («اللقطات من ...») is
about the pictures, not a claim about the story. Common background that the source does not state but does not
contradict (a club's country, a studio's parent company, a well-known release year) is a "note", never a fault.
A fault is only what would make a viewer believe something the source does not support, or a real language error.
Never rewrite a fact yourself: for editorial faults say exactly what is wrong; the writer rewrites. For grammar,
spelling and glossary give the exact corrected words in "fix" (the same span as "text").
Return ONE JSON object only:
{"claims": [{"claim": "...", "fields": ["..."], "supported": true, "evidence": "source words"}],
 "faults": [{"kind": "...", "field": "<field name>", "text": "<exact Arabic words>", "why": "...", "fix": "<exact
 replacement, mechanical kinds only>"}],
 "flags": [{"text": "...", "cleared": true, "why": "..."}],
 "verdict": "approve" or "send_back"}"""


HOOK_FIRST_BRIEF = """

HOOK-FIRST OPENING: this Reel opens on two texts, read before anything else. "hook_first_block" is alone on screen first
and is the picture in the profile grid; "hook_first_line" appears under it. Read them together as one sentence: the block
names the new thing in the story, the line gives its one fact (it may be missing: then the block stands alone). Judge them as strictly as the headline. It is a "meaning"
fault when the two together say something the source does not, or when a viewer could not tell which game it is about."""


def packet(ref, root=ROOT):
    """What the reader receives: the brief, the source text, the Arabic texts and the code's flags. Nothing else."""
    c = check(ref, root)
    src = ST.text_of(ST.get(c['story'], root=root))
    brief = READER_BRIEF + (HOOK_FIRST_BRIEF if any(k.startswith('hook_first_') for k in c['texts']) else '')
    return (brief + '\n\nCODE FLAGS:\n' + json.dumps(c['flags'] + c['hard'], ensure_ascii=False, indent=1) +
            '\n\nSOURCE TEXT:\n' + (src or '(none could be read)') +
            '\n\nARABIC TEXTS (field: text):\n' + json.dumps(c['texts'], ensure_ascii=False, indent=1)), c


# ---------- record, ingest, gate ----------

def rec_path(sid, root=ROOT):
    return os.path.join(root, 'newsroom', 'copyedit', f'{sid}.json')


def record(sid, root=ROOT):
    return load(rec_path(sid, root), None) or {'story': sid, 'state': 'pending', 'rounds': []}


def save(rec, root=ROOT):
    p = rec_path(rec['story'], root)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(rec, open(p, 'w'), ensure_ascii=False, indent=1)


def log_time(sid, what, secs, root=ROOT):
    p = os.path.join(root, 'newsroom', 'stations', 'copy_edit.jsonl')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'a') as f:
        f.write(json.dumps({'at': now(), 'story': sid, 'station': 'copy_edit', 'result': what,
                            'secs': round(secs, 1)}, ensure_ascii=False) + '\n')


def _apply_fix(job_p, st_p, field, old, new):
    """A mechanical fix applied to the exact words, in the job (Reel words) or the story file (post words)."""
    if not old or not isinstance(new, str) or old == new:
        return False
    done = False
    for p in (job_p, st_p):
        if not p:
            continue
        raw = open(p).read()
        d = json.loads(raw)
        s = json.dumps(d, ensure_ascii=False)
        o, n = json.dumps(old, ensure_ascii=False)[1:-1], json.dumps(new, ensure_ascii=False)[1:-1]
        if s.count(o) >= 1:
            # never apply a fix inside words that already carry it: «تصدر» -> «ستصدر» must leave «ستصدر» alone,
            # or the same fix on three captions writes «سسستصدر» (Forza, 14 Dec 2026)
            s2 = n.join(part.replace(o, n) for part in s.split(n)) if o in n else s.replace(o, n)
            if s2 != s:
                json.dump(json.loads(s2), open(p, 'w'), ensure_ascii=False, indent=1)
                done = True
    return done


def ingest(ref, reader, by, secs=None, root=ROOT):
    """One reading: the code part again on the current words, then the reader's faults. Mechanical fixes applied;
    editorial faults sent back (two send-backs at most, then HELD); approval bound to the words' hash."""
    t0 = time.time()
    sid, job_p, st_p, job, story, t = gather(ref, root)
    rec = record(sid, root)
    if rec.get('state') == 'held':
        return rec
    if any(r.get('by') == by for r in rec.get('rounds') or []) and rec.get('state') == 'sent_back':
        raise SystemExit(f'copyedit: {by} already read a version of this story; a new helper reads the rewrite')
    mech, edit = [], []
    for f in reader.get('faults') or []:
        k = str(f.get('kind', '')).lower()
        if k in ('note', 'notes', 'minor', 'style'):
            continue                              # a note never blocks (recorded with the round)
        if any(m in k for m in MECHANICAL):
            f = dict(f, kind=next(m for m in MECHANICAL if m in k))
            mech.append(f)
        else:
            edit.append(f)
    applied = []
    for f in mech:
        if _apply_fix(job_p, st_p, f.get('field'), f.get('text'), f.get('fix')):
            applied.append(f)
        else:
            edit.append(dict(f, kind=f.get('kind'), why=(f.get('why') or '') + ' (the fix could not be placed on the '
                                                                                 'exact words: the writer fixes it)'))
    c = check(ref, root)                          # the words after the mechanical fixes
    hard = c['hard']
    open_flags = []
    cleared = {str(x.get('text')).strip() for x in reader.get('flags') or [] if x.get('cleared')}
    for fl in c['flags']:
        if fl.get('kind') == 'source':
            continue
        # a reader may write the field after the text, «22.6 مليون (post_instagram)» (15 Dec 2026, TGA v2): that clears
        # that field's flag only; a bare text clears it in every field
        if str(fl.get('text')).strip() not in cleared and f"{fl.get('text')} ({fl.get('field')})" not in cleared:
            open_flags.append(dict(fl, kind=fl['kind'] if fl['kind'] in EDITORIAL else 'unsupported',
                                   why=fl['why'] + ' (not cleared by the reader)'))
    faults = hard + edit + open_flags
    n_sent = sum(1 for r in rec['rounds'] if r.get('result') == 'sent_back')
    row = {'at': now(), 'by': by, 'hash_read': c['hash'], 'claims': len(reader.get('claims') or []),
           'mechanical_fixed': [{'field': f.get('field'), 'from': f.get('text'), 'to': f.get('fix')} for f in applied],
           'faults': faults}
    if not faults:
        row['result'] = 'approved'
        rec['state'] = 'approved'
        rec['approval'] = {'id': f"ce-{c['hash'][:12]}", 'hash': c['hash'], 'at': now(), 'by': by,
                           'round': len(rec['rounds']) + 1}
        rec.pop('held', None)
    elif n_sent >= MAX_SENDBACKS:
        row['result'] = 'held'
        rec['state'] = 'held'
        rec['held'] = {'at': now(), 'reason': '; '.join(f"{f.get('kind')}: {f.get('text', '')} ({f.get('why', '')})"
                                                         for f in faults)[:900]}
        rec.pop('approval', None)
    else:
        row['result'] = 'sent_back'
        rec['state'] = 'sent_back'
        rec.pop('approval', None)
    rec['rounds'].append(row)
    rec['event'] = c['event']
    save(rec, root)
    log_time(sid, row['result'], (secs if secs is not None else 0) + (time.time() - t0), root)
    return rec


def gate(ref, root=ROOT):
    """(code, why): 0 approved for exactly these words or the switch is off; 3 no current approval; 4 held."""
    if not switch('copy_edit', root):
        return 0, 'copy_edit off'
    sid, job_p, st_p, job, story, t = gather(ref, root)
    rec = record(sid, root)
    if rec.get('state') == 'held':
        return 4, f"held by the copy edit: {(rec.get('held') or {}).get('reason', '')}"
    ap = rec.get('approval') or {}
    if rec.get('state') == 'approved' and ap.get('hash') == text_hash(t):
        return 0, f"approved {ap.get('id')} by {ap.get('by')} at {ap.get('at')}"
    if ap:
        return 3, 'the approval is void: a word changed after it was given (read again)'
    return 3, f"no copy edit approval yet (state {rec.get('state')})"


def pending(root=ROOT):
    out = []
    d = os.path.join(root, 'jobs', 'live')
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if f.endswith('.json'):
            code, why = gate(os.path.join(d, f), root)
            if code:
                out.append((f[:-5], code, why))
    return out


def main(argv):
    if len(argv) >= 2 and argv[0] == 'check':
        c = check(argv[1])
        print(json.dumps({k: c[k] for k in ('story', 'event', 'hash', 'hard', 'flags', 'source_chars')},
                         ensure_ascii=False, indent=1))
        return 1 if c['hard'] else 0
    if len(argv) >= 2 and argv[0] == 'packet':
        p, c = packet(argv[1])
        if '--out' in argv:
            open(argv[argv.index('--out') + 1], 'w').write(p)
            print(f"packet for {c['story']}: {len(p)} chars, {len(c['hard'])} hard, {len(c['flags'])} flags")
        else:
            print(p)
        return 0
    if len(argv) >= 3 and argv[0] == 'ingest':
        by = argv[argv.index('--by') + 1] if '--by' in argv else 'helper'
        secs = float(argv[argv.index('--secs') + 1]) if '--secs' in argv else None
        raw = open(argv[2]).read()
        m = re.search(r'\{.*\}', raw, re.S)
        rec = ingest(argv[1], json.loads(m.group(0)) if m else {}, by, secs)
        last = rec['rounds'][-1] if rec.get('rounds') else {}
        print(f"copyedit: {rec['story']}: {rec['state']} ({len(last.get('faults') or [])} fault(s), "
              f"{len(last.get('mechanical_fixed') or [])} mechanical fix(es))")
        for f in last.get('faults') or []:
            print(f"  - {f.get('kind')} [{f.get('field')}] {f.get('text', '')}: {f.get('why', '')}")
        return {'approved': 0, 'sent_back': 3, 'held': 4}.get(rec['state'], 1)
    if len(argv) >= 2 and argv[0] == 'faults':
        sid = resolve(argv[1])[0]
        rec = record(sid)
        last = rec['rounds'][-1] if rec.get('rounds') else {}
        print(f"{sid}: {rec.get('state')}")
        for f in last.get('faults') or []:
            print(f"  - {f.get('kind')} [{f.get('field')}] «{f.get('text', '')}»: {f.get('why', '')}")
        return 0
    if len(argv) >= 2 and argv[0] == 'gate':
        code, why = gate(argv[1])
        print(f'copyedit gate: {why}')
        return code
    if argv and argv[0] == 'pending':
        rows = pending()
        for name, code, why in rows:
            print(f'{name}: {why}')
        print(f'{len(rows)} built job(s) waiting for a copy edit')
        return 0
    print(__doc__)
    return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
