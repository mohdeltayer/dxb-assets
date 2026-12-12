#!/usr/bin/env python3
"""Replay of the continuous line (Mohammad, 12 Dec 2026, order "Stations: work as a continuous line", part 1).

  python3 ops/replay/line.py [--n 20] [--out ops/replay/results/line.json]
  python3 ops/replay/run.py line                      (the same)

The last N stories that reached a render (newsroom/serverpost.jsonl ready or scheduled rows, with their job in
jobs/done, story file, slipwatch hand-over and render-times entry) are run two ways, offline:

(a) Same result per story. The stations' own code, unchanged, on the job as it went to the render:
    old  the order inside today's render: the text step (autofix.text, text fit first), then sound (plan, F1/F4),
         then the assets station (station_assets.run), each after the other;
    line the real engine (templates/line.py, its threads and queues, an in-memory store): date, duplicate, then
         assets and text fit side by side on their own copies, joined, then sound; then the render's own text step
         with the stations the line stamped skipped.
    Same means: every station's result and note identical, and the job that goes to the encode identical (records
    aside). The render, qc and the schedule decision read only that job, so their recorded results stand for both.
    (The network steps of the assets station are off in the replay, the same way in both.)
(b) Time from the first station to scheduled. Old: the recorded times (slipwatch's hand-over, then the first ready or
    scheduled row in serverpost.jsonl). Line: a discrete-event model of the line on the same stories with the recorded
    durations: the slip build as recorded (slip.yml); the pre-render stations as measured in (a), and once more at their
    full budgets (the pessimistic case); the render as its recorded encode time plus the start-up it took when nothing
    was queued (the lower quartile of slip-to-render waits), on the render slots of server-lanes.json, which the other
    renders of the window still hold at their recorded times; the schedule station at the render's end plus the
    Director's 20 minutes (the unchanged rule) plus one 20-second poll, where the old sweep waited for a keeper tick.

Writes ops/replay/results/line.json and prints the two numbers.
"""
import copy
import datetime as dt
import heapq
import json
import os
import statistics
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'templates'))
UTC = dt.timezone.utc
OUT = os.path.join(ROOT, 'ops', 'replay', 'results', 'line.json')
DIRECTOR_WAIT_S = 20 * 60          # serverpost.WAIT_MIN, unchanged
POLL_S = 20                        # the line's schedule poll


def _t(s):
    if not s:
        return None
    s = str(s).replace('Z', '+00:00')
    if len(s) == 16 + 6 and s[10] == 'T' and s.count(':') == 2:      # 2026-12-12T01:48+00:00
        s = s[:16] + ':00' + s[16:]
    try:
        x = dt.datetime.fromisoformat(s)
        return x if x.tzinfo else x.replace(tzinfo=UTC)
    except ValueError:
        return None


