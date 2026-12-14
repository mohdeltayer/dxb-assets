#!/usr/bin/env python3
"""The waiting clock (advisor order, 14 Dec 2026, recorded on the in-force card).

A story waiting more than 20 minutes for any station is passed forward by the server. Waiting means the story sits in a
station's queue and nobody has started it; a story a station is working on is not waiting.

  The line's worker stations (date, duplicate, assets, text_fit, sound): the station is recorded "fallback: passed
  forward by the server, waited N min" and the story goes to the next station as it came.
  The started-and-polled stations (template = the slip build, build = the render, schedule): the line starts the story
  past its capacity; a build passed forward goes out on lane auto, so it may overflow to the GitHub runner.
  The chat-run stations (score, route, template, brief, facts, picture: keysless.JUDGES): a story built more than 20
  minutes ago with no record at that station passes on defaults, recorded "passed on default: ...":
    score     Small
    route     the lane its hours left give (agelane)
    template  the standard template for its type (storykind)
    brief     the plain headline as the hook
    picture   the first verified official picture in its footage
  Facts stays strict: it never passes on a default. A story waiting there stays red on the station board until the
  session decides it (a wrong fact is a hard stop).

The station board (templates/stationstatus.py) shows each station's longest wait and turns it red past 20 minutes.

Switch: ops/cadence.json "line_wait_clock" (true or false); the limit "line_wait_min" (20). Off, nothing is passed
forward; the board still shows the waits.

  python3 templates/waitclock.py run        pass forward what has waited too long (every session run does this first)
  python3 templates/waitclock.py status     the longest wait per station, one line each

Unchanged: the four hard stops, nothing dropped, the body layout of 1 and 7 Dec, official pictures only.
"""
import datetime as dt
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
UTC = dt.timezone.utc
CADENCE = os.path.join(ROOT, 'ops', 'cadence.json')
CHAT = ('score', 'route', 'template', 'brief', 'facts', 'picture')
STRICT = ('facts',)
LOCAL = ('date', 'duplicate', 'assets', 'text_fit', 'sound')
EXTERNAL = ('template', 'build', 'schedule')
WINDOW_H = 24                     # chat stations: only stories built in the last 24 hours


