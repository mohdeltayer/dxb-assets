"""Tests for templates/stations.py (Weekend rollout Block 1, A1 and A4)."""
import json
import os
import tempfile
import unittest

import stations as S


class StationRecord(unittest.TestCase):
    def test_stamp_keeps_latest_and_log(self):
        d = {'id': 'x'}
        S.stamp(d, 'assets', 'fallback', 'no official still', at='2026-12-11T19:00:00Z')
        S.stamp(d, 'assets', 'fixed', 'key art from the store page', at='2026-12-11T19:01:00Z')
        S.stamp(d, 'text_fit', 'pass', at='2026-12-11T19:02:00Z')
        self.assertEqual(d['stations']['assets']['result'], 'fixed')
        self.assertEqual(len(d['stations_log']), 3)
        self.assertEqual(S.line(d), 'assets fixed: key art from the store page · text_fit pass')

    def test_bad_values_refused(self):
        with self.assertRaises(ValueError):
            S.stamp({}, 'colour', 'pass')
        with self.assertRaises(ValueError):
            S.stamp({}, 'assets', 'dropped')

    def test_record_writes_file(self):
        with tempfile.TemporaryDirectory() as t:
            p = os.path.join(t, '2026-12-11-x.json')
            with open(p, 'w') as f:
                json.dump({'id': '2026-12-11-x', 'status': 'building'}, f)
            out = S.record(p, 'duplicate', 'pass')
            self.assertEqual(out, 'duplicate pass')
            d = json.load(open(p))
            self.assertEqual(d['status'], 'building')        # nothing else in the story changes
            self.assertIn('duplicate', d['stations'])

    def test_switches_default_off(self):
        self.assertFalse(S.enabled('assets', {}))
        self.assertTrue(S.enabled('assets', {'stations': {'assets': True}}))
        self.assertIsNone(S.budget_min('assets', {}))
        self.assertEqual(S.budget_min('assets', {'station_budget_min': {'assets': 4}}), 4.0)


class DailyCount(unittest.TestCase):
    def test_count_reads_files_slipwatch_and_dashboard(self):
        with tempfile.TemporaryDirectory() as t:
            def put(name, d):
                with open(os.path.join(t, name + '.json'), 'w') as f:
                    json.dump(d, f)
            put('2026-12-10-a', {'status': 'dropped', 'dropped': {'reason': 'old'}})
            put('2026-12-10-b', {'status': 'building'})
            put('2026-12-10-c', {'reel_dropped': {'reason': 'cover'}})
            put('2026-12-09-d', {'status': 'dropped', 'dropped': {'reason': 'old'}})
            sw = {'2026-12-10-e': {'state': 'dropped', 'note': 'old: first reported 9 Dec'}}
            dash = {'2026-12-10-b': ('held', 'overlap')}
            c = S.count('2026-12-10', stories_dir=t, slipwatch=sw, dash=dash)
            self.assertEqual(c['stopped'], 4)
            self.assertEqual(c['held'], 1)
            self.assertEqual(c['by_reason']['old'], 2)
            self.assertEqual(c['by_cause']['wrong asset'], 1)
            self.assertEqual(c['by_cause']['duplicate'], 1)
            self.assertIn('against 10 Dec 24', c['line'])


if __name__ == '__main__':
    unittest.main()
