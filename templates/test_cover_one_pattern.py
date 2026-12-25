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


def setUpModule():      # the old cover, kept for the undo of the hook-first opening (25 Dec 2026)
    os.environ['COVER_HOOK_FIRST'] = '0'


def tearDownModule():
    os.environ.pop('COVER_HOOK_FIRST', None)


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
            c = json.load(open(O.CADENCE, encoding='utf-8'))
            self.assertEqual(O.one_pattern(), bool(c.get('cover_one_pattern')))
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

    def test_rebuild_keeps_its_own_art_either_way(self):
        keep = (FP.recent_covers, FP.recent_covers_all, FP.dhash, O.steam_screens)
        O.steam_screens = lambda job, n=4: []
        FP.recent_covers = lambda g, d=14: [{'url': 'u1', 'name': 'job-a', 'at': '2026-12-11', 'kind_used': 'story image'}]
        FP.recent_covers_all = lambda d=1, skip_game=None: []
        FP.dhash = lambda p, size=8: None
        try:
            with Switch(False):              # main's rule since 13 Dec 2026 (cover crash fix): a rebuild keeps its own art
                self.assertEqual(len(O.fresh_only({'game': 'G', 'name': 'job-a'}, [('story image (official)', 'p', 'u1')])), 1)
                self.assertEqual(O.fresh_only({'game': 'G', 'name': 'job-b'}, [('story image (official)', 'p', 'u1')]), [])
            with Switch(True):               # a rebuild keeps its own art; another story's cover still counts
                self.assertEqual(len(O.fresh_only({'game': 'G', 'name': 'job-a'}, [('story image (official)', 'p', 'u1')])), 1)
                # round 2, 3c (13 Dec 2026): the repeat rule never bars a game's only official art
                self.assertEqual(len(O.fresh_only({'game': 'G', 'name': 'job-b'}, [('story image (official)', 'p', 'u1')])), 1)
                O.steam_screens = lambda job, n=4: [('screenshot (Steam, official)', 's', 'u2')]
                self.assertEqual(O.fresh_only({'game': 'G', 'name': 'job-b'}, [('story image (official)', 'p', 'u1')]),
                                 [('screenshot (Steam, official)', 's', 'u2')])
        finally:
            FP.recent_covers, FP.recent_covers_all, FP.dhash, O.steam_screens = keep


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

    def test_past_2x_is_never_the_cover(self):
        im = Image.new('RGB', (450, 800), (10, 10, 10))   # needs 2.4x to fill 9:16: over the cover's 2.2x
        O.place_one(im, 0.5, os.path.join(self.tmp, 'f.png'), 401)
        self.assertIn(401, O.OVER)
        im = Image.new('RGB', (600, 900), (10, 10, 10))   # 2.13x: a cover still may take it (round 2, 3a)
        O.place_one(im, 0.5, os.path.join(self.tmp, 'g.png'), 402)
        self.assertNotIn(402, O.OVER)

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


class RoundTwo(unittest.TestCase):
    """Covers, one pattern, round 2 (Mohammad, 13 Dec 2026)."""

    def test_glued_prefix_spaced(self):
        self.assertEqual(O._tidy('وصلت Rayman إلى Switch وXbox'), 'وصلت Rayman إلى Switch و Xbox')

    def test_today_when_nothing_meets_the_rule(self):
        calls = []

        def fake(job, upath, video, resolved=None):
            calls.append(O.one_pattern())
            if O.one_pattern():
                raise O.TodayCover('art: key art: needs 2.4x')
            return 'today note'
        keep = O._build
        O._build = fake
        try:
            with Switch(True):
                j = {'name': 'x'}
                self.assertEqual(O.build(j, '/u', '/v.mp4'), 'today note')
                self.assertEqual(calls, [True, False])
                self.assertEqual(j['cover_fallback'], 'today')
                self.assertTrue(O.one_pattern())        # the switch reads on again afterwards
        finally:
            O._build = keep

    def test_lettering_moves_the_crop(self):
        keep = O.logo_blobs
        O.logo_blobs = lambda art: [(0.52, 0.29, 0.95, 0.40)]   # METRO on its square store art
        try:
            f = O.lettering_safe_focus('x', 0.5625, 0.3)
            x0 = f * (1 - 0.5625)
            self.assertTrue(x0 <= 0.52 and x0 + 0.5625 >= 0.95 or x0 >= 0.95 or x0 + 0.5625 <= 0.52)
        finally:
            O.logo_blobs = keep

    def test_cut_lettering_fails_rule_four(self):
        self.assertTrue(O.logo_problems([(0.6, 0.3, 1.4, 0.4)]))
        self.assertFalse(O.logo_problems([(1.1, 0.3, 1.4, 0.4)]))
