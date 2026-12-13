"""Station E, date and deadline (Mohammad, 11 Dec 2026, Weekend rollout Block 1, E1 to E5)."""
import datetime as dt
import json
import os
import sys
import tempfile
import time
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'ops', 'backoffice', 'keeper'))
import stations as ST  # noqa: E402
import station_date as SD  # noqa: E402

U = dt.timezone.utc


def T(s):
    return dt.datetime.fromisoformat(s.replace('Z', '+00:00'))


def on(station):
    return station == 'date'


class FirstReport(unittest.TestCase):
    """E1: the age from the first report anywhere, never a relay's time."""

    def fr(self, text, sid='2026-12-10-x', now='2026-12-11T00:00:00Z', **kw):
        return SD.first_report(dict({'id': sid, 'first_report': text}, **kw), T(now))

    def test_plain_outlet_time(self):
        self.assertEqual(self.fr('Rock Paper Shotgun 9 Dec 2026 10:30Z; Steam page shows 25 Jan 2027')['at'],
                         T('2026-12-09T10:30:00Z'))

    def test_relay_time_never_used(self):
        r = self.fr('Mojang announcement via GoNintendo, 10 Dec 2026 18:42Z')
        self.assertLess(r['at'], T('2026-12-10T18:42:00Z'))
        self.assertEqual(r['at'], T('2026-12-10T12:42:00Z'))       # 6 h before it, within its day
        self.assertTrue(r['changed'])

    def test_relay_back_stays_within_the_day(self):
        r = self.fr('GameDiscoverCo, relayed by Automaton, 9 Dec 2026 03:12Z')
        self.assertEqual(r['at'], T('2026-12-09T00:00:00Z'))

    def test_our_digest_read_is_not_a_report(self):
        r = self.fr('Games Press at The Game Awards, 11 Dec 2026 (digest 01:31Z)', sid='2026-12-11-x',
                    now='2026-12-11T03:00:00Z')
        self.assertLess(r['at'], T('2026-12-11T01:31:00Z'))

    def test_never_later_than_an_earlier_read(self):
        r = self.fr('Xbox Wire at The Game Awards, 11 Dec 2026 (digest 04:00Z); Famitsu 04:11Z', sid='2026-12-11-x',
                    now='2026-12-11T06:00:00Z')
        self.assertLessEqual(r['at'], T('2026-12-11T04:00:00Z'))

    def test_followers_in_brackets_do_not_make_a_relay(self):
        r = self.fr('Xbox Wire, 8 Dec 2026 18:00 UTC (Insider Gaming and The Verge followed)', sid='2026-12-08-x',
                    now='2026-12-09T00:00:00Z')
        self.assertEqual(r['at'], T('2026-12-08T18:00:00Z'))

    def test_first_carried_by_is_a_first_report(self):
        r = self.fr('first carried by 4Gamer, Game Watch and Famitsu 10 Dec 2026 09:30Z')
        self.assertEqual(r['at'], T('2026-12-10T09:30:00Z'))

    def test_zones(self):
        self.assertEqual(self.fr('Game*Spark, 1 Dec 2026 07:30 JST', sid='2026-12-01-x', now='2026-12-02T00:00:00Z')['at'],
                         T('2026-11-30T22:30:00Z'))
        self.assertEqual(self.fr('Nintendo of America X post, 11 Dec 2026 10:33 Dubai', sid='2026-12-11-x',
                                 now='2026-12-12T00:00:00Z')['at'], T('2026-12-11T06:33:00Z'))

    def test_date_after_the_time(self):
        r = self.fr('Paradox press release 25 Nov 2026 (date); PlayStation release trailer 09:30Z 9 Dec 2026',
                    sid='2026-12-09-x', now='2026-12-10T00:00:00Z')
        self.assertEqual(r['at'], T('2026-12-09T09:30:00Z'))

    def test_writer_field_never_moved_later(self):
        r = self.fr('PC Gamer 10 Dec 2026 10:00Z', first_report_at='2026-12-10T08:00:00Z')
        self.assertEqual(r['at'], T('2026-12-10T08:00:00Z'))

    def test_writer_field_that_is_a_relay_time_is_replaced(self):
        r = self.fr('Insider Gaming, citing Variety, 3 Dec 2026 17:53Z', sid='2026-12-03-x',
                    first_report_at='2026-12-03T17:53:00Z', now='2026-12-04T00:00:00Z')
        self.assertLess(r['at'], T('2026-12-03T17:53:00Z'))

    def test_no_time_start_of_day(self):
        r = self.fr('LEVEL-5 launch, 9 Dec 2026 (US launch day)')
        self.assertEqual(r['at'], T('2026-12-09T00:00:00Z'))

    def test_future_dates_ignored(self):
        r = self.fr('Gematsu 9 Dec 2026 14:12Z; Steam store page lists Jan 21, 2027')
        self.assertEqual(r['at'], T('2026-12-09T14:12:00Z'))

    def test_month_word_not_eaten_by_a_name(self):          # «Shotgun 9» is not a month
        r = self.fr('Rock Paper Shotgun 9 Dec 2026 10:30Z')
        self.assertEqual(r['at'], T('2026-12-09T10:30:00Z'))


