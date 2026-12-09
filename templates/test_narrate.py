"""Tashkeel for narration (9 Dec 2026, Part 1): voice script and captions."""
import unittest
from unittest import mock

import narrate as N

PHR = ['6 ألعاب، وجائزة واحدة.', 'تتنافس على لقب لعبة العام', 'في The Game Awards: GTA VI،', 'و Ocarina of Time.']
VS = 'سِتُّ ألعابٍ، وجائزةٌ واحدة. تتنافسُ على لقبِ لعبةِ العام في The Game Awards: GTA VI، و Ocarina of Time.'


class T(unittest.TestCase):
    def test_vocalise(self):
        self.assertEqual(N.vocalise('ست ألعاب وست جوائز والستة', [('ست', 'سِتّ')]), 'سِتّ ألعاب وسِتّ جوائز والستة')
        self.assertEqual(N.vocalise('سِتُّ ألعاب', [('ست', 'سِتّ')]), 'سِتُّ ألعاب')

    def test_align_digit_phrase(self):
        own = [i for _w, i in N.align(PHR, VS)]
        self.assertEqual(own[:4], [0, 0, 0, 0])
        self.assertEqual(own, sorted(own))

    def test_times_with_digits(self):
        words = [(0.1, 0.4, 'ست'), (0.4, 0.8, 'ألعاب'), (0.9, 1.3, 'وجائزة'), (1.3, 1.7, 'واحدة'), (2.0, 2.4, 'تتنافس'),
                 (2.4, 2.6, 'على'), (2.6, 2.9, 'لقب'), (2.9, 3.2, 'لعبة'), (3.2, 3.5, 'العام'), (3.6, 3.7, 'في'),
                 (3.7, 4.5, 'ذا'), (5.5, 6.2, 'و'), (6.2, 7.0, 'اوكارينا')]
        with mock.patch.object(N, 'span', return_value=(0.1, 7.0)), mock.patch.object(N, 'snap', side_effect=lambda s, t: s):
            times, _ = N.phrase_times(PHR, 'x', None, heard_words=words, vscript=VS)
        self.assertEqual([a for a, _ in times][:3], [0.1, 2.0, 3.6])

    def test_pair(self):
        self.assertEqual(N.pair_problems({'voice_script': VS, 'narration': {'phrases': PHR}}), [])
        p = N.pair_problems({'voice_script': 'ستصدر في 2027', 'narration': {'phrases': ['ستصدر في 2027']}})
        self.assertTrue(any('digits' in x for x in p))
        self.assertEqual(N.pair_problems({'voice_script': 'لعبة 007 First Light', 'narration': {'phrases': ['لعبة 007 First Light']}}), [])
        self.assertTrue(N.pair_problems({'narration': {'phrases': PHR}}))

    def test_verify(self):
        bad = N.verify({'voice_script': 'تتنافسُ على لقبِ العام'}, None,
                       heard_words=[(0, 1, 'تتنافس'), (1, 2, 'علي'), (2, 3, 'لقب'), (3, 4, 'العالم')])
        self.assertEqual(bad, [('العام', 'العالم')])


if __name__ == '__main__':
    unittest.main()
