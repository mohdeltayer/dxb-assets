"""Tests for the continuous line (templates/line.py): queue order, hand-over, budget fallback, restart from records,
parallel independent stations. python3 -m pytest templates/test_line.py -q (or python3 templates/test_line.py)."""
import os
import sys
import tempfile
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import line as L  # noqa: E402


def mk(tmp, jobs=None):
    return L.Store(root=tmp, repo=tmp, jobs={} if jobs is None else jobs)


def passer(name, delay=0.0, log=None, edit=None):
    def h(rec, job):
        if log is not None:
            log.append((name, rec['id'] if rec else None, time.monotonic()))
        time.sleep(delay)
        if job is not None and edit:
            edit(job)
        return {'result': 'pass', 'note': name + ' ok', 'job': job}
    return h


class Ext:
    def __init__(self, ready_after=0.0, result=None):
        self.ready_after, self.result, self.started = ready_after, result or {'result': 'pass'}, {}

    def start(self, rec):
        self.started[rec['id']] = time.monotonic()
        return 'tok-' + rec['id']

    def poll(self, rec, tok):
        if time.monotonic() - self.started.get(rec['id'], 0) < self.ready_after:
            return None
        r = dict(self.result)
        if rec.get('job') is None:
            r['updates'] = {'job': 'jobs/live/%s.json' % rec['id']}
        return r


def handlers(log=None, **over):
    h = {'date': passer('date', log=log), 'duplicate': passer('duplicate', log=log), 'template': Ext(),
         'assets': passer('assets', log=log, edit=lambda j: j.__setitem__('footage', ['a'])),
         'text_fit': passer('text_fit', log=log, edit=lambda j: j.__setitem__('lines', ['t'])),
         'sound': passer('sound', log=log), 'build': Ext(), 'schedule': Ext()}
    h.update(over)
    return h


def seed_jobs(store, ids):
    for sid in ids:
        store.jobs['jobs/live/%s.json' % sid] = {'name': sid, 'lines': ['x'], 'footage': []}


def test_queue_order_deadline_then_big():
    with tempfile.TemporaryDirectory() as tmp:
        st = mk(tmp)
        L.enter(st, '2026-12-12-late', slip={'deadline': '2026-12-13T10:00:00Z'})
        L.enter(st, '2026-12-12-small', slip={'deadline': '2026-12-12T20:10:00Z'})
        L.enter(st, '2026-12-12-big', slip={'deadline': '2026-12-12T20:40:00Z', 'big': True})
        ln = L.Line(st, handlers(), budgets={})
        ln.rebuild()
        assert ln.queues['date'] == ['2026-12-12-big', '2026-12-12-small', '2026-12-12-late']


def test_hand_over_runs_every_station_and_stamps_job():
    with tempfile.TemporaryDirectory() as tmp:
        st = mk(tmp)
        seed_jobs(st, ['2026-12-12-a'])
        L.enter(st, '2026-12-12-a', slip={'deadline': '2026-12-13T00:00:00Z'})
        ln = L.Line(st, handlers(), budgets={}, poll_s=0.01, idle_s=0.01)
        ln.start()
        assert ln.drain(10)
        ln.stop()
        rec = st.get('2026-12-12-a')
        assert set(rec['done']) == {'date', 'duplicate', 'template', 'assets', 'text_fit', 'sound', 'build', 'schedule'}
        assert rec['finished_at'] and rec['outcome'] == 'scheduled'
        job = st.jobs['jobs/live/2026-12-12-a.json']
        assert job['footage'] == ['a'] and job['lines'] == ['t']          # both parallel stations kept
        assert L.valid_stamp(job) == {'assets', 'text_fit', 'sound'}
        state = L._load(os.path.join(tmp, 'state.json'))
        assert set(state) == set(L.KEYS) and state['schedule']['last']['result'] == 'pass'


def test_station_never_waits_for_later_stations():
    """While the render holds story A, the earlier stations finish B and C."""
    with tempfile.TemporaryDirectory() as tmp:
        st = mk(tmp)
        ids = ['2026-12-12-a', '2026-12-12-b', '2026-12-12-c']
        seed_jobs(st, ids)
        for i, sid in enumerate(ids):
            L.enter(st, sid, slip={'deadline': '2026-12-13T0%d:00:00Z' % i})
        build = Ext(ready_after=0.6)
        ln = L.Line(st, handlers(build=build), capacity={'build': 1}, budgets={}, poll_s=0.01, idle_s=0.01)
        ln.start()
        time.sleep(0.4)
        recs = {s: st.get(s) for s in ids}
        assert all('sound' in recs[s]['done'] for s in ids)              # all three past sound, one render running
        assert sum(1 for s in ids if 'build' in (recs[s].get('inflight') or {})) == 1
        assert ln.drain(10)
        ln.stop()
        assert all(st.get(s)['outcome'] == 'scheduled' for s in ids)


