#!/usr/bin/env python3
"""The server picks up every slip pushed to the desk and does the mechanical steps itself (Mohammad, 7 Dec 2026).

Case: Production 2 ran every hour on 7 Dec but published nothing for 14 hours. It wrote slips and never dispatched them,
and its slips had no Publer gate row and no first_report_at. Production 2's job now ends at pushing a correct slip to
dxb-queue desk/slips/<id>.json. On every keeper tick (server-post.yml) this script:

1. lists the slips of the last two days on the desk (read-only token QUEUE_READ_TOKEN);
2. for a slip it has not handled at its current version (blob sha): runs the slip check without the network
   (slip.problems after slip.fill_age, which fills first_report_at and first_report_search from the slip's own words);
   a problem only the writer can fix (a text, a field) is recorded as "missing" and nothing is dispatched;
3. runs the Publer gate (publercheck.gate, stage build) on the server's own read of Publer (PUBLER_POST_KEY, through
   serverpost.publer_posts), once per tick for all slips; a story already live or the same game and topic stops it,
   recorded as "missing" with the gate's line;
4. prints `slipwatch: dispatch <id>` for each slip ready; the workflow dispatches slip.yml for those lines.

State: newsroom/slipwatch.json {id: {sha, first_seen, dispatched_at, state, missing, note}}. The keeper's work order
lists every slip older than 15 minutes that is not built (keeper alarm "slip"), with what is missing; the inbox mirror
carries the work order to the desk board. A slip already built or failed by slip.yml at its current version is left
alone; an edited slip (new sha) is handled again.

    python3 templates/slipwatch.py run [--dry]       one pass (the workflow)
    python3 templates/slipwatch.py status             the state, one line per slip
    python3 templates/slipwatch.py seed               once, before the first run: record the slips already there

A slip with "dropped": "<reason>" is left alone until it changes.
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
STATE = os.path.join(ROOT, 'newsroom', 'slipwatch.json')
RESULTS = os.path.join(ROOT, 'newsroom', 'slips')
QUEUE = 'https://api.github.com/repos/mohdeltayer/dxb-queue/contents/desk/slips?ref=desk'
UTC = dt.timezone.utc
WINDOW_DAYS = 2
STUCK_MIN = 15


def _now():
    return dt.datetime.now(UTC)


def _iso(t):
    return t.strftime('%Y-%m-%dT%H:%M:%SZ')


def _t(s):
    try:
        return dt.datetime.fromisoformat(str(s).replace('Z', '+00:00'))
    except (TypeError, ValueError):
        return None


def _get(url, token, raw=False):
    hdr = ['-H', 'Accept: application/vnd.github.raw' if raw else 'Accept: application/vnd.github+json']
    r = subprocess.run(['curl', '-sSL', '--max-time', '30', '-H', f'Authorization: Bearer {token}', *hdr, url],
                       capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f'GET failed ({r.returncode})')
    return r.stdout


def desk_slips(token, now):
    """[(id, sha)] for the slips of the last WINDOW_DAYS days on the desk."""
    items = json.loads(_get(QUEUE, token))
    if not isinstance(items, list):
        raise RuntimeError(f'desk/slips: {str(items)[:120]}')
    out = []
    for it in items:
        name = str(it.get('name') or '')
        m = re.match(r'(\d{4}-\d{2}-\d{2})-.+\.json$', name)
        if not m:
            continue
        try:
            day = dt.date.fromisoformat(m.group(1))
        except ValueError:
            continue
        if (now.date() - day).days <= WINDOW_DAYS:
            out.append((name[:-5], it.get('sha')))
    return out


def load_state():
    try:
        return json.load(open(STATE, encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def result_of(sid):
    try:
        return json.load(open(os.path.join(RESULTS, sid + '.json'), encoding='utf-8'))
    except (OSError, ValueError):
        return None


def writer_problems(slip, now):
    """The slip check without the network, after the server's own fills: what only the writer can fix."""
    import slip as S
    slip, _ = S.fill_age(slip)
    if not _line_on():                                # with the continuous line on, its date worker does this (12 Dec)
        slip = date_door(slip, now)                   # station E at the door (behind "stations": {"date"})
    slip, _ = S.server_grammar(slip)                  # the server runs the grammar stage when the slip has none (9 Dec 2026)
    slip, _ = S.grammar_fix(slip)
    slip, _ = S.autofix(slip)
    hard, _soft = S.split_problems(S.problems(slip, now, reviewed=slip))
    hard += S.review_problems(slip)
    for f in (S.age_problem, S.person_problem, S.trailer_problem):
        p = f(slip) if f is not S.age_problem else f(slip, now)
        if p:
            hard.append(p)
    return slip, hard


