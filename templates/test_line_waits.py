"""18 Dec 2026: a story the build keeps back says why; a failed render's own result ends the build at once.
python3 -m pytest templates/test_line_waits.py -q"""
import datetime as dt
import json
import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import line as L  # noqa: E402
import renderfail as RF  # noqa: E402
from test_line import Ext, handlers, mk, seed_jobs  # noqa: E402


class Gated(Ext):
    def __init__(self):
        super().__init__()
        self.ok = False

    def ready(self, rec):
        return (True, 'approved') if self.ok else (False, 'the approval is void: a word changed after it was given')


def test_kept_back_says_why_then_starts():
    with tempfile.TemporaryDirectory() as tmp:
        st = mk(tmp)
        sid = '2026-12-18-gated'
        seed_jobs(st, [sid])
        L.enter(st, sid, slip={})
        b = Gated()
        ln = L.Line(st, handlers(build=b), capacity={'build': 1}, budgets={}, poll_s=0.01, idle_s=0.01)
        ln.start()
        time.sleep(0.5)
        rec = st.get(sid)
        assert rec['waiting']['station'] == 'build' and 'void' in rec['waiting']['why']
        assert 'void' in ln.state['build'].get('why', '')
        b.ok = True
        assert ln.drain(10)
        ln.stop()
        rec = st.get(sid)
        assert 'waiting' not in rec and rec['outcome'] == 'scheduled'
        assert 'why' not in ln.state['build']


def test_renderfail_summarise():
    q, why = RF.summarise({'findings': []}, 'x\nrender_job: quick only (assets station): one distinct official '
                                             'picture: 3.8 s of story, under 8 s\n')
    assert q and why.startswith('quick only: one distinct')
    q, why = RF.summarise({'findings': [{'detail': 'cover hook: unreadable text'}]}, '')
    assert not q and 'cover hook' in why


def _poll_with(fail, token):
    orig = L._origin
    L._origin = lambda p: fail if p.startswith('newsroom/render-fail/') else None
    try:
        return L.Build().poll({'job': 'jobs/live/x.json'}, token)
    finally:
        L._origin = orig


def test_build_poll_reads_render_fail():
    tok = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=3)).strftime('%Y-%m-%dT%H:%M:%SZ')
    now = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    r = _poll_with({'at': now, 'quick_only': True, 'reason': 'quick only: one picture'}, tok)
    assert r['finish'] == 'quick_only'
    r = _poll_with({'at': now, 'quick_only': False, 'reason': 'cover hook too long'}, tok)
    assert r['stop'] == 'render' and 'cover hook' in r['note']
    old = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=5)).strftime('%Y-%m-%dT%H:%M:%SZ')
    assert _poll_with({'at': old, 'quick_only': True}, tok) is None       # an older failure is not this render


def test_renderfail_write(tmp_path=None):
    with tempfile.TemporaryDirectory() as tmp:
        qc = os.path.join(tmp, 'qc.json')
        json.dump({'verdict': 'fail', 'findings': [{'detail': 'text check: 1 problem'}]}, open(qc, 'w'))
        rec = RF.write('jobs/live/abc.json', qc, None, 7, root=tmp)
        assert rec['job'] == 'abc' and os.path.exists(os.path.join(tmp, 'newsroom', 'render-fail', 'abc.json'))


if __name__ == '__main__':
    for n, f in list(globals().items()):
        if n.startswith('test_'):
            f()
            print('ok', n)


def test_no_lone_word_row_when_a_smaller_size_fits():
    import textfit as TF
    t = 'تضم توسعة Starfield: Shattered Space'          # 18 Dec 2026: re-broken as «تضم» alone over the Latin run
    assert TF.wrap(t, 54) is None                        # the caller steps down
    assert TF.wrap(t, 44) == [t]
