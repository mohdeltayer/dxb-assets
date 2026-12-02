"""Review roundups on the slip lane: the reviewscores template (adv-20261104-review-scores-template, 2 Dec 2026)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import slip as S   # noqa: E402

ROW = {'outlet': 'آي جي إن (IGN)', 'score': '9/10', 'date': 'في 4 نوفمبر'}
V = {'outlet': 'آي جي إن (IGN)', 'reviewer': 'بقلم لوغان بلانت', 'score': '9/10',
     'positive': {'ar': 'تجربة ساحرة', 'en': 'a magical experience'}, 'negative': {'ar': 'خانة حفظ واحدة', 'en': 'one save slot'}}


def slip(**kw):
    rs = {'mc': 'game-slug', 'oc': '1/game', 'spread': [ROW] * 4, 'high': V, 'low': V}
    rs.update(kw)
    return {'id': 't', 'label': 'التقييمات', 'game': 'Game', 'headline': 'x', 'spoken': 'جملة.', 'credit': 'المصدر: x',
            'first_report': 'x', 'sources': [{'role': 'primary', 'url': 'u'}], 'footage': 'steam:1', 'review_scores': rs}


class Reviews(unittest.TestCase):
    def test_shape(self):
        self.assertEqual(S.shape(slip())['template'], 'reviewscores')

    def test_problems(self):
        self.assertEqual(S.review_problems(slip()), [])
        self.assertTrue(S.review_problems(slip(spread=[ROW] * 3)))
        self.assertTrue(S.review_problems(slip(mc='')))
        long = dict(V, positive={'ar': ' '.join(['كلمة'] * 16), 'en': 'x'})
        self.assertTrue(S.review_problems(slip(high=long)))

    def test_job_cards(self):
        s = dict(slip(), _review_totals={'read_at': '2026-12-02T14:00:00+00:00', 'metacritic': {'score': 90, 'reviews': 50},
                                         'opencritic': {'top_critic_average': 89, 'percent_recommended': 95,
                                                        'top_critic_reviews': 40, 'reviews': 80}})
        job = S.job_from(s, {'file': 'f.mp4', 'url': 'u'}, lane='test')
        self.assertEqual(job['template'], 'reviewscores')
        self.assertEqual(job['label'], 'التقييمات')
        self.assertEqual([g['kind'] for g in job['gfx']], ['scores', 'verdict', 'verdict', 'totals'])
        self.assertEqual(job['review_scores']['metacritic']['score'], 90)

    def test_no_totals_no_card(self):
        job = S.job_from(slip(), {'file': 'f.mp4', 'url': 'u'}, lane='test')
        self.assertNotIn('totals', [g['kind'] for g in job['gfx']])


if __name__ == '__main__':
    unittest.main()
