"""Replay 16: a viewer's choice lands where it says, covers the canvas and never repeats a picture."""
import sys
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import choose  # noqa: E402


def picture(w, h, x, y, head):
    """Grey picture with one red square where the head is."""
    a = np.full((h, w, 3), 90, np.uint8)
    k = round(head * h / 2)
    cx, cy = round(x * w), round(y * h)
    a[max(0, cy - k):cy + k, max(0, cx - k):cx + k] = (255, 0, 0)
    return Image.fromarray(a)


def red(p):
    a = np.asarray(p).astype(int)
    ys, xs = np.where((a[..., 0] > 200) & (a[..., 1] < 60))
    return xs.mean(), ys.mean(), ys.max() - ys.min()


class Choose(unittest.TestCase):
    def test_head_is_centred_above_the_headline(self):
        for w, h, x, y, head in ((3840, 1240, .7, .3, .4), (1920, 1080, .45, .25, .2), (1200, 1800, .5, .25, .2)):
            c = dict(x=x, y=y, head=head)
            p, s = choose.plate(picture(w, h, x, y, head), c)
            self.assertEqual(p.size, (1080, 1920))
            rx, ry, rh = red(p)
            self.assertAlmostEqual(rx, 540, delta=4)
            self.assertLess(ry + rh / 2, 1080)      # the head ends above the headline box

    def test_low_head_is_lifted_by_zoom(self):
        c = dict(x=.5, y=.5, head=.2)
        s, _, y0 = choose.placement(picture(1920, 1080, .5, .5, .2), c)
        self.assertGreater(s, 1920 / 1080)
        self.assertLessEqual(s, choose.aim.MAX_ZOOM)
        self.assertLess(.5 * 1080 * s + y0, 960)

    def test_canvas_always_covered(self):
        for x, y in ((0, 0), (1, 1), (.02, .9)):
            im = picture(1920, 1080, x, y, .2)
            s, x0, y0 = choose.placement(im, dict(x=x, y=y, head=.2))
            self.assertLessEqual(x0, 0)
            self.assertLessEqual(y0, 0)
            self.assertGreaterEqual(x0 + im.width * s, 1080 - 1)
            self.assertGreaterEqual(y0 + im.height * s, 1920 - 1)

    def test_bottom_limit_hides_what_is_below(self):
        im = picture(1920, 1080, .5, .3, .2)
        s, _, y0 = choose.placement(im, dict(x=.5, y=.3, head=.2, bottom=.75))
        self.assertGreaterEqual(y0 + .75 * 1080 * s, 1920 - 2)

    def test_lift_brightens_and_is_capped(self):
        im = Image.new('RGB', (1080, 1920), (40, 40, 40))
        c = dict(x=.5, y=.4, head=.2)
        v = [choose.plate(im, dict(c, **k))[0].getpixel((5, 5))[0] for k in ({}, {'lift': 1.5}, {'lift': 2}, {'lift': 9})]
        self.assertEqual(v[0], 40)
        self.assertTrue(v[0] < v[1] < v[2] == v[3])

    def test_extend_keeps_the_head_and_fills(self):
        im = picture(1000, 1000, .5, .7, .2)
        p, _ = choose.plate(im, dict(x=.5, y=.7, head=.2, s=1.92, yc=740, extend=True, mirror=True))
        self.assertEqual(p.size, (1080, 1920))

    def test_whole_head_box_is_never_cut(self):
        """Every box over many shapes: the whole box lands in the zone and the canvas is covered, or it is refused."""
        ok = cut = 0
        for w, h in ((3840, 1240), (1920, 1080), (1200, 1800), (1000, 1000), (616, 900)):
            im = Image.new('RGB', (w, h))
            for x in np.arange(.02, .95, .08):
                for y in np.arange(.02, .9, .08):
                    for k in (.08, .2, .35, .6):
                        kw = k * h / w
                        if x + kw > .98 or y + k > .98:
                            continue
                        try:
                            c = dict(box=[x, y, x + kw, y + k])
                            s, x0, y0 = choose.placement(im, c)
                        except choose.HeadCut:
                            cut += 1
                            continue
                        ok += 1
                        bx, by, bw, bh = choose.head_box(im, c)
                        z = choose.ZONE
                        self.assertTrue(bx >= z[0] and by >= z[1] and bx + bw <= z[2] and by + bh <= z[3], (w, h, x, y, k))
                        self.assertTrue(x0 <= 0 and y0 <= choose.SKY and x0 + w * s >= 1079 and y0 + h * s >= 1919)
        self.assertGreater(ok, 200)
        self.assertGreater(cut, 20)

    def test_a_head_near_the_top_gets_background_above_it(self):
        im = picture(600, 900, .45, .16, .22)
        c = dict(box=[.45 - .165, .05, .45 + .165, .27])
        p, _ = choose.plate(im, c)
        self.assertEqual(p.size, (1080, 1920))
        _, ry, rh = red(p)
        self.assertGreaterEqual(ry - rh / 2, choose.ZONE[1])
        self.assertLess(ry + rh / 2, 1080)
        self.assertLess(abs(p.getpixel((540, 5))[0] - 90), 6)       # background, not the head, is carried up

    def test_a_head_the_picture_cuts_is_refused(self):
        with self.assertRaises(choose.HeadCut):
            choose.placement(Image.new('RGB', (1920, 1080)), dict(box=[.4, 0, .6, .4]))


if __name__ == '__main__':
    unittest.main()