def load(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def jsonl(p):
    out = []
    for ln in open(p, encoding='utf-8') if os.path.exists(p) else []:
        try:
            out.append(json.loads(ln))
        except ValueError:
            pass
    return out


# ---------------------------------------------------------------------------------------------------------------
def pick(n=20):
    rows = jsonl(os.path.join(ROOT, 'newsroom', 'serverpost.jsonl'))
    sw = load(os.path.join(ROOT, 'newsroom', 'slipwatch.json'), {}) or {}
    times = load(os.path.join(ROOT, 'templates', 'assets', 'render-times.json'), []) or []
    by_name = {}
    for e in times:
        by_name.setdefault(e.get('name'), e)
    firsts = {}
    for r in rows:
        if r.get('state') in ('ready', 'scheduled') and r.get('story'):
            firsts.setdefault(r['story'], r)
    order = sorted(firsts.values(), key=lambda r: r.get('at') or '', reverse=True)
    out, skipped = [], []
    for r in order:
        sid, base = r['story'], r.get('base')
        job = load(os.path.join(ROOT, 'jobs', 'done', '%s.json' % base))
        story = load(os.path.join(ROOT, 'newsroom', 'stories', '%s.json' % sid))
        slip = load(os.path.join(ROOT, 'newsroom', 'slips', '%s.json' % sid))
        rt = by_name.get(os.path.basename(r.get('out') or ''))
        hand = (sw.get(sid) or {}).get('dispatched_at')
        miss = [k for k, v in (('job', job), ('story', story), ('slip', slip), ('render', rt), ('slipwatch', hand))
                if not v]
        if miss:
            skipped.append({'story': sid, 'missing': miss})
            continue
        out.append({'id': sid, 'base': base, 'job': job, 'story': story, 'slip': slip, 'render': rt, 'row': r,
                    'start': _t(hand), 'built': _t(slip.get('at')), 'end_old': _t(r.get('at'))})
        if len(out) >= n:
            break
    return out, skipped, times


# ---------------------------------------------------------------------------------------------------------------
# (a) same result
# ---------------------------------------------------------------------------------------------------------------
def clean(job):
    import line as L
    return {k: v for k, v in job.items() if k not in L.RECORD_KEYS}


def results_of(job):
    st = job.get('stations') or {}
    return {k: {'result': (st.get(k) or {}).get('result'), 'what': (st.get(k) or {}).get('what', '')}
            for k in ('assets', 'text_fit', 'sound')}


def old_way(job, story):
    """Today's render order, one after the other."""
    import autofix as AF
    import station_assets as SA
    import station_sound as SS
    import line as L
    L.LOADED.clear()
    j = copy.deepcopy(job)
    secs = {}
    t = time.monotonic()
    AF.text(j, font=False)
    secs['text_fit'] = time.monotonic() - t
    t = time.monotonic()
    SS.plan(j, log=lambda m: None)
    secs['sound'] = time.monotonic() - t
    t = time.monotonic()
    SA.run(j, story, net=False, warn=None)
    secs['assets'] = time.monotonic() - t
    return j, secs


def line_way(c):
    """The real engine on one story, then the render's own text step with the line's stations skipped."""
    import autofix as AF
    import line as L
    import station_assets as SA
    import station_date as SD
    import station_duplicate as DU
    import station_sound as SS
    import textfit as TF
    rel = 'jobs/live/%s.json' % c['base']
    job0 = copy.deepcopy(c['job'])

    class Done:
        def __init__(self, upd=None):
            self.upd = upd

        def start(self, rec):
            return 'x'

        def poll(self, rec, tok):
            return {'result': 'pass', 'note': 'recorded', 'updates': dict(self.upd or {})}

    def h_date(rec, job):
        o, e = SD.door(dict(c['story']), c['start'], stamp=False)
        return {'result': e['result'], 'note': e.get('what', ''),
                'updates': {k: o[k] for k in ('deadline', 'big') if o.get(k) not in (None, '')}}

    def h_dup(rec, job):
        r = DU.run_case(c['id'], moment=c['start'] - dt.timedelta(minutes=1))
        return {'result': 'pass' if r and r['action'] in DU.P.OK else 'fallback', 'note': (r or {}).get('line', '')[:200]}

    def h_assets(rec, job):
        res, what = SA.run(job, c['story'], net=False, warn=None)
        return {'result': res, 'note': what, 'job': job}

    def h_tf(rec, job):
        r = TF.fit_job(job)
        return {'result': r['result'], 'note': r.get('what', ''), 'job': job}

    def h_sound(rec, job):
        d = SS.plan(job, log=lambda m: None)
        return {'result': d.get('result', 'pass'), 'note': d.get('what', ''), 'job': job}

    with tempfile.TemporaryDirectory() as tmp:
        store = L.Store(root=tmp, repo=tmp, jobs={rel: job0})
        L.enter(store, c['id'], slip=dict(c['story']))
        hs = {'date': h_date, 'duplicate': h_dup, 'template': Done({'job': rel}), 'assets': h_assets,
              'text_fit': h_tf, 'sound': h_sound, 'build': Done(), 'schedule': Done()}
        ln = L.Line(store, hs, budgets={}, poll_s=0.005, idle_s=0.005, log=lambda m: None)
        ln.start()
        ok = ln.drain(120)
        ln.stop()
        rec = store.get(c['id'])
        j = store.jobs[rel]
    L.LOADED.clear()
    L.LOADED.update(L.valid_stamp(j))                     # render_job.mark_loaded with the switch on
    stamped = bool(L.LOADED)
    AF.text(j, font=False)                                # the render's text step; text fit skipped when stamped
    L.restamp(j, stamped)
    L.LOADED.clear()
    secs = {k: (rec['done'].get(k) or {}).get('secs', 0) for k in ('date', 'duplicate', 'assets', 'text_fit', 'sound')}
    return j, rec, secs, ok


def compare(c):
    jo, so = old_way(c['job'], c['story'])
    jl, rec, sl, ok = line_way(c)
    ro, rl = results_of(jo), results_of(jl)
    diffs = []
    for k in ro:
        if ro[k] != rl[k]:
            diffs.append('%s: old %s, line %s' % (k, ro[k], rl[k]))
    a, b = clean(jo), clean(jl)
    for k in sorted(set(a) | set(b)):
        if json.dumps(a.get(k), sort_keys=True, ensure_ascii=False) != json.dumps(b.get(k), sort_keys=True,
                                                                                ensure_ascii=False):
            diffs.append('job key %s differs' % k)
    return {'story': c['id'], 'same': not diffs and ok, 'diffs': diffs, 'stations_old': ro, 'stations_line': rl,
            'line_record': {k: v.get('result') for k, v in (rec.get('done') or {}).items()},
            'drained': ok, 'secs_line': sl, 'secs_old': so,
            'render_qc': c['row'].get('qc') or 'pass', 'schedule_state': c['row'].get('state')}


# ---------------------------------------------------------------------------------------------------------------
# (b) time: a discrete-event model of the line
# ---------------------------------------------------------------------------------------------------------------
def render_secs(e):
    return float(e.get('total') or 60.0 * float(e.get('render_min') or 1.5))


def simulate(cases, measured, background, slots, startup_s, budgets=None):
    """Returns {story id: finish datetime}. Stations: date, duplicate (one worker each), template (the slip build,
    recorded, no limit), assets and text_fit side by side (one worker each), sound, build (render slots shared with
    the background renders at their recorded times), schedule (render end + Director wait + one poll)."""
    import line as L
    t0 = min(c['start'] for c in cases)
    sec = lambda x: (x - t0).total_seconds()        # noqa: E731
    dur = {}
    for c in cases:
        m = measured.get(c['id'], {})
        d = {k: max(0.05, m.get(k, 0.05)) for k in ('date', 'duplicate', 'assets', 'text_fit', 'sound')}
        if budgets:
            d.update({k: budgets[k] * 60 for k in budgets})
        d['template'] = max(0.0, sec(c['built']) - sec(c['start']))
        d['build'] = startup_s + render_secs(c['render'])
        dur[c['id']] = d
    recs = {c['id']: {'id': c['id'], 'deadline': c['story'].get('deadline'), 'big': c['story'].get('big'),
                      'entered_at': c['start'].strftime('%Y-%m-%dT%H:%M:%SZ')} for c in cases}
    free_at = {'date': [0.0], 'duplicate': [0.0], 'assets': [0.0], 'text_fit': [0.0], 'sound': [0.0]}
    # render slots: each slot is a list of busy intervals from the background renders
    busy = [[] for _ in range(slots)]
    for i, (a, b) in enumerate(sorted(background)):
        k = min(range(slots), key=lambda s: busy[s][-1][1] if busy[s] else -1e18)
        busy[k].append((sec(a), sec(b)))
    ready = {c['id']: sec(c['start']) for c in cases}
    fin = {}
    # process station by station in FLOW order; inside a station, stories by arrival then line order (deadline, Big)
    stage_done = dict(ready)
    for st in ('date', 'duplicate', 'template', 'pre', 'sound', 'build'):
        order = sorted(stage_done, key=lambda s: (stage_done[s], L.order_key(recs[s])))
        new = {}
        if st == 'template':
            for s in order:
                new[s] = stage_done[s] + dur[s]['template']
        elif st == 'pre':
            fa, ft = free_at['assets'], free_at['text_fit']
            for s in order:
                a0 = max(stage_done[s], fa[0])
                fa[0] = a0 + dur[s]['assets']
                b0 = max(stage_done[s], ft[0])
                ft[0] = b0 + dur[s]['text_fit']
                new[s] = max(fa[0], ft[0])
        elif st == 'build':
            # a priority queue over arrival: at each slot opening, the waiting story with the best line order goes
            pending = sorted(order, key=lambda s: stage_done[s])
            waiting = []
            clock = 0.0
            while pending or waiting:
                while pending and stage_done[pending[0]] <= clock:
                    s = pending.pop(0)
                    heapq.heappush(waiting, (L.order_key(recs[s]), s))
                if not waiting:
                    clock = stage_done[pending[0]]
                    continue
                _k, s = heapq.heappop(waiting)
                need = dur[s]['build']
                best = None
                for k in range(slots):
                    t = _slot_fit(busy[k], clock, need)
                    if best is None or t < best[0]:
                        best = (t, k)
                start, k = best
                if pending and stage_done[pending[0]] < start:
                    heapq.heappush(waiting, (_k, s))      # someone else may arrive first with a better order
                    clock = max(clock + 1, min(start, stage_done[pending[0]]))
                    continue
                busy[k].append((start, start + need))
                busy[k].sort()
                new[s] = start + need
                clock = start
        else:
            for s in order:
                b0 = max(stage_done[s], free_at[st][0])
                free_at[st][0] = b0 + dur[s][st]
                new[s] = free_at[st][0]
        stage_done = new
    for s, t in stage_done.items():
        fin[s] = t0 + dt.timedelta(seconds=t + DIRECTOR_WAIT_S + POLL_S)
    return fin


def _slot_fit(intervals, t, need):
    """The earliest start >= t in a slot with `need` seconds free."""
    for a, b in intervals:
        if t + need <= a:
            return t
        if b > t:
            t = b
    return t


def timing(cases, measured, times):
    starts = [c['start'] for c in cases]
    lo, hi = min(starts), max(c['end_old'] for c in cases)
    mine = {os.path.basename(c['row'].get('out') or '') for c in cases}
    bg = []
    for e in times:
        if e.get('name') in mine or e.get('lane') != 'selfhosted':
            continue
        a, b = _t(e.get('queued_at')), _t(e.get('finished_at'))
        if a and b and b >= lo and a <= hi:
            bg.append((a, max(b, a + dt.timedelta(seconds=render_secs(e)))))
    waits = sorted(max(0.0, (_t(c['render'].get('queued_at')) - c['built']).total_seconds()) for c in cases
                   if _t(c['render'].get('queued_at')))
    startup = waits[len(waits) // 4] if waits else 180.0
    lanes = load(os.path.join(ROOT, 'templates', 'assets', 'server-lanes.json'), {}) or {}
    slots = int(lanes.get('render_slots') or 1)
    import stations as ST
    budgets = {k: ST.budget_min(k) or 0 for k in ('assets', 'text_fit', 'sound', 'date', 'duplicate')}
    fin = simulate(cases, measured, bg, slots, startup)
    fin_b = simulate(cases, measured, bg, slots, startup, budgets=budgets)
    rows = []
    for c in cases:
        old = (c['end_old'] - c['start']).total_seconds() / 60
        new = (fin[c['id']] - c['start']).total_seconds() / 60
        newb = (fin_b[c['id']] - c['start']).total_seconds() / 60
        rows.append({'story': c['id'], 'start': c['start'].strftime('%Y-%m-%dT%H:%M:%SZ'),
                     'old_min': round(old, 1), 'line_min': round(new, 1), 'line_budgets_min': round(newb, 1),
                     'old_end': c['end_old'].strftime('%Y-%m-%dT%H:%M:%SZ'),
                     'line_end': fin[c['id']].strftime('%Y-%m-%dT%H:%M:%SZ'),
                     'old_render_wait_min': round(((_t(c['render'].get('queued_at')) or c['built']) - c['built'])
                                                  .total_seconds() / 60, 1)})
    return rows, {'render_slots': slots, 'startup_s': startup, 'background_renders': len(bg),
                  'director_wait_s': DIRECTOR_WAIT_S, 'poll_s': POLL_S, 'budgets_min': budgets}


def main(argv):
    n = int(argv[argv.index('--n') + 1]) if '--n' in argv else 20
    out = argv[argv.index('--out') + 1] if '--out' in argv else OUT
    cases, skipped, times = pick(n)
    same = [compare(c) for c in cases]
    measured = {r['story']: r['secs_line'] for r in same}
    rows, model = timing(cases, measured, times)
    s_old = sum(r['old_min'] for r in rows)
    s_new = sum(r['line_min'] for r in rows)
    s_newb = sum(r['line_budgets_min'] for r in rows)
    summary = {
        'stories': len(cases),
        'same_result': sum(1 for r in same if r['same']),
        'different': [{'story': r['story'], 'diffs': r['diffs']} for r in same if not r['same']],
        'total_old_min': round(s_old, 1), 'total_line_min': round(s_new, 1),
        'total_line_at_full_budgets_min': round(s_newb, 1),
        'note_outliers': 'stories whose old time exceeds 6 h (the sweep window) were scheduled by hand on a later '
                         'day, not by the pipeline; the totals without them are given apart',
        'outliers': [r['story'] for r in rows if r['old_min'] > 360],
        'total_old_without_outliers_min': round(sum(r['old_min'] for r in rows if r['old_min'] <= 360), 1),
        'total_line_without_outliers_min': round(sum(r['line_min'] for r in rows if r['old_min'] <= 360), 1),
        'median_old_min': round(statistics.median(r['old_min'] for r in rows), 1) if rows else None,
        'median_line_min': round(statistics.median(r['line_min'] for r in rows), 1) if rows else None,
    }
    rep = {'generated_at': dt.datetime.now(UTC).strftime('%Y-%m-%dT%H:%M:%SZ'), 'summary': summary, 'model': model,
           'timing': rows, 'same': same, 'skipped': skipped[:40]}
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(rep, f, ensure_ascii=False, indent=1, default=str)
        f.write('\n')
    print('line replay: same result %d of %d; first station to scheduled, total %.0f min old, %.0f min line '
          '(%.0f min with every pre-render station at its full budget); median %s old, %s line; without the %d '
          'stories scheduled by hand on a later day: %.0f min old, %.0f min line'
          % (summary['same_result'], summary['stories'], s_old, s_new, s_newb, summary['median_old_min'],
             summary['median_line_min'], len(summary['outliers']), summary['total_old_without_outliers_min'],
             summary['total_line_without_outliers_min']))
    for d in summary['different']:
        print('  different:', d['story'], '; '.join(d['diffs'])[:300])
    return 0 if summary['same_result'] == summary['stories'] else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
