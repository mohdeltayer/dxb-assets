"""The cover hook is never cut (Mohammad, 5 Dec 2026, Crusader Kings 3: «اعترف مدير Crusader Kings 3 باستخدام»)."""
import os
import unittest

import opener as O
import framepick as FP


def setUpModule():      # the old cover, kept for the undo of the hook-first opening (25 Dec 2026)
    os.environ['COVER_HOOK_FIRST'] = '0'


def tearDownModule():
    os.environ.pop('COVER_HOOK_FIRST', None)


CK = 'اعترف مدير Crusader Kings 3 باستخدام الذكاء الاصطناعي'


class Forms(unittest.TestCase):
    def test_whole_hook_then_short(self):
        f = O.hook_forms({'headline': 'h', 'opener_hook': CK, 'hook_short': 'مدير Crusader Kings 3 يعترف'}, {})
        self.assertEqual(f, [('opener_hook', CK), ('hook_short', 'مدير Crusader Kings 3 يعترف')])

    def test_never_cut(self):
        self.assertEqual(O.hook_text({'opener_hook': CK}, {}), CK)

    def test_legacy_headline_as_short(self):
        f = O.hook_forms({'headline': 'سطر\nثان', 'opener_hook': CK}, {})
        self.assertEqual(f[1], ('headline', 'سطر\nثان'))

    def test_last_word(self):
        self.assertEqual(O.last_word(CK), 'الاصطناعي')


class Stop(unittest.TestCase):
    def setUp(self):
        self.keep = O.hook_lines

    def tearDown(self):
        O.hook_lines = self.keep

    def fake(self, fits):
        def hl(text, probe, room):
            if text not in fits:
                raise ValueError('does not fit')
            return [text], O.HOOK_SIZE
        O.hook_lines = hl

    def test_short_form_used(self):
        self.fake({'مدير Crusader Kings 3 يعترف'})
        job = {'opener_hook': CK, 'hook_short': 'مدير Crusader Kings 3 يعترف', 'headline': 'x', 'game': 'Crusader Kings 3'}
        try:
            self.assertEqual(O.cover_hook(job, {}, probe=object(), room=814)[1], 'مدير Crusader Kings 3 يعترف')
        except ImportError:
            self.skipTest('no PIL')

    def test_neither_fits_stops(self):
        self.fake(set())
        job = {'opener_hook': CK, 'hook_short': 'مدير Crusader Kings 3 يعترف', 'game': 'Crusader Kings 3'}
        with self.assertRaises(O.HookUnreadable) as e:
            O.cover_hook(job, {}, probe=object(), room=814)
        self.assertIn('cover hook: unreadable text', str(e.exception))


class Complete(unittest.TestCase):
    """Mohammad, 7 Dec 2026, 4: a short hook keeps its unit, number and subject."""
    def test_unit_dropped(self):
        job = {'game': 'Fortnite', 'opener': True, 'opener_hook': 'يمنحك Fortnite Crew حتى 1600 V-Bucks شهريًا',
               'hook_short': 'لعبة Fortnite Crew: حتى 1600'}
        self.assertIn('without its unit', O.hook_complete_problem(job))

    def test_unit_kept(self):
        job = {'game': 'Fortnite', 'opener': True, 'opener_hook': 'يمنحك Fortnite Crew حتى 1600 V-Bucks شهريًا',
               'hook_short': 'Fortnite Crew: حتى 1600 V-Bucks'}
        self.assertIsNone(O.hook_complete_problem(job))

    def test_title_number_and_year(self):
        job = {'game': 'STALKER 2', 'opener': True, 'opener_hook': 'لعبة STALKER 2 تصدر في 2028'}
        self.assertIsNone(O.hook_complete_problem(job))


class CutFace(unittest.TestCase):
    def test_face_mostly_outside_is_still_cut(self):
        det = {'faces': [(0.05, 0.2, 0.2, 0.4)], 'face': None, 'boxes': []}
        win = (0.1, 0.0, 0.6, 1.0)
        h = FP._heads(det, win)[0]
        self.assertTrue(0 < FP._inter(h, win) < 0.97 * FP._area(h))


if __name__ == '__main__':
    unittest.main()


def test_digit_hooks_give_way_to_headline():
    """14 Dec 2026: Silksong 253k and Path of Exile 2 958k covers showed only «أرقام»: every hook form opened on a digit."""
    import opener as O
    j = {'headline': 'تقترب Path of Exile 2\nمن مليون لاعب متزامن', 'opener_hook': '958 ألف لاعب في\nPath of Exile 2',
         'hook_short': '958 ألف لاعب في Path of Exile 2'}
    assert O.hook_forms(j, {}) == [('headline', 'تقترب Path of Exile 2\nمن مليون لاعب متزامن')]
