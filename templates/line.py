#!/usr/bin/env python3
"""The continuous line (Mohammad, 12 Dec 2026, order "Stations: work as a continuous line", part 1).

Before: a story entered and ran through every station in one pass while the next story waited; one render held the
render slot for the assets station, text fit, the render, sound and qc. Now every station is a worker with its own
queue. It takes the next story (nearest deadline first, Big before Small: station_date.order_key), does its check and
fix inside its time budget (stations.budgeted; when the budget runs out it takes its fallback and hands on), writes its
record and puts the story in the next station's queue, then takes its next story at once. It never waits for the
stations after it, so several stories are in the line at once, one per station.

Behind one switch: ops/cadence.json "line" (false by default). Off, nothing here runs and nothing else changes.
Unchanged: every station's own rule and switch, the four hard stops, the 28 Sep rule (no YouTube downloads), nothing
waits for Mohammad.

The line, in order (the dashboard's keys, templates/stationstatus.py):
  capture date score duplicate route facts template brief assets text_fit picture sound build final schedule
  publish_check
Stations with a worker: date, duplicate, assets, text_fit, sound, build, schedule; plus "template", the slip lane's
build of the story file and the job (slip.yml, no model), which the line starts and waits for like the render. The
others pass a story through without work. The working order (FLOW):

  date -> duplicate -> template -> [assets | text_fit] -> sound -> build -> schedule

  assets and text_fit do not depend on each other: both take the story at once, each on its own copy of the job, and
  the second to finish joins them (the keys each changed are merged; when both changed the same key, text fit runs
  again on the assets result, said in its record). Both records are kept.
  sound here is the pre-render part (F4 exemptions, F1 numbers Reels on our bed). F2 (the music-led stretch after the
  audio split) and F3 (loudness) need the encoded sound, so they stay inside the render, as does qc: the build station
  is the render with those two inside it.
  build dispatches render-live for one job per free render slot (templates/assets/server-lanes.json render_slots; the
  line never overflows a job it holds) and reads the result from the render's commit (jobs/done/<job>.json and its
  qc.json). schedule is serverpost.sweep for that story alone (the 20-minute Director wait and every slot rule as
  before).

Hand-over by the story's record, newsroom/line/stories/<story id>.json:
  {"id", "title", "deadline", "big", "entered_at", "slip", "job", "out", "done": {station: {"result", "note", "at",
   "secs"}}, "inflight": {station: {"token", "since"}}, "work": {station: <job copy>}, "stopped": {...},
   "finished_at", "outcome"}
A restart rebuilds every queue from the records: each story goes back to the first station of FLOW it has not done
(an external station in flight is polled again, never started twice). The line's state for the dashboard is
newsroom/line/state.json: {"<station>": {"state": "working"|"idle", "story", "since", "queue": [ids], "last":
{"story", "result", "note", "at"}}}.

The render skips the stations the line already did for that job: the line writes job["line"] = {"hash", "done"},
the hash of the job without its records; render_job checks it once at load (`mark_loaded`, `skip`), so nothing runs
twice and nothing is skipped: a job edited after the line (a fix render, a hand edit) has another hash and every
station runs in the render as before. The render's own text step carries the stamp forward (`restamp`).

  python3 templates/line.py run [--minutes 9]     the driver (line.yml, on every keeper tick)
  python3 templates/line.py state                 the state file, one line per station
  python3 templates/line.py show <story id>       one story's record
"""
import copy
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

UTC = dt.timezone.utc
CADENCE = os.path.join(ROOT, 'ops', 'cadence.json')
LINE_DIR = os.path.join(ROOT, 'newsroom', 'line')
KEYS = ('capture', 'date', 'score', 'duplicate', 'route', 'facts', 'template', 'brief', 'assets', 'text_fit',
        'picture', 'sound', 'build', 'final', 'schedule', 'publish_check')
WORKERS = ('date', 'duplicate', 'template', 'assets', 'text_fit', 'sound', 'build', 'schedule')
FLOW = ('date', 'duplicate', 'template', ('assets', 'text_fit'), 'sound', 'build', 'schedule')
EXTERNAL = ('template', 'build', 'schedule')        # started, then polled: the worker never waits on them
JOB_STATIONS = ('assets', 'text_fit', 'sound')       # stations that work on the job file before the render
RECORD_KEYS = ('line', 'stations', 'stations_log')   # never part of the job hash
REASONS = ('old', 'overlap', 'unverified', 'language', 'credit', 'cover', 'footage', 'detail', 'render', 'hold',
           'other')


def now_iso(t=None):
    return (t or dt.datetime.now(UTC)).strftime('%Y-%m-%dT%H:%M:%SZ')


def _t(s):
    try:
        x = dt.datetime.fromisoformat(str(s).replace('Z', '+00:00'))
        return x if x.tzinfo else x.replace(tzinfo=UTC)
    except (TypeError, ValueError):
        return None


