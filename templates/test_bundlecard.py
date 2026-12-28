"""The 4:5 bundle card (card prod-20261226-bundle-card-live): layout checks, long names on one row, the switch."""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw
import bundlecard as B

D = ImageDraw.Draw(Image.new('L', (8, 8)))
LONG = "لعبة JoJo's Bizarre Adventure: All-Star Battle R"


class Card(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.pic = os.path.join(self.d, 'p.jpg')
        Image.new('RGB', (1920, 1080), (90, 140, 60)).save(self.pic)
        self.c = {'headline': 'لعبة Filter Faker\nمتوفرة على Steam', 'fact': 'اكشف من يقلّد تغيير الصوت', 'label': 'متوفر الآن',
                  'certainty': 'confirmed', 'image': self.pic, 'source': 'Steam'}
        self.out = os.path.join(self.d, 'o.jpg')

    def go(self, **k):
        return B.build(dict(self.c, **k), self.out)

    def test_a_good_card_is_written_at_4_by_5_with_the_picture_over_half(self):
        info, bad = self.go()
        self.assertEqual(bad, [])
        self.assertEqual(Image.open(self.out).size, (1080, 1350))
        self.assertGreaterEqual(info['picture'][1], 675)

    def test_a_long_name_keeps_one_row_and_the_news_row_stays_large(self):
        info, bad = self.go(headline=LONG + '\nمتوفرة على Steam')
        self.assertEqual(bad, [])
        self.assertEqual(len(info['headline']), 2)
        self.assertLess(info['headline_px'][0], 60)
        self.assertGreaterEqual(info['headline_px'][1], 72)

    def test_bad_cards_are_refused_and_not_written(self):
        for k in ({'headline': 'صف واحد'}, {'headline': 'Filter Faker\nمتوفرة على Steam'}, {'fact': ''}, {'certainty': 'sure'},
                  {'source': ''}, {'source': 'x' * 60}, {'headline': 'لعبة ' + 'W' * 60 + '\nمتوفرة'}):
            _, bad = self.go(**k)
            self.assertTrue(bad, k)
            self.assertFalse(os.path.exists(self.out), k)

    def test_a_tiny_picture_is_refused(self):
        Image.new('RGB', (300, 170)).save(self.pic)
        self.assertTrue(any('enlarged' in b for b in self.go()[1]))

    def test_black_bars_are_trimmed_and_a_dark_picture_is_not(self):
        im = Image.new('RGB', (1920, 1080), (0, 0, 0))
        im.paste((90, 140, 60), (0, 60, 1920, 1020))
        self.assertEqual(B.no_bars(im).size, (1920, 956))
        full = Image.new('RGB', (1920, 1080), (90, 140, 60))
        self.assertEqual(B.no_bars(full).size, full.size)

    def test_the_switch(self):
        os.makedirs(os.path.join(self.d, 'ops'))
        for v, want in ((True, True), (False, False), (None, False)):
            json.dump({} if v is None else {'bundle_card': v}, open(os.path.join(self.d, 'ops', 'cadence.json'), 'w'))
            self.assertEqual(B.on(self.d), want)


if __name__ == '__main__':
    unittest.main()
