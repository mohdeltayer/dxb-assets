"""The waiting clock (14 Dec 2026): chat-run stations pass on defaults after 20 minutes, Facts stays strict, local line
stations pass forward, the switch keeps it off, and the station board gets the longest wait."""
import datetime as dt
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import waitclock as WC  # noqa: E402

UTC = dt.timezone.utc
NOW = dt.datetime(2026, 12, 14, 13, 0, tzinfo=UTC)


def _root(on=True, built_min=30, queued_min=25):
    r = tempfile.mkdtemp()
    for d in ('ops', 'newsroom/line/stories', 'newsroom/stories', 'newsroom/stations'):
        os.makedirs(os.path.join(r, d))
    json.dump({'line_wait_clock': on, 'line_wait_min': 20}, open(os.path.join(r, 'ops', 'cadence.json'), 'w'))
    t = lambda m: (NOW - dt.timedelta(minutes=m)).strftime('%Y-%m-%dT%H:%M:%SZ')  # noqa: E731
    built = {'id': 's-built', 'title': 'built story', 'entered_at': t(60), 'done': {
        'date': {'at': t(60)}, 'duplicate': {'at': t(60)}, 'template': {'at': t(built_min)},
        'assets': {'at': t(29)}, 'text_fit': {'at': t(29)}, 'sound': {'at': t(29)}},
        'inflight': {'build': {'token': t(28), 'since': t(28)}}}
    queued = {'id': 's-queued', 'title': 'queued story', 'entered_at': t(queued_min), 'done': {}}
    for rec in (built, queued):
        json.dump(rec, open(os.path.join(r, 'newsroom', 'line', 'stories', rec['id'] + '.json'), 'w'))
    json.dump({'title': 'built story', 'headline': 'عنوان القصة', 'footage': [{'file': 'a.mp4', 'url': 'https://x/a.mp4'}]},
              open(os.path.join(r, 'newsroom', 'stories', 's-built.json'), 'w'))
    return r


def _rows(r, st):
    p = os.path.join(r, 'newsroom', 'stations', st + '.jsonl')
    return [json.loads(x) for x in open(p)] if os.path.exists(p) else []


def test_chat_defaults_and_facts_strict():
    r = _root()
    try:
        rows = WC.pass_forward(NOW, r, log=lambda m: None)
        st = {x[0] for x in rows if x[1] == 's-built'}
        assert {'score', 'brief', 'picture', 'template', 'route'} <= st
        assert 'facts' not in st
        assert _rows(r, 'score')[0]['what'].startswith('passed on default: Small')
        assert 'عنوان القصة' in _rows(r, 'brief')[0]['what']
        assert 'a.mp4' in _rows(r, 'picture')[0]['what']
        assert WC.longest(NOW, r)['facts']['min'] >= 20       # still waiting, red on the board
    finally:
        shutil.rmtree(r)


def test_local_station_passed_forward():
    r = _root()
    try:
        WC.pass_forward(NOW, r, log=lambda m: None)
        rec = json.load(open(os.path.join(r, 'newsroom', 'line', 'stories', 's-queued.json')))
        assert rec['done']['date']['result'] == 'fallback'
        assert 'passed forward' in rec['done']['date']['note']
    finally:
        shutil.rmtree(r)


def test_under_limit_and_switch_off():
    r = _root(built_min=10, queued_min=10)
    try:
        assert WC.pass_forward(NOW, r, log=lambda m: None) == []
    finally:
        shutil.rmtree(r)
    r = _root(on=False)
    try:
        assert WC.pass_forward(NOW, r, log=lambda m: None) == []
        assert WC.longest(NOW, r)                              # the board still shows the waits
    finally:
        shutil.rmtree(r)


def test_inflight_is_not_waiting():
    r = _root()
    try:
        assert not any(st == 'build' for st, *_ in WC.line_waits(NOW, r))
    finally:
        shutil.rmtree(r)


def test_ready_reel_turns_schedule_red():
    """14 Dec 2026: "ready" is not finished; a Reel ready over 20 min and not in Publer is a Schedule wait."""
    r = _root()
    try:
        t = (NOW - dt.timedelta(minutes=35)).strftime('%Y-%m-%dT%H:%M:%SZ')
        with open(os.path.join(r, 'newsroom', 'serverpost.jsonl'), 'w') as f:
            f.write(json.dumps({'at': t, 'story': 's-ready', 'base': 'b', 'out': 'cards/x-reel-v1.mp4', 'state': 'ready'}) + '\n')
            f.write(json.dumps({'at': t, 'story': 's-done', 'base': 'c', 'out': 'cards/y-reel-v1.mp4', 'state': 'ready'}) + '\n')
            f.write(json.dumps({'at': t, 'story': 's-done', 'base': 'c', 'out': 'cards/y-reel-v1.mp4', 'state': 'scheduled'}) + '\n')
        lw = WC.longest(NOW, r)
        assert lw['schedule']['id'] == 's-ready' and lw['schedule']['min'] >= 35
    finally:
        shutil.rmtree(r)