def _load(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def _dump(p, data):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write('\n')
    os.replace(tmp, p)


def enabled(cadence=None):
    """ops/cadence.json "line": true turns the line on. Off by default."""
    c = cadence if cadence is not None else _load(CADENCE, {}) or {}
    return c.get('line') is True


# ---------------------------------------------------------------------------------------------------------------
# the job stamp: the render skips what the line did for this job version
# ---------------------------------------------------------------------------------------------------------------
def job_hash(job):
    body = {k: v for k, v in (job or {}).items() if k not in RECORD_KEYS}
    return hashlib.sha1(json.dumps(body, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()[:16]


def stamp_job(job, done):
    """The line's stamp on a job it hands to the render: the stations done and the hash of the job as written."""
    job['line'] = {'hash': job_hash(job), 'done': sorted(set(done)), 'at': now_iso()}
    return job


def valid_stamp(job):
    """The stations the line did for exactly this job version, else an empty set."""
    s = (job or {}).get('line')
    if not isinstance(s, dict) or s.get('hash') != job_hash(job):
        return set()
    return set(s.get('done') or [])


LOADED = set()


def mark_loaded(job):
    """render_job, once at load: remember which stations the line did for this job version (switch on only)."""
    LOADED.clear()
    try:
        if enabled():
            LOADED.update(valid_stamp(job))
    except Exception:                                    # noqa: BLE001  never in the way of a render
        pass
    return set(LOADED)


def skip(station):
    """True when the render may skip this station: the line did it for the job as loaded."""
    return station in LOADED


def restamp(job, before_valid):
    """render_job text --fix rewrote the job: carry a valid line stamp forward to the new version."""
    if before_valid and isinstance(job.get('line'), dict):
        job['line']['hash'] = job_hash(job)
    return job


# ---------------------------------------------------------------------------------------------------------------
# the store: records, state, jobs
# ---------------------------------------------------------------------------------------------------------------
class Store:
    """Records under <root>/stories, the state under <root>/state.json. Jobs through `load_job`/`save_job` (files
    under the repository by default; the replay and the tests keep them in memory)."""

    def __init__(self, root=LINE_DIR, repo=ROOT, jobs=None):
        self.root, self.repo = root, repo
        self.jobs = jobs                                  # None: files; a dict: in memory {path: job}
        self.lock = threading.RLock()
        self.state = {}

    def path(self, sid):
        return os.path.join(self.root, 'stories', sid + '.json')

    def get(self, sid):
        return _load(self.path(sid), None)

    def put(self, rec):
        with self.lock:
            _dump(self.path(rec['id']), rec)

    def all(self):
        d = os.path.join(self.root, 'stories')
        out = []
        for n in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            if n.endswith('.json'):
                r = _load(os.path.join(d, n))
                if isinstance(r, dict) and r.get('id'):
                    out.append(r)
        return out

    def load_job(self, rel):
        if self.jobs is not None:
            return copy.deepcopy(self.jobs.get(rel))
        return _load(os.path.join(self.repo, rel))

    def save_job(self, rel, job):
        with self.lock:
            if self.jobs is not None:
                self.jobs[rel] = copy.deepcopy(job)
            else:
                _dump(os.path.join(self.repo, rel), job)

    def save_state(self, state):
        with self.lock:
            self.state = copy.deepcopy(state)
            _dump(os.path.join(self.root, 'state.json'), state)


def enter(store, sid, slip=None, title=None, job=None, at=None, done=None):
    """A story enters the line at its first station (slipwatch's capture, or a job built by hand). A story already in
    the line keeps its record: entering twice never restarts it."""
    rec = store.get(sid)
    if rec and not rec.get('finished_at') and not rec.get('stopped'):
        return rec
    rec = {'id': sid, 'title': title or (slip or {}).get('headline') or sid[11:].replace('-', ' '),
           'entered_at': at or now_iso(), 'slip': slip, 'job': job, 'done': dict(done or {}), 'inflight': {},
           'work': {}, 'stopped': None, 'finished_at': None}
    for k in ('deadline', 'big', 'first_report_at'):
        if (slip or {}).get(k) not in (None, ''):
            rec[k] = slip[k]
    store.put(rec)
    return rec


def owns(base_or_sid, root=LINE_DIR):
    """True when a story (by id or job base) is in the line and not finished: server-post's sweep leaves it to the
    line's schedule station."""
    d = os.path.join(root, 'stories')
    if not os.path.isdir(d):
        return False
    for n in os.listdir(d):
        r = _load(os.path.join(d, n), {}) or {}
        if r.get('finished_at') or r.get('stopped'):
            continue
        base = os.path.basename(str(r.get('job') or ''))[:-5] if r.get('job') else None
        if base_or_sid in (r.get('id'), base):
            return True
    return False


def order_key(rec):
    try:
        import station_date as SD
        return SD.order_key(rec) + (rec.get('entered_at') or '', rec['id'])
    except Exception:                                    # noqa: BLE001
        return ((rec.get('deadline') or '9999'), 0 if rec.get('big') else 1, rec.get('entered_at') or '', rec['id'])


def next_stations(rec):
    """The stations a story waits at, from its record alone (restart safety): the first step of FLOW not done; for
    the parallel step, each member not done (both, or the one left)."""
    done = rec.get('done') or {}
    if rec.get('stopped') or rec.get('finished_at'):
        return []
    for step in FLOW:
        if isinstance(step, tuple):
            left = [s for s in step if s not in done]
            if left:
                return left
            continue
        if step not in done:
            return [step]
    return []


def _changed_keys(base, new):
    ks = set(base) | set(new)
    return {k for k in ks if k not in RECORD_KEYS and json.dumps(base.get(k), sort_keys=True, ensure_ascii=False)
            != json.dumps(new.get(k), sort_keys=True, ensure_ascii=False)}


def merge(base, parts, rerun=None):
    """Join the parallel stations' job copies. parts: [(station, job)] in FLOW order. Keys only one station changed
    are taken from it; the records are united. When two changed the same key, the later station in FLOW runs again
    on the merged job (`rerun(station, job)`), and the note says so. Returns (job, note)."""
    out = copy.deepcopy(base)
    seen, clash = {}, []
    for st, j in parts:
        ch = _changed_keys(base, j)
        both = ch & set(seen)
        if both:
            clash.append((st, sorted(both)))
            continue
        for k in ch:
            if k in j:
                out[k] = copy.deepcopy(j[k])
            else:
                out.pop(k, None)
            seen[k] = st
    log = list(out.get('stations_log') or [])
    stations = dict(out.get('stations') or {})
    for st, j in parts:
        for e in j.get('stations_log') or []:
            if e not in log:
                log.append(e)
        for k, v in (j.get('stations') or {}).items():
            if v != (base.get('stations') or {}).get(k):
                stations[k] = v
    if log:
        out['stations_log'] = log[-40:]
    if stations:
        out['stations'] = stations
    note = ''
    for st, keys in clash:
        if rerun:
            rerun(st, out)
        note += '%s ran again after the others (both changed %s); ' % (st, ', '.join(keys))
    return out, note.strip('; ')


# ---------------------------------------------------------------------------------------------------------------
# the engine
# ---------------------------------------------------------------------------------------------------------------
class Line:
    """handlers: {station: callable(rec, job) -> result dict} for local stations, and {station: object with
    start(rec) -> token and poll(rec, token) -> None (still running) or a result dict} for external ones.
    A result dict: {"result": pass|fixed|fallback, "note", "job" (a changed job), "stop" (a reason code: the story
    leaves the line here), "finish" (the story is done here, e.g. a quick-only story), "updates" (record fields)}.
    capacity: {external station: how many stories at once} (build: the render slots)."""

    def __init__(self, store, handlers, capacity=None, budgets=None, poll_s=20.0, idle_s=1.0, clock=None,
                 log=print):
        self.store, self.h = store, handlers
        self.capacity = dict({'template': 4, 'build': 2, 'schedule': 50}, **(capacity or {}))
        self.budgets = budgets if budgets is not None else self._budgets()
        self.poll_s, self.idle_s = poll_s, idle_s
        self.clock = clock or (lambda: dt.datetime.now(UTC))
        self.log = log
        self.queues = {s: [] for s in WORKERS}
        self.inflight = {s: {} for s in EXTERNAL}
        self.state = {k: {'state': 'idle', 'story': '', 'since': None, 'queue': [], 'last': {}} for k in KEYS}
        self.cv = threading.Condition(store.lock)
        self.stop_ev = threading.Event()
        self.threads = []
        self.trace = []                                   # (station, sid, event, at) for the tests and the replay

    @staticmethod
    def _budgets():
        try:
            import stations as ST
            return {s: ST.budget_min(s) for s in ST.STATIONS}
        except Exception:                                # noqa: BLE001
            return {}

    # -- queues ---------------------------------------------------------------------------------------------
    def _push(self, station, sid):
        with self.cv:
            if station in EXTERNAL and sid in self.inflight[station]:
                return
            if sid not in self.queues[station]:
                self.queues[station].append(sid)
                self._sort(station)
            self.cv.notify_all()

    def _sort(self, station):
        recs = {sid: self.store.get(sid) or {'id': sid} for sid in self.queues[station]}
        self.queues[station].sort(key=lambda s: order_key(recs[s]))
        self.state[station]['queue'] = list(self.queues[station])

    def _pop(self, station):
        with self.cv:
            if not self.queues[station]:
                return None
            self._sort(station)                           # a deadline stamped since may move a story up
            sid = self.queues[station].pop(0)
            self.state[station]['queue'] = list(self.queues[station])
            return sid

    def rebuild(self):
        """Restart: every queue from the records (each story at the station it reached)."""
        for s in self.queues:
            self.queues[s] = []
        for rec in self.store.all():
            for st in next_stations(rec):
                inf = (rec.get('inflight') or {}).get(st)
                if st in EXTERNAL and inf is not None:
                    self.inflight[st][rec['id']] = inf.get('token')
                    continue
                self.queues[st].append(rec['id'])
        for s in self.queues:
            self._sort(s)
        self._write_state()

    def rebuild_new(self):
        """Stories entered or moved on main by another writer since the start (pulled by the sync): queued once. A
        story a worker holds is never queued twice into work: each worker checks the record before it starts."""
        with self.cv:
            for rec in self.store.all():
                for st in next_stations(rec):
                    if st in EXTERNAL and (rec['id'] in self.inflight[st] or (rec.get('inflight') or {}).get(st)):
                        continue
                    if rec['id'] not in self.queues[st]:
                        self.queues[st].append(rec['id'])
            for s in self.queues:
                self._sort(s)

    # -- one station's work ---------------------------------------------------------------------------------
    def _set(self, station, state, sid=''):
        rec = self.store.get(sid) if sid else None
        self.state[station].update(state=state, story=(rec or {}).get('title', sid)[:90] if sid else '',
                                   since=now_iso(self.clock()) if state == 'working' else None)
        if state != 'waiting':
            self.state[station].pop('why', None)
        self._write_state()

    def _write_state(self):
        with self.cv:
            for s in self.queues:
                self.state[s]['queue'] = list(self.queues[s]) + (list(self.inflight.get(s, {})) if s in EXTERNAL
                                                                  else [])
            self.store.save_state(self.state)

    def _job_for(self, rec, station):
        if not rec.get('job'):
            return None
        return self.store.load_job(rec['job'])

    def _budget_run(self, station, fn, *args):
        import stations as ST
        b = self.budgets.get(station)
        return ST.budgeted(station, fn, *args, minutes=b if b else 0)

    def work_local(self, station, sid):
        rec = self.store.get(sid)
        if not rec or station not in next_stations(rec):
            return
        self._set(station, 'working', sid)
        self.trace.append((station, sid, 'start', time.monotonic()))
        job = self._job_for(rec, station)
        t0 = time.monotonic()
        try:
            val, late, secs = self._budget_run(station, self.h[station], copy.deepcopy(rec),
                                               copy.deepcopy(job) if job is not None else None)
            if late:
                b = self.budgets.get(station)
                val = {'result': 'fallback', 'note': 'time budget %g min ran out: handed on as it came (E3)' % b}
        except Exception as e:                            # noqa: BLE001  a station never stops a story
            val = {'result': 'fallback', 'note': 'station error %s: %s; handed on as it came' % (type(e).__name__, e)}
        self.trace.append((station, sid, 'end', time.monotonic()))
        self.finish_step(station, sid, val or {'result': 'pass'}, time.monotonic() - t0, job)

    def finish_step(self, station, sid, val, secs, job_before=None):
        with self.cv:
            rec = self.store.get(sid)
            if not rec:
                return
            res = val.get('result') if val.get('result') in ('pass', 'fixed', 'fallback') else 'pass'
            entry = {'result': res, 'note': str(val.get('note') or '')[:240], 'at': now_iso(self.clock()),
                     'secs': round(secs, 2)}
            rec.setdefault('done', {})[station] = entry
            rec.setdefault('inflight', {}).pop(station, None)
            rec.update(val.get('updates') or {})
            if station in JOB_STATIONS and val.get('job') is not None:
                rec.setdefault('work', {})[station] = val['job']
            self._stamp_story(rec, station, res, entry['note'])
            self.state[station].update(state='idle', story='', since=None,
                                       last={'story': rec.get('title', sid)[:90], 'result': res,
                                             'note': entry['note'], 'at': entry['at']})
            if val.get('stop'):
                reason = val['stop'] if val['stop'] in REASONS else 'other'
                rec['stopped'] = {'station': station, 'reason': reason, 'note': entry['note'], 'at': entry['at']}
                rec['outcome'] = 'stopped: ' + reason
                self.store.put(rec)
                self._write_state()
                return
            if val.get('finish'):
                rec['finished_at'] = entry['at']
                rec['outcome'] = str(val['finish'])
                self.store.put(rec)
                self._write_state()
                return
            self._join_if_ready(rec)
            nxt = next_stations(rec)
            if not nxt:
                rec['finished_at'] = entry['at']
                rec.setdefault('outcome', 'scheduled')
            self.store.put(rec)
            group = next((g for g in FLOW if isinstance(g, tuple) and station in g), ())
            for s in nxt:
                if s in group:
                    continue                              # a sibling of the parallel step: already queued or working
                self._push(s, sid)
            self._write_state()

    def _join_if_ready(self, rec):
        """After a job station: write the job the next station reads. For the parallel step, once every member is
        done, merge their copies (the second to finish does it)."""
        done = rec.get('done') or {}
        work = rec.get('work') or {}
        if not rec.get('job') or not work:
            return
        group = next((g for g in FLOW if isinstance(g, tuple) and set(g) & set(work)), None)
        if group:
            if not all(s in done for s in group):
                return                                    # the other member is still working
            base = self.store.load_job(rec['job']) or {}
            parts = [(s, work[s]) for s in group if s in work]
            job, note = merge(base, parts, rerun=self._rerun)
            if note:
                rec['done'][group[-1]]['note'] = (rec['done'][group[-1]]['note'] + '; ' + note).strip('; ')[:240]
            for s in group:
                work.pop(s, None)
        else:
            s = next(iter(work))
            job = work.pop(s)
        stamp_job(job, [s for s in JOB_STATIONS if s in done])
        self.store.save_job(rec['job'], job)

    def _rerun(self, station, job):
        try:
            v = self.h[station](None, job)
            if v and v.get('job') is not None:
                job.clear()
                job.update(v['job'])
        except Exception:                                # noqa: BLE001
            pass

    def _stamp_story(self, rec, station, result, note):
        """The story file carries the stations' record too (stations.stamp), when it exists. Never created here:
        slipwatch reads a story file as "built"."""
        try:
            import stations as ST
            if station not in ST.STATIONS:
                return
            p = ST.story_path(rec['id'])
            if os.path.exists(p) and self.store.jobs is None:
                d = _load(p, {}) or {}
                ST.stamp(d, station, result, note)
                _dump(p, d)
        except Exception:                                # noqa: BLE001
            pass

    def work_external(self, station):
        """Start what the capacity allows, then poll what is in flight. Never blocks on one story."""
        cap = self.capacity.get(station, 1)
        late = self._waited_too_long(station)             # the waiting clock (14 Dec 2026): past capacity once late
        not_ready = []                                    # a station's ready() said wait (the copy edit, 14 Dec 2026)
        while len(self.inflight[station]) < cap or late:
            sid = late.pop(0) if late else self._pop(station)
            if not sid or sid in not_ready:
                break
            with self.cv:
                if sid in self.queues[station]:
                    self.queues[station].remove(sid)
            rec = self.store.get(sid)
            if not rec or station not in next_stations(rec):
                continue
            arg = copy.deepcopy(rec)
            ready = getattr(self.h[station], 'ready', None)
            if ready:
                ok, why = ready(arg)
                if ok == 'held':
                    self.finish_step(station, sid, {'result': 'fallback', 'stop': 'hold', 'note': why}, 0)
                    continue
                if not ok:
                    not_ready.append(sid)
                    self._set(station, 'waiting', sid)
                    self._note_wait(station, sid, why)    # said on the record and the board, never silent (18 Dec)
                    continue
            if len(self.inflight[station]) >= cap:
                arg['wait_pass'] = True                   # Build: lane auto, so it may overflow to the runner
                self.log('line: %s %s waited past the clock: started past capacity' % (station, sid))
            try:
                tok = self.h[station].start(arg)
            except Exception as e:                        # noqa: BLE001
                self.finish_step(station, sid, {'result': 'fallback', 'stop': 'render' if station == 'build' else 'other',
                                                'note': 'could not start: %s: %s' % (type(e).__name__, e)}, 0)
                continue
            with self.cv:
                self.inflight[station][sid] = tok
                rec = self.store.get(sid)
                rec.setdefault('inflight', {})[station] = {'token': tok, 'since': now_iso(self.clock())}
                rec.pop('waiting', None)
                self.store.put(rec)
            self.trace.append((station, sid, 'start', time.monotonic()))
            self._set(station, 'working', sid)
        if not_ready:
            with self.cv:
                for sid in not_ready:
                    if sid not in self.queues[station]:
                        self.queues[station].append(sid)
        for sid, tok in list(self.inflight[station].items()):
            rec = self.store.get(sid)
            try:
                val = self.h[station].poll(copy.deepcopy(rec), tok)
            except Exception as e:                        # noqa: BLE001  a poll error is tried again next time
                self.log('line: %s poll %s: %s: %s' % (station, sid, type(e).__name__, e))
                continue
            if val is None:
                continue
            since = _t(((rec.get('inflight') or {}).get(station) or {}).get('since'))
            secs = (self.clock() - since).total_seconds() if since else 0
            with self.cv:
                self.inflight[station].pop(sid, None)
            self.trace.append((station, sid, 'end', time.monotonic()))
            self.finish_step(station, sid, val, secs)
        if self.inflight[station]:
            first = next(iter(self.inflight[station]))
            self._set(station, 'working', first)
        elif self.state[station]['state'] == 'working':
            self._set(station, 'idle')

    def _note_wait(self, station, sid, why):
        """A story a station's ready() keeps back (the build's copy edit gate) carries the reason on its record and on
        the station's state, from the first time it is kept back (18 Dec 2026: Bethesda DLC sat six hours behind a void
        copy edit approval and the board only said "queued server side")."""
        with self.cv:
            rec = self.store.get(sid)
            if not rec:
                return
            w = rec.get('waiting') or {}
            if w.get('station') != station or w.get('why') != why:
                rec['waiting'] = {'station': station, 'why': why, 'since': now_iso(self.clock())}
                self.store.put(rec)
                self.log('line: %s %s kept back: %s' % (station, sid, why))
            self.state[station]['why'] = '%s: %s' % (sid, why)
        self._write_state()

    def _waited_too_long(self, station):
        """Queued stories at this external station that have waited past the clock (ops/cadence.json
        "line_wait_clock", "line_wait_min"); empty when the clock is off."""
        try:
            import waitclock as WC
            c = WC.cadence()
            if not WC.enabled(c):
                return []
            lim = WC.limit_min(c)
            now = self.clock()
            out = []
            with self.cv:
                for sid in list(self.queues[station]):
                    rec = self.store.get(sid)
                    s = WC.queue_since(rec, station) if rec else None
                    if s and (now - s).total_seconds() / 60.0 > lim:
                        out.append(sid)
            return out
        except Exception:                                # noqa: BLE001
            return []

    # -- threads ----------------------------------------------------------------------------------------------
    def _loop(self, station):
        while not self.stop_ev.is_set():
            if station in EXTERNAL:
                self.work_external(station)
                self.stop_ev.wait(self.poll_s if self.inflight[station] or not self.queues[station] else 0.01)
                continue
            sid = self._pop(station)
            if sid is None:
                with self.cv:
                    self.cv.wait(self.idle_s)
                continue
            self.work_local(station, sid)

    def start(self):
        self.rebuild()
        for s in WORKERS:
            if s in self.h:
                th = threading.Thread(target=self._loop, args=(s,), name='line-' + s, daemon=True)
                th.start()
                self.threads.append(th)

    def busy(self):
        with self.cv:
            return any(self.queues[s] for s in self.queues if s in self.h) or any(self.inflight[s] for s in EXTERNAL) \
                or any(v['state'] == 'working' for k, v in self.state.items() if k in WORKERS)

    def drain(self, timeout=60.0):
        t0 = time.monotonic()
        time.sleep(0.05)
        while time.monotonic() - t0 < timeout:
            if not self.busy():
                time.sleep(0.05)
                if not self.busy():
                    return True
            time.sleep(0.02)
        return False

    def stop(self):
        self.stop_ev.set()
        with self.cv:
            self.cv.notify_all()
        for th in self.threads:
            th.join(5)
        for s in KEYS:
            if self.state[s]['state'] == 'working' and s not in EXTERNAL:
                self.state[s].update(state='idle', story='', since=None)
        self._write_state()


# ---------------------------------------------------------------------------------------------------------------
# live handlers (the server): each calls the station's own code, unchanged
# ---------------------------------------------------------------------------------------------------------------
def _gh(args, timeout=60):
    r = subprocess.run(['gh'] + args, capture_output=True, text=True, timeout=timeout)
    if r.returncode:
        raise RuntimeError((r.stderr or r.stdout).strip()[-200:])
    return r.stdout


def _story(sid):
    return _load(os.path.join(ROOT, 'newsroom', 'stories', sid + '.json'), {}) or {}


def h_date(rec, job):
    """Station E at the door (station_date.door), then the 24-hour rule (slip.age_problem), as slipwatch ran them."""
    import slip as S
    import station_date as SD
    now = dt.datetime.now(UTC)
    slip = rec.get('slip') or {}
    after, e = SD.door(slip, now)
    upd = {'slip': after}
    for k in ('deadline', 'big', 'first_report_at'):
        if after.get(k) not in (None, ''):
            upd[k] = after[k]
    p = S.age_problem(after, now)
    import agelane as AL
    if AL.on() and after.get('first_report_at') and len(after.get('first_report_search') or []) >= 2:
        # age picks the line, never the end (Mohammad, 13 Dec 2026); slip.build takes the lane at the next station
        lane = AL.lane(after['first_report_at'], now, seen=S.first_seen(rec['id']) or rec.get('entered_at'))
        if lane['lane'] == 'not_picked_up':
            return {'result': e['result'], 'note': lane['reason'], 'stop': 'old', 'updates': upd}
        if lane['lane'] != 'reel':
            upd['age_lane'] = lane['lane']
            return {'result': 'fallback', 'note': lane['reason'], 'updates': upd}
        return {'result': e['result'], 'note': e.get('what', ''), 'updates': upd}
    if p:
        return {'result': e['result'], 'note': p, 'stop': 'old', 'updates': upd}
    return {'result': e['result'], 'note': e.get('what', ''), 'updates': upd}


def h_duplicate(rec, job):
    """The Publer gate, stage build (publercheck), on the server's own Publer read, else the records, as slipwatch."""
    import publercheck as PC
    import slipwatch as SW
    now = dt.datetime.now(UTC)
    slip = rec.get('slip') or {}
    sid = rec['id']
    upd = slip.get('update') or ({'new': slip['repeat_ok']} if slip.get('repeat_ok') else None)
    posts = SW.server_posts(now)
    if posts is None:
        if not PC.require(sid, 'build', now):
            return {'result': 'pass', 'note': 'a session gate row of the last 2 hours stands'}
        act, line = PC.server_gate(sid, slip.get('game'), slip.get('instagram') or slip.get('x'), update=upd, now=now)
    else:
        act, line = PC.gate(sid, 'build', posts, game=slip.get('game'), text=slip.get('instagram') or slip.get('x'),
                            update=upd, now=now)
    if act not in ('prepare', 'update', 'replace'):
        return {'result': 'fallback', 'note': line, 'stop': 'overlap'}
    return {'result': 'pass', 'note': line}


def _origin(path):
    """A small file as it is on origin/main (the driver fetches every pass)."""
    r = subprocess.run(['git', '-C', ROOT, 'show', 'origin/main:' + path], capture_output=True, text=True)
    if r.returncode:
        return None
    try:
        return json.loads(r.stdout)
    except ValueError:
        return None


class Template:
    """The slip lane's build of the story file and the job (slip.yml, no model). With the line on, slip.yml does not
    start the render: the build station does."""

    def start(self, rec):
        _gh(['workflow', 'run', 'slip.yml', '--repo', os.environ.get('GITHUB_REPOSITORY', 'mohdeltayer/dxb-assets'),
             '--ref', 'main', '-f', 'slip=' + rec['id'], '-f', 'lane=live'])
        return now_iso()

    def poll(self, rec, token):
        r = _origin('newsroom/slips/%s.json' % rec['id'])
        if not r or (_t(r.get('at')) or _t('2000-01-01')) < (_t(token) or _t('2000-01-01')) - dt.timedelta(minutes=1):
            if _t(token) and dt.datetime.now(UTC) - _t(token) > dt.timedelta(minutes=30):
                return {'result': 'fallback', 'stop': 'other', 'note': 'slip.yml gave no result in 30 minutes'}
            return None
        st = r.get('state')
        if st == 'built':
            return {'result': 'pass', 'note': 'story file and job built (slip.yml, %s s)' % r.get('build_secs', '?'),
                    'updates': {'job': r.get('job')}}
        if st == 'quick_only':
            why = r.get('quick_only_reason') or 'quick only: the Reel waits (exact game rule)'
            return {'result': 'fallback', 'note': why, 'finish': 'quick_only'}
        if st == 'tray':                              # moved to roundup by the age lane (13 Dec 2026)
            return {'result': 'fallback', 'note': r.get('tray_reason') or 'moved to roundup', 'finish': 'tray'}
        return {'result': 'fallback', 'stop': 'other', 'note': 'slip.yml: ' + '; '.join(r.get('problems') or [st or '?'])}


def h_assets(rec, job):
    """Station B before any fetch (station_assets.run, as render_job.station_b ran it)."""
    import station_assets as SA
    if job is None:
        return {'result': 'pass', 'note': 'no job'}
    res, what = SA.run(job, _story(rec['id']) if rec else {}, net=True, warn=None)
    return {'result': res, 'note': what, 'job': job}


def h_text_fit(rec, job):
    """Station C on the job (textfit.fit_job, as autofix.text ran it)."""
    import textfit as TF
    if job is None:
        return {'result': 'pass', 'note': 'no job'}
    if not TF.enabled():
        return {'result': 'pass', 'note': 'station off', 'job': job}
    r = TF.fit_job(job)
    return {'result': r['result'], 'note': r.get('what', ''), 'job': job}


def h_sound(rec, job):
    """Station F before the render (F4, F1: station_sound.plan). F2 and F3 stay inside the render."""
    import stations as ST
    import station_sound as SS
    if job is None:
        return {'result': 'pass', 'note': 'no job'}
    if not ST.enabled('sound'):
        return {'result': 'pass', 'note': 'station off', 'job': job}
    d = SS.plan(job, log=lambda m: None)
    return {'result': d.get('result', 'pass'), 'note': d.get('what', ''), 'job': job}


class Build:
    """The render: render-live for one job per free render slot; the result from the render's commit."""

    def __init__(self, sync=None):
        self.sync = sync or (lambda: None)

    def ready(self, rec):
        """The copy edit (14 Dec 2026, switch "copy_edit"): the build starts only with an approval for these exact
        words; a held story stops here with the reason; without one it stays queued."""
        try:
            import copyedit as CE
            code, why = CE.gate(rec['job'])
        except Exception as e:                            # noqa: BLE001  never blocks the line on its own error
            return True, 'copy edit gate not read: %s' % type(e).__name__
        if code == 4:
            return 'held', why
        return code == 0, why

    def start(self, rec):
        self.sync()                                       # the stamped job must be on main before the render reads it
        base = os.path.basename(rec['job'])[:-5]
        lane = 'auto' if rec.get('wait_pass') else 'server'   # waited past the clock: may overflow (14 Dec 2026)
        _gh(['workflow', 'run', 'render-live.yml', '--repo', os.environ.get('GITHUB_REPOSITORY',
             'mohdeltayer/dxb-assets'), '--ref', 'main', '-f', 'job=' + base, '-f', 'lane=' + lane])
        return now_iso()

    def poll(self, rec, token):
        base = os.path.basename(rec['job'])[:-5]
        done = _origin('jobs/done/%s.json' % base)
        out = (done or {}).get('out') or ''
        if out.startswith('cards/'):
            q = _origin(out[:-4] + '-qc.json') or _origin(out.rsplit('-reel-', 1)[0] + '-qc.json')
            if q:
                if q.get('verdict') == 'fail':
                    return {'result': 'fallback', 'stop': 'render', 'note': 'qc fail: never posted',
                            'updates': {'out': out}}
                return {'result': 'pass', 'note': 'rendered %s, qc %s' % (os.path.basename(out), q.get('verdict')),
                        'updates': {'out': out}}
        fail = _origin('newsroom/render-fail/%s.json' % base)  # a failed render's own result (18 Dec 2026)
        if fail and _t(fail.get('at')) and _t(token) and _t(fail['at']) >= _t(token) - dt.timedelta(minutes=1):
            if fail.get('quick_only'):
                return {'result': 'fallback', 'note': fail.get('reason') or 'quick only', 'finish': 'quick_only'}
            return {'result': 'fallback', 'stop': 'render', 'note': 'render failed: %s' % (fail.get('reason') or '?')}
        if _t(token) and dt.datetime.now(UTC) - _t(token) > dt.timedelta(minutes=75):
            return {'result': 'fallback', 'stop': 'render', 'note': 'no render result 75 minutes after the dispatch'}
        return None


class Schedule:
    """serverpost.sweep for this story alone: the Director wait and every slot rule as before."""

    def start(self, rec):
        return now_iso()

    def poll(self, rec, token):
        import serverpost as SPo
        base = os.path.basename(rec['job'])[:-5]
        SPo.sweep(key=os.environ.get('PUBLER_POST_KEY') or None, only={base})
        rows = [r for r in SPo.jsonl(SPo.LEDGER) if r.get('base') == base and r.get('out') == rec.get('out')]
        last = rows[-1] if rows else None
        if not last:
            return None
        st = last.get('state')
        if st == 'scheduled':
            return {'result': 'pass', 'note': 'scheduled ' + str(last.get('slot'))}
        if st == 'ready':
            return {'result': 'fallback', 'note': 'ready for the connector, slot ' + str(last.get('slot')),
                    'finish': 'ready'}
        if st in ('held', 'duplicate'):
            return {'result': 'fallback', 'stop': 'overlap' if st == 'duplicate' else 'hold', 'note': last.get('note')}
        if st == 'fix_render':
            return {'result': 'fallback', 'note': 'Director fix: rendered once more by the sweep', 'finish': 'fix_render'}
        return None


def git_sync(log=print):
    """Commit the line's files and push, rebasing on main; on a conflict the line's own files win and the logs keep
    every row of both sides (as server-post does)."""
    paths = ['newsroom/line', 'jobs/live', 'newsroom/stories', 'newsroom/serverpost.jsonl', 'newsroom/submissions.jsonl',
             'newsroom/slipwatch.json', 'newsroom/publer-gate.jsonl', 'newsroom/publer-48h.json',
             'newsroom/tray.json', 'newsroom/quickpost.jsonl', 'newsroom/stations']   # age lane, station log (13 Dec 2026)
    g = ['git', '-C', ROOT]
    subprocess.run(g + ['add', '--sparse', '-A'] + paths, capture_output=True)
    if subprocess.run(g + ['diff', '--cached', '--quiet']).returncode:
        subprocess.run(g + ['commit', '-q', '-m', 'line: station records and hand-overs'], capture_output=True)
    for i in range(5):
        if subprocess.run(g + ['pull', '-q', '--rebase', 'origin', 'main'], capture_output=True).returncode == 0:
            if subprocess.run(g + ['push', '-q', 'origin', 'HEAD:main'], capture_output=True).returncode == 0:
                return True
        else:
            subprocess.run(g + ['rebase', '--abort'], capture_output=True)
            keep = {}
            for p in paths:
                ap = os.path.join(ROOT, p)
                if os.path.isfile(ap):
                    keep[p] = open(ap, encoding='utf-8').read()
            line_files = {}
            for dp, _dn, fn in os.walk(LINE_DIR):
                for n in fn:
                    ap = os.path.join(dp, n)
                    line_files[ap] = open(ap, encoding='utf-8').read()
            subprocess.run(g + ['fetch', '-q', 'origin', 'main'], capture_output=True)
            subprocess.run(g + ['reset', '-q', '--hard', 'origin/main'], capture_output=True)
            for ap, txt in line_files.items():
                os.makedirs(os.path.dirname(ap), exist_ok=True)
                open(ap, 'w', encoding='utf-8').write(txt)
            for p, txt in keep.items():
                ap = os.path.join(ROOT, p)
                if p.endswith('.jsonl') and os.path.exists(ap):
                    have = set(open(ap, encoding='utf-8').read().splitlines())
                    with open(ap, 'a', encoding='utf-8') as fh:
                        for ln in txt.splitlines():
                            if ln and ln not in have:
                                fh.write(ln + '\n')
            subprocess.run(g + ['add', '--sparse', '-A'] + paths, capture_output=True)
            subprocess.run(g + ['commit', '-q', '-m', 'line: records merged after a conflict'], capture_output=True)
        time.sleep(2 * (i + 1))
    log('line: push failed five times; the records stay local until the next pass')
    return False


def render_slots():
    """Renders the line runs at once: server-lanes.json render_slots, cut to a fixed runner count when one is set."""
    c = _load(os.path.join(HERE, 'assets', 'server-lanes.json'), {}) or {}
    slots = int(c.get('render_slots') or 1)
    if isinstance(c.get('runners'), int):
        slots = min(slots, c['runners'])
    return max(1, slots)


def run_driver(minutes=9.0, capture_every_s=120, sync_every_s=45):
    """One driver pass (line.yml, on every keeper tick): capture slips into the line (slipwatch with the line on),
    run every station's worker for `minutes`, sync records to main as it goes, and stop cleanly so the next tick
    picks up every story from its record."""
    if not enabled():
        print('line: off (ops/cadence.json "line": false); nothing done')
        return 0
    store = Store()
    sync_lock = threading.Lock()

    def sync():
        with sync_lock, store.lock:
            git_sync()
    handlers = {'date': h_date, 'duplicate': h_duplicate, 'template': Template(), 'assets': h_assets,
                'text_fit': h_text_fit, 'sound': h_sound, 'build': Build(sync), 'schedule': Schedule()}
    ln = Line(store, handlers, capacity={'build': render_slots()})
    ln.start()
    t_end = time.monotonic() + minutes * 60
    last_cap = last_sync = 0.0
    try:
        while time.monotonic() < t_end:
            if time.monotonic() - last_cap >= capture_every_s:
                last_cap = time.monotonic()
                try:
                    import slipwatch as SW
                    for sid in SW.run() or []:                # with the line on, slipwatch enters slips into the line
                        rec = store.get(sid)
                        if rec:
                            for s in next_stations(rec):
                                ln._push(s, sid)
                except Exception as e:                    # noqa: BLE001
                    print('line: capture: %s: %s' % (type(e).__name__, e))
            if time.monotonic() - last_sync >= sync_every_s:
                last_sync = time.monotonic()
                try:                                      # the waiting clock (14 Dec 2026): records, then the queues
                    import waitclock as WC
                    with store.lock:
                        moved = WC.pass_forward(log=lambda m: None)
                    for st, sid, _ in moved:
                        rec = store.get(sid)
                        if rec:
                            with ln.cv:
                                if st in ln.queues and sid in ln.queues[st]:
                                    ln.queues[st].remove(sid)
                            for s2 in next_stations(rec):
                                ln._push(s2, sid)
                except Exception as e:                    # noqa: BLE001
                    print('line: waitclock: %s: %s' % (type(e).__name__, e))
                sync()
                ln.rebuild_new()
            time.sleep(2)
    finally:
        ln.stop()
        sync()
    return 0




def main(argv):
    if argv[:1] == ['run']:
        m = float(argv[argv.index('--minutes') + 1]) if '--minutes' in argv else 9.0
        return run_driver(m)
    if argv[:1] == ['state']:
        st = _load(os.path.join(LINE_DIR, 'state.json'), {}) or {}
        for k in KEYS:
            v = st.get(k) or {}
            print('%-13s %-7s %-40s queue %d  last %s' % (k, v.get('state', '-'), str(v.get('story', ''))[:40],
                                                         len(v.get('queue') or []), (v.get('last') or {}).get('result', '')))
        return 0
    if argv[:1] == ['show'] and len(argv) > 1:
        print(json.dumps(Store().get(argv[1]), ensure_ascii=False, indent=1))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
