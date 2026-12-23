"""The per-job cover switch ("cover_in_video": false) and the hook-first samples (23 Dec 2026)."""
import os
import shutil
import subprocess
import tempfile
import unittest

import emptyground as EG
import hookfirst as HF
import render_job as R


def clip(path, secs, colour):
    subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-f', 'lavfi', '-i', f'color=c={colour}:s=108x192:r=30:d={secs}',
                    '-f', 'lavfi', '-t', str(secs), '-i', 'anullsrc=r=48000:cl=stereo', '-shortest', path], check=True)


class Apart(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.v = os.path.join(self.d, 'x-reel-v1.mp4')
        clip(self.v, 2, 'red')

    def tearDown(self):
        shutil.rmtree(self.d)

    def test_only_an_explicit_false_turns_it_on(self):
        for j in ({}, {'cover_in_video': True}, {'cover_in_video': None}, {'cover_in_video': 0}, None):
            self.assertFalse(R.cover_apart(j))
        self.assertTrue(R.cover_apart({'cover_in_video': False}))

    def test_the_cover_is_a_file_and_the_video_is_untouched(self):
        before = open(self.v, 'rb').read()
        w = self.v + '.apart.mp4'
        clip(w, 3, 'blue')
        t = R.cover_aside(self.v, w)
        self.assertTrue(t.endswith('x-reel-v1-thumb.jpg') and os.path.exists(t))
        self.assertFalse(os.path.exists(w))
        self.assertEqual(before, open(self.v, 'rb').read())
        self.assertEqual(EG.thumb_of(self.v), t)

    def test_the_quality_check_reads_the_cover_file(self):
        import quality as Q
        w = self.v + '.apart.mp4'
        clip(w, 3, 'blue')
        im = Q.frame(R.cover_aside(self.v, w), 0)
        self.assertGreater(im.getpixel((50, 50))[2], 200)          # the blue cover, not the red video

    def test_no_cover_built_leaves_no_file(self):
        w = self.v + '.apart.mp4'
        shutil.copy(self.v, w)
        self.assertIsNone(R.cover_aside(self.v, w))
        self.assertIsNone(EG.thumb_of(self.v))


class HookFirst(unittest.TestCase):
    J = {'theme': 'cold', 'label': 'رسمي', 'hook_first': {'block': 'فيلم Zelda', 'line': 'أول عرض رسمي', 'line_at': 'above'}}

    def test_nothing_without_the_key(self):
        self.assertIsNone(HF.spec({'headline': 'x'}))

    def test_frame_zero_is_the_block_alone_and_the_block_never_moves(self):
        lay = HF.layout(self.J)
        a, b = HF.frame(self.J, 0, lay), HF.frame(self.J, 2, lay)
        x0, y0, x1, y1 = lay['box']
        r = HF.RADIUS                       # inside the rounded corners, where the band shows through
        for bx in ((x0 + r, y0 + 1, x1 - r, y1 - 1), (x0 + 1, y0 + r, x1 - 1, y1 - r)):
            self.assertEqual(a.crop(bx).tobytes(), b.crop(bx).tobytes())
        above = (0, lay['top'], 1080, lay['box'][1] - 2)
        px = a.crop(above).convert('RGBA').tobytes()
        self.assertTrue(all(px[i:i + 3] == bytes(HF.BAND_COL) or px[i + 3] < 8 for i in range(0, len(px), 4 * 997)))

    def test_settled_and_long_hook(self):
        self.assertEqual(HF.chip_state(HF.SETTLED), (1.0, 1.0))
        with self.assertRaises(ValueError):
            HF.layout(dict(self.J, hook_first={'block': 'لعبة ' + 'Metroid Ravenous ' * 3}))
        with self.assertRaises(Exception):
            HF.layout(dict(self.J, hook_first={'block': 'Zelda فيلم'}))


if __name__ == '__main__':
    unittest.main()