def _load(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except Exception:                                   # noqa: BLE001
        return d


def _t(s):
    if not s:
        return None
    try:
        t = dt.datetime.fromisoformat(str(s).replace('Z', '+00:00'))
        return t if t.tzinfo else t.replace(tzinfo=UTC)
    except ValueError:
        return None


def _iso(t):
    return t.astimezone(UTC).strftime('%Y-%m-%dT%H:%M:%SZ')


def cadence(root=ROOT):
    return _load(os.path.join(root, 'ops', 'cadence.json'), {}) or {}


def enabled(c=None, root=ROOT):
    c = cadence(root) if c is None else c
    return bool(c.get('line_wait_clock', False))


def limit_min(c=None, root=ROOT):
    c = cadence(root) if c is None else c
    try:
        return float(c.get('line_wait_min', 20))
    except (TypeError, ValueError):
        return 20.0


def records(root=ROOT):
    out = []
    for p in glob.glob(os.path.join(root, 'newsroom', 'line', 'stories', '*.json')):
        r = _load(p)
        if isinstance(r, dict) and r.get('id'):
            r['_path'] = p
            out.append(r)
    return out


def open_rec(rec):
    return not rec.get('finished_at') and not rec.get('stopped')


def queue_since(rec, station):
    """When the story reached this station's queue: the last station it finished, else when it entered."""
    import line as L
    done = rec.get('done') or {}
    prev = []
    for step in L.FLOW:
        names = step if isinstance(step, tuple) else (step,)
        if station in names:
            break
        prev.extend(n for n in names if n in done)
    ts = [_t(done[n].get('at')) for n in prev if _t(done[n].get('at'))]
    return max(ts) if ts else _t(rec.get('entered_at'))


def line_waits(now, root=ROOT):
    """[(station, minutes, story id, title)] for stories queued at a worker station and not started."""
    import line as L
    out = []
    for rec in records(root):
        if not open_rec(rec):
            continue
        for st in L.next_stations(rec):
            if st in EXTERNAL and (rec.get('inflight') or {}).get(st):
                continue
            s = queue_since(rec, st)
            if s:
                out.append((st, (now - s).total_seconds() / 60.0, rec['id'], str(rec.get('title') or rec['id'])))
    return out


def judged(root=ROOT):
    """{(station, story id)} with any record in the station log or the story file's stations_log."""
    seen = set()
    for p in glob.glob(os.path.join(root, 'newsroom', 'stations', '*.jsonl')):
        st = os.path.basename(p)[:-6]
        try:
            for ln in open(p, encoding='utf-8'):
                try:
                    r = json.loads(ln)
                except ValueError:
                    continue
                if r.get('story'):
                    seen.add((st, r['story']))
        except OSError:
            pass
    return seen


def chat_waits(now, root=ROOT):
    """[(station, minutes, story id, title)] for line stories built in the last 24 h with no record at a chat-run
    station. "Built" is the slip build (the line's template step); the wait counts from then."""
    seen = judged(root)
    out = []
    for rec in records(root):
        if not open_rec(rec):                           # scheduled, finished or stopped: nothing waits any more
            continue
        b = _t(((rec.get('done') or {}).get('template') or {}).get('at'))
        if not b or now - b > dt.timedelta(hours=WINDOW_H):
            continue
        story = _load(os.path.join(root, 'newsroom', 'stories', rec['id'] + '.json'), {}) or {}
        logged = {e.get('station') for e in story.get('stations_log') or [] if isinstance(e, dict)}
        for st in CHAT:
            if (st, rec['id']) in seen or st in logged:
                continue
            out.append((st, (now - b).total_seconds() / 60.0, rec['id'], str(rec.get('title') or rec['id'])))
    return out


def ready_waits(now, root=ROOT):
    """[("schedule", minutes, story id, title)] for Reels whose latest schedule row is "ready" (Mohammad, 14 Dec 2026:
    "ready" is not a finished state; past the limit the Schedule station turns red)."""
    try:
        import keysless as KL
        rows = KL.ready(root=root, t=now)
    except Exception:                                   # noqa: BLE001
        return []
    return [('schedule', r['minutes'], r['story'] or r['base'], str(r['story'] or r['base'])) for r in rows]


def longest(now=None, root=ROOT):
    """{station: {"min", "story"}}: the longest wait at each station now."""
    now = now or dt.datetime.now(UTC)
    best = {}
    for st, m, sid, title in line_waits(now, root) + chat_waits(now, root) + ready_waits(now, root):
        if st not in best or m > best[st]['min']:
            best[st] = {'min': round(m, 1), 'story': title.replace('\n', ' ')[:90], 'id': sid}
    return best


def default_for(station, sid, root=ROOT):
    story = _load(os.path.join(root, 'newsroom', 'stories', sid + '.json'), {}) or {}
    if station == 'score':
        return 'Small'
    if station == 'route':
        try:
            import keysless as KL
            return 'the lane its hours left give: ' + KL.judge(sid, root=root)['stations']['route']['what']
        except Exception as e:                          # noqa: BLE001
            return 'Reel (route not read: %s)' % type(e).__name__
    if station == 'template':
        try:
            import storykind as SK
            r = SK.report(dict(story, kind=story.get('kind_news') or story.get('kind')))
            return 'the standard template for its type: %s (%s)' % (r['template'], r['class'])
        except Exception:                               # noqa: BLE001
            return 'the standard template for its type: trailer'
    if station == 'brief':
        h = str(story.get('headline') or story.get('title') or '').replace('\n', ' ')
        return 'the plain headline as the hook' + (': «%s»' % h if h else '')
    if station == 'picture':
        foot = story.get('footage') or []
        first = None
        for f in foot if isinstance(foot, list) else []:
            if isinstance(f, dict) and (f.get('url') or f.get('steam') or f.get('repo')):
                first = f.get('file') or f.get('url')
                break
        if not first and isinstance(foot, str):
            first = foot
        return 'the first verified official picture: %s' % (first or 'the story\'s official footage')
    return ''


def pass_forward(now=None, root=ROOT, log=print, dry=False):
    """Pass what has waited too long. Returns the rows written: (station, story id, what)."""
    now = now or dt.datetime.now(UTC)
    c = cadence(root)
    if not enabled(c):
        log('waitclock: off (ops/cadence.json "line_wait_clock": false); nothing passed')
        return []
    lim = limit_min(c)
    rows = []
    import keysless as KL
    for st, m, sid, title in ready_waits(now, root):   # first, every pass: the Reels waiting for a submit
        log('waitclock: READY %s for %d min: submit it now on Instagram, X and Threads%s' %
            (sid, m, ' (Schedule is red)' if m > lim else ''))
    for st, m, sid, title in chat_waits(now, root):
        if m <= lim or st in STRICT:
            continue
        what = 'passed on default: %s (waited %d min)' % (default_for(st, sid, root), m)
        rows.append((st, sid, what))
        if not dry:
            KL.log(st, sid, 'fallback', what, root=root)
    for st, m, sid, title in line_waits(now, root):
        if m <= lim or st not in LOCAL:
            continue                                    # started-and-polled stations: the line starts them past capacity
        p = os.path.join(root, 'newsroom', 'line', 'stories', sid + '.json')
        rec = _load(p, {}) or {}
        if not open_rec(rec) or st in (rec.get('done') or {}):
            continue
        what = 'passed forward by the server: waited %d min (wait clock)' % m
        rec.setdefault('done', {})[st] = {'result': 'fallback', 'note': what, 'at': _iso(now), 'secs': 0.0}
        rows.append((st, sid, what))
        if not dry:
            with open(p, 'w', encoding='utf-8') as f:
                json.dump(rec, f, ensure_ascii=False, indent=1)
            KL.log(st, sid, 'fallback', what, root=root) if st in KL.STATIONS else None
    for st, sid, what in rows:
        log('waitclock: %s %s: %s' % (st, sid, what))
    if not rows:
        log('waitclock: nothing waiting over %g min' % lim)
    return rows


def main(argv):
    if argv[:1] == ['run']:
        pass_forward(dry='--dry' in argv)
        return 0
    if argv[:1] == ['status']:
        lim = limit_min()
        for st, v in sorted(longest().items(), key=lambda kv: -kv[1]['min']):
            print('%-14s %6.1f min%s  %s' % (st, v['min'], '  RED' if v['min'] > lim else '', v['story']))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
