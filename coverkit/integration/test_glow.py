"""The glow (20 Dec 2026, Mohammad: «a subtle highlight over the text»): darkens round the letters, leaves the picture."""
import sys
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'kit'))
import art  # noqa: E402
import fit  # noqa: E402


class Glow(unittest.TestCase):
    def test_glow_hugs_the_letters(self):
        font = fit.Type()
        pale = Image.new('RGB', (1080, 1920), (235, 235, 235))
        j = {'lines': ['لعبة Raft', 'توسعة جديدة'], 'fontPx': 80, 'storyId': 't', 'shading': 'glow'}
        im, rep = art.shade(pale, j, font)
        self.assertEqual(rep['mode'], 'glow')
        self.assertGreaterEqual(rep['opacityPercent'], art.GLOW_MIN)
        a = np.asarray(im)
        self.assertTrue((a[:900] == 235).all())            # the picture above the headline is untouched
        self.assertLess(a[1100:1400, 600:1016].min(), 120)   # round the letters it is clearly darker


if __name__ == '__main__':
    unittest.main()
