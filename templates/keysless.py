"""Nothing waits for a key (Mohammad, 13 Dec 2026: "the keys are the last part").

The stations that will one day need the Publer posting key or the model key run now without them:

  backlog                         every Reel rendered (qc pass, last 72 h) and not recorded as scheduled: the list the
                                  session's Publer connector schedules at the start of every run (part 1)
  log <station> <story> <result> "<what>"
                                  one station record in newsroom/stations/<station>.jsonl (result pass, fixed or
                                  fallback); the station board reads it (part 2 publish_check, part 3 capture and
                                  final, part 4 the judgment stations, schedule)
  judge <slip or story id|path>   the six judgment stations (score, route, template, brief, facts, picture) with their
                                  mechanical checks done and a proposed result each; the session checks its own part,
                                  fixes what it finds and logs each one. None sends a story back. When the model key
                                  arrives, the same checks move to the server unchanged (JUDGES below is the contract).

No keys, tokens or Publer ids are read or written here.
"""
import datetime as dt
import glob
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LOG_DIR = os.path.join(ROOT, 'newsroom', 'stations')
UTC = dt.timezone.utc
RESULTS = ('pass', 'fixed', 'fallback')
STATIONS = ('capture', 'date', 'score', 'duplicate', 'route', 'facts', 'template', 'brief', 'assets', 'text_fit',
            'picture', 'sound', 'build', 'final', 'schedule', 'publish_check')
HARD = ('wrong fact', 'graphic content', 'unreadable text', 'broken video')

# The judgment stations' contract: what each checks, what it may fix, its fallback. A model run later reads this.
JUDGES = {
    'score': {'checks': 'news value and urgency: tier (T0 breaking, T1 fresh reveal, T2 routine, T3 evergreen), Big or '
                        'Small (station_date.is_big), hours left of the 24 (agelane)',
              'fixes': 'the tier and Big flag on the slip',
              'fallback': 'Small, T2'},
    'route': {'checks': 'the line the story takes: Reel, stills Reel, roundup tray or quick post (agelane.lane: 6, 3 and '
                        '1 h left; the assets station: footage of the exact game, two or more official stills)',
              'fixes': 'the lane',
              'fallback': 'quick post with the official image'},
    'template': {'checks': 'type and template from the story kind (storykind.report: numbers, people, list, debate, '
                           'trailer, reviewscores, edition), the skin by genre',
                 'fixes': 'kind, template, skin',
                 'fallback': 'trailer'},
    'brief': {'checks': 'the four-line brief (hook, why now, what it means here, payoff), spoken 2 to 3 sentences, the '
                        'hook names the game, verb first and tense, house words, no em dash, every line opens Arabic, '
                        'x, threads and instagram texts present',
              'fixes': 'the words (the grammar stage runs again on what changed)',
              'fallback': 'the plain headline as the hook'},
    'facts': {'checks': 'label on the ladder never louder than the source (رسمي needs a primary; تقرير names the outlet '
                        'and says the company has not confirmed), first_report_at with two places searched, dates and '
                        'prices from the primary, the company named for its own numbers',
              'fixes': 'the label, the attribution line, the first report',
              'fallback': 'تقرير with the outlet named; a wrong fact is the only stop (hard stop)'},
    'picture': {'checks': 'official pictures only (publisher, platform, store, press wire, the game\'s own Steam app), '
                          'the exact game, the new item\'s own art for DLC and updates, no outlet picture, no repeat '
                          'cover art within 24 h',
                'fixes': 'the footage or still source',
                'fallback': 'official stills, then key art, then the quick post\'s image'},
}


def now():
    return dt.datetime.now(UTC)


def iso(t):
    return t.astimezone(UTC).strftime('%Y-%m-%dT%H:%M:%SZ')


