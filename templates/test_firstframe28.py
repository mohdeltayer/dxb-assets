"""The Reel opens on its cover (Finish the Kabsa went out on its body, 28 Dec 2026)."""
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ['COVER_HOOK_FIRST'] = '1'
from PIL import Image
import hookfirst as HF
import hookpick as HP
import reel

KABSA = {'name': 'kabsa', 'headline': 'تصدر Finish the Kabsa\nيوم 7 يناير 2027', 'label': 'موعد الإصدار', 'certainty': 'confirmed',
         'game': 'Finish the Kabsa', 'theme': 'stylized', 'opener': {'auto': True},
         'hook_first': {'block': 'تصدر بالعربية\nيوم 7 يناير', 'line': 'لعبة Finish the Kabsa'}}


def film(im, d, name='v.mp4'):
    p, v = os.path.join(d, 'f.png'), os.path.join(d, name)
    im.convert('RGB').save(p)
    subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-loop', '1', '-t', '1.6', '-i', p, '-r', '10', '-pix_fmt', 'yuv420p', v], check=True)
    return v


def body():
    """The body's head: the chip in the same colour at the same margin, no block."""
    from PIL import ImageDraw
    im = Image.new('RGBA', (1080, 1920), (30, 26, 60, 255))
    reel.G._chip(ImageDraw.Draw(im), KABSA['label'], reel.W - reel.R, reel.HEAD_TOP + 75, HF.CT.COLOUR['confirmed'], (13, 11, 32), size=reel.CHIP_SIZE)
    return im


def cover(foot=1470, col='confirmed', ground=(120, 90, 60, 255)):
    j = dict(KABSA, certainty=col, _hf={'foot': foot})
    im = Image.new('RGBA', (1080, 1920), ground)
    im.alpha_composite(HF.frame(j, 0.0))
    return im


class Places(unittest.TestCase):
    def test_every_place_offered_is_one_the_drawing_step_accepts(self):
        ps = [f for f, _ in HP.places_for(KABSA)]
        self.assertIn(1470, ps)
        self.assertNotIn(910, ps)                          # the place that cost Kabsa its cover
        with tempfile.TemporaryDirectory() as d:
            for f in ps:
                HF.card(dict(KABSA, _hf={'foot': f}), os.path.join(d, 'c.png'))

    def test_no_place_stops_before_the_render(self):
        old = HP.places_for
        HP.places_for = lambda job: []
        try:
            with self.assertRaises(SystemExit):
                HF.places_stop(KABSA)
        finally:
            HP.places_for = old
        HF.places_stop(KABSA)


class FirstFrame(unittest.TestCase):
    def test_the_margin_is_the_reels_own(self):
        self.assertEqual(reel.W - reel.R, 910)

    def test_block_is_read_in_every_colour_and_place(self):
        for c in HF.CT.COLOUR:
            self.assertTrue(HF.block_seen(cover(col=c)), c)
        for f, _ in HP.places_for(KABSA):
            self.assertTrue(HF.block_seen(cover(f)), f)

    def test_block_on_a_sky_of_nearly_its_colour(self):
        self.assertTrue(HF.block_seen(cover(ground=(110, 190, 235, 255))))

    def test_the_body_chip_and_plain_pictures_are_not_a_cover(self):
        self.assertIsNone(HF.block_seen(body()))
        self.assertIsNone(HF.block_seen(Image.new('RGB', (1080, 1920), HF.CT.COLOUR['confirmed'])))

    def test_a_reel_without_its_cover_is_a_hard_stop(self):
        with tempfile.TemporaryDirectory() as d:
            v = film(body(), d)
            for j in (KABSA, dict(KABSA, _hf={'foot': 910})):
                with self.assertRaises(HF.NoCover) as e:
                    HF.check_first(j, v)
                self.assertTrue(e.exception.hard)
            self.assertIsNone(HF.cover_fault(film(cover(), d, 'c.mp4')))


if __name__ == '__main__':
    unittest.main()