def test_budget_fallback_hands_on():
    with tempfile.TemporaryDirectory() as tmp:
        st = mk(tmp)
        seed_jobs(st, ['2026-12-12-slow'])
        L.enter(st, '2026-12-12-slow', slip={})
        slow = passer('assets', delay=1.5, edit=lambda j: j.__setitem__('footage', ['never']))
        ln = L.Line(st, handlers(assets=slow), budgets={'assets': 0.01}, poll_s=0.01, idle_s=0.01)   # 0.6 s
        ln.start()
        assert ln.drain(10)
        ln.stop()
        rec = st.get('2026-12-12-slow')
        assert rec['done']['assets']['result'] == 'fallback' and 'budget' in rec['done']['assets']['note']
        assert rec['outcome'] == 'scheduled'
        assert st.jobs['jobs/live/2026-12-12-slow.json']['footage'] == []   # handed on as it came


def test_stop_leaves_the_line():
    with tempfile.TemporaryDirectory() as tmp:
        st = mk(tmp)
        L.enter(st, '2026-12-12-dup', slip={})
        dup = lambda rec, job: {'result': 'fallback', 'note': 'same game and fact', 'stop': 'overlap'}  # noqa: E731
        ln = L.Line(st, handlers(duplicate=dup), budgets={}, poll_s=0.01, idle_s=0.01)
        ln.start()
        assert ln.drain(10)
        ln.stop()
        rec = st.get('2026-12-12-dup')
        assert rec['stopped']['reason'] == 'overlap' and 'template' not in rec['done']


def test_restart_from_records():
    with tempfile.TemporaryDirectory() as tmp:
        st = mk(tmp)
        seed_jobs(st, ['2026-12-12-r1', '2026-12-12-r2'])
        r1 = L.enter(st, '2026-12-12-r1', slip={}, job='jobs/live/2026-12-12-r1.json')
        r1['done'] = {k: {'result': 'pass'} for k in ('date', 'duplicate', 'template', 'assets')}
        st.put(r1)
        r2 = L.enter(st, '2026-12-12-r2', slip={}, job='jobs/live/2026-12-12-r2.json')
        r2['done'] = {k: {'result': 'pass'} for k in ('date', 'duplicate', 'template', 'assets', 'text_fit', 'sound')}
        r2['inflight'] = {'build': {'token': 'tok-r2', 'since': '2026-12-12T10:00:00Z'}}
        st.put(r2)
        log = []
        build = Ext()
        ln = L.Line(st, handlers(log=log, build=build), budgets={}, poll_s=0.01, idle_s=0.01)
        ln.rebuild()
        assert ln.queues['text_fit'] == ['2026-12-12-r1'] and not ln.queues['assets']
        assert ln.inflight['build'] == {'2026-12-12-r2': 'tok-r2'}          # polled again, not started twice
        ln.start()
        assert ln.drain(10)
        ln.stop()
        assert '2026-12-12-r2' not in build.started
        assert not [x for x in log if x[0] in ('date', 'duplicate', 'assets')]   # nothing done twice
        assert st.get('2026-12-12-r1')['outcome'] == st.get('2026-12-12-r2')['outcome'] == 'scheduled'


def test_parallel_stations_overlap_in_time():
    with tempfile.TemporaryDirectory() as tmp:
        st = mk(tmp)
        seed_jobs(st, ['2026-12-12-p'])
        L.enter(st, '2026-12-12-p', slip={})
        log = []
        h = handlers(log=log, assets=passer('assets', 0.3, log, lambda j: j.__setitem__('footage', ['a'])),
                     text_fit=passer('text_fit', 0.3, log, lambda j: j.__setitem__('lines', ['t'])))
        ln = L.Line(st, h, budgets={}, poll_s=0.01, idle_s=0.01)
        t0 = time.monotonic()
        ln.start()
        assert ln.drain(10)
        ln.stop()
        starts = {n: t for n, _s, t in log}
        assert abs(starts['assets'] - starts['text_fit']) < 0.25           # both started together
        rec = st.get('2026-12-12-p')
        assert rec['done']['assets'] and rec['done']['text_fit']           # the record shows both
        assert time.monotonic() - t0 < 2


def test_merge_clash_reruns_later_station():
    base = {'lines': ['x'], 'footage': []}
    a = {'lines': ['dropped beat'], 'footage': ['f'], 'stations': {'assets': {'result': 'fixed'}}}
    t = {'lines': ['fitted'], 'footage': [], 'stations': {'text_fit': {'result': 'fixed'}}}
    seen = []
    out, note = L.merge(base, [('assets', a), ('text_fit', t)],
                        rerun=lambda st, j: (seen.append(st), j.__setitem__('lines', ['refit'])))
    assert seen == ['text_fit'] and out['lines'] == ['refit'] and out['footage'] == ['f']
    assert set(out['stations']) == {'assets', 'text_fit'} and 'ran again' in note


def test_render_skip_only_for_same_version():
    job = {'name': 'x', 'lines': ['a']}
    L.stamp_job(job, ['assets', 'sound'])
    assert L.valid_stamp(job) == {'assets', 'sound'}
    job['stations'] = {'assets': {'result': 'pass'}}                     # records do not change the version
    assert L.valid_stamp(job) == {'assets', 'sound'}
    job['lines'] = ['edited by hand']
    assert L.valid_stamp(job) == set()                                   # an edit: every station runs in the render
    L.restamp(job, True)
    assert L.valid_stamp(job) == {'assets', 'sound'}


if __name__ == '__main__':
    n = 0
    for k, v in list(globals().items()):
        if k.startswith('test_'):
            v()
            n += 1
            print('ok', k)
    print(n, 'tests passed')