class Deadline(unittest.TestCase):
    """E2: a deadline on every story, nearest deadline first, Big before Small."""

    def test_24_hours(self):
        s = {'id': '2026-12-10-x', 'first_report': 'PC Gamer 10 Dec 2026 10:00Z'}
        self.assertEqual(SD.deadline(s, T('2026-12-10T12:00:00Z'))[0], T('2026-12-11T10:00:00Z'))

    def test_evergreen_has_none(self):
        s = {'id': '2026-12-10-x', 'first_report': 'Steam store page read 10 Dec 2026 05:55Z (evergreen guide)'}
        self.assertIsNone(SD.deadline(s)[0])

    def test_update_counts_from_its_time(self):
        s = {'id': '2026-12-10-x', 'first_report': 'PC Gamer 1 Dec 2026 10:00Z',
             'update': {'new': 'a new date for the beta test', 'at': '2026-12-10T09:00:00Z'}}
        self.assertEqual(SD.deadline(s, T('2026-12-10T12:00:00Z'))[0], T('2026-12-11T09:00:00Z'))

    def test_order(self):
        a = {'id': 'a', 'deadline': '2026-12-11T10:40:00Z'}
        b = {'id': 'b', 'deadline': '2026-12-11T10:10:00Z'}
        c = {'id': 'c', 'deadline': '2026-12-11T10:50:00Z', 'big': True}
        d = {'id': 'd', 'deadline': '2026-12-11T09:55:00Z'}
        e = {'id': 'e'}                                         # evergreen: last
        import agelane as AL
        from unittest import mock
        with mock.patch.object(AL, 'on', return_value=False):   # the hour, then Big (11 Dec 2026)
            self.assertEqual([x['id'] for x in SD.order([a, b, c, d, e])], ['d', 'c', 'b', 'a', 'e'])
        with mock.patch.object(AL, 'on', return_value=True):    # Big first, then the shortest time left (13 Dec 2026)
            self.assertEqual([x['id'] for x in SD.order([a, b, c, d, e])], ['c', 'd', 'b', 'a', 'e'])

    def test_big(self):
        self.assertTrue(SD.is_big({'slip': {'tier': 0}}))
        self.assertTrue(SD.is_big({'label': 'عاجل'}))
        self.assertFalse(SD.is_big({'slip': {'tier': 1}}))


