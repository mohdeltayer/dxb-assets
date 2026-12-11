"""Tests for templates/textfit.py, station C of the factory line (Weekend rollout Block 1, 11 Dec 2026)."""
import copy
import io
import json
import os
import contextlib
import unittest
from unittest import mock

import autofix as AF
import linecut as LC
import stations as ST
import textfit as TF

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FIXTURE = os.path.join(ROOT, 'ops', 'replay', 'textfit-fixture.json')


def font_px(t, z):
    """The server's measure, simulated (the Dubai font is not in the repository): a Latin character wider."""
    return sum((0.65 if (c.isascii() and c.isalnum() or c == '|') else 0.25 if c == ' ' else 0.55) * z for c in t)


def fixture_cases():
    with open(FIXTURE, encoding='utf-8') as f:
        return json.load(f)['cases']


def tales():
    for c in fixture_cases():
        if c['case'].startswith('Tales'):
            return copy.deepcopy(c['input'])
    raise AssertionError('Tales case missing from the fixture')


def lines_of(job):
    return [x[0] for g in job['lines'] for x in g[2]]


def words(texts):
    return [LC._norm(w) for t in texts for w in t.split() if LC._norm(w)]


def on(station='text_fit'):
    return mock.patch.object(ST, 'enabled', lambda s, cadence=None: s == station)


def off():
    return mock.patch.object(ST, 'enabled', lambda s, cadence=None: False)


class Units(unittest.TestCase):
    def test_platform_names_whole(self):
        us = TF.units('كما ستصل إلى Xbox Series X|S وإلى Switch 2، برسوميات')
        self.assertIn('Xbox Series X|S', us)
        self.assertIn('Switch 2،', us)

    def test_sentence_end_after_number_is_a_boundary(self):
        self.assertEqual(TF.clauses('التي صدرت أول مرة في 2005. ستصدر في 2027 على الكمبيوتر'),
                         ['التي صدرت أول مرة في 2005.', 'ستصدر في 2027 على الكمبيوتر'])

    def test_arabic_name_with_its_bracket_whole(self):
        self.assertIn('نوتبوك تشيك (Notebookcheck)', TF.units('يرجّح موقع نوتبوك تشيك (Notebookcheck) أن'))
        self.assertIn('غيمينغ أون لينكس (GamingOnLinux)', TF.units('ذكر موقع غيمينغ أون لينكس (GamingOnLinux) أن'))
        self.assertIn('كابكوم (Capcom)', TF.units('أعلنت كابكوم (Capcom) أن'))

    def test_abbreviation_inside_brackets_not_a_sentence_end(self):
        self.assertIn('وارنر براذرز غيمز (Warner Bros. Games)', TF.units('قسم وارنر براذرز غيمز (Warner Bros. Games) وعن'))


class Boundaries(unittest.TestCase):
    def test_cuts(self):
        self.assertTrue(TF.boundary_ok('أعلنت بانداي نامكو خلال حفل The Game Awards', 'عن نسخة جديدة'))
        self.assertTrue(TF.boundary_ok('التي صدرت أول مرة في 2005.', 'ستصدر في 2027'))
        self.assertFalse(TF.boundary_ok('أعلنت بانداي نامكو خلال حفل The Game Awards عن نسخة', 'جديدة من لعبة'))
        self.assertFalse(TF.boundary_ok('وعلى جهاز PS5، كما ستصل إلى', 'Xbox Series X|S وإلى Switch 2،'))
        self.assertFalse(TF.boundary_ok('تبحر فيها Hornet فوق', 'محيط Pharloom المنسي'))
        self.assertTrue(TF.boundary_ok('أن تحديث Genshin Impact 7.3', 'بعنوان The World She Loves', strict=False))


class TalesCase(unittest.TestCase):
    """11 Dec 2026, commit a35c70110: the server's text step re-cut the lines inside clauses and refused the render."""

    def test_as_pushed_passes_unchanged(self):
        j = tales()
        before = lines_of(j)
        rec = TF.fit_job(j)
        self.assertEqual(rec['result'], 'pass')
        self.assertEqual(lines_of(j), before)
        self.assertEqual(j['stations']['text_fit']['result'], 'pass')

    def test_root_cause_on_main(self):
        """Switch off, with the font judging one line too wide: linecut.merge_job re-cuts the run from the spoken
        sentences inside a clause (the Tales break), as on the server."""
        j = tales()
        with off(), mock.patch.object(LC, '_px', font_px), contextlib.redirect_stdout(io.StringIO()):
            AF.LOG.clear()
            AF.text(j, font=False)
        flat = ' | '.join(t.replace('\n', ' ') for t in lines_of(j))
        self.assertIn('عن نسخة | جديدة', flat)
        self.assertNotIn('text_fit', j)

    def test_station_on_keeps_clauses_through_the_whole_text_step(self):
        j = tales()
        before = lines_of(j)
        with on(), mock.patch.object(LC, '_px', font_px), contextlib.redirect_stdout(io.StringIO()):
            AF.LOG.clear()
            AF.text(j, font=False)
        out = [t.replace('\n', ' ') for t in lines_of(j)]
        flat = ' | '.join(out)
        self.assertNotIn('وإلى Xbox Series X|S Switch 2', flat)
        self.assertNotIn('عن نسخة | جديدة', flat)
        self.assertIn('Xbox Series X|S', flat)
        self.assertIn('وإلى Switch 2،', flat)
        self.assertIn('2005.', flat)
        self.assertEqual(words(out), words(before))          # nothing dropped, added or reordered
        for t in lines_of(j):
            for row in t.split('\n'):
                self.assertFalse(TF.is_latin(row.split()[0]), row)
        self.assertTrue(all(x[1]['size'] >= TF.MIN_SIZE for g in j['lines'] for x in g[2]))
        self.assertTrue(j['text_fit']['fitted'])