def date_door(slip, now):
    """Station E (Mohammad, 11 Dec 2026, E1 and E2; templates/station_date.py), on only with ops/cadence.json "stations":
    {"date": true}: the age from the first report anywhere, never a relay's time (first_report_at moves earlier when a
    relay's or our own read time had been used), the deadline (24 h from it) and Big stamped on the slip. Never a stop;
    an error leaves the slip as it came."""
    try:
        import stations as ST_
        if not ST_.enabled('date'):
            return slip
        import station_date as SD_
        return SD_.door(slip, now)[0]
    except Exception as ex:                          # noqa: BLE001  the station never holds a slip
        print(f'slipwatch: date station: {type(ex).__name__}: {ex}')
        return slip


def server_posts(now):
    """Scheduled and last-48-hour published posts from the server's own Publer read, or None without the key."""
    key = os.environ.get('PUBLER_POST_KEY')
    if not key:
        return None
    import serverpost as SP
    ctx, why = SP.publer_ctx(key)
    if not ctx:
        raise RuntimeError(why)
    return SP.publer_posts(key, ctx[0], now)


def _line_on():
    """The continuous line (Mohammad, 12 Dec 2026; ops/cadence.json "line"): slips enter the line after the writer's
    checks; its date and duplicate workers take them from there, so slipwatch neither gates nor dispatches."""
    try:
        import line as LN_
        return LN_.enabled()
    except Exception:                                 # noqa: BLE001
        return False


def _date_on():
    try:
        import stations as ST_
        return ST_.enabled('date')
    except Exception:                                 # noqa: BLE001
        return False


def _switch(name, default=True):
    """A switch in ops/cadence.json (true/false); missing means the default."""
    try:
        v = json.load(open(os.path.join(ROOT, 'ops', 'cadence.json'), encoding='utf-8')).get(name)
    except (OSError, ValueError):
        return default
    return default if v is None else bool(v)


