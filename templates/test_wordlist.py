"""Tests for templates/wordlist.py (house word list at the text fit station, 12 Dec 2026)."""
import unittest

import wordlist as W


class WordList(unittest.TestCase):
    def fix(self, t):
        return W.apply(t)[0]

    def test_rewrites(self):
        self.assertIn('الجمعة البيضاء (White Friday)', self.fix('عروض الجمعة السوداء'))
        self.assertIn('الجمعة البيضاء', self.fix('عروض بلاك فرايداي'))
        self.assertEqual(self.fix('في نسخة ورقية'), 'في نسخة مطبوعة')
        self.assertEqual(self.fix('النسخة المادية'), 'النسخة المطبوعة')
        self.assertEqual(self.fix('تعود البوكيمون'), 'تعود Pokémon')
        self.assertEqual(self.fix('أعلنت بايووير'), 'أعلنت بايوير (BioWare)')
        self.assertEqual(self.fix('يتبقى 5 أيام'), 'باقي 5 أيام')
        self.assertIn('فنون القتال الصينية (Wuxia)', self.fix('لعبة ووشيا جديدة'))
        self.assertEqual(self.fix('تصل اللعبة في 20 مارس 2027'), 'ستصدر اللعبة في 20 مارس 2027')
        self.assertIn('حسب وصف الاستوديو', self.fix('قصة أسلافنا.'))

    def test_allowed_forms_kept(self):
        for t in ('تصل اللعبة إلى Switch 2 في 2027', 'تصل الإعلانات إلى الصحفيين', 'النسخة المطبوعة',
                  'أعلنت بايوير (BioWare)', 'فنون القتال الصينية (Wuxia)', 'باقي يومان'):
            self.assertEqual(self.fix(t), t)

    def test_bioware_first_mention_only(self):
        st = {}
        a = W.apply('أعلنت بايوير', st)[0]
        b = W.apply('وقالت بايوير', st)[0]
        self.assertEqual((a, b), ('أعلنت بايوير (BioWare)', 'وقالت بايوير'))

    def test_no_row_flagged_not_rewritten(self):
        self.assertEqual(self.fix('آلهة الإغريق'), 'آلهة الإغريق')
        self.assertTrue(W.flags('يواجه آلهة الإغريق'))


if __name__ == '__main__':
    unittest.main()