class Door(unittest.TestCase):
    def test_fresh_relay_fixed_and_recorded(self):
        s = {'id': '2026-12-10-x', 'first_report': 'Mojang announcement via GoNintendo, 10 Dec 2026 18:42Z'}
        o, e = SD.door(s, T('2026-12-10T20:00:00Z'))
        self.assertEqual(e['result'], 'fixed')
        self.assertEqual(o['first_report_at'], '2026-12-10T12:42:00Z')
        self.assertEqual(o['deadline'], '2026-12-11T12:42:00Z')
        self.assertEqual(o['stations']['date']['result'], 'fixed')
        self.assertNotIn('stations', s)                         # the input is not changed

    def test_old_at_the_door_is_said_not_dropped(self):
        s = {'id': '2026-12-10-x', 'first_report': 'LEVEL-5 launch, 9 Dec 2026'}
        o, e = SD.door(s, T('2026-12-10T06:00:00Z'))
        self.assertEqual(e['result'], 'fallback')
        self.assertIn('old at the door', e['what'])
        self.assertNotIn('dropped', o)

    def test_budget_fallback(self):
        with mock.patch.object(ST, 'budgeted', return_value=(None, True, 60.0)):
            o, e = SD.door({'id': '2026-12-10-x', 'first_report': 'PC Gamer 10 Dec 2026 10:00Z'}, T('2026-12-10T11:00:00Z'))
        self.assertEqual(e['result'], 'fallback')
        self.assertIn('budget', e['what'])

    def test_story_stamp(self):
        s, _ = SD.door({'id': '2026-12-10-x', 'first_report': 'PC Gamer 10 Dec 2026 10:00Z'}, T('2026-12-10T11:00:00Z'))
        story = SD.story_stamp({'id': '2026-12-10-x'}, s)
        self.assertEqual(story['deadline'], '2026-12-11T10:00:00Z')
        self.assertEqual(story['stations']['date']['result'], 'pass')


class Budget(unittest.TestCase):
    """E3: a station that runs past its budget hands on."""

    def test_late(self):
        t0 = time.monotonic()
        v, late, _ = ST.budgeted('date', time.sleep, 2, minutes=0.01)
        self.assertTrue(late)
        self.assertIsNone(v)
        self.assertLess(time.monotonic() - t0, 1.9)

    def test_in_time_and_errors(self):
        self.assertEqual(ST.budgeted('date', lambda x: x + 1, 1, minutes=0.05)[:2], (2, False))
        with self.assertRaises(ValueError):
            ST.budgeted('date', int, 'x', minutes=0.05)

    def test_no_budget_runs_inline(self):
        self.assertEqual(ST.budgeted('nothing', lambda: 3, cadence={})[:2], (3, False))


class Slots(unittest.TestCase):
    """E2 + E4: before the deadline when a gap allows; built and not scheduled."""

    def test_in_between(self):
        now = T('2026-12-10T10:00:00Z')
        posts = [T('2026-12-10T10:30:00Z'), T('2026-12-10T11:00:00Z'), T('2026-12-10T11:30:00Z')]
        slot, note = SD.before_deadline(now, T('2026-12-10T12:00:00Z'), T('2026-12-10T10:50:00Z'), posts)
        self.assertEqual(slot, T('2026-12-10T10:15:00Z'))
        self.assertIn('in between', note)

    def test_no_gap_keeps_the_slot_and_says_so(self):
        now = T('2026-12-10T10:00:00Z')
        posts = [T('2026-12-10T10:15:00Z'), T('2026-12-10T10:30:00Z')]
        slot, note = SD.before_deadline(now, T('2026-12-10T11:00:00Z'), T('2026-12-10T10:35:00Z'), posts)
        self.assertEqual(slot, T('2026-12-10T11:00:00Z'))
        self.assertIn('after its deadline', note)

    def test_slot_before_deadline_untouched(self):
        s = T('2026-12-10T11:00:00Z')
        self.assertEqual(SD.before_deadline(T('2026-12-10T10:00:00Z'), s, T('2026-12-10T12:00:00Z'), []), (s, ''))


