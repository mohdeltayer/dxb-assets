"""Colour = how sure, label = kind of news (25 Dec 2026), and the switch that puts back the look of before."""
import json
import os
import unittest
import unittest.mock as M

import breaking  # noqa: F401  (its import order is the render's)
import buildgate as BG
import certainty as CT
import copyedit as CE
import fast_ar as FA
import hookfirst as HF
import opener as OP
import quickmark as QM
import render_job as R
import slip as SL
import storycard as SC

PRIM, OUT = {'role': 'primary', 'name': 'X', 'url': 'https://x.com'}, {'role': 'outlet', 'name': 'IGN', 'url': 'https://ign.com'}


def switch(v):
    return M.patch.dict(os.environ, {'COLOUR_BY_CERTAINTY': v})


def lum(c):
    v = [x / 255 / 12.92 if x / 255 <= 0.03928 else ((x / 255 + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]


@switch('1')
class On(unittest.TestCase):
    def test_derived(self):
        d = lambda **k: CT.derive(k, {})
        self.assertEqual([d(label=x) for x in ('رسمي', 'جديد', 'تقرير', 'شائعة', 'تسريب', 'دليل', 'عاجل', 'تأجيل')],
                         ['confirmed', 'confirmed', 'reported', 'unverified', 'unverified', 'ours', 'breaking', 'confirmed'])
        self.assertEqual(d(label='أرقام', kind='famitsu'), 'ours')
        self.assertEqual(d(label='تأجيل', sources=[OUT]), 'reported')
        self.assertEqual(d(label='تأجيل', sources=[OUT, PRIM]), 'confirmed')
        self.assertEqual(d(label='حوار', sources=[OUT]), 'confirmed')
        self.assertEqual(d(label='حوار', label_was='تقرير'), 'reported')
        self.assertEqual(d(label='تأجيل', certainty='reported', sources=[PRIM]), 'reported')
        self.assertEqual(CT.derive({'label': 'تأجيل'}, {'certainty': 'unverified'}), 'unverified')

    def test_type_reads_on_every_colour(self):
        g = lum(FA.GROUND)
        for k, c in CT.COLOUR.items():
            self.assertGreaterEqual((lum(c) + 0.05) / (g + 0.05), 4.5, k)
            self.assertFalse(c[0] > 200 and c[2] > 150 and c[1] < 140, k)     # never pink

    def test_every_word_has_a_chip(self):
        for w in CT.LABELS:
            self.assertIn(w, FA.PICKS + FA.EVERGREEN + FA.KIND_PICKS)
            self.assertIn(w, SL.LABELS + SL.MORE_LABELS + ('عاجل',))

    def test_refuses_the_rung_word_on_a_kind(self):
        for k in ('delay', 'price', 'numbers', 'interview', 'reviews', 'update', 'launch'):
            for w in ('رسمي', 'تقرير'):
                self.assertTrue(CT.label_problem(w, {'kind_news': k}), k)
        self.assertIsNone(CT.label_problem('تقرير', {'kind_news': 'reveal'}))
        self.assertIsNone(CT.label_problem('تأجيل', {'kind_news': 'delay'}))

    def test_slip_takes_a_reported_delay_with_the_brief(self):
        base = {'label': 'تأجيل', 'kind': 'delay', 'sources': [OUT]}
        p = ' '.join(SL.problems(base))
        self.assertNotIn('needs a source', p)
        self.assertIn('angle.why_now', p)
        self.assertIn('needs a source', ' '.join(SL.problems(dict(base, certainty='confirmed'))))
        self.assertIn('one of confirmed', ' '.join(SL.problems(dict(base, certainty='sure'))))
        self.assertIn('«تأجيل»', ' '.join(SL.problems(dict(base, label='تقرير'))))

    def test_copy_edit(self):
        job = {'label': 'تأجيل', 'kind_news': 'delay', 'certainty': 'reported'}
        f = lambda cap, **k: CE.label_faults({'label': job['label'], 'post_x': cap}, 'delay', {}, [], dict(job, **k))[0]
        self.assertEqual(f('تقرير: كذا'), [])
        self.assertEqual(f('تأجيل: كذا'), [])
        self.assertTrue(f('رسمي: كذا'))
        self.assertTrue(CE.label_faults({'label': 'تقرير'}, 'delay', {}, [], {'label': 'تقرير', 'kind_news': 'delay'})[0])
        self.assertTrue(CE.label_faults({'label': 'تأجيل', 'certainty': 'confirmed'}, 'x', {}, [], job)[0])
        self.assertEqual(CE.label_faults({'label': 'تقرير'}, 'the studio is shutting down', {}, [], {'kind_news': 'update'})[0], [])

    def test_an_old_approval_keeps_its_hash(self):
        job = {'label': 'رسمي', 'headline': 'كذا', 'kind_news': 'date'}
        on = CE.text_hash(CE.texts(job, {}))
        with switch('0'):
            self.assertEqual(CE.text_hash(CE.texts(job, {})), on)

    def test_reports_keep_their_checks_under_a_kind_label(self):
        job = {'label': 'تأجيل', 'certainty': 'reported', 'headline': 'x'}
        self.assertTrue(BG.report_angle_problems(job, {}))
        self.assertEqual(OP.flavour(job), 'neon_c')

    def test_the_desks_kind_word_stands(self):
        job = {'label': 'تأجيل', 'kind_news': 'interview'}
        self.assertIsNone(R.piece_label(job))
        self.assertEqual(job['label'], 'تأجيل')

    def test_layers_without_a_job(self):
        with M.patch.object(CT, 'NOW', None):
            CT.settle({'label': 'تأجيل', 'certainty': 'reported'})
            self.assertEqual(CT.chip_colour('تأجيل'), CT.COLOUR['reported'])
        self.assertEqual(QM.rule_colour('ours'), CT.COLOUR['ours'])
        self.assertEqual(QM.rule_colour(''), QM.AZURE)
        self.assertIn('حوار', SC.LABELS)


@switch('0')
class Off(unittest.TestCase):
    def test_as_before(self):
        self.assertEqual(CT.colour({'label': 'تقرير'}, 'old'), 'old')
        self.assertIsNone(CT.settle({'label': 'تقرير'}))
        self.assertEqual(CT.chip_colour('تقرير', 'old'), 'old')
        self.assertIsNone(CT.label_problem('تقرير', {'kind_news': 'delay'}))
        self.assertEqual(QM.rule_colour('ours'), QM.AZURE)
        self.assertIn('needs a source', ' '.join(SL.problems({'label': 'تأجيل', 'sources': [OUT]})))
        job = {'label': 'رسمي', 'kind_news': 'interview'}
        self.assertEqual(R.piece_label(job), 'حوار')


class Switch(unittest.TestCase):
    def test_in_cadence(self):
        d = json.load(open(os.path.join(CT.ROOT, 'ops', 'cadence.json'), encoding='utf-8'))
        self.assertIsInstance(d['colour_by_certainty'], bool)


if __name__ == '__main__':
    unittest.main()
