"""Order 9 Dec 2026 Part 2: publish check, draft flag, Instagram silence."""
import datetime as dt
import unittest

import workorder as W

U = dt.timezone.utc
NOW = dt.datetime(2026, 12, 9, 12, 0, tzinfo=U)   # 16:00 Dubai


def post(mins, net, state, story='2026-12-09-x', extra=None, reason=''):
    labels = ['story:' + story, 'kind:news'] + (extra or [])
    return {'at': (NOW + dt.timedelta(minutes=mins)).strftime('%Y-%m-%dT%H:%M:%SZ'), 'network': net, 'state': state,
            'labels': labels, 'reason': reason}


class T(unittest.TestCase):
    def test_failed_and_missing(self):
        s = {'posts': [post(-40, 'instagram', 'failed', reason='video too long'), post(-40, 'x', 'published'),
                       post(-40, 'threads', 'published'),
                       post(-60, 'instagram', 'published', 'b'), post(-60, 'x', 'published', 'b'), post(-60, 'threads', 'scheduled', 'b'),
                       post(-5, 'instagram', 'scheduled', 'c')]}
        a = W.publish_check(s, NOW)
        kinds = sorted(x['kind'] for x in a)
        self.assertEqual(kinds, ['not-published', 'post-failed'])
        self.assertIn('video too long', [x for x in a if x['kind'] == 'post-failed'][0]['line'])

    def test_draft_flag(self):
        s = {'posts': [post(20, 'instagram', 'draft', 'd'), post(20, 'x', 'draft', 'e', ['hold']), post(120, 'x', 'draft', 'f')]}
        a = W.draft_alarms(s, NOW)
        self.assertEqual(len(a), 1)
        self.assertIn('will not publish', a[0]['line'])

    def test_silence(self):
        s = {'posts': [post(-100, 'instagram', 'published', 'g'), post(30, 'instagram', 'scheduled', 'h')]}
        a = W.silence_alarm(s, NOW)
        self.assertEqual(len(a), 1)
        self.assertIn('100 min', a[0]['line'])
        self.assertIn('h at', a[0]['line'])
        self.assertEqual(W.silence_alarm(s, NOW, board_md='- HOLD from Mohammad: no posts until 18:00'), [])
        s2 = {'posts': [post(-30, 'instagram', 'published', 'g')]}
        self.assertEqual(W.silence_alarm(s2, NOW), [])
        night = dt.datetime(2026, 12, 9, 4, 0, tzinfo=U)   # 08:00 Dubai, outside 12:00 to 24:00
        self.assertEqual(W.silence_alarm(s, night), [])

    def test_cards_and_drafts_not_posts(self):
        s = {'posts': [post(20, 'instagram', 'draft', 'd')]}
        self.assertEqual(W.posts_from_server(s), [])
        cards = W.inbox_cards(W.draft_alarms(s, NOW), NOW)
        self.assertEqual(len(cards), 1)
        self.assertNotIn('http', cards[0]['body'])


if __name__ == '__main__':
    unittest.main()