class Sweep(unittest.TestCase):
    """E4: a ready Reel whose slot passed is given the next free slot again, and the row says the slot is from the
    records when Publer is not read. Off with the switch off."""

    def setUp(self):
        import serverpost as SP
        self.SP = SP
        self.tmp = tempfile.mkdtemp()
        self.ledger = os.path.join(self.tmp, 'serverpost.jsonl')
        out = 'cards/2026-12/demo-reel-v1.mp4'
        with open(self.ledger, 'w') as f:
            f.write(json.dumps({'at': '2026-12-10T10:00:00Z', 'story': '2026-12-10-demo', 'base': 'demo', 'out': out,
                                'state': 'ready', 'slot': '2026-12-10T10:30:00Z'}) + '\n')
        self.job = {'story': '2026-12-10-demo', 'out': out}
        self.story = {'id': '2026-12-10-demo', 'game': 'Demo', 'first_report': 'PC Gamer 10 Dec 2026 08:00Z',
                      'texts': {'instagram': 'a', 'x': 'b', 'threads': 'c'}}
        real_load = SP.load

        def fake_load(path, default=None):
            if path.endswith('/jobs/done/demo.json'):
                return self.job
            if path.endswith('/stories/2026-12-10-demo.json'):
                return self.story
            return real_load(path, default)
        empty = os.path.join(self.tmp, 'empty.jsonl')
        open(empty, 'w').close()
        self.patches = [
            mock.patch.object(SP, 'LEDGER', self.ledger), mock.patch.object(SP, 'SUBMISSIONS', empty),
            mock.patch.object(SP, 'PUBLISHED', empty), mock.patch.object(SP, 'QUICK', empty),
            mock.patch.object(SP, 'load', fake_load),
            mock.patch.object(SP, 'candidates', lambda now, times=None: {
                'demo': {'name': 'demo-reel-v1.mp4', '_at': T('2026-12-10T09:30:00Z')}}),
            mock.patch.object(SP, 'qc_of', lambda out: {'verdict': 'pass'}),
            mock.patch.object(SP, 'next_slot', lambda now, extra=(), publer=None: T('2026-12-10T12:00:00Z')),
            mock.patch.object(SP, 'labels_for', lambda job, story, qc: []),
            mock.patch.object(SP, 'quick_sweep', lambda *a, **k: []),
            mock.patch.object(SP, 'taken_posts', lambda now, extra=(), publer=None: []),
            mock.patch('publercheck.from_logs', lambda now=None, hours=48: []),
            mock.patch('publercheck.verdict', lambda *a, **k: ('prepare', 'publer check: ok')),
        ]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()

    def test_reslot_with_the_switch_on(self):
        with mock.patch('stations.enabled', on):
            acts = self.SP.sweep(T('2026-12-10T11:00:00Z'), dry=True)
        self.assertEqual(len(acts), 1)
        self.assertEqual(acts[0]['slot'], '2026-12-10T12:00:00Z')
        self.assertIn('re-slotted', acts[0]['note'])
        self.assertIn('slot from the records', acts[0]['note'])

    def test_no_reslot_with_the_switch_off(self):
        with mock.patch('stations.enabled', lambda s: False):
            self.assertEqual(self.SP.sweep(T('2026-12-10T11:00:00Z'), dry=True), [])

    def test_future_ready_slot_left_alone(self):
        with mock.patch('stations.enabled', on):
            self.assertEqual(self.SP.sweep(T('2026-12-10T10:10:00Z'), dry=True), [])