def autoexpire(state, token, now):
    """Order of 10 Dec 2026, item 10 (switch "slip_autoexpire" in ops/cadence.json): a slip past 24 hours from its first
    report anywhere, with no "update": {"new": ...}, is marked dropped with reason "old" and its alarm clears. Reads the
    slips that are still open only (not built, dropped or expired). Returns the ids it dropped."""
    if not _switch('slip_autoexpire'):
        return []
    import slip as SL
    import agelane as AL
    age_on = AL.on()
    out = []
    if age_on:                                        # tray items with 1 h or less left go out as quick posts (13 Dec 2026)
        for sid, ok in AL.tray_sweep(now):
            print(f'slipwatch: {sid}: moved to quick from the tray (image dispatched: {ok})')
    for sid, e in sorted(state.items()):
        if e.get('state') in ('built', 'quick_only', 'dropped', 'expired', 'tray'):   # quick_only: exact game rule, 11 Dec
            continue
        try:
            raw = json.loads(_get(f'https://api.github.com/repos/mohdeltayer/dxb-queue/contents/desk/slips/{sid}.json?ref=desk',
                                  token, raw=True))
        except Exception:                             # noqa: BLE001  unreadable: left to the normal pass
            continue
        if isinstance(raw, dict) and raw.get('encoding') == 'base64' and 'content' in raw:
            import base64                             # the contents API's metadata came back instead of the raw file
            try:                                      # (13 Dec 2026: the sweep had skipped every slip read this way)
                raw = json.loads(base64.b64decode(raw['content']).decode('utf-8'))
            except (ValueError, UnicodeDecodeError):
                continue
        if not isinstance(raw, dict) or (raw.get('update') or {}).get('new') or raw.get('repeat_ok'):
            continue
        try:
            raw = SL.fill_age(raw)[0]
        except Exception:                             # noqa: BLE001
            pass
        raw = date_door(raw, now)                     # E1: never a relay's time (date station on)
        first = _t(raw.get('first_report_at'))
        if age_on and first:
            # age picks the line, never the end (Mohammad, 13 Dec 2026): the tray at 3 h left, quick at 1 h left or past;
            # stills at 6 h is slip.build's (the slip is built on its stills when it is dispatched)
            inflight = e.get('state') in ('dispatched', 'line') and e.get('dispatched_at') and \
                now - _t(e['dispatched_at']) < dt.timedelta(minutes=45)
            lane = AL.lane(first, now, seen=e.get('first_seen'), render_started=bool(inflight))
            dup = next((m for m in e.get('missing') or [] if 'publer gate' in str(m) and
                        re.search(r'already|skip it|same game', str(m))), None)
            if dup:                                   # the duplicate station decides, unchanged: never moved for age
                if now - first > dt.timedelta(hours=24):
                    e.update(state='expired', reason='overlap', note='duplicate (the Publer gate): ' + str(dup)[:220])
                    state[sid] = e
                    out.append(sid)
                continue
            if lane['lane'] == 'not_picked_up':
                e.update(state='expired', reason='old', missing=[], note=lane['reason'])
                state[sid] = e
                out.append(sid)
                print(f'slipwatch: {sid}: {lane["reason"]}')
                continue
            raw.setdefault('id', sid)
            if lane['lane'] == 'stills' and not inflight and e.get('age_lane') != 'stills':
                # a slip stalled in "dispatched" or failed: sent once more, and slip.build builds it on its stills
                e.update(state='new', age_lane='stills', note=lane['reason'], missing=[])
                e.pop('dispatched_at', None)
            elif lane['lane'] == 'tray' and not inflight:
                AL.to_tray(raw, lane['reason'], now)
                e.update(state='tray', missing=[], age_lane='tray', note=lane['reason'])
            elif lane['lane'] == 'quick' and not AL.has_quick(sid):
                q = AL.to_quick(raw, lane['reason'], now)
                e.update(state='quick_only', missing=[], age_lane='quick',
                         note=lane['reason'] + ('' if q['dispatched'] else '; the image was not dispatched: P1 makes it'))
            else:
                continue
            state[sid] = e
            out.append(sid)
            print(f'slipwatch: {sid}: {e["note"]}')
            continue
        if not first or now - first <= dt.timedelta(hours=24):
            continue
        hours = int((now - first).total_seconds() // 3600)
        e.update(state='dropped', reason='old', missing=[],
                 note=f'dropped by the server: {hours} h from the first report ({raw.get("first_report_at")}), '
                      f'no update.new (order of 10 Dec 2026, item 10)')
        state[sid] = e
        out.append(sid)
        print(f'slipwatch: expired {sid}: {hours} h from the first report, dropped (old)')
    return out


def run(dry=False, now=None):
    now = now or _now()
    token = os.environ.get('QUEUE_READ_TOKEN')
    if not token:
        print('slipwatch: no QUEUE_READ_TOKEN: the desk cannot be read, nothing done')
        return []
    state = load_state()
    if not dry:
        autoexpire(state, token, now)
    ready, posts, posts_err = [], None, None
    for sid, sha in desk_slips(token, now):
        e = state.get(sid) or {}
        res = result_of(sid)
        if not e and res:                             # first sight of a slip slip.yml already handled: its result stands
            state[sid] = {'sha': sha, 'first_seen': res.get('at') or _iso(now), 'dispatched_at': res.get('at'),
                          'state': res.get('state') or 'failed', 'missing': res.get('problems') or []}
            continue
        if not e and os.path.exists(os.path.join(ROOT, 'newsroom', 'stories', sid + '.json')):
            state[sid] = {'sha': sha, 'first_seen': _iso(now), 'state': 'built', 'missing': [],
                          'note': 'story file already on main (built by hand)'}
            continue
        if e.get('state') in ('dropped', 'built', 'quick_only', 'expired', 'tray') and e.get('sha') == sha:
            continue                                  # done, or dropped by an editor (a note says why), until it changes
        if e.get('sha') != sha:                       # new, or edited since: handled again
            e = {'sha': sha, 'first_seen': e.get('first_seen') or _iso(now), 'state': 'new'}
        if e.get('dispatched_at') and res and _t(res.get('at')) and _t(res.get('at')) >= _t(e['dispatched_at']):
            e['state'] = res.get('state') or 'failed'
            e['missing'] = res.get('problems') or []
            state[sid] = e
            continue
        if e.get('state') in ('dispatched', 'failed', 'line') and e.get('dispatched_at'):
            state[sid] = e                            # waiting for slip.yml's result, or failed there: the writer edits
            continue
        try:
            slip = json.loads(_get(f'https://api.github.com/repos/mohdeltayer/dxb-queue/contents/desk/slips/{sid}.json?ref=desk',
                                   token, raw=True))
            if isinstance(slip, dict) and slip.get('encoding') == 'base64' and 'content' in slip and 'sha' in slip:
                import base64                         # the contents API's metadata came back instead of the raw file
                slip = json.loads(base64.b64decode(slip['content']).decode('utf-8'))
            if not isinstance(slip, dict) or not slip or set(slip) <= {'message', 'documentation_url', 'status'}:
                raise RuntimeError(f"GitHub said: {str(slip.get('message') if isinstance(slip, dict) else slip)[:80]}")
        except Exception as ex:                       # noqa: BLE001
            e.update(state='unread', missing=[f'slip not readable: {type(ex).__name__}: {str(ex)[:120]}'])
            state[sid] = e
            continue
        if not e.get('captured_at'):                  # station Capture (13 Dec 2026): every story taken in, once
            try:
                cfg = json.load(open(os.path.join(ROOT, 'ops', 'cadence.json'), encoding='utf-8'))
                if (cfg.get('stations') or {}).get('capture'):
                    import keysless as KL_
                    fr = slip.get('first_report_at')
                    KL_.log('capture', sid, 'pass' if fr else 'fallback',
                            f'taken in {_iso(now)}; first report {fr}' if fr else
                            f'taken in {_iso(now)}; no first_report_at on the slip (the date station reads its own)')
                    e['captured_at'] = _iso(now)
            except Exception:                         # noqa: BLE001  the record never stops the door
                pass
        if slip.get('dropped'):                       # the writer or the editor dropped it, with the reason
            e.update(state='dropped', missing=[], note=str(slip['dropped'])[:200])
            state[sid] = e
            continue
        exp = _t(slip.get('expires'))
        if exp and exp <= now:
            e.update(state='expired', missing=[f'expired {slip.get("expires")}'])
            state[sid] = e
            continue
        slip, hard = writer_problems(slip, now)
        if hard:
            e.update(state='missing', missing=hard[:4])
            state[sid] = e
            continue
        if _line_on():                                # the continuous line: the story enters at its date station
            import line as LN_
            LN_.enter(LN_.Store(), sid, slip=slip, at=_iso(now))
            e.update(state='line', entered_at=_iso(now), dispatched_at=_iso(now), missing=[])
            state[sid] = e
            ready.append(sid)
            print(f'slipwatch: line {sid}')
            continue
        if posts is None and posts_err is None:
            try:
                posts = server_posts(now)
                if posts is None:
                    posts_err = 'no PUBLER_POST_KEY on the server'
            except Exception as ex:                   # noqa: BLE001
                posts_err = f'Publer read failed: {ex}'
        import publercheck as PC
        if posts is None:
            if PC.require(sid, 'build', now):         # no server read and no session row: the server's own gate on the
                upd = slip.get('update') or ({'new': slip['repeat_ok']} if slip.get('repeat_ok') else None)   # logs
                act, line = (PC.server_gate(sid, slip.get('game'), slip.get('instagram') or slip.get('x'), update=upd,
                                            now=now) if not dry else ('prepare', 'dry run'))   # (9 Dec 2026)
                if act not in ('prepare', 'update', 'replace'):
                    e.update(state='missing', missing=[line])
                    state[sid] = e
                    continue
        else:
            upd = slip.get('update') or ({'new': slip['repeat_ok']} if slip.get('repeat_ok') else None)
            act, line = (PC.gate(sid, 'build', posts, game=slip.get('game'), text=slip.get('instagram') or slip.get('x'),
                                 update=upd, now=now) if not dry else ('prepare', 'dry run'))
            if act not in ('prepare', 'update', 'replace'):
                e.update(state='missing', missing=[line])
                state[sid] = e
                continue
        e.update(state='dispatched', dispatched_at=_iso(now), missing=[])
        for k in ('first_report_at', 'deadline', 'big'):    # station E's stamps (date station on)
            if slip.get(k) not in (None, ''):
                e[k] = slip[k]
        if isinstance((slip.get('stations') or {}).get('date'), dict):
            e['date'] = slip['stations']['date']
        state[sid] = e
        ready.append(sid)
        if not _date_on():
            print(f'slipwatch: dispatch {sid}')
    if _date_on() and not _line_on():                 # E2: nearest deadline first, Big before Small
        import station_date as SD_
        ready = [x['id'] for x in SD_.order([dict(state.get(r) or {}, id=r) for r in ready])]
        for sid in ready:
            e = state.get(sid) or {}
            print(f'slipwatch: dispatch {sid}' + (f" (deadline {e['deadline']}{', Big' if e.get('big') else ''})"
                                                    if e.get('deadline') else ''))
    cut = now - dt.timedelta(days=WINDOW_DAYS + 1)    # old rows leave the file
    state = {k: v for k, v in state.items() if (_t(v.get('first_seen')) or now) >= cut}
    if not dry:
        json.dump(state, open(STATE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for sid, e in sorted(state.items()):
        if e.get('state') in ('missing', 'unread'):
            print(f'slipwatch: missing {sid}: ' + ' | '.join(str(x)[:200] for x in e.get('missing') or []))
    return ready


def stuck(state=None, now=None, minutes=STUCK_MIN):
    """[(id, minutes, what)] for slips seen more than `minutes` ago that are not built (the keeper's alarm)."""
    now = now or _now()
    state = load_state() if state is None else state
    out = []
    for sid, e in sorted(state.items()):
        if e.get('state') in ('built', 'expired', 'dropped'):
            continue
        seen = _t(e.get('first_seen'))
        if not seen:
            continue
        age = int((now - seen).total_seconds() // 60)
        if age > minutes:
            what = '; '.join(str(x)[:160] for x in e.get('missing') or []) or {
                'dispatched': 'dispatched, waiting for slip.yml', 'new': 'not handled yet',
                'failed': 'slip.yml failed', 'line': 'in the continuous line (newsroom/line/stories)'}.get(e.get('state'), e.get('state') or '?')
            out.append((sid, age, what))
    return out


def seed(now=None):
    """First run only: every slip already on the desk is recorded as it stands (built if slip.yml or a hand build
    handled it, else 'dropped' with a note), so turning the watcher on builds nothing the editors had left. Editing
    such a slip (a new sha) has it handled like a new one."""
    now = now or _now()
    if os.path.exists(STATE):
        print('slipwatch: state exists, nothing seeded')
        return
    state = {}
    for sid, sha in desk_slips(os.environ['QUEUE_READ_TOKEN'], now):
        res = result_of(sid)
        if res:
            state[sid] = {'sha': sha, 'first_seen': res.get('at') or _iso(now), 'state': res.get('state') or 'failed',
                          'missing': res.get('problems') or []}
        elif os.path.exists(os.path.join(ROOT, 'newsroom', 'stories', sid + '.json')):
            state[sid] = {'sha': sha, 'first_seen': _iso(now), 'state': 'built', 'missing': []}
        else:
            state[sid] = {'sha': sha, 'first_seen': _iso(now), 'state': 'dropped', 'missing': [],
                          'note': 'on the desk before the watcher started (7 Dec 2026); edit the slip to have it built'}
        print(f"slipwatch: seed {sid}: {state[sid]['state']}")
    json.dump(state, open(STATE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def main(argv):
    if argv[:1] == ['seed']:
        seed()
        return 0
    if argv[:1] == ['run']:
        run(dry='--dry' in argv)
        return 0
    if argv[:1] == ['status']:
        for sid, e in sorted(load_state().items()):
            print(f"{sid}: {e.get('state')} {'; '.join(str(x)[:120] for x in e.get('missing') or [])}")
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
