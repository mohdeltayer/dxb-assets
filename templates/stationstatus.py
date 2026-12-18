#!/usr/bin/env python3
"""Station status for the inbox page's Stations section (Mohammad, 12 Dec 2026, order "Stations: work as a continuous
line, and show their status", part 2).

One document per station of the line, in the collection "stations" of the inbox page, document id = the station's key.
The server cannot write the page; this script builds the documents from the records the server keeps, and a session
writes them to the page (ArtifactData batch, file_path from `--out`). Fields per station:

  name, order, on, state ("working" or "idle"), story and since (working), last_story, last_result ("passed",
  "fixed", "fallback"), last_note, last_at, today {done, pass, fixed, fallback} since 00:00 Dubai, waiting,
  budget_min, updated_at.

Sources, in order of trust:
  1. newsroom/line/state.json, written by the continuous line (part 1, switch ops/cadence.json "line") when it runs:
     {"<key>": {"state", "story", "since", "queue": [story ids], "last": {"story", "result", "note", "at"}}};
  2. the story records: newsroom/stories/*.json "stations_log" (every station stamp, templates/stations.py), and the
     render's qc.json "stations" (read from the render log, 11 Dec 2026) for the stations that run inside the render;
  3. newsroom/slipwatch.json for what waits at the door and at the build.

Every station of the planned line is listed, built or not; a station not built yet is "on": false. No tokens, ids or
keys: story titles and short notes only.

    python3 templates/stationstatus.py [--out FILE] [--now ISO]     prints or writes {"docs": {key: fields}}
"""
import datetime as dt
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DUBAI = dt.timezone(dt.timedelta(hours=4))

# the whole line, in order (Mohammad, 12 Dec 2026). built: the switch in ops/cadence.json that turns it on, or a
# constant for a stage that always runs (the render, the schedule step); None for a station not built yet.
LINE = [
    ('capture', 'Capture', ('stations', 'capture')),
    ('date', 'Date and identity', ('stations', 'date')),
    ('score', 'Score', ('stations', 'score')),
    ('duplicate', 'Duplicate', ('stations', 'duplicate')),
    ('route', 'Route', ('stations', 'route')),
    ('facts', 'Facts', ('stations', 'facts')),
    ('template', 'Type and template', ('stations', 'template')),
    ('brief', 'Brief and words', ('stations', 'brief')),
    ('assets', 'Assets', ('stations', 'assets')),
    ('text_fit', 'Text fit', ('stations', 'text_fit')),
    ('picture', 'Picture', ('stations', 'picture')),
    ('sound', 'Sound', ('stations', 'sound')),
    ('build', 'Build', True),
    ('final', 'Final file', ('stations', 'final')),
    ('schedule', 'Schedule', True),
    ('publish_check', 'Publish check', ('stations', 'publish_check')),
]
RESULT = {'pass': 'passed', 'fixed': 'fixed', 'fallback': 'fallback'}


def _load(p, default=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _ts(s):
    try:
        t = dt.datetime.fromisoformat(str(s).replace('Z', '+00:00'))
        return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)
    except ValueError:
        return None


def _iso(t):
    return t.astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def switch_on(spec, cadence):
    if spec is None:
        return False
    if spec is True:
        return True
    v = cadence
    for k in spec:
        v = (v or {}).get(k) if isinstance(v, dict) else None
    return bool(v)


def _title(story_id, story):
    t = (story or {}).get('title') or ''
    if not t:
        t = str(story_id)[11:] if str(story_id)[:4].isdigit() else str(story_id)
        t = t.replace('-', ' ')
    return str(t)[:90]


def _short(note):
    note = ' '.join(str(note or '').split())
    return note if len(note) <= 120 else note[:117].rstrip() + '...'


def events(root=ROOT):
    """Every station outcome on record: (key, at, story_id, title, result, note)."""
    out = []
    for p in glob.glob(os.path.join(root, 'newsroom', 'stories', '*.json')):
        d = _load(p, {}) or {}
        sid = os.path.basename(p)[:-5]
        for e in d.get('stations_log') or []:
            at = _ts(e.get('at'))
            if at and e.get('station'):
                out.append((e['station'], at, sid, _title(sid, d), e.get('result'), e.get('what', '')))
    for p in glob.glob(os.path.join(root, 'cards', '*', '*-qc.json')):
        q = _load(p, {}) or {}
        at = _ts(q.get('at'))
        if not at:
            continue
        name = str(q.get('name') or os.path.basename(p)[:-8])
        for k, v in (q.get('stations') or {}).items():
            if isinstance(v, dict):
                out.append((k, at, name, name.replace('-', ' ')[:90], v.get('result'), v.get('what', '')))
        out.append(('build', at, name, name.replace('-', ' ')[:90],
                    'pass' if q.get('verdict') == 'pass' else 'fallback', 'qc ' + str(q.get('verdict'))))
    try:                                         # the station log (13 Dec 2026: capture, final, publish check, the
        sys.path.insert(0, HERE)                 # judgment stations, schedule): newsroom/stations/<station>.jsonl
        import keysless as KL
        for st, at, sid, res, what in KL.events(root):
            t = _ts(at)
            if t:
                d = _load(os.path.join(root, 'newsroom', 'stories', f'{sid}.json'), {}) or {}
                out.append((st, t, sid, _title(sid, d), res, what))
    except Exception:                            # noqa: BLE001
        pass
    return out


