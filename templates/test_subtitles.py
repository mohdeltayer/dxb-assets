import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import subtitles as S  # noqa: E402

ROWS = [[12.0, 14.0, 'أمنية من تريدون أن تسمعوا؟'], [20.0, 23.0, 'لديّ أمنيات كثيرة.', 'I have many.']]


def job(**k):
    return dict({'track': ['a.mp4', 10.0], 'audio_split': False, 'layout': 'showcase', 'label': 'رسمي', 'subtitles': ROWS}, **k)


def need(t):
    return 2.5


class Subtitles(unittest.TestCase):
    def setUp(self):
        p = mock.patch.dict(os.environ, SUBTITLES='1')
        p.start()
        self.addCleanup(p.stop)

    def test_the_repo_switch_is_off(self):
        os.environ.pop('SUBTITLES')
        self.assertFalse(S.on())
        self.assertEqual(S.skips(job()), 'switch off')
        self.assertEqual(S.words(job()), [])

    def test_who_has_none(self):
        self.assertIsNone(S.skips(job()))
        self.assertIsNone(S.skips(job(audio_split=None, speech_keep=True)))
        for k in ({'subtitles': 'off'}, {'subtitles': None}, {'profile': 'breaking'}, {'label': 'عاجل'}, {'kind': 'breaking'},
                  {'track': 'bed'}, {'track': ['a.mp4', 1, 'music']}, {'audio_split': None}, {'layout': None}):
            self.assertTrue(S.skips(job(**k)), k)
            self.assertEqual(S.check(job(**k), 20), [])

    def test_times_follow_the_trailer_file(self):
        self.assertEqual([x[:2] for x in S.times(job(), 20)], [(1.92, 4.25), (9.92, 13.25)])
        self.assertEqual(S.times(job(track=['a.mp4', 11.0]), 20)[0][0], 0.92)

    def test_a_moved_start_leaves_out_only_what_is_gone(self):
        j = job(track=['a.mp4', 15.0])
        with self.assertRaises(ValueError):
            S.times(j, 20)
        self.assertEqual([x[2] for x in S.times(j, 20, strict=False)], [ROWS[1][2]])

    def test_two_are_never_up_together(self):
        t = S.times(job(subtitles=[[12, 14, 'نص أول'], [14, 16, 'نص ثان']]), 20)
        self.assertLess(t[0][1], t[1][0])

    def test_faults_are_named(self):
        for rows, word in (([[12, 14, 'English only']], 'no Arabic'), ([[12, 14, 'نص — نص']], 'dashes'), ([[14, 12, 'نص']], 'ends before'),
                           ([[12, 15, 'نص'], [13, 16, 'نص']], 'starts before'), ([[2, 4, 'نص']], 'outside'), ([['x']], 'from, to'),
                           ([[12, 12.5, 'كلام ' * 12], [13, 15, 'نص']], 'too fast')):
            with self.assertRaisesRegex(ValueError, word):
                S.times(job(subtitles=rows), 20)

    def test_our_lines_take_the_pauses(self):
        subs = S.times(job(), 20)
        got = S.clear_lines([('سطر أول', 0, 9, {}), ('سطر ثان', 9, 20, {})], subs, 20, need)
        for _, a, z, _ in got:
            self.assertGreaterEqual(z - a, 2.5)
            for s, e, _ in subs:
                self.assertTrue(z <= s or a >= e, (a, z, s, e))
        self.assertEqual(S.clear_lines([(' ', 0, 20, {})], subs, 20, need), [])
        with self.assertRaisesRegex(ValueError, 'pauses are'):
            S.clear_lines([('سطر', 0, 9, {})] * 5, subs, 20, need)

    def test_rows(self):
        wide = lambda s: 20 * len(s)
        self.assertEqual(S.rows('نص قصير', wide), ['نص قصير'])
        two = S.rows('عثر المسافر على عالم الظل وفتحا بوابات الهاوية', wide)
        self.assertEqual(len(two), 2)
        self.assertRegex(S.rows('عثر البطل في الليل على Third Descender وعاد مسرعا', wide)[1], '^[\u0621-\u064a]')
        with self.assertRaises(ValueError):
            S.rows('كلمة ' * 40, wide)

    def test_an_unsure_reading_is_marked(self):
        got = S.agree([(0, 2, 'may the curtain never fall'), (3, 5, 'who do you carry')],
                      [(0.1, 0.5, 'may'), (0.5, 1, 'the curtain'), (1, 2, 'never fall'), (3, 5, 'hooded caddy')])
        self.assertEqual([g[3] for g in got], ['clear', 'UNCLEAR'])
        got = S.agree([(0, 1, 'hello there')], [(0, 1, 'hello there'), (4, 4.5, 'only'), (4.5, 5, 'here')])
        self.assertEqual(got[1], (4, 5, 'only here', 'UNCLEAR'))


if __name__ == '__main__':
    unittest.main()