class LiveEvents(unittest.TestCase):
    """E5: Instagram is never kept clear during a live event unless Mohammad says so."""
    MD = ('| Date | Event | Time | Confirmed by | Read | Notes |\n|---|---|---|---|---|---|\n'
          '| 10 Dec 2026 | The Game Awards | pre-show 16:30 PT = 04:30 Dubai; main show 17:00 PT = 01:00Z = '
          '**05:00 Dubai, Fri 11 Dec** | x | x | x |\n'
          '| 3 Dec 2026 | EA SPORTS FC 27 Season 3 begins | 10:00 Dubai | x | x | x |\n')

    def test_events_from_md(self):
        evs = SD.events_from_md(self.MD)
        self.assertEqual(len(evs), 1)                           # a season start is not a show
        self.assertEqual(evs[0]['start'], T('2026-12-11T01:00:00Z'))
        self.assertIsNotNone(SD.live_event(T('2026-12-11T03:00:00Z'), self.MD, {}))
        self.assertIsNone(SD.live_event(T('2026-12-11T09:00:00Z'), self.MD, {}))
        c = {'live_events': [{'name': 'Direct', 'start': '2026-12-12T14:00:00Z', 'end': '2026-12-12T15:00:00Z'}]}
        self.assertEqual(SD.live_event(T('2026-12-12T14:30:00Z'), '', c)['name'], 'Direct')

    def test_clear_claims_and_hold(self):
        md = '- 22:47Z p1-desk: six ahead; TGA window 04:30 to 09:00 kept clear on Instagram).\n- 23:00Z other line\n'
        self.assertEqual(len(SD.clear_claims(md)), 1)
        with mock.patch('stations.enabled', on):
            self.assertEqual(len(SD.clear_alarms({}, md)), 1)
            self.assertEqual(SD.clear_alarms({}, md + '- HOLD from Mohammad: keep Instagram clear tonight\n'), [])
        with mock.patch('stations.enabled', lambda s: False):
            self.assertEqual(SD.clear_alarms({}, md), [])

    def test_silence_alarm_runs_during_an_event(self):
        import workorder as W
        now = T('2026-12-11T03:00:00Z')                         # 07:00 Dubai, outside 12:00 to 24:00
        server = {'posts': [{'at': '2026-12-10T23:00:00Z', 'network': 'instagram', 'state': 'published',
                             'labels': ['story:2026-12-10-y']}]}
        ev = {'name': 'The Game Awards', 'start': T('2026-12-11T01:00:00Z'), 'end': T('2026-12-11T06:00:00Z')}
        with mock.patch.object(W, '_live_event', lambda n: ev):
            a = W.silence_alarm(server, now)
            self.assertEqual(len(a), 1)
            self.assertIn('The Game Awards', a[0]['line'])
            self.assertEqual(W.silence_alarm(server, now, board_md='- HOLD from Mohammad: Instagram clear for the show'), [])
        with mock.patch.object(W, '_live_event', lambda n: None):
            self.assertEqual(W.silence_alarm(server, now), [])  # unchanged outside an event

    def test_live_event_off_with_the_switch(self):
        import workorder as W
        with mock.patch('stations.enabled', lambda s: False):
            self.assertIsNone(W._live_event(T('2026-12-11T03:00:00Z')))


class Lanes(unittest.TestCase):
    """The door in the slip lane and slipwatch, behind the switch."""
    SLIP = {'id': '2026-12-10-x', 'first_report': 'Mojang announcement via GoNintendo, 10 Dec 2026 18:42Z'}

    def test_slipwatch_door(self):
        import slipwatch as SW
        with mock.patch('stations.enabled', lambda s: False):
            self.assertEqual(SW.date_door(dict(self.SLIP), T('2026-12-10T20:00:00Z')), self.SLIP)
        with mock.patch('stations.enabled', on):
            o = SW.date_door(dict(self.SLIP), T('2026-12-10T20:00:00Z'))
        self.assertEqual(o['deadline'], '2026-12-11T12:42:00Z')

    def test_slip_date_station(self):
        import slip as SL
        with mock.patch('stations.enabled', lambda s: False):
            self.assertEqual(SL.date_station(dict(self.SLIP), T('2026-12-10T20:00:00Z')), (self.SLIP, []))
        with mock.patch('stations.enabled', on):
            o, notes = SL.date_station(dict(self.SLIP), T('2026-12-10T20:00:00Z'))
        self.assertEqual(o['first_report_at'], '2026-12-10T12:42:00Z')
        self.assertTrue(any('relay' in n for n in notes))

    def test_unscheduled_alarms_off(self):
        with mock.patch('stations.enabled', lambda s: False):
            self.assertEqual(SD.unscheduled_alarms(T('2026-12-10T20:00:00Z')), [])


class Replay(unittest.TestCase):
    def test_replay_passes(self):
        sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'ops', 'replay'))
        import run as R
        rep = R.run('date', ['named', 'stopped_10dec', 'published_60'])
        self.assertTrue(rep['summary']['passes'], rep['summary'])
        self.assertEqual(rep['summary']['published_60']['regressions'], [])


if __name__ == '__main__':
    unittest.main()
