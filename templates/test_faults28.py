"""The three server faults of 28 Dec 2026 (card adv-20261228-to-p1-server-faults-from-reel-desk): another title's footage, a
fixed cover replaced, plain ground behind dark footage. Run: python3 templates/test_faults28.py"""
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock as M

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import emptyground as EG
import hookpick as HP
import reel
import render_job as RJ

TARKOV = {'game': 'Escape from Tarkov', 'game_short': 'Tarkov', 'game_aliases': ['EFT'], 'footage': [
    {'file': 'tarkov-s2-clean.mp4', 'game': 'Escape from Tarkov'}]}


class Footage(unittest.TestCase):
    def fetch(self, job, names):
        got = []
        with M.patch.object(RJ, 'games_named', return_value=names), \
                M.patch.object(RJ, '_steam_app', side_effect=lambda n, *a, **k: got.append(n)):
            try:
                RJ.game_footage(job)
            except Exception:                   # noqa: BLE001  only which names were looked up matters
                pass
        return got

    def test_a_place_in_the_text_is_never_fetched(self):
        job = dict(TARKOV, footage=list(TARKOV['footage']))
        self.assertEqual(self.fetch(job, ['End of the Line']), [])
        self.assertEqual(len(job['footage']), 1)

    def test_a_declared_title_still_is(self):
        job = dict(TARKOV, games=['Arena Breakout'], footage=list(TARKOV['footage']))
        self.assertEqual(self.fetch(job, ['Arena Breakout', 'End of the Line']), ['Arena Breakout'])

    def test_the_check_stops_another_title(self):
        old = {'file': 'x.mp4', 'game': 'End of the Line', 'seconds': RJ.GAME_FOOT_SECS, 'steam': 1879810}
        for it in (old, {'file': 'x.mp4', 'game': 'End of the Line', 'auto_game': True}):
            with self.assertRaises(SystemExit) as e:
                RJ.foreign_footage_stop(dict(TARKOV, footage=TARKOV['footage'] + [it]))
            self.assertIn('End of the Line', str(e.exception))
            RJ.foreign_footage_stop(dict(TARKOV, games=['End of the Line'], footage=TARKOV['footage'] + [it]))

    def test_the_desks_own_footage_passes(self):
        RJ.foreign_footage_stop(dict(TARKOV, footage=TARKOV['footage'] + [{'file': 'b.mp4', 'game': 'Another Game'}]))


