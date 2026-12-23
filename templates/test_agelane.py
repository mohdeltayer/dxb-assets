"""Age picks the line, never the end (Mohammad, 13 Dec 2026)."""
import datetime as dt
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import agelane as AL     # noqa: E402

UTC = dt.timezone.utc
F = dt.datetime(2026, 12, 11, 3, 0, tzinfo=UTC)


def at(h):
    return F + dt.timedelta(hours=h)


class Lane(unittest.TestCase):
    def test_thresholds(self):
        self.assertEqual(AL.lane(F, at(10), at(1))['lane'], 'reel')
        self.assertEqual(AL.lane(F, at(18.5), at(1))['lane'], 'stills')
        self.assertEqual(AL.lane(F, at(18.5), at(1), render_started=True)['lane'], 'reel')
        self.assertEqual(AL.lane(F, at(21.5), at(1))['lane'], 'tray')
        self.assertEqual(AL.lane(F, at(23.2), at(1))['lane'], 'quick')
        self.assertEqual(AL.lane(F, at(30), at(1))['lane'], 'quick')          # already past: quick, never dropped
        self.assertEqual(AL.lane(F, at(23.2), at(1), render_started=True)['lane'], 'quick')
        self.assertEqual(AL.lane(F, at(30), at(1), built=True)['lane'], 'reel')

    def test_first_seen_after_24_hours_is_not_picked_up(self):
        r = AL.lane(F, at(40), at(26))
        self.assertEqual(r['lane'], 'not_picked_up')
        self.assertNotIn('dropped', r['reason'])

    def test_reasons_say_moved_never_dropped(self):
        for h, word in ((19, 'moved to stills'), (22, 'moved to roundup'), (23.5, 'moved to quick')):
            r = AL.lane(F, at(h), at(1))
            self.assertTrue(r['reason'].startswith(word), r['reason'])
            self.assertNotIn('dropped', r['reason'])

    def test_order_shortest_time_left_first_inside_each_rank(self):
        items = [{'id': 'a', 'big': False, 'deadline': AL.iso(at(30))},
                 {'id': 'b', 'big': True, 'deadline': AL.iso(at(40))},
                 {'id': 'c', 'big': False, 'deadline': AL.iso(at(25))},
                 {'id': 'd', 'big': True, 'deadline': AL.iso(at(26))}]
        self.assertEqual([x['id'] for x in sorted(items, key=AL.order_key)], ['d', 'b', 'c', 'a'])


SLIP = {'id': '2026-12-11-test-game-delay', 'headline': 'تأجلت لعبة Test\nإلى 2027', 'title': 'Test delayed',
        'game': 'Test Game', 'label': 'تقرير', 'x': 'تقرير: تأجلت Test Game إلى 2027، بحسب موقع Example.',
        'threads': 'تقرير: تأجلت Test Game إلى 2027.\n\nالمصدر: Example', 'footage': 'steam:1',
        'first_report_at': AL.iso(F), 'first_report_search': ['publisher site: nothing earlier', 'JP press: nothing'],
        'quick_image': 'https://example.com/hero.jpg', 'source': 'Example'}


