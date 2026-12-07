"""slipwatch: the server picks up desk slips (Mohammad, 7 Dec 2026)."""
import datetime as dt
import os
import tempfile
import unittest
from unittest import mock

import slipwatch as W

NOW = dt.datetime(2026, 12, 7, 12, 0, tzinfo=dt.timezone.utc)


class Stuck(unittest.TestCase):
    def test_old_unbuilt_slip_alarms(self):
        st = {'2026-12-07-a': {'first_seen': '2026-12-07T11:30:00Z', 'state': 'missing', 'missing': ['game missing']},
              '2026-12-07-b': {'first_seen': '2026-12-07T11:50:00Z', 'state': 'missing', 'missing': ['x']},
              '2026-12-07-c': {'first_seen': '2026-12-07T10:00:00Z', 'state': 'built'},
              '2026-12-07-d': {'first_seen': '2026-12-07T10:00:00Z', 'state': 'dropped'}}
        rows = W.stuck(st, NOW)
        self.assertEqual([r[0] for r in rows], ['2026-12-07-a'])
        self.assertEqual(rows[0][1], 30)
        self.assertIn('game missing', rows[0][2])


class Run(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.p = mock.patch.object(W, 'STATE', os.path.join(self.tmp, 's.json'))
        self.p.start()
        os.environ['QUEUE_READ_TOKEN'] = 'x'

    def tearDown(self):
        self.p.stop()

    def test_built_and_dropped_are_left_alone(self):
        import json
        json.dump({'2026-12-07-a': {'sha': '1', 'first_seen': '2026-12-07T11:00:00Z', 'state': 'built'},
                   '2026-12-07-b': {'sha': '2', 'first_seen': '2026-12-07T11:00:00Z', 'state': 'dropped'}},
                  open(W.STATE, 'w'))
        with mock.patch.object(W, 'desk_slips', return_value=[('2026-12-07-a', '1'), ('2026-12-07-b', '2')]), \
                mock.patch.object(W, '_get', side_effect=AssertionError('read')), \
                mock.patch.object(W, 'result_of', return_value=None):
            self.assertEqual(W.run(now=NOW), [])

    def test_writer_problem_is_missing_not_dispatched(self):
        slip = {'id': '2026-12-07-c'}
        with mock.patch.object(W, 'desk_slips', return_value=[('2026-12-07-c', '3')]), \
                mock.patch.object(W, '_get', return_value='{"id": "2026-12-07-c"}'), \
                mock.patch.object(W, 'result_of', return_value=None), \
                mock.patch.object(W, 'writer_problems', return_value=(slip, ['headline missing'])):
            self.assertEqual(W.run(now=NOW), [])
        import json
        self.assertEqual(json.load(open(W.STATE))['2026-12-07-c']['state'], 'missing')

    def test_ready_slip_dispatched_after_gate(self):
        slip = {'id': '2026-12-07-e', 'game': 'X', 'instagram': 'نص'}
        gate = mock.Mock(return_value=('prepare', 'ok'))
        with mock.patch.object(W, 'desk_slips', return_value=[('2026-12-07-e', '4')]), \
                mock.patch.object(W, '_get', return_value='{"id": "2026-12-07-e"}'), \
                mock.patch.object(W, 'result_of', return_value=None), \
                mock.patch.object(W, 'writer_problems', return_value=(slip, [])), \
                mock.patch.object(W, 'server_posts', return_value=[]), \
                mock.patch('publercheck.gate', gate):
            self.assertEqual(W.run(now=NOW), ['2026-12-07-e'])
        gate.assert_called_once()

    def test_dropped_field(self):
        with mock.patch.object(W, 'desk_slips', return_value=[('2026-12-07-f', '5')]), \
                mock.patch.object(W, '_get', return_value='{"dropped": "older than 24 h"}'), \
                mock.patch.object(W, 'result_of', return_value=None):
            self.assertEqual(W.run(now=NOW), [])


if __name__ == '__main__':
    unittest.main()
