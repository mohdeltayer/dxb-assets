"""New default Reel layout on every lane (Mohammad, 1 and 2 Dec 2026)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_job as R   # noqa: E402

S = [['a.mp4', 10.0, 3.0, None]]


class Default(unittest.TestCase):
    def test_trailer_job_takes_fixed_layout(self):   # Mohammad, 7 Dec 2026: full width 16:9, never cropped, flat bands
        j = {'template': 'trailer', 'shots': S, 'spoken': 'جملة.'}
        self.assertTrue(R.default_layout(j))
        self.assertEqual((j['layout'], j['showcase_fit'], j['showcase_bg']), ('showcase', 'full', R.body_backdrop()))
        self.assertTrue(j['opener'])

    def test_blur_never_kept(self):
        j = {'template': 'trailer', 'shots': S, 'layout': 'showcase', 'showcase_reason': 'the trailer itself is the news',
             'showcase_bg': 'blur'}
        self.assertTrue(R.default_layout(j))
        self.assertEqual(j['showcase_reason'], 'the trailer itself is the news')
        self.assertEqual(j['showcase_bg'], R.body_backdrop())

    def test_full_crop_needs_reason(self):
        j = {'template': 'trailer', 'shots': S, 'full_crop': True}
        self.assertTrue(R.default_layout(j))
        j = {'template': 'trailer', 'shots': S, 'full_crop': True,
             'full_crop_reason': 'a single face close-up with no on-screen text'}
        self.assertFalse(R.default_layout(j))
        self.assertNotEqual(j.get('layout'), 'showcase')

    def test_vertical_source_full_screen(self):
        from unittest import mock
        j = {'template': 'trailer', 'shots': S}
        with mock.patch.object(R, 'vertical_source', return_value=True):
            self.assertFalse(R.default_layout(j))
        self.assertNotEqual(j.get('layout'), 'showcase')

    def test_designed_pieces_keep_body_get_opener(self):
        for extra in ({'kind': 'famitsu'}, {'kind': 'breaking'}, {'intro': {'series': 'ocarina'}},
                      {'template': 'storybeat'}, {'template': 'retro'}, {'label': 'في مثل هذا اليوم'},
                      {'products': [['a.png', 'x', '']]}, {'tribute': True}):
            j = dict({'template': 'trailer', 'shots': S}, **extra)
            self.assertFalse(R.default_layout(j), extra)
            self.assertNotEqual(j.get('showcase_rows'), 3, extra)
            self.assertTrue(j.get('opener'), extra)

    def test_opt_out_keeps_opener(self):
        j = {'template': 'trailer', 'shots': S, 'new_layout': False}
        self.assertFalse(R.default_layout(j))
        self.assertTrue(j['opener'])



class Backdrop(unittest.TestCase):
    def test_fillcheck_exempts_the_blurred_backdrop(self):    # 3 Dec 2026
        import fillcheck as FC
        self.assertTrue(FC.blur_backdrop({'layout': 'showcase', 'showcase_bg': 'blur'}))
        self.assertFalse(FC.blur_backdrop({'layout': 'showcase', 'showcase_bg': 'flat'}))
        self.assertEqual(FC.empty_bands('x.mp4', {'layout': 'showcase', 'showcase_bg': 'blur'}, [], 1, '/'), [])


class Chip(unittest.TestCase):
    def test_review_piece_is_taqyimat(self):       # Rayman Legends Retold reviews, 2 Dec 2026
        j = {'label': 'تقرير', 'template': 'numbers', 'kind_news': 'reviews', 'headline': 'تنال 82 على ميتاكريتيك'}
        self.assertEqual(R.piece_label(j), 'التقييمات')
        self.assertEqual(j['label'], 'التقييمات')

    def test_text_alone_is_enough(self):
        j = {'label': 'تقرير', 'template': 'trailer', 'headline': 'مراجعة Dawn of War IV'}
        self.assertEqual(R.piece_label(j), 'التقييمات')

    def test_interview_is_hiwar(self):              # Persona 3 / Wada, 2 Dec 2026
        j = {'label': 'تقرير', 'template': 'people', 'kind_news': 'person',
             'spoken': 'قال كازوهيسا وادا لموقع آي جي إن إن الحديث كان دائرًا.'}
        self.assertEqual(R.piece_label(j), 'حوار')
        import opener as O
        self.assertEqual(O.kind_text(j), 'مقابلة')

    def test_statement_in_a_post_is_not_an_interview(self):     # nWay closure, 14 Dec 2026
        j = {'label': 'تقرير', 'template': 'trailer', 'kind_news': 'person', 'story_class': 'trailer',
             'spoken': 'سيغلق استوديو nWay أبوابه، بحسب موقع IGN. وأكد رئيس الاستوديو ستيف كوروكي الخبر في منشور '
                       'على LinkedIn، بعد أن أُعلن سحب اللعبة من المتاجر.'}
        self.assertIsNone(R.piece_label(j))
        self.assertEqual(j['label'], 'تقرير')

    def test_person_story_told_to_an_outlet_is_hiwar(self):
        j = {'label': 'تقرير', 'template': 'trailer', 'kind_news': 'person',
             'spoken': 'قال المخرج لموقع IGN إن اللعبة ستصدر العام المقبل.'}
        self.assertEqual(R.piece_label(j), 'حوار')

    def test_interview_kind_is_hiwar(self):
        self.assertEqual(R.piece_label({'label': 'رسمي', 'template': 'trailer', 'kind_news': 'interview',
                                        'spoken': 'تحدث المنتج عن اللعبة.'}), 'حوار')

    def test_hire_without_speech_untouched(self):
        self.assertIsNone(R.piece_label({'label': 'رسمي', 'template': 'people', 'spoken': 'عُيّن رئيسًا للاستوديو.'}))

    def test_breaking_and_other_news_untouched(self):
        self.assertIsNone(R.piece_label({'label': 'عاجل', 'kind_news': 'reviews'}))
        self.assertIsNone(R.piece_label({'label': 'رسمي', 'headline': 'تصدر اللعبة في مارس'}))


class Cut(unittest.TestCase):
    def test_never_inside_a_latin_name(self):     # Ace Combat 8, 2 Dec 2026
        t = ('يضيف التحديث طائرات جديدة ومهمات جديدة وبطاقة موسم جديدة، وتتيح البطاقة المميزة طائرة Mihaly A. Shilage '
             'التي ظهرت في ACE COMBAT 7.')
        head, tail = R._arabic_cut(t)
        self.assertTrue(head.endswith('جديدة،'))
        self.assertTrue(tail.startswith('وتتيح'))

    def test_initial_is_not_a_sentence_end(self):
        sp = 'أطلقت بانداي نامكو التحديث. وتتيح البطاقة طائرة Mihaly A. Shilage التي ظهرت في ACE COMBAT 7. وتقام حفلة.'
        self.assertEqual(len(R._sentences(sp)), 3)
        self.assertIn('Mihaly A. Shilage التي', R._sentences(sp)[1])

    def test_no_arabic_boundary(self):
        self.assertEqual(R._arabic_cut('Mihaly A. Shilage'), ('Mihaly A. Shilage', ''))


if __name__ == '__main__':
    unittest.main()
