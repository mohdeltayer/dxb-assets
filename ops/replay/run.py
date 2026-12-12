"""Replay one station on the replay set (Mohammad, 11 Dec 2026, Weekend rollout Block 1: replay before live).

  python3 ops/replay/run.py <station> [--group named|stopped_10dec|published_60|fixture|all] [--out <file>]
  python3 ops/replay/run.py line [--n 20]      (the continuous line: ops/replay/line.py)

A station with its own fixture (FIXTURES, e.g. ops/replay/textfit-fixture.json for text_fit) also runs it as the
group "fixture"; a named case the set marks missing is then covered by that fixture (the named case reports it).

A station goes on only if it fixes its cases and no earlier case comes back. Each station module exposes
  replay_case(case, job, story) -> {"result": "pass"|"fixed"|"fallback", "what": str,
                                     "expect_met": True|False|None, "applies": bool}
run offline on the job as it was rendered (named cases: the job file at the commit of that Reel's render, read
through the GitHub API because the clone is shallow; cached under ops/replay/cache/, which is gitignored).

The report: per group, the cases the station fixed, the ones it could not (expect_met False), and regressions
(a published Reel the station would now stop with a fallback that drops it, the "earlier case comes back" test).
Written to ops/replay/results/<station>.json and printed as one card-ready paragraph.
"""
import base64
import importlib.util
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SET = os.path.join(ROOT, 'ops', 'replay-set.json')
CACHE = os.path.join(ROOT, 'ops', 'replay', 'cache')
RESULTS = os.path.join(ROOT, 'ops', 'replay', 'results')
REPO = 'mohdeltayer/dxb-assets'
FIXTURES = {'text_fit': 'ops/replay/textfit-fixture.json', 'sound': 'ops/replay/sound-fixture.json'}   # a station's own cases (group "fixture")
MODULES = {'assets': 'templates/station_assets.py', 'text_fit': 'templates/textfit.py',
           'duplicate': 'templates/station_duplicate.py', 'date': 'templates/station_date.py',
           'sound': 'templates/station_sound.py'}


def load(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def at_commit(path, sha):
    """One small JSON file as it was at a commit (GitHub contents API; cached)."""
    if not sha:
        return load(os.path.join(ROOT, path))
    os.makedirs(CACHE, exist_ok=True)
    c = os.path.join(CACHE, '%s-%s' % (sha[:12], path.replace('/', '__')))
    if os.path.exists(c):
        return load(c)
    try:
        r = subprocess.run(['gh', 'api', 'repos/%s/contents/%s?ref=%s' % (REPO, path, sha)],
                           capture_output=True, text=True, timeout=60)
        body = json.loads(r.stdout or '{}')
        data = json.loads(base64.b64decode(body.get('content') or '').decode('utf-8'))
    except (OSError, subprocess.SubprocessError, ValueError):
        return load(os.path.join(ROOT, path))
    with open(c, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False)
    return data


def module(station):
    p = os.path.join(ROOT, MODULES[station])
    sys.path.insert(0, os.path.join(ROOT, 'templates'))
    spec = importlib.util.spec_from_file_location('station_' + station, p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def story_of(case):
    sid = case.get('story')
    if not sid and case.get('job'):
        import glob
        hits = sorted(glob.glob(os.path.join(ROOT, 'newsroom', 'stories', '*-%s.json' % case['job'])))
        sid = os.path.basename(hits[-1])[:-5] if hits else None
    return (load(os.path.join(ROOT, 'newsroom', 'stories', sid + '.json'), {}) if sid else {}) or {}


def run(station, groups):
    data = dict(load(SET, {}) or {})
    if station in FIXTURES:
        data['fixture'] = (load(os.path.join(ROOT, FIXTURES[station]), {}) or {}).get('cases', [])
    m = module(station)
    report = {'station': station, 'groups': {}}
    for g in groups:
        rows = []
        for case in data.get(g, []):
            if g == 'named' and station not in (case.get('stations') or []):
                continue
            if case.get('missing') and not case.get('job') and not (g == 'named' and station in FIXTURES):
                rows.append({'case': case.get('case'), 'skipped': case['missing']})
                continue
            jf = case.get('job_file') or ('jobs/done/%s.json' % case['job'] if case.get('job') else None)
            job = at_commit(jf, case.get('commit')) if jf else None
            if not job and case.get('job') and not case.get('job_file'):     # a job still in jobs/live
                job = load(os.path.join(ROOT, 'jobs', 'live', case['job'] + '.json'))
            try:
                r = m.replay_case(case, job or {}, story_of(case))
            except Exception as e:             # a replay never crashes the run; the error is the result
                r = {'result': 'error', 'what': '%s: %s' % (type(e).__name__, e), 'expect_met': False}
            r = dict(r, case=case.get('case') or case.get('story') or case.get('job'))
            rows.append(r)
        report['groups'][g] = rows
    report['summary'] = summarise(report)
    os.makedirs(RESULTS, exist_ok=True)
    with open(os.path.join(RESULTS, station + '.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
        f.write('\n')
    return report


def summarise(report):
    s = {}
    for g, rows in report['groups'].items():
        applies = [r for r in rows if r.get('applies', True) and not r.get('skipped')]
        s[g] = {'cases': len(rows), 'applies': len(applies),
                'fixed': sum(1 for r in applies if r.get('result') == 'fixed'),
                'fallback': sum(1 for r in applies if r.get('result') == 'fallback'),
                'expect_met': sum(1 for r in applies if r.get('expect_met') is True),
                'not_met': [r['case'] for r in applies if r.get('expect_met') is False],
                'errors': [r['case'] for r in rows if r.get('result') == 'error'],
                'skipped': [r['case'] for r in rows if r.get('skipped')]}
        if g == 'published_60':
            s[g]['regressions'] = [r['case'] for r in applies if r.get('drops')]
    s['passes'] = all(not v['not_met'] and not v['errors'] and not v.get('regressions')
                      for v in s.values() if isinstance(v, dict))
    return s


def main(argv):
    if argv[:1] == ['line']:                   # the continuous line (12 Dec 2026): its own replay, ops/replay/line.py
        spec = importlib.util.spec_from_file_location('line_replay', os.path.join(ROOT, 'ops', 'replay', 'line.py'))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return m.main(argv[1:])
    if not argv or argv[0] not in MODULES:
        print(__doc__)
        return 2
    g = argv[argv.index('--group') + 1] if '--group' in argv else 'all'
    groups = ['named', 'stopped_10dec', 'published_60'] + (['fixture'] if argv[0] in FIXTURES else []) \
        if g == 'all' else [g]
    rep = run(argv[0], groups)
    print(json.dumps(rep['summary'], ensure_ascii=False, indent=1))
    return 0 if rep['summary']['passes'] else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
