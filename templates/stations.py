"""The factory line's record (Mohammad, 11 Dec 2026, Weekend rollout Block 1, A1 and A4).

Each queue works like a factory line: a station checks its point, fixes it itself, records it and hands the story
forward. Nothing is sent back to the start. This module is the shared record and the switches; the stations
themselves live where their work is (assets in render_job/exactgame, text fit in textfit, duplicate in
publercheck, date in slip/slipwatch, sound in render_job).

A1. One record per story, carried through the line. For each station: "pass", "fixed: what" or
    "fallback: why", with the time (UTC ISO). Written to the story file under "stations" and shown on the
    dashboard row (collection "stories", field "stations", the one-line form from `line()`).
A4. Daily count by cause: stories stopped that Dubai day, by station and by reason, against the 10 Dec baseline
    (16 stopped in the records: 13 dropped, 3 held; old 2, wrong asset 7, text fit 0, duplicate 2,
    other 5; Mohammad, 12 Dec 2026, replacing the project doc's 24). Written to newsroom/stopcount/<date>.json;
    the dashboard row "stopcount-<date>" and the morning digest read it.

Switches: ops/cadence.json "stations": {"assets": false, ...}. A station is off until its replay passes
(ops/replay-set.json, `python3 ops/replay/run.py <station>`). `enabled()` reads the switch; nothing here stops a
story.

CLI:
  stations.py record <story id|path> <station> <pass|fixed|fallback> [what]
  stations.py show <story id|path>
  stations.py count [YYYY-MM-DD] [--write] [--dash <dir of exported dashboard rows>]  (Dubai day; default today)
  stations.py switches
"""
import datetime
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STORIES = os.path.join(ROOT, 'newsroom', 'stories')
CADENCE = os.path.join(ROOT, 'ops', 'cadence.json')
STOPCOUNT = os.path.join(ROOT, 'newsroom', 'stopcount')
DUBAI = datetime.timezone(datetime.timedelta(hours=4))

STATIONS = ('assets', 'text_fit', 'duplicate', 'date', 'sound')
RESULTS = ('pass', 'fixed', 'fallback')
# the dashboard's reason codes (Mohammad, 10 Dec 2026)
REASONS = ('old', 'overlap', 'unverified', 'language', 'credit', 'cover', 'footage', 'detail', 'render', 'hold',
           'other')
# which station a stop reason belongs to (A4: by station and reason)
REASON_STATION = {'old': 'date', 'overlap': 'duplicate', 'footage': 'assets', 'cover': 'assets',
                  'credit': 'text_fit', 'language': 'text_fit', 'render': 'render', 'unverified': 'source',
                  'detail': 'editor', 'hold': 'editor', 'other': 'other'}
# 10 Dec 2026, the baseline: the 16 stopped stories in our records (Mohammad, 12 Dec 2026)
BASELINE = {'date': '2026-12-10', 'dropped': 13, 'held': 3, 'stopped': 16,
            'by_cause': {'old': 2, 'wrong asset': 7, 'text fit': 0, 'duplicate': 2},
            'note': 'the 16 stopped stories of 10 Dec in our records (Mohammad, 12 Dec 2026: use 16, not the 24 of the '
                    'project doc); other 5 (render 3, unverified 2)'}
# the order's causes, mapped onto the reason codes so a day compares with the baseline
CAUSE_OF = {'old': 'old', 'footage': 'wrong asset', 'cover': 'wrong asset', 'credit': 'text fit',
            'language': 'text fit', 'overlap': 'duplicate'}