def build(now=None, root=ROOT):
    now = now or dt.datetime.now(dt.timezone.utc)
    cadence = _load(os.path.join(root, 'ops', 'cadence.json'), {}) or {}
    budgets = cadence.get('station_budget_min') or {}
    day0 = now.astimezone(DUBAI).replace(hour=0, minute=0, second=0, microsecond=0)
    ev = events(root)
    line = _load(os.path.join(root, 'newsroom', 'line', 'state.json'), {}) or {}
    sw = _load(os.path.join(root, 'newsroom', 'slipwatch.json'), {}) or {}
    waiting_door = sum(1 for v in sw.values() if isinstance(v, dict) and v.get('state') in ('missing', 'waiting'))
    recent = now - dt.timedelta(hours=24)
    waiting_build = sum(1 for v in sw.values() if isinstance(v, dict) and v.get('state') == 'dispatched'
                        and (_ts(v.get('dispatched_at')) or now) >= recent)
    posts = []                                 # the schedule station: serverpost.jsonl rows (ready, scheduled)
    for ln in open(os.path.join(root, 'newsroom', 'serverpost.jsonl'), encoding='utf-8') if os.path.exists(
            os.path.join(root, 'newsroom', 'serverpost.jsonl')) else []:
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        at = _ts(r.get('at'))
        if at and r.get('state') in ('ready', 'scheduled'):
            posts.append(r)
            ev.append(('schedule', at, r.get('story', ''), _title(r.get('story', ''), None),
                       'pass' if r['state'] == 'scheduled' else 'fallback',
                       ('scheduled for ' if r['state'] == 'scheduled' else 'ready, waits for a hand submit, slot ')
                       + str(r.get('slot', ''))[:16].replace('T', ' ')))
    sched = {r.get('story') for r in posts if r.get('state') == 'scheduled'}
    waiting_sched = len({r.get('story') for r in posts if r.get('state') == 'ready'
                         and (_ts(r.get('at')) or now) >= recent} - sched)
    docs = {}
    for order, (key, name, spec) in enumerate(LINE, 1):
        mine = sorted((e for e in ev if e[0] == key), key=lambda e: e[1])
        today = {'done': 0, 'pass': 0, 'fixed': 0, 'fallback': 0}
        for e in mine:
            if e[1] >= day0:
                today['done'] += 1
                if e[4] in today:
                    today[e[4]] += 1
        on = switch_on(spec, cadence)
        d = {'name': name, 'order': order, 'on': on, 'built': spec is not None,
             'status': 'not built' if spec is None else ('on' if on else 'off'), 'state': 'idle',
             'today': today, 'waiting': 0, 'budget_min': budgets.get(key), 'updated_at': _iso(now)}
        if mine:
            last = mine[-1]
            d.update({'last_story': last[3], 'last_result': RESULT.get(last[4], str(last[4] or '')),
                      'last_note': _short(last[5]), 'last_at': _iso(last[1])})
        if key == 'date':
            d['waiting'] = waiting_door
            # the age lane's moves today (13 Dec 2026): never "dropped" for age
            mv = {'moved to stills': 0, 'moved to roundup': 0, 'moved to quick': 0}
            for e in mine:
                if e[1] >= day0:
                    for k in mv:
                        if str(e[5]).startswith(k):
                            mv[k] += 1
            d['moves_today'] = mv
        if key == 'build':
            d['waiting'] = waiting_build
        if key == 'schedule':
            d['waiting'] = waiting_sched
        ls = line.get(key) if isinstance(line, dict) else None
        if isinstance(ls, dict):                  # the continuous line's own state wins when it runs
            d['waiting'] = len(ls.get('queue') or [])
            if ls.get('state') == 'working' and ls.get('story'):
                d.update({'state': 'working', 'story': str(ls['story'])[:90], 'since': ls.get('since')})
            if ls.get('state') == 'waiting' and ls.get('why'):   # kept back, with the reason (18 Dec 2026)
                d.update({'state': 'waiting', 'story': str(ls.get('story', ''))[:90], 'kept_back': _short(ls['why'])})
            la = ls.get('last') or {}
            if la.get('at'):
                d.update({'last_story': str(la.get('story', ''))[:90],
                          'last_result': RESULT.get(la.get('result'), str(la.get('result') or '')),
                          'last_note': _short(la.get('note')), 'last_at': la['at']})
        d['longest_wait_min'] = 0
        d['longest_wait_story'] = ''
        docs[key] = d
    try:                                         # the waiting clock (14 Dec 2026): the longest wait, red past 20 min
        sys.path.insert(0, HERE)
        import waitclock as WC
        lim = WC.limit_min(cadence)
        for k, v in WC.longest(now, root).items():
            if k in docs:
                docs[k]['longest_wait_min'] = v['min']
                docs[k]['longest_wait_story'] = v['story']
                docs[k]['wait_red'] = v['min'] > lim
    except Exception as e:                       # noqa: BLE001
        print('stationstatus: waitclock: %s: %s' % (type(e).__name__, e))
    return {'generated_at': _iso(now), 'docs': docs}


def main(argv):
    out, now = None, None
    if '--out' in argv:
        out = argv[argv.index('--out') + 1]
    if '--now' in argv:
        now = _ts(argv[argv.index('--now') + 1])
    res = build(now)
    if out:
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        for k, d in res['docs'].items():                    # one file per document, for ArtifactData file_path
            with open(os.path.join(os.path.dirname(os.path.abspath(out)), f'{k}.json'), 'w', encoding='utf-8') as f:
                json.dump(d, f, ensure_ascii=False)
        with open(out, 'w', encoding='utf-8') as f:
            json.dump(res, f, ensure_ascii=False, indent=1)
        print(f'stationstatus: {len(res["docs"])} stations written to {out}')
    else:
        print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