def _load(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def _jsonl(p):
    out = []
    try:
        for l in open(p, encoding='utf-8'):
            if l.strip():
                try:
                    out.append(json.loads(l))
                except ValueError:
                    pass
    except OSError:
        pass
    return out


# ------------------------------------------------------------------------------------------------ the station log
def log(station, story, result, what='', at=None, root=ROOT, kind=None):
    if station not in STATIONS:
        raise ValueError(f'station must be one of {STATIONS}')
    if result not in RESULTS:
        raise ValueError(f'result must be one of {RESULTS}')
    if re.search(r'\bdropped\b', str(what), re.I) and not any(h in str(what).lower() for h in HARD):
        what = re.sub(r'\bdropped\b', 'stopped', str(what), flags=re.I)     # "dropped" only beside a hard stop
    d = os.path.join(root, 'newsroom', 'stations')
    os.makedirs(d, exist_ok=True)
    row = {'at': at or iso(now()), 'story': story, 'result': result, 'what': str(what)[:300]}
    with open(os.path.join(d, station + '.jsonl'), 'a', encoding='utf-8') as f:
        f.write(json.dumps(row, ensure_ascii=False) + '\n')
    if station == 'publish_check' and result == 'pass':    # the Release station closes the record in this step
        try:
            import storyrecords as SR
            k = kind or ('story' if re.search(r'\bstory\b', str(what), re.I) and 'quick' not in str(what).lower()
                         else 'quick' if 'quick' in str(what).lower() else 'reel')
            SR.release(story, k, at=row['at'], root=root)
        except Exception as e:                         # noqa: BLE001  a record write never stops the station log
            print(f'keysless: story record not written: {e}', file=sys.stderr)
    return row


def events(root=ROOT):
    """(station, at, story, result, what) for every logged record; read by stationstatus."""
    out = []
    for p in glob.glob(os.path.join(root, 'newsroom', 'stations', '*.jsonl')):
        st = os.path.basename(p)[:-6]
        for r in _jsonl(p):
            out.append((st, r.get('at'), r.get('story', ''), r.get('result'), r.get('what', '')))
    return out


# ------------------------------------------------------------------------------------------------ part 1: backlog
def _qc_files(root):
    local = glob.glob(os.path.join(root, 'cards', '20*', '*-qc.json'))
    if local:
        return [(p, lambda p=p: _load(p, {})) for p in local]
    try:                                               # a sparse checkout without cards/: read them from main
        names = subprocess.run(['git', '-C', root, 'ls-tree', '-r', '--name-only', 'origin/main', 'cards/'],
                               capture_output=True, text=True, timeout=60).stdout.split()
    except Exception:                                  # noqa: BLE001
        return []

    def read(n):
        try:
            return json.loads(subprocess.run(['git', '-C', root, 'show', 'origin/main:' + n], capture_output=True,
                                             text=True, timeout=60).stdout)
        except Exception:                              # noqa: BLE001
            return {}
    return [(n, lambda n=n: read(n)) for n in names if n.endswith('-qc.json')]


def backlog(hours=72, root=ROOT, t=None):
    t = t or now()
    since = iso(t - dt.timedelta(hours=hours))
    sp = _jsonl(os.path.join(root, 'newsroom', 'serverpost.jsonl'))
    done = {r.get('story') for r in sp if r.get('state') in ('scheduled', 'published')} | \
        {r.get('base') for r in sp if r.get('state') in ('scheduled', 'published')}
    quick = {r.get('story') for r in _jsonl(os.path.join(root, 'newsroom', 'quickpost.jsonl'))
             if r.get('state') in ('scheduled', 'published', 'ready')}
    rows = []
    for path, read in _qc_files(root):
        name = os.path.basename(path)[:-8]
        stamp = re.search(r'(\d{4}-\d{2})', path)
        if stamp and stamp.group(1) < since[:7]:
            continue
        q = read() or {}
        if q.get('verdict') != 'pass' or str(q.get('at', '')) < since:
            continue
        name = q.get('name') or name
        job = _load(os.path.join(root, 'jobs', 'done', name + '.json'), {}) or {}
        sid = job.get('story') or name
        if name in done or sid in done:
            continue
        story = _load(os.path.join(root, 'newsroom', 'stories', f'{sid}.json'), {}) or {}
        status = str(story.get('status') or '')
        note = ''
        if re.search(r'dropped|held|pulled|parked', status, re.I):
            note = 'decided earlier: ' + status[:160]
        elif sid in quick:
            note = 'a quick post went out for this story (the Reel goes to Instagram, X and Threads only if the quick '\
                   'post is under 24 h old; else Instagram only, split by platform)'
        elif job.get('post_kind') == 'evergreen' or job.get('kind') == 'evergreen':
            note = 'evergreen bank piece: scheduled on its own date (newsroom/evergreen.md)'
        rows.append({'render_at': q.get('at'), 'name': name, 'story': sid, 'game': job.get('game') or story.get('game'),
                     'out': job.get('out') or q.get('out'), 'note': note})
    return sorted(rows, key=lambda r: r['render_at'] or '')


def ready(root=ROOT, t=None, hours=48):
    """"Ready" is not a finished state (Mohammad, 14 Dec 2026, after nothing published from 13:46 Dubai while Reels sat
    ready): every Reel whose latest schedule-ledger row is "ready" (no later scheduled, published, held or duplicate row
    for the same file), with when it first became ready. Every run and every waiting-clock pass submits these first."""
    t = t or now()
    since = iso(t - dt.timedelta(hours=hours))
    last, first, done_story = {}, {}, {}
    for r in _jsonl(os.path.join(root, 'newsroom', 'serverpost.jsonl')):
        key = r.get('out') or r.get('base') or r.get('story')
        if not key or str(r.get('at', '')) < since:
            continue
        st = r.get('state')
        if st == 'ready':
            if last.get(key, {}).get('state') != 'ready':
                first[key] = r.get('at')
        last[key] = r
        if st in ('scheduled', 'published', 'held', 'duplicate') and r.get('story'):
            done_story[r['story']] = max(done_story.get(r['story'], ''), str(r.get('at', '')))
    out = []
    for key, r in last.items():
        if r.get('state') != 'ready':
            continue
        # a later version of the same story scheduled, published or held settles the older version's ready row
        if r.get('story') and done_story.get(r['story'], '') > str(r.get('at', '')):
            continue
        f = first.get(key) or r.get('at')
        try:
            age = (t - dt.datetime.fromisoformat(str(f).replace('Z', '+00:00'))).total_seconds() / 60.0
        except ValueError:
            age = 0.0
        out.append({'story': r.get('story'), 'base': r.get('base'), 'out': r.get('out'), 'slot': r.get('slot'),
                    'ready_since': f, 'minutes': round(age, 1), 'labels': r.get('labels')})
    return sorted(out, key=lambda x: x['ready_since'] or '')


# ------------------------------------------------------------------------------------------------ part 4: judges
def _subject(ref, root=ROOT):
    if os.path.exists(ref):
        return _load(ref, {}) or {}, os.path.basename(ref)[:-5]
    for p in (os.path.join(root, 'newsroom', 'stories', ref + '.json'), os.path.join(root, 'newsroom', 'slips', ref + '.json')):
        d = _load(p, None)
        if isinstance(d, dict):
            return d, ref
    return {}, ref


def judge(ref, t=None, net=False, root=ROOT):
    sys.path.insert(0, HERE)
    t = t or now()
    s, sid = _subject(ref, root)
    tx = s.get('texts') or {k: s.get(k) for k in ('instagram', 'x', 'threads') if s.get(k)}
    out = {}
    try:
        import station_date as SD
        big = SD.is_big(s)
    except Exception:                                  # noqa: BLE001
        big = bool(s.get('big'))
    import agelane as AL
    seen = s.get('first_seen')
    if not seen:
        try:
            import slip as SL
            seen = SL.first_seen(sid, root)
        except Exception:                              # noqa: BLE001
            seen = None
    sp = _jsonl(os.path.join(root, 'newsroom', 'serverpost.jsonl'))
    built = str(s.get('status')) in ('built', 'published', 'scheduled') or \
        any(r.get('story') == sid and r.get('state') in ('ready', 'scheduled', 'published') for r in sp) or \
        any(r.get('story') == sid for r in _jsonl(os.path.join(root, 'newsroom', 'quickpost.jsonl')))
    lane = AL.lane(s.get('first_report_at'), t, seen=seen or s.get('first_report_at'), built=built)
    left = lane.get('left')
    out['score'] = {'result': 'pass', 'what': f'{"Big" if big else "Small"}, tier {s.get("tier", (s.get("slip") or {}).get("tier", "?"))}'
                    + (f', {left:.1f} h left' if isinstance(left, (int, float)) else ', no first report (evergreen or own piece)')}
    out['route'] = {'result': 'pass' if lane['lane'] == 'reel' else 'fallback',
                    'what': lane['lane'] + (': ' + lane['reason'] if lane.get('reason') else '')}
    try:
        import storykind as SK
        r = SK.report(dict(s, kind=s.get('kind_news') or s.get('kind')))
        tpl = s.get('template')
        out['template'] = {'result': 'pass' if not tpl or tpl == r['template'] or r['class'] == 'trailer' else 'fixed',
                           'what': f'class {r["class"]} -> {r["template"]} ({r["why"]}); skin {r["skin"]}'
                                   + (f'; the story says {tpl}' if tpl and tpl != r['template'] else '')}
    except Exception as e:                             # noqa: BLE001
        out['template'] = {'result': 'fallback', 'what': f'trailer (classifier: {type(e).__name__})'}
    spoken = str(s.get('spoken') or '')
    n = len([x for x in re.split(r'[.!؟?]\s', spoken) if x.strip()]) if spoken else 0
    miss = [k for k in ('instagram', 'x', 'threads') if not tx.get(k)]
    bad = []
    for k, v in list(tx.items()) + [('spoken', spoken)]:
        if '—' in str(v):
            bad.append(f'{k}: em dash')
        if re.search(r'(^|\n)[A-Za-z0-9(]', str(v)):
            bad.append(f'{k}: a line opens on a Latin word, digit or bracket')
        if re.search(r'لم نجد|نعتذر', str(v)):
            bad.append(f'{k}: first person or an apology')
    out['brief'] = {'result': 'pass' if not (miss or bad or (spoken and not 2 <= n <= 3)) else 'fixed',
                    'what': '; '.join(([f'missing texts: {", ".join(miss)}'] if miss else []) + bad +
                                      ([f'spoken has {n} sentences (2 to 3)'] if spoken and not 2 <= n <= 3 else []))
                            or 'texts present, no em dash, Arabic first, spoken 2 to 3 sentences'}
    label = s.get('label') or s.get('chip')
    srcs = s.get('sources') or []
    prim = any(isinstance(x, dict) and x.get('role') == 'primary' for x in srcs)
    fb = []
    if label == 'رسمي' and srcs and not prim:
        fb.append('رسمي with no primary among the sources: تقرير with the outlet named')
    import certainty as CT
    if (label == 'تقرير' or (CT.on() and label in CT.FACT_LABELS and CT.derive(s) == 'reported')) and not re.search(r'لم تؤكد|لم يؤكد', json.dumps(tx, ensure_ascii=False)):
        fb.append('تقرير without «لم تؤكد [الشركة] الخبر بعد» in the texts')
    if s.get('first_report_at') is None and s.get('kind') != 'evergreen' and s.get('post_kind') != 'evergreen':
        fb.append('no first_report_at')
    out['facts'] = {'result': 'pass' if not fb else 'fixed', 'what': '; '.join(fb) or f'label {label}, sources {len(srcs)}'}
    if net:
        img = AL.official_image(dict(s, footage=s.get('footage_source') or s.get('footage')))
        out['picture'] = {'result': 'pass' if img else 'fallback', 'what': f'official image: {img}' if img else
                          'no official image found by the tools: the desk finds the publisher\'s own'}
    else:
        out['picture'] = {'result': 'pass', 'what': 'not read (run with --net for the official image check)'}
    return {'story': sid, 'stations': out}


def main(argv):
    if argv[:1] == ['backlog']:
        rows = backlog()
        for r in rows:
            print(f"{r['render_at']}  {r['name']}  story {r['story']}  game {r['game']}" + (f"  NOTE: {r['note']}" if r['note'] else ''))
        print(f'{len(rows)} rendered, not recorded as scheduled')
        if '--json' in argv:
            json.dump(rows, open(argv[argv.index('--json') + 1], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        return 0
    if argv[:1] == ['ready']:
        rows = ready()
        for r in rows:
            print(f"READY {r['minutes']:6.1f} min  {r['story']}  {r['out']}  (slot in the record {r['slot']})")
        print(f'{len(rows)} ready, waiting for a submit: submit each now (Instagram, X, Threads), then '
              '`serverpost.py scheduled <story> --slot <ISO>`, or a "held" row in newsroom/serverpost.jsonl with the reason')
        return 0
    if argv[:1] == ['log'] and len(argv) >= 4:
        kind = argv[argv.index('--kind') + 1] if '--kind' in argv else None
        pos = [a for i, a in enumerate(argv) if a != '--kind' and (i == 0 or argv[i - 1] != '--kind')]
        print(json.dumps(log(pos[1], pos[2], pos[3], pos[4] if len(pos) > 4 else '', kind=kind), ensure_ascii=False))
        return 0
    if argv[:1] == ['judge'] and len(argv) >= 2:
        r = judge(argv[1], net='--net' in argv)
        for k, v in r['stations'].items():
            print(f"{k:9} {v['result']:8} {v['what']}")
        return 0
    print(__doc__)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
