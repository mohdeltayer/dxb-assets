"""One cover pattern (Mohammad, 12 Dec 2026), behind ops/cadence.json "cover_one_pattern" (false on main).

Rule 1: every Reel opens on a cover (the opener is always set, and a failed cover falls back to the logo on our ground,
never the body first). Rule 2: one picture full screen, never band_frame or the windowed whole_art. Rule 7: box art
cropped into its artwork. The off switch: everything as before."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from PIL import Image, ImageDraw

import framepick as FP
import opener as O
import render_job as R


class Switch:
    def __init__(self, on):
        self.on = on

    def __enter__(self):
        self.keep = os.environ.get('COVER_ONE_PATTERN')
        os.environ['COVER_ONE_PATTERN'] = '1' if self.on else '0'

    def __exit__(self, *a):
        if self.keep is None:
            os.environ.pop('COVER_ONE_PATTERN', None)
        else:
            os.environ['COVER_ONE_PATTERN'] = self.keep


def _noisy(w, h, seed=1):
    import numpy as np
    rng = np.random.default_rng(seed)
    return Image.fromarray(rng.integers(0, 255, (h, w, 3), dtype='uint8'))


class OffSwitch(unittest.TestCase):
    def test_main_ships_it_on(self):                 # Mohammad's yes, 13 Dec 2026
        c = json.load(open(O.CADENCE, encoding='utf-8'))
        self.assertIs(c.get('cover_one_pattern'), True)

    def test_off_reads_cadence(self):
        keep = os.environ.pop('COVER_ONE_PATTERN', None)
        try:
            self.assertTrue(O.one_pattern())
        finally:
            if keep is not None:
                os.environ['COVER_ONE_PATTERN'] = keep

    def test_off_cover_first_changes_nothing(self):
        with Switch(False):
            j = {'name': 'x', 'opener': False, 'shots': []}
            self.assertFalse(R.cover_first(j))
            self.assertIs(j['opener'], False)

    def test_off_fallback_does_nothing(self):
        with Switch(False):
            self.assertIsNone(O.fallback_cover({'name': 'x'}, '/nonexistent', '/nonexistent.mp4'))

    def test_off_rebuild_still_skips_its_own_art(self):
        keep = (FP.recent_covers, FP.recent_covers_all, FP.dhash)
        FP.recent_covers = lambda g, d=14: [{'url': 'u1', 'name': 'job-a', 'at': '2026-12-11', 'kind_used': 'story image'}]
        FP.recent_covers_all = lambda d=1, skip_game=None: []
        FP.dhash = lambda p, size=8: None
        try:
            with Switch(False):              # since 13 Dec 2026 a rebuild keeps its own art with the switch off too
                self.assertEqual(len(O.fresh_only({'game': 'G', 'name': 'job-a'}, [('story image (official)', 'p', 'u1')])), 1)
            with Switch(True):               # a rebuild keeps its own art; another story's cover still counts
                self.assertEqual(len(O.fresh_only({'game': 'G', 'name': 'job-a'}, [('story image (official)', 'p', 'u1')])), 1)
                self.assertEqual(O.fresh_only({'game': 'G', 'name': 'job-b'}, [('story image (official)', 'p', 'u1')]), [])
        finally:
            FP.recent_covers, FP.recent_covers_all, FP.dhash = keep


class RuleOne(unittest.TestCase):
    def test_opener_always_set_when_on(self):
        with Switch(True):
            j = {'name': 'x', 'opener': False, 'strict': True}
            self.assertTrue(R.cover_first(j))
            self.assertEqual(j['opener'], {'auto': True})

    def test_voiced_keeps_its_opening(self):
        with Switch(True):
            j = {'name': 'x', 'voice_master': {'file': 'v.mp3'}}
            self.assertFalse(R.cover_first(j))
            self.assertNotIn('opener', j)

    def test_failed_cover_still_opens_on_a_cover(self):
        """The body (blue) is never the first frame: the fallback cover (red, our ground) is joined ahead of it."""
        tmp = tempfile.mkdtemp()
        keep = (O.card_png, O.designed_cover, O.logo_file, O.jingle_wav)
        try:
            video = os.path.join(tmp, 'reel.mp4')
            subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'color=c=blue:s=1080x1920:r=30:d=1',
                            '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo', '-t', '1', '-c:v', 'libx264', '-preset',
                            'ultrafast', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-shortest', video], check=True)

            def card(job, opt, path, **kw):
                Image.new('RGBA', (1080, 1920), (0, 0, 0, 0)).save(path)
                return path, (96, 300, 910, 600)

            def designed(job, upath, box, t, ground=None, logo=None):
                self.assertIsNone(ground)        # rule 2 and 8: our ground, never a dimmed copy of a picture
                p = os.path.join(t, 'designed.png')
                Image.new('RGB', (1080, 1920), (220, 20, 20)).save(p)
                return p
            O.card_png, O.designed_cover, O.logo_file, O.jingle_wav = card, designed, (lambda *a: None), (lambda *a: None)
            with Switch(True):
                job = {'name': 'x', 'game': 'G'}
                note = O.fallback_cover(job, tmp, video)
            self.assertIn('fallback cover', note)
            self.assertEqual(job['cover_fallback'], 'designed')
            first = os.path.join(tmp, 'first.png')
            subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', video, '-frames:v', '1', first], check=True)
            r, g, b = Image.open(first).convert('RGB').resize((1, 1)).getpixel((0, 0))
            self.assertGreater(r, 150)
            self.assertLess(b, 80)
        finally:
            O.card_png, O.designed_cover, O.logo_file, O.jingle_wav = keep
            shutil.rmtree(tmp, ignore_errors=True)


class RuleTwo(unittest.TestCase):
    def setUp(self):
        self.keep = (O.band_frame, O.whole_art)

        def never(*a, **k):
            raise AssertionError('a window or band cover with the switch on')
        O.band_frame = O.whole_art = never
        O.OVER.clear()
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        O.band_frame, O.whole_art = self.keep
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_full_screen_edge_to_edge(self):
        im = Image.new('RGB', (1920, 1080), (30, 140, 60))
        out = O.place_one(im, 0.5, os.path.join(self.tmp, 'f.png'), 400)
        got = Image.open(out).convert('RGB')
        self.assertEqual(got.size, (1080, 1920))
        ex = got.getextrema()                    # every pixel is the picture: no band, no blur, no ground
        self.assertTrue(all(lo >= c - 2 and hi <= c + 2 for (lo, hi), c in zip(ex, (30, 140, 60))))
        self.assertNotIn(400, O.OVER)

    def test_portrait_capsule_fills_at_2_13x(self):   # decision (a), Mohammad 13 Dec 2026: covers up to 2.15x
        im = Image.new('RGB', (600, 900), (10, 10, 10))   # a 600x900 capsule needs 2.13x to fill 9:16
        O.place_one(im, 0.5, os.path.join(self.tmp, 'f.png'), 401)
        self.assertNotIn(401, O.OVER)

    def test_past_cap_is_never_the_cover(self):
        im = Image.new('RGB', (480, 800), (10, 10, 10))   # needs 2.40x: over the 2.15x cover cap
        O.place_one(im, 0.5, os.path.join(self.tmp, 'f.png'), 402)
        self.assertIn(402, O.OVER)

    def test_ladder_order(self):
        kinds = ['key art (Steam portrait)', 'key art (kept)', 'story image (official)', 'key art (store hero)',
                 'key art (Steam hero)', 'dlc art (official)', 'person photo', 'event art']
        order = sorted(kinds, key=O.ladder_tier)
        self.assertEqual(order[:4], ['story image (official)', 'dlc art (official)', 'person photo', 'event art'])
        self.assertEqual(set(order[4:6]), {'key art (kept)', 'key art (Steam hero)'})
        self.assertEqual(set(order[6:]), {'key art (Steam portrait)', 'key art (store hero)'})


class BoxArt(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_banner_cut_into_artwork(self):
        im = _noisy(600, 800)
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, 599, 95), fill=(0, 70, 200))          # a platform banner, 12% of the height
        d.rectangle((20, 25, 110, 70), fill=(255, 255, 255))     # with its platform logo on the left
        p = os.path.join(self.tmp, 'box.png')
        im.save(p)
        out = O.unbox(p)
        self.assertNotEqual(out, p)
        w, h = Image.open(out).size
        self.assertEqual(w, 600)
        self.assertTrue(690 <= h <= 712, h)

    def test_artwork_left_alone(self):
        p = os.path.join(self.tmp, 'art.png')
        _noisy(600, 800, 2).save(p)
        self.assertEqual(O.unbox(p), p)

    def test_sky_is_not_a_banner(self):
        im = _noisy(600, 800, 3)
        d = ImageDraw.Draw(im)
        for y in range(160):                                     # a smooth sky running into the artwork
            d.line((0, y, 599, y), fill=(90 + y // 4, 150 + y // 4, 230))
        p = os.path.join(self.tmp, 'sky.png')
        im.save(p)
        out = O.unbox(p)
        self.assertEqual(Image.open(out).size[1], 800)


class RuleFour(unittest.TestCase):
    def test_logo_whole_or_out(self):
        self.assertEqual(O.logo_problems([(0.2, 0.3, 0.8, 0.36)]), [])
        self.assertTrue(O.logo_problems([(-0.1, 0.3, 0.5, 0.36)]))         # cut by the left edge
        self.assertEqual(O.logo_problems([(1.1, 0.3, 1.5, 0.36)]), [])      # wholly outside the frame
        self.assertTrue(O.logo_problems([(0.2, 0.05, 0.8, 0.11)]))          # above the 3:4 grid window

    def test_face_in_grid_window(self):
        keep = FP.detect
        try:
            FP.detect = lambda paths: [{'faces': [(0.4, 0.06, 0.6, 0.16)], 'face': None}]
            self.assertTrue(O.grid_problems('x.png'))
            FP.detect = lambda paths: [{'faces': [(0.4, 0.3, 0.6, 0.42)], 'face': None}]
            self.assertEqual(O.grid_problems('x.png'), [])
            FP.detect = lambda paths: [{'faces': [(0.8, 0.3, 1.0, 0.42)], 'face': None}]   # cut by the right edge
            self.assertEqual(O.grid_problems('x.png'), ['a face cut by the frame'])
        finally:
            FP.detect = keep


if __name__ == '__main__':
    unittest.main()