class Moves(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.root, 'newsroom', 'stories'))
        json.dump({'rule': 'x', 'items': []}, open(os.path.join(self.root, 'newsroom', 'tray.json'), 'w'))

    def tearDown(self):
        shutil.rmtree(self.root)

    def test_tray_then_quick_from_the_tray(self):
        AL.to_tray(SLIP, 'moved to roundup: 2.5 h left', at(21.5), root=self.root)
        tray = json.load(open(os.path.join(self.root, 'newsroom', 'tray.json')))
        self.assertEqual(tray['items'][0]['state'], 'waiting')
        story = json.load(open(os.path.join(self.root, 'newsroom', 'stories', SLIP['id'] + '.json')))
        self.assertEqual(story['stations']['date']['result'], 'fallback')
        self.assertTrue(story['stations']['date']['what'].startswith('moved to roundup'))
        moved = AL.tray_sweep(at(23.5), root=self.root, run=False)
        self.assertEqual([m[0] for m in moved], [SLIP['id']])
        tray = json.load(open(os.path.join(self.root, 'newsroom', 'tray.json')))
        self.assertEqual(tray['items'][0]['state'], 'moved_quick')
        rows = [json.loads(l) for l in open(os.path.join(self.root, 'newsroom', 'quickpost.jsonl'))]
        self.assertEqual(rows[-1]['state'], 'ready')
        self.assertIn('lane:quick', rows[-1]['labels'])

    def test_one_quick_post_per_story(self):
        AL.to_quick(SLIP, 'moved to quick: 0.5 h left', at(23.5), root=self.root, run=False)
        AL.to_quick(SLIP, 'moved to quick: past', at(25), root=self.root, run=False)
        rows = [l for l in open(os.path.join(self.root, 'newsroom', 'quickpost.jsonl')) if l.strip()]
        self.assertEqual(len(rows), 1)

    def test_build_takes_the_lane(self):
        import slip as S
        with mock.patch.object(AL, 'on', return_value=True), \
                mock.patch.object(S, 'first_seen', return_value=AL.iso(at(1))), \
                mock.patch('publercheck.require', return_value=None), \
                mock.patch('publercheck.from_logs', return_value=[]), \
                mock.patch('publercheck.snapshot_posts', return_value=[]), \
                mock.patch.object(S, 'problems', return_value=[]), \
                mock.patch.object(S, 'review_problems', return_value=[]), \
                mock.patch.object(S, 'server_grammar', side_effect=lambda s: (s, [])), \
                mock.patch.object(S, 'date_station', side_effect=lambda s, n: (s, [])):
            r = S.build(dict(SLIP), lane='live', resolve=False, root=self.root, now=at(23.5))
            self.assertEqual(r['state'], 'quick_only')
            self.assertTrue(r['quick_only_reason'].startswith('moved to quick'))
            r = S.build(dict(SLIP, id=SLIP['id'] + '-b'), lane='live', resolve=False, root=self.root, now=at(22))
            self.assertEqual(r['state'], 'tray')
            self.assertEqual(r['age_lane'], 'tray')

    def test_first_seen_late_is_refused_as_before(self):
        import slip as S
        with mock.patch.object(AL, 'on', return_value=True), \
                mock.patch.object(S, 'first_seen', return_value=AL.iso(at(30))), \
                mock.patch('publercheck.require', return_value=None), \
                mock.patch('publercheck.from_logs', return_value=[]), \
                mock.patch('publercheck.snapshot_posts', return_value=[]), \
                mock.patch.object(S, 'problems', return_value=[]), \
                mock.patch.object(S, 'review_problems', return_value=[]), \
                mock.patch.object(S, 'server_grammar', side_effect=lambda s: (s, [])), \
                mock.patch.object(S, 'date_station', side_effect=lambda s, n: (s, [])):
            r = S.build(dict(SLIP), lane='live', resolve=False, root=self.root, now=at(31))
            self.assertEqual(r['state'], 'failed')
            self.assertTrue(r['problems'])


if __name__ == '__main__':
    unittest.main()


class Sweep(unittest.TestCase):
    def test_server_sweep_moves_and_never_drops(self):
        import slipwatch as SW
        import slip as S
        state = {'s-quick': {'state': 'missing', 'first_seen': AL.iso(at(1))},
                 's-tray': {'state': 'failed', 'first_seen': AL.iso(at(1))},
                 's-late': {'state': 'missing', 'first_seen': AL.iso(at(26))}}
        firsts = {'s-quick': F, 's-tray': F + dt.timedelta(hours=1.5), 's-late': F}
        moved = []
        with mock.patch.object(SW, '_switch', return_value=True), mock.patch.object(AL, 'on', return_value=True), \
                mock.patch.object(SW, '_get', side_effect=lambda u, t, raw=False: json.dumps(
                    dict(SLIP, id=u.split('/')[-1].split('.json')[0],
                         first_report_at=AL.iso(firsts[u.split('/')[-1].split('.json')[0]])))), \
                mock.patch.object(S, 'fill_age', side_effect=lambda s: (s, [])), \
                mock.patch.object(SW, 'date_door', side_effect=lambda s, n: s), \
                mock.patch.object(AL, 'tray_sweep', return_value=[]), \
                mock.patch.object(AL, 'has_quick', return_value=False), \
                mock.patch.object(AL, 'to_quick', side_effect=lambda s, w, n: moved.append(('quick', s['id'])) or
                                  {'dispatched': True}), \
                mock.patch.object(AL, 'to_tray', side_effect=lambda s, w, n: moved.append(('tray', s['id']))):
            SW.autoexpire(state, 'tok', at(23.5))
        self.assertIn(('quick', 's-quick'), moved)
        self.assertIn(('tray', 's-tray'), moved)          # 1.5 h later first report: 2.0 h left at 23.5
        self.assertEqual(state['s-quick']['state'], 'quick_only')
        self.assertEqual(state['s-tray']['state'], 'tray')
        self.assertEqual(state['s-late']['state'], 'expired')
        for e in state.values():
            self.assertNotIn('dropped', str(e.get('note', '')))


class Base64Read(unittest.TestCase):
    def test_sweep_reads_the_contents_api_metadata(self):
        import base64
        import slipwatch as SW
        meta = json.dumps({'encoding': 'base64', 'sha': 'x', 'content': base64.b64encode(
            json.dumps(dict(SLIP, id='s-old', first_report_at=AL.iso(F))).encode()).decode()})
        state = {'s-old': {'state': 'missing', 'first_seen': AL.iso(at(30))}}
        with mock.patch.object(SW, '_switch', return_value=True), mock.patch.object(AL, 'on', return_value=True), \
                mock.patch.object(SW, '_get', return_value=meta), mock.patch.object(AL, 'tray_sweep', return_value=[]), \
                mock.patch.object(SW, 'date_door', side_effect=lambda s, n: s):
            SW.autoexpire(state, 'tok', at(40))
        self.assertEqual(state['s-old']['state'], 'expired')