def now_iso():
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def _load(path, default=None):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _dump(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write('\n')


def story_path(story):
    """A story id (YYYY-MM-DD-slug), a bare slug (newest dated match) or a path."""
    if story.endswith('.json') and os.path.exists(story):
        return story
    p = os.path.join(STORIES, story + '.json')
    if os.path.exists(p):
        return p
    hits = sorted(glob.glob(os.path.join(STORIES, '*-' + story + '.json')))
    return hits[-1] if hits else p


# ---------------------------------------------------------------------------------------------------------------
# switches
# ---------------------------------------------------------------------------------------------------------------
def switches(cadence=None):
    c = cadence if cadence is not None else _load(CADENCE, {}) or {}
    s = c.get('stations') or {}
    return {k: bool(s.get(k, False)) for k in STATIONS}


def enabled(station, cadence=None):
    """True only when ops/cadence.json "stations" turns this station on (each is off until its replay passes)."""
    return switches(cadence).get(station, False)


def budget_min(station, cadence=None):
    """E3: the station's time budget in minutes (ops/cadence.json "station_budget_min"); None when unset."""
    c = cadence if cadence is not None else _load(CADENCE, {}) or {}
    v = (c.get('station_budget_min') or {}).get(station)
    return float(v) if isinstance(v, (int, float)) else None


def budgeted(station, fn, *args, minutes=None, cadence=None, **kw):
    """E3 (Mohammad, 11 Dec 2026): run one station's work inside its time budget. Returns (value, late, seconds):
    late True when the budget ran out first, and the caller takes its fallback and hands the story on (the work is
    left to finish in a daemon thread whose result is ignored, so give it a copy of anything it changes). An error in
    the work is raised to the caller as before. No budget set: the work runs as it always did."""
    import threading
    import time
    b = minutes if minutes is not None else budget_min(station, cadence)
    t0 = time.monotonic()
    if not b or b <= 0:
        return fn(*args, **kw), False, time.monotonic() - t0
    box = {}

    def work():
        try:
            box['value'] = fn(*args, **kw)
        except BaseException as e:             # noqa: BLE001  handed to the caller
            box['error'] = e
    th = threading.Thread(target=work, name='station-' + station, daemon=True)
    th.start()
    th.join(b * 60)
    secs = time.monotonic() - t0
    if th.is_alive():
        return None, True, secs
    if 'error' in box:
        raise box['error']
    return box.get('value'), False, secs


# ---------------------------------------------------------------------------------------------------------------
# A1: the record
# ---------------------------------------------------------------------------------------------------------------
def entry(result, what='', at=None):
    if result not in RESULTS:
        raise ValueError('result must be one of %s' % (RESULTS,))
    e = {'result': result, 'at': at or now_iso()}
    if what:
        e['what'] = str(what)[:240]
    return e


def stamp(story_obj, station, result, what='', at=None):
    """Write one station's outcome into a story dict (in place) and return it. The latest outcome per station is
    kept under "stations"; every outcome is also appended to "stations_log" so a second pass is not lost."""
    if station not in STATIONS:
        raise ValueError('station must be one of %s' % (STATIONS,))
    e = entry(result, what, at)
    st = story_obj.setdefault('stations', {})
    if not isinstance(st, dict):
        st = story_obj['stations'] = {}
    st[station] = e
    log = story_obj.setdefault('stations_log', [])
    log.append(dict(e, station=station))
    del log[:-40]
    return story_obj


def record(story, station, result, what='', at=None):
    """Stamp the story file on disk. A missing story file is created with only its id, so a station never fails
    for want of one. Returns the dashboard line."""
    p = story_path(story)
    d = _load(p, None)
    if not isinstance(d, dict):
        d = {'id': os.path.basename(p)[:-5]}
    stamp(d, station, result, what, at)
    _dump(p, d)
    return line(d)


def text(e):
    if not isinstance(e, dict):
        return ''
    r = e.get('result', '')
    return '%s: %s' % (r, e['what']) if e.get('what') and r != 'pass' else r


def line(story_obj):
    """The dashboard field "stations": one short line, the stations in line order, e.g.
    'assets fixed: key art from the store page · text_fit pass · duplicate pass'."""
    st = (story_obj or {}).get('stations') or {}
    parts = ['%s %s' % (k, text(st[k])) for k in STATIONS if k in st]
    return ' · '.join(parts)[:480]


# ---------------------------------------------------------------------------------------------------------------
# A4: daily count by cause
# ---------------------------------------------------------------------------------------------------------------
def _reason_of(d):
    """(state, reason) for a stopped story, else (None, None). Reads the drop and hold records the desks write:
    "dropped" / "held" {reason}, "reel_dropped" (a Reel stopped while a quick post went out counts as a Reel stop),
    status, and a station fallback that ended the story."""
    status = str(d.get('status') or '').lower()
    for key, state in (('dropped', 'dropped'), ('held', 'held')):
        v = d.get(key)
        if isinstance(v, dict) and v.get('reason'):
            return state, str(v['reason'])
    if status in ('dropped', 'held'):
        drop = d.get('drop') if isinstance(d.get('drop'), dict) else {}
        r = d.get('reason') or drop.get('reason')
        return status, str(r or 'other')
    rd = d.get('reel_dropped')
    if isinstance(rd, dict) and rd.get('reason') and not d.get('quick_post'):
        return 'dropped', str(rd['reason'])
    return None, None


def _day_of(d, path):
    m = re.match(r'(\d{4}-\d{2}-\d{2})-', os.path.basename(path))
    return m.group(1) if m else None


def dash_rows(dash_dir):
    """Rows exported from the dashboard (ArtifactData query with out_dir): {story id: (state, reason)} for the
    dropped and held rows. The dashboard is where the desks write reason codes, so it is read with the files."""
    out = {}
    for p in glob.glob(os.path.join(dash_dir or '', '**', '*.json'), recursive=True):
        r = _load(p, {}) or {}
        d = r.get('data', r) if isinstance(r, dict) else {}
        sid = r.get('id') or os.path.basename(p)[:-5]
        st = str(d.get('state') or d.get('status') or '').lower()
        if st in ('dropped', 'held'):
            reason = str(d.get('reason') or 'other')
            out[sid] = (st, reason if reason in REASONS else 'other')
    return out


def count(day=None, stories_dir=None, slipwatch=None, dash=None):
    """Stories stopped on a Dubai day (story id date), by station and reason, against the 10 Dec baseline."""
    day = day or datetime.datetime.now(DUBAI).strftime('%Y-%m-%d')
    sd = stories_dir or STORIES
    seen = {}
    for p in sorted(glob.glob(os.path.join(sd, day + '-*.json'))):
        d = _load(p, {}) or {}
        state, reason = _reason_of(d)
        if state:
            seen[os.path.basename(p)[:-5]] = (state, reason if reason in REASONS else 'other')
    sw = slipwatch if slipwatch is not None else _load(os.path.join(ROOT, 'newsroom', 'slipwatch.json'), {}) or {}
    for sid, v in sw.items():
        if not sid.startswith(day) or sid in seen or not isinstance(v, dict):
            continue
        if v.get('state') in ('dropped', 'held', 'expired'):
            note = str(v.get('note') or '')
            r = note.split(':', 1)[0].strip().lower() if ':' in note else ('old' if v.get('state') == 'expired' else 'other')
            seen[sid] = ('held' if v.get('state') == 'held' else 'dropped', r if r in REASONS else 'other')
    for sid, v in (dash or {}).items():
        if sid.startswith(day):
            seen[sid] = v                      # the dashboard's reason code wins over a file's guess
    by_reason, by_station, by_cause = {}, {}, {}
    for state, reason in seen.values():
        by_reason[reason] = by_reason.get(reason, 0) + 1
        s = REASON_STATION.get(reason, 'other')
        by_station[s] = by_station.get(s, 0) + 1
        c = CAUSE_OF.get(reason, 'other')
        by_cause[c] = by_cause.get(c, 0) + 1
    out = {'date': day, 'at': now_iso(),
           'stopped': len(seen), 'dropped': sum(1 for s, _ in seen.values() if s == 'dropped'),
           'held': sum(1 for s, _ in seen.values() if s == 'held'),
           'by_reason': dict(sorted(by_reason.items(), key=lambda kv: -kv[1])),
           'by_station': dict(sorted(by_station.items(), key=lambda kv: -kv[1])),
           'by_cause': dict(sorted(by_cause.items(), key=lambda kv: -kv[1])),
           'baseline': BASELINE,
           'stories': {k: {'state': s, 'reason': r} for k, (s, r) in sorted(seen.items())}}
    out['line'] = summary_line(out)
    return out


def summary_line(c):
    b = BASELINE['by_cause']
    causes = ', '.join('%s %d (10 Dec %d)' % (k, c['by_cause'].get(k, 0), b[k]) for k in b)
    other = c['by_cause'].get('other', 0)
    return ('stopped %d (dropped %d, held %d) against 10 Dec %d: %s%s'
            % (c['stopped'], c['dropped'], c['held'], BASELINE['stopped'], causes,
               ', other %d' % other if other else ''))


def write_count(c):
    p = os.path.join(STOPCOUNT, c['date'] + '.json')
    _dump(p, c)
    return p


def main(argv):
    if not argv or argv[0] in ('-h', '--help'):
        print(__doc__)
        return 0
    cmd = argv[0]
    if cmd == 'record' and len(argv) >= 4:
        print(record(argv[1], argv[2], argv[3], ' '.join(argv[4:])))
        return 0
    if cmd == 'show' and len(argv) >= 2:
        d = _load(story_path(argv[1]), {}) or {}
        print(line(d) or 'no station record')
        return 0
    if cmd == 'count':
        day = next((a for a in argv[1:] if re.match(r'\d{4}-\d{2}-\d{2}$', a)), None)
        dd = argv[argv.index('--dash') + 1] if '--dash' in argv else None
        c = count(day, dash=dash_rows(dd) if dd else None)
        print(c['line'])
        if '--write' in argv:
            print(write_count(c))
        return 0
    if cmd == 'switches':
        print(json.dumps(switches(), indent=1))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
