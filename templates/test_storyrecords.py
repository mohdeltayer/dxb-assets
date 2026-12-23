"""Story records close by themselves (15 Dec 2026): release writes published, replaced closes done, sweep marks
overdue 2 h past the slot, the audit counts only open records over 24 h."""
import datetime as dt
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import storyrecords as SR  # noqa: E402

UTC = dt.timezone.utc


def run():
    root = tempfile.mkdtemp()
    os.makedirs(os.path.join(root, 'newsroom'))
    t0 = dt.datetime(2026, 12, 15, 12, 0, tzinfo=UTC)
    SR.scheduled('a', 'reel', '2026-12-15T12:00:00Z', root=root)
    SR.release('a', 'quick', at='2026-12-15T12:05:00Z', root=root)
    assert SR.load(root)['a']['state'] == 'quick_out', 'a quick post never closes a Reel story'
    assert SR.owed(t0 + dt.timedelta(hours=1), root) == [('a', 0.9)], SR.owed(t0 + dt.timedelta(hours=1), root)
    SR.release('a', 'reel', at='2026-12-15T13:00:00Z', root=root)
    SR.release('q', 'quick', at='2026-12-15T12:05:00Z', root=root)
    assert SR.load(root)['q']['state'] == 'quick_out'
    SR.commission('q', 'quick', root=root)
    assert SR.load(root)['q']['state'] == 'published', 'a quick-commissioned story closes on its quick post'
    r = SR.load(root)['a']
    assert r['state'] == 'published' and r['published_at'] == '2026-12-15T12:05:00Z', r
    assert r['quick_at'] == '2026-12-15T12:05:00Z' and r['reel_at'] == '2026-12-15T13:00:00Z', r
    assert [p['kind'] for p in r['published']] == ['quick', 'reel'], r
    SR.scheduled('b', 'reel', '2026-12-15T12:00:00Z', root=root)
    assert SR.sweep(t0 + dt.timedelta(hours=1), root) == []
    assert SR.sweep(t0 + dt.timedelta(hours=3), root) == ['b']
    assert SR.load(root)['b']['state'] == 'overdue'
    SR.replaced('c', 'c-v2', root=root)
    SR.bank('d', root=root)
    SR.held('e', 'trailer on YouTube only', root=root)
    recs = SR.load(root)
    assert recs['c']['state'] == 'done' and recs['c']['replaced_by'] == 'c-v2'
    later = dt.datetime.now(UTC) + dt.timedelta(days=2)
    st = dict(SR.stale(later, root))
    assert set(st) == {'b'}, st                      # published, done, bank and held-with-reason are not stale
    print('test_storyrecords: 7 checks pass')


if __name__ == '__main__':
    run()