class Rules(unittest.TestCase):
    def test_fragment_joins_its_clause(self):
        pieces, what, _, _ = TF.fit_run(['ستصدر اللعبة على الكمبيوتر وأجهزة سوني', 'في 2027.'], 54)
        self.assertEqual([p for p, _ in pieces], ['ستصدر اللعبة على الكمبيوتر وأجهزة سوني في 2027.'])

    def test_line_on_a_latin_word_joins_the_clause_before(self):
        out, what = TF.latin_first([('ستصل اللعبة إلى', 54), ('Switch 2 في مارس.', 54)])
        self.assertEqual(out[0][0], 'ستصل اللعبة إلى Switch 2 في مارس.')

    def test_game_name_takes_lub_ba(self):
        out, _ = TF.latin_first([('Hollow Knight متوفرة الآن.', 54)], names=['Hollow Knight'])
        self.assertEqual(out[0][0], 'لعبة Hollow Knight متوفرة الآن.')

    def test_shorten_by_rule(self):
        forms = TF.shorten('وقالت كابكوم (Capcom) أيضًا إن اللعبة ستصدر في مارس، حسب موقع فاميتسو', {'Capcom'})
        texts = [t for t, _, _ in forms]
        self.assertIn('وقالت كابكوم أيضًا إن اللعبة ستصدر في مارس، حسب موقع فاميتسو', texts)
        self.assertIn('وقالت كابكوم إن اللعبة ستصدر في مارس', texts)
        self.assertEqual([s for _, _, s in forms if s], ['موقع فاميتسو'])

    def test_bracket_kept_at_first_mention(self):
        self.assertEqual(TF.shorten('أعلنت كابكوم (Capcom) عن اللعبة', set()), [])

    def test_never_empties_never_raises(self):
        j = {'lines': [[0, 0, [['ا' * 200, {'size': 54}]]], [1, 1, [['ب' * 3, {'size': 54}]]]],
             'shots': [['f.mp4', 0, 3], ['f.mp4', 3, 3]]}
        rec = TF.fit_job(j)
        self.assertIn(rec['result'], ('fixed', 'fallback', 'pass'))
        self.assertTrue(all(t.strip() for t in lines_of(j)))

    def test_list_template_untouched(self):
        j = {'template': 'list', 'lines': [[0, 0, [['والثانية', {'size': 54}]]], [1, 1, [['لعبة X', {'size': 54}]]]],
             'shots': [['f.mp4', 0, 3], ['f.mp4', 3, 3]]}
        before = copy.deepcopy(j['lines'])
        TF.fit_job(j)
        self.assertEqual(j['lines'], before)

    def test_hook_short_by_rule_keeps_the_number(self):
        j = {'opener_hook': 'باعت لعبة Persona 3 Reload أكثر من 4 ملايين نسخة حول العالم حسب أطلس',
             'headline': 'باعت Persona 3 Reload\n4 ملايين نسخة', 'game': 'Persona 3 Reload'}
        ch, what, fb = TF.fit_hook(j)
        self.assertFalse(fb)
        if ch:
            self.assertIn('4', j['hook_short'])
            self.assertIn('Persona 3 Reload', j['hook_short'])

    def test_reading_time_two_clauses_share_a_line(self):
        j = {'lines': [[1, 1, [['وقال الفريق إنه عطّل الكشف،', {'size': 54}]]],
                       [2, 2, [['وألغى كل الحالات.', {'size': 54}]]]],
             'shots': [['f.mp4', 0, 4.0], ['f.mp4', 4, 1.6], ['f.mp4', 6, 1.6]]}
        TF.fit_job(j)
        self.assertEqual(len(lines_of(j)), 1)
        self.assertEqual(lines_of(j)[0].replace('\n', ' '), 'وقال الفريق إنه عطّل الكشف، وألغى كل الحالات.')


class Switch(unittest.TestCase):
    def test_off_by_default(self):
        self.assertFalse(TF.enabled({'stations': {}}))
        self.assertTrue(TF.enabled({'stations': {'text_fit': True}}))

    def test_merge_job_recuts_a_fitted_job_only_with_the_switch_on(self):
        j = tales()
        j['text_fit'] = {'fitted': True}
        with off(), mock.patch.object(LC, '_px', font_px):
            self.assertTrue(LC.merge_job(copy.deepcopy(j)))      # off: main's behaviour, even on a marked job
        with on(), mock.patch.object(LC, '_px', font_px):
            self.assertEqual(LC.merge_job(copy.deepcopy(j)), [])

    def test_slip_autofix_runs_the_station_only_when_on(self):
        import slip as S
        sl = {'game': 'Hollow Knight', 'headline': 'Hollow Knight متوفرة الآن', 'spoken': 'صدرت اللعبة اليوم. وهي مجانية.'}
        with off():
            a, _ = S.autofix(sl)
        with on():
            b, _ = S.autofix(sl)
        self.assertTrue(a['headline'].startswith('لعبة') or a['headline'].startswith('متوفرة'))
        self.assertTrue(b['headline'].startswith('لعبة Hollow Knight'))


class Replay(unittest.TestCase):
    def test_fixture_cases_met(self):
        cases = fixture_cases()
        self.assertGreaterEqual(len(cases), 12)
        for c in cases:
            r = TF.replay_case(c, {}, {})
            self.assertTrue(r['expect_met'], (c['case'], r['what']))
            self.assertFalse(r['drops'])


if __name__ == '__main__':
    unittest.main()
