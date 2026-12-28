"""Tests for the carousel's first card (templates/firstcard.py, 28 Dec 2026)."""
import json
import os
import tempfile
import unittest

from PIL import Image

import firstcard as F

OK = {'block': 'ثلاث ألعاب في يناير', 'line': 'من 11 إلى 20 يناير على Steam', 'label': 'موعد الإصدار', 'certainty': 'confirmed'}


class T(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.out = os.path.join(self.d, 'o.jpg')
        self.pic = Image.new('RGB', (1280, 1600), (90, 120, 60))
        self.old, F.QM.fetch = F.QM.fetch, lambda u: self.pic

    def tearDown(self):
        F.QM.fetch = self.old

    def go(self, **k):
        return F.build(dict(OK, image='https://x/a.jpg', **k) if 'image' not in k else dict(OK, **k), self.out)

    def test_a_good_card(self):
        info, bad = self.go()
        self.assertEqual(bad, [])
        im = Image.open(self.out)
        self.assertEqual(im.size, (1080, 1350))
        self.assertEqual(F.tile(im).size, (1012, 1350))

    def test_the_block_takes_the_colour_of_how_sure_it_is(self):
        for sure in ('confirmed', 'reported'):
            self.assertEqual(F.build(dict(OK, image='u', certainty=sure), self.out)[1], [])
            want = tuple(F.CT.COLOUR[sure][:3])
            px = [p for _, p in sorted(Image.open(self.out).convert('RGB').quantize(16).convert('RGB').getcolors(16), reverse=True)]
            self.assertTrue(any(max(abs(a - b) for a, b in zip(p, want)) < 14 for p in px), (sure, want, px))

    def test_refusals_write_nothing(self):
        for k in ({'line': ''}, {'certainty': None}, {'inside': ['https://x/a.jpg']}, {'block': 'Steam ثلاث ألعاب'},
                  {'line': 'سطر طويل جدًا ' * 9}):
            self.assertTrue(self.go(**k)[1], k)
            self.assertFalse(os.path.exists(self.out), k)

    def test_a_small_picture_is_refused(self):
        self.pic = Image.new('RGB', (600, 700))
        self.assertIn('picture', self.go()[1][0])

    def test_off_unless_the_switch_says_so(self):
        os.makedirs(self.d + '/ops')
        self.assertFalse(F.on(self.d))
        for v in (False, True):
            json.dump({'carousel': v}, open(self.d + '/ops/cadence.json', 'w'))
            self.assertIs(F.on(self.d), v)


if __name__ == '__main__':
    unittest.main()
