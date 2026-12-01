"""People plate fix (Mohammad, 1 Dec 2026): a name or no plate, never a role-only plate."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import personfix as PF   # noqa: E402

P3 = ('ذكر موقع غيمز رادار (GamesRadar) أن كازوهيسا وادا (Kazuhisa Wada)، المنتج الإبداعي والمخرج الرئيسي في استوديو '
      'بي ستوديو (P-Studio) التابع لأتلس (Atlus)، قال لموقع آي جي إن (IGN) إن الحديث كان دائرًا.')


def job(name, role='', photo=None, spoken=P3, **kw):
    j = {'spoken': spoken, 'headline': 'x', 'template': 'people', 'game': 'Persona 3 Reload',
         'person': [[photo, name, role, 0.0, 3.5, {}]], 'subject_person': {'name': name, 'role': role}}
    j.update(kw)
    return j


class Fix(unittest.TestCase):
    def test_role_only_gets_the_name(self):           # the Atlus / Persona 3 Reel, 1 Dec
        j = job('المنتج')
        cases = PF.fix(j, log=lambda *_: None)
        self.assertEqual(j['person'][0][1], 'كازوهيسا وادا (Kazuhisa Wada)')
        self.assertEqual(j['person'][0][2], 'المنتج الإبداعي والمخرج الرئيسي')
        self.assertIn('name filled', cases[0])
        self.assertIn('text plate', cases[0])

    def test_empty_name_gets_the_name(self):
        j = job('')
        PF.fix(j, log=lambda *_: None)
        self.assertEqual(j['person'][0][1], 'كازوهيسا وادا (Kazuhisa Wada)')

    def test_no_name_in_story_drops_the_plate(self):  # GT7 v2, 29 Nov: «السلسلة على حسابه في X»
        j = job('السلسلة على حسابه في X', 'منتج', spoken='كما أكد منتج السلسلة على حسابه في X أن التحديث يصدر.')
        cases = PF.fix(j, log=lambda *_: None)
        self.assertNotIn('person', j)
        self.assertEqual(j['template'], 'trailer')
        self.assertIn('plate dropped', cases[0])

    def test_named_person_kept(self):
        j = job('كازوهيسا وادا (Kazuhisa Wada)', 'المنتج', photo='w.jpg')
        cases = PF.fix(j, log=lambda *_: None)
        self.assertEqual(j['person'][0][1], 'كازوهيسا وادا (Kazuhisa Wada)')
        self.assertIn('kept', cases[0])
        self.assertIn('photo + name + role', cases[0])

    def test_outlets_and_companies_are_not_people(self):
        found = PF.find(P3)
        self.assertEqual([p['latin'] for p in found], ['Kazuhisa Wada'])


class Parser(unittest.TestCase):
    def test_storykind_reads_the_bracketed_name(self):
        import storykind as SK
        p = SK.person({'spoken': P3, 'headline': 'حديث عن مصير أتلس (Atlus)'})
        self.assertEqual(p['name'], 'كازوهيسا وادا (Kazuhisa Wada)')

    def test_storykind_no_name_is_none(self):
        import storykind as SK
        self.assertIsNone(SK.person({'spoken': 'كما أكد منتج السلسلة على حسابه في X أن التحديث يصدر.', 'headline': 'x'}))


if __name__ == '__main__':
    unittest.main()
