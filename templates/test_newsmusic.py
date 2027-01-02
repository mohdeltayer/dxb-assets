import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import newsmusic as N  # noqa: E402

SR = N.SR


def job(**k):
    return dict({'name': 'x', 'out': 'cards/x-reel.mp4', 'track': 'bed', 'label': 'جديد', 'headline': 'خبر', 'genre': ['rpg']}, **k)


class Choice(unittest.TestCase):
    def test_switch_is_off_in_the_repo_file(self):
        with mock.patch.dict(os.environ):
            os.environ.pop('NEWS_MUSIC', None)
            self.assertFalse(N.on())
            self.assertEqual(N.keeps(job()), 'switch off')
            self.assertIsNone(N.lay(job(), '/nowhere.mp4', 2.5))

    def test_what_keeps_its_own_sound(self):
        with mock.patch.dict(os.environ, NEWS_MUSIC='1'):
            self.assertIsNone(N.keeps(job()))
            for k in ({'track': ['a.mp4', 3]}, {'track': None}, {'news_music': 'off'}, {'voice_open': {'x': 1}}, {'narration': 'x'},
                      {'tribute': True}, {'full_trailer': True}, {'paid': True}, {'intro': {}}):
                self.assertTrue(N.keeps(job(**k)), k)

    def test_kinds(self):
        for j, k in ((job(label='شائعة'), 'serious'), (job(kind='delay'), 'serious'), (job(kind='interview'), 'everyday'),
                     (job(kind='trailer', genre=['shooter']), 'exciting'), (job(kind='date', genre=['simulation']), 'everyday'),
                     (job(kind='numbers', genre=['shooter']), 'everyday'), (job(kind='date', genre=['shooter', 'simulation']), 'exciting')):
            self.assertEqual(N.kind(j)[0], k, j)

    def test_turns_and_rerender(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, NEWS_MUSIC_DIR=d):
            for n in (1, 2, 10):
                open(f'{d}/serious-{n}.mp3', 'w').close()
            self.assertEqual(N.takes('serious'), ['serious-1', 'serious-2', 'serious-10'])
            t = d + '/times.json'

            def past(*p):
                json.dump([{'name': a + '-reel.mp4', 'sound': b} for a, b in p], open(t, 'w'))
            past()
            self.assertEqual(N.pick(job(), 'serious', t), 'serious-1')
            past(('a', N.label('serious-1') + ' (why)'), ('b', N.label('serious-2')), ('c', N.label('serious-10')))
            self.assertEqual(N.pick(job(), 'serious', t), 'serious-1')
            past(('b', N.label('serious-2')), ('x', N.label('serious-1')))      # its own earlier render does not count
            self.assertEqual(N.pick(job(), 'serious', t), 'serious-1')
            self.assertIsNone(N.pick(job(), 'exciting', t))


class Sound(unittest.TestCase):
    def tone(self, secs, f=220):
        t = np.arange(int(secs * SR)) / SR
        return np.repeat((0.2 * np.sin(2 * np.pi * f * t))[:, None], 2, 1)

    def test_band_enters_on_the_cover_cut(self):
        x = np.concatenate([self.tone(1), np.zeros((2 * SR, 2)), self.tone(20)])
        y = N.arrange(x, 15 * SR, 2.5, {'start': 0, 'enters': 3.0, 'gap': 1.5})
        on = 1.5 + np.flatnonzero(np.abs(y[int(1.5 * SR):]).max(1) > 0.05)[0] / SR
        self.assertAlmostEqual(on, 2.5, delta=0.01)

    def test_long_reel_repeats_without_a_hole(self):
        y = N.arrange(self.tone(10), 27 * SR, 2.5, {'start': 0, 'end': 9, 'loop': 4})
        self.assertEqual(len(y), 27 * SR)
        r = [np.sqrt(np.mean(y[i:i + 2400] ** 2)) for i in range(0, len(y) - 2400, 2400)]
        self.assertGreater(min(r[1:]), 0.07)

    def test_levels_on_a_real_file(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, NEWS_MUSIC='1', NEWS_MUSIC_DIR=d):
            v, m = d + '/r.mp4', d + '/serious-1.mp3'
            ff = ['ffmpeg', '-v', 'error', '-y']
            subprocess.run(ff + ['-f', 'lavfi', '-i', 'testsrc=s=90x160:r=30:d=14', '-f', 'lavfi', '-i', 'sine=990:r=48000:d=14',
                                 '-ac', '2', '-c:a', 'aac', '-shortest', v], check=True)
            subprocess.run(ff + ['-f', 'lavfi', '-i', 'anoisesrc=a=0.2:c=pink:r=48000:d=9', m], check=True)
            old, pic = N._read(v), subprocess.run(['ffmpeg', '-v', 'error', '-i', v, '-map', '0:v', '-c', 'copy', '-f', 'md5', '-'],
                                                  capture_output=True).stdout
            r = N.lay(job(label='شائعة'), v, 2.5)
            self.assertEqual(r['piece'], 'serious-1')
            new = N._read(v)
            self.assertEqual(pic, subprocess.run(['ffmpeg', '-v', 'error', '-i', v, '-map', '0:v', '-c', 'copy', '-f', 'md5', '-'],
                                                 capture_output=True).stdout)
            self.assertAlmostEqual(N.lufs(new[:int(2.3 * SR)]), -14, delta=0.7)
            self.assertAlmostEqual(N.lufs(new[3 * SR:int(11 * SR)]), -17, delta=0.7)
            a, b = (np.sqrt(np.mean(z[int(12.2 * SR):int(13.5 * SR)] ** 2)) for z in (old, new))
            self.assertAlmostEqual(a, b, delta=0.02 * a)                        # the end card's sound is the old one

    def test_a_failure_leaves_the_reel(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, NEWS_MUSIC='1', NEWS_MUSIC_DIR=d):
            open(d + '/everyday-1.mp3', 'w').write('not music')
            p = d + '/r.mp4'
            open(p, 'w').write('reel')
            self.assertIsNone(N.lay(job(), p, 2.5))
            self.assertEqual(open(p).read(), 'reel')


if __name__ == '__main__':
    unittest.main()
