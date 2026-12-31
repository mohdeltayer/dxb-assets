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

    def test_the_blurred_panel_takes_the_pictures_colour_and_holds_white_text(self):
        for rgb in ((255, 255, 255), (255, 210, 60), (90, 140, 60), (8, 8, 12)):
            Image.new('RGB', (1920, 1080), rgb).save(self.pic)
            info, bad = self.go(panel='blur')
            self.assertEqual(bad, [])
            r, g, b = Image.open(self.out).convert('RGB').getpixel((20, 1200))
            self.assertLess(0.299 * r + 0.587 * g + 0.114 * b, 100, rgb)
        Image.new('RGB', (1920, 1080), (200, 40, 40)).save(self.pic)
        self.go(panel='blur')
        r, g, b = Image.open(self.out).convert('RGB').getpixel((20, 1200))
        self.assertGreater(r, 2 * b)
        self.go(panel='plain')
        self.assertLess(max(abs(x - y) for x, y in zip(Image.open(self.out).convert('RGB').getpixel((20, 1200)), B.QM.GROUND)), 6)

    def test_every_card_has_the_same_lines_and_one_right_edge(self):
        edges = set()
        for k in ({}, {'headline': LONG + '\nمتوفرة على Steam'}, {'fact': 'لعبة تعاونية عن الحفر والبناء حتى أربعة لاعبين معًا على الشبكة'}):
            info, bad = self.go(panel='plain', **k)
            self.assertEqual(bad, [])
            self.assertEqual(info['picture'], [1080, B.PIC])
            im = Image.open(self.out).convert('L').point(lambda v: 255 if v > 120 else 0)
            for y0, y1 in ((B.PIC + 40, B.PIC + 135), (B.PIC + 145, B.PIC + 245), (B.PIC + 250, 1250)):
                edges.add(im.crop((0, y0, 1080, y1)).getbbox()[2])
        self.assertLessEqual(max(edges) - min(edges), 4, edges)
        self.assertLessEqual(abs(max(edges) - (B.W - B.M)), 3, edges)

    def test_the_maker_row_sits_between_the_name_and_the_news(self):
        info, bad = self.go(panel='plain', maker_on=True, maker='Colter Grant Robinson')
        self.assertEqual(bad, [])
        self.assertEqual((info['maker'], info['maker_px']), ('من تطوير Colter Grant Robinson', 44))
        self.assertEqual(info['picture'], [1080, B.PIC])
        im = Image.open(self.out).convert('L').point(lambda v: 255 if v > 120 else 0)
        bands, y = [], B.PIC + 2
        while y < 1250:                                     # four rows of text, none touching the next
            if im.crop((0, y, 1080, y + 1)).getbbox():
                y0 = y
                while im.crop((0, y, 1080, y + 1)).getbbox():
                    y += 1
                if y - y0 > 20:
                    bands.append((y0, y))
            y += 1
        self.assertEqual(len(bands), 4, bands)
        edges = [im.crop((0, a, 1080, b)).getbbox()[2] for a, b in bands]
        self.assertLessEqual(max(edges) - min(edges), 4, edges)

    def test_without_a_maker_the_card_is_the_one_of_before(self):
        self.go(maker_on=False)
        old = Image.open(self.out).tobytes()
        two = 'لعبة تعاونية عن الحفر والبناء حتى أربعة لاعبين معًا على الشبكة'
        for k in ({}, {'maker': ' '}, {'maker': 'W' * 60}):
            info, bad = self.go(maker_on=True, **k)
            self.assertEqual((bad, info['maker']), ([], None))
            self.assertTrue(info['maker_left_out'])
            self.assertEqual(Image.open(self.out).tobytes(), old, k)
        info, bad = self.go(maker_on=True, maker='Alfamonk', fact=two)
        self.assertEqual((bad, info['maker'], len(info['fact'])), ([], None, 2))

    def test_the_words_before_the_name_are_not_written_twice(self):
        self.assertEqual(self.go(maker_on=True, maker='من تطوير Alfamonk')[0]['maker'], 'من تطوير Alfamonk')

    def test_the_maker_switch(self):
        os.makedirs(os.path.join(self.d, 'ops'))
        for v, want in ((True, True), (False, False), (None, False)):
            json.dump({} if v is None else {'bundle_maker': v}, open(os.path.join(self.d, 'ops', 'cadence.json'), 'w'))
            self.assertEqual(B.maker_on(self.d), want)

    def test_the_panel_setting(self):
        os.makedirs(os.path.join(self.d, 'ops'))
        for v, want in (('blur', 'blur'), ('plain', 'plain'), (None, 'plain')):
            json.dump({} if v is None else {'bundle_panel': v}, open(os.path.join(self.d, 'ops', 'cadence.json'), 'w'))
            self.assertEqual(B.panel(self.d), want)

    def test_the_switch(self):
        os.makedirs(os.path.join(self.d, 'ops'))
        for v, want in ((True, True), (False, False), (None, False)):
            json.dump({} if v is None else {'bundle_card': v}, open(os.path.join(self.d, 'ops', 'cadence.json'), 'w'))
            self.assertEqual(B.on(self.d), want)


if __name__ == '__main__':
    unittest.main()