class NamedCover(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        Image.effect_noise((320, 180), 90).convert('RGB').save(os.path.join(self.d, 'c.jpg'))
        self.job = {'name': 'a', 'opener': {'cover_fixed': True, 'cover_at': [['c.jpg', 0]]},
                    'footage': [{'file': 'c.jpg', 'url': 'https://x/c.jpg'}]}

    def tearDown(self):
        shutil.rmtree(self.d)

    def stop(self, used=(), **kw):
        import framepick as FP
        import hookfirst as HF
        with M.patch.object(FP, 'recent_covers_all', return_value=list(used)), M.patch.object(HF, 'on', return_value=True):
            return HP.named_stop(dict(self.job, **kw), self.d)

    def test_there_and_readable(self):
        self.assertEqual(self.stop(), 'c.jpg')

    def test_missing_broken_or_used_stops(self):
        op = lambda f: {'cover_fixed': True, 'cover_at': [[f, 0]]}
        with self.assertRaises(SystemExit):
            self.stop(opener=op('gone.jpg'))
        open(os.path.join(self.d, 'bad.jpg'), 'w').write('no')
        with self.assertRaises(SystemExit):
            self.stop(opener=op('bad.jpg'))
        with self.assertRaises(SystemExit):
            self.stop(opener={'cover_fixed': True})
        used = [{'name': 'b', 'url': 'https://x/c.jpg'}]
        with self.assertRaises(SystemExit):
            self.stop(used)
        self.assertEqual(self.stop(used, cover_repeat_ok='same story'), 'c.jpg')

    def test_not_fixed_is_left_alone(self):
        self.assertIsNone(self.stop(opener={'cover_at': [['gone.jpg', 0]]}))


def scene(level, seed=2, tint=(0.75, 0.7, 1.25)):
    """A scene with some structure at about `level` in mean luma; a night's blue unless `tint` says otherwise."""
    rng = np.random.default_rng(seed)
    a = np.asarray(Image.fromarray(rng.integers(0, 255, (9, 16, 3), dtype='uint8')).resize((640, 360), Image.BICUBIC), float)
    a = a * np.array(tint)
    return Image.fromarray(np.clip(a * level / a.mean(), 0, 255).astype('uint8'))


DAY = (1.2, 1.05, 0.75)


def on_ground(im):
    a = EG.compose(im, 0.5)
    a[:157], a[309:] = EG.GROUND, EG.GROUND
    return a


class Backdrop(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp() + '/'
        self.p = M.patch.object(RJ.C, 'U', self.d)
        self.p.start()
        self.keep = (reel.SHOW_BG_DIM, reel.SHOW_BG_DIMS)

    def tearDown(self):
        reel.SHOW_BG_DIM, reel.SHOW_BG_DIMS = self.keep
        self.p.stop()
        shutil.rmtree(self.d)

    def plan(self, *pictures):
        shots = []
        for i, im in enumerate(pictures):
            im.save(f'{self.d}{i}.png')
            shots.append([f'{i}.png', 0, 5.0, 0.5])
        job = {}
        RJ.backdrop_dim(job, shots)
        return job, dict(reel.SHOW_BG_DIMS)

    def test_the_composition_is_the_renders(self):
        self.assertEqual(EG.GROUND, tuple(reel.A.GROUND))
        self.assertEqual(EG.HEAD_ALPHA, reel.HEAD_BAND)

    def test_bright_footage_is_untouched(self):
        job, lifted = self.plan(*[scene(v, i, DAY) for i, v in enumerate((120, 110, 130))])
        self.assertEqual(lifted, {})
        self.assertIsNone(job['backdrop_dim']['plain'])

    def test_a_dark_shot_gets_light_and_a_bright_one_does_not(self):
        job, lifted = self.plan(scene(120, 0, DAY), Image.new('RGB', (640, 360), (50, 44, 80)), scene(120, 2, DAY))
        self.assertEqual([k[0] for k in lifted], ['1.png'])
        self.assertTrue(job['backdrop_dim']['dim'] < lifted[('1.png', 0.0)] <= RJ.BACKDROP_LIFT)

    def test_a_still_without_a_start_is_drawn_with_its_dim(self):   # the replay of 28 Dec: float(None) stopped 7 of 10
        Image.new('RGB', (640, 360), (50, 44, 80)).save(self.d + 's.png')
        RJ.backdrop_dim({}, [['s.png', None, 1.0, 0.5]])
        dim = reel._bg_dim('s.png', None)
        self.assertGreater(dim, 0.5)
        with M.patch.object(reel, 'SHOWCASE', (0, 629, 1080, 606)), M.patch.object(reel, 'SHOW_BG', 'blur'), \
                M.patch.object(reel.C, 'U', self.d):
            out = self.d + 'o.mkv'
            reel.montage([('s.png', None, 1.0, 0.5)] * 2, out, 'test picture', fast=True)
            fr = self.d + 'o.png'
            import subprocess
            subprocess.run(['ffmpeg', '-y', '-v', 'error', '-ss', '0.5', '-i', out, '-frames:v', '1', fr], check=True)
        got = np.asarray(Image.open(fr).convert('RGB'), float)[1400:1800].mean(axis=(0, 1))
        want = np.array([50 * dim, 44 * dim, 80 * (dim + 0.06)])
        self.assertLess(float(np.abs(got - want).max()), 6)

    def test_a_shot_that_turns_bright_keeps_its_dim(self):     # the Kafka clip in the replay of 28 Dec
        import subprocess
        for i, im in enumerate((Image.new('RGB', (640, 360), (50, 44, 80)), scene(140, 2, DAY))):
            im.save(f'{self.d}{i}.png')
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-loop', '1', '-t', '3', '-i', self.d + '0.png', '-loop', '1', '-t', '3',
                        '-i', self.d + '1.png', '-filter_complex', '[0][1]concat=n=2', '-r', '30', '-pix_fmt', 'yuv420p',
                        self.d + 'v.mp4'], check=True)
        RJ.backdrop_dim({}, [['v.mp4', 0.0, 2.5, 0.5]])
        self.assertGreater(reel._bg_dim('v.mp4', 0.0), 0.5)     # dark all through: lifted
        RJ.backdrop_dim({}, [['v.mp4', 0.0, 6.0, 0.5]])
        self.assertLessEqual(reel._bg_dim('v.mp4', 0.0) * 140, 75)

    def test_too_dark_to_be_seen_stops(self):
        job, _ = self.plan(*[Image.new('RGB', (640, 360), (20, 19, 44))] * 3)
        self.assertIn('plain ground', job['backdrop_dim']['plain'])
        with self.assertRaises(SystemExit):
            RJ.backdrop_stop(job)
        RJ.backdrop_stop({})

    def test_the_final_check_tells_the_clip_from_the_ground(self):
        ims = [scene(60, i) for i in range(3)]
        self.assertIsNone(EG.ground_fault([(i, EG.compose(m, 0.6)) for i, m in enumerate(ims)]))
        self.assertIn('plain ground', EG.ground_fault([(i, on_ground(m)) for i, m in enumerate(ims)]))


if __name__ == '__main__':
    unittest.main()
