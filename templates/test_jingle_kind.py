"""Opening jingle by news kind (Mohammad, 2 Dec 2026): one flavour per Reel, the same motif."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import opener as O   # noqa: E402

CASES = [({'label': 'عاجل'}, 'breaking'), ({'label': 'تقرير', 'kind_news': 'date'}, 'neon_c'),
         ({'label': 'شائعة'}, 'neon_c'), ({'label': 'تسريب', 'kind': 'reveal'}, 'neon_c'),
         ({'label': 'متوفر الآن'}, 'launch'), ({'label': 'رسمي', 'kind_news': 'date'}, 'launch'),
         ({'label': 'جديد', 'kind_news': 'reveal'}, 'launch'), ({'label': 'رسمي', 'kind_news': 'update'}, 'neon'),
         ({'label': 'رسمي', 'template': 'numbers'}, 'stats'), ({'kind': 'famitsu'}, 'stats'),
         ({'label': 'في مثل هذا اليوم'}, 'retro'), ({'label': 'دليل', 'kind': 'arabic'}, 'hijaz'),
         ({'template': 'list'}, 'digest'), ({'kind': 'recap'}, 'digest'), ({}, 'neon')]


class Flavour(unittest.TestCase):
    def test_map(self):
        for job, want in CASES:
            self.assertEqual(O.flavour(job), want, job)

    def test_report_never_launch(self):
        self.assertEqual(O.flavour({'label': 'تقرير', 'kind_news': 'release', 'kind': 'launch'}), 'neon_c')



class Hook(unittest.TestCase):                       # the opening card's free hook line (3 Dec 2026)
    def test_hook_source_order(self):
        self.assertEqual(O.hook_text({'headline': 'h', 'opener_hook': 'slip'}, {'hook': 'opt'}), 'opt')
        self.assertEqual(O.hook_text({'headline': 'h', 'opener_hook': 'slip'}, {}), 'slip')
        self.assertEqual(O.hook_text({'headline': 'h', 'hook': {'not': 'text'}}, {}), 'h')

    def test_slip_hook_reaches_the_job(self):
        import slip as S
        self.assertIn('hook', S.OPTIONAL_TEXTS)


if __name__ == '__main__':
    unittest.main()
