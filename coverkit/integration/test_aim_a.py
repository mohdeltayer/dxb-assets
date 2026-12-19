"""Blocker A (17 Dec 2026): aim.plate_problems refuses dark and empty plates and faces cut by the canvas edge."""
import sys
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'kit'))
import aim  # noqa: E402


def busy(luma=128):
    y, x = np.mgrid[0:aim.H, 0:aim.W]
    a = luma + 60 * np.sin(x / 9.0) * np.cos(y / 11.0)          # fine detail everywhere: no flat cell
    a = np.clip(np.repeat(a[..., None], 3, axis=2), 0, 255).astype('uint8')
    return Image.fromarray(a)


class PlateA(unittest.TestCase):
    def test_dark(self):
        self.assertTrue(any('dark' in w for w in aim.plate_problems(busy(15), layout='solo')))

    def test_empty(self):
        flat = Image.new('RGB', (aim.W, aim.H), (90, 110, 140))
        self.assertTrue(any('empty' in w for w in aim.plate_problems(flat, layout='solo')))

    def test_face_cut(self):
        face = {'box': [1000, 600, 200, 260], 'eyes': [1100, 700], 'score': .9}
        self.assertTrue(any('face cut' in w for w in aim.plate_problems(busy(), [face], layout='solo')))

    def test_face_whole_and_off_canvas(self):
        inside = {'box': [400, 500, 220, 260], 'eyes': [510, 600], 'score': .9}
        outside = {'box': [1500, 500, 200, 260], 'eyes': [1600, 600], 'score': .9}
        self.assertEqual(aim.plate_problems(busy(), [inside, outside], layout='solo'), [])


if __name__ == '__main__':
    unittest.main()


class SceneSubject(unittest.TestCase):
    def test_scene_without_subject_refused_only_when_required(self):
        self.assertFalse(any('no subject' in w for w in aim.plate_problems(busy(), [], layout='scene', subs=[])))
        aim.SUBJECT_REQUIRED = True
        try:
            self.assertTrue(any('no subject' in w for w in aim.plate_problems(busy(), [], layout='scene', subs=[])))
        finally:
            aim.SUBJECT_REQUIRED = False

    def test_scene_subject_cut_refused(self):
        sub = {'box': [800, 400, 600, 900], 'cls': 'person', 'score': .9}
        self.assertTrue(any('cut' in w for w in aim.plate_problems(busy(), [], layout='scene', subs=[sub])))

    def test_scene_whole_subject_passes_that_rule(self):
        sub = {'box': [300, 500, 400, 800], 'cls': 'person', 'score': .9}
        self.assertFalse(any('no subject' in w or 'person cut' in w for w in aim.plate_problems(busy(), [], layout='scene', subs=[sub])))

    def test_detector_missing_keeps_old_rule(self):
        self.assertFalse(any('no subject' in w for w in aim.plate_problems(busy(), [], layout='scene', subs=None)))


def test_dark_logo_gets_light_glow(tmp_path):
    """Replay 9: a dark logo on the indigo ground read as empty; it now sits on a pale glow."""
    from PIL import Image, ImageDraw
    import aim as A
    lg = Image.new('RGBA', (600, 200), (0, 0, 0, 0))
    ImageDraw.Draw(lg).rectangle([40, 40, 560, 160], fill=(15, 15, 20, 255))
    out = tmp_path / 'c.png'
    d = A.logo_cover(lg, out)
    assert d['dark_logo'] is True
    im = Image.open(out).convert('L')
    assert im.getpixel((540, 200)) < 60          # the ground stays indigo away from the glow
    assert A.logo_luma(lg) < A.DARK_LOGO
    light = Image.new('RGBA', (600, 200), (0, 0, 0, 0))
    ImageDraw.Draw(light).rectangle([40, 40, 560, 160], fill=(240, 240, 240, 255))
    assert A.logo_cover(light, tmp_path / 'l.png')['dark_logo'] is False
