"""No drop without a hard stop (Mohammad, 13 Dec 2026, item 1): a short hook that loses its number and a footage source
the resolver refuses no longer end a story."""
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import opener as O      # noqa: E402
import slip as S        # noqa: E402
import textfit as TF    # noqa: E402

JOB = {'name': 'mm', 'game': 'Mega Man', 'headline': 'تأجل إصدار Mega Man\nإلى 18 مارس 2027',
       'opener_hook': 'تأجلت Mega Man\nإلى 18 مارس 2027', 'hook_short': 'تأجلت Mega Man إلى مارس'}


class Hook(unittest.TestCase):
    def test_short_hook_that_drops_the_day_is_replaced(self):
        j = dict(JOB)
        self.assertIsNotNone(O.hook_complete_problem(j))
        changed, what, fb = TF.fit_hook(j)
        self.assertTrue(changed)
        self.assertIsNone(O.hook_complete_problem(j))
        self.assertIn('dropped a number', what[0])

    def test_complete_short_hook_is_kept(self):
        j = dict(JOB, hook_short='تأجلت Mega Man\nإلى 18 مارس 2027')
        TF.fit_hook(j)
        self.assertEqual(j['hook_short'], 'تأجلت Mega Man\nإلى 18 مارس 2027')

    def test_long_latin_name_is_measured_wider(self):
        # 13 Dec 2026: the server's font check refused «تأجلت Wandering Sword» and passed «لعبة Wandering Sword»
        self.assertFalse(TF.hook_fits('تأجلت Wandering Sword\nإلى 18 مارس 2027'))
        self.assertTrue(TF.hook_fits('تأجل إصدار\nلعبة Wandering Sword'))
        self.assertTrue(TF.hook_fits('ستقود سيري\nلعبة The Witcher 4'))


class Footage(unittest.TestCase):
    def test_refused_source_with_no_stills_is_a_quick_post(self):
        res = {'flags': [], 'problems': []}
        slip = {'id': '2026-12-13-x', 'headline': 'x', 'footage': 'https://www.xbox.com/en-US/consoles/xbox-series-x'}
        with tempfile.TemporaryDirectory() as root, mock.patch.object(S, 'story_file', lambda s, n: {'id': s['id']}):
            out = S.quick_only(res, slip, root, 'quick only: test')
            self.assertEqual(out['state'], 'quick_only')
            self.assertTrue(os.path.exists(os.path.join(root, 'newsroom', 'stories', '2026-12-13-x.json')))


if __name__ == '__main__':
    unittest.main()
