"""Nothing waits for a key (Mohammad, 13 Dec 2026): the station log, the backlog, the final file."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import finalfile as FF   # noqa: E402
import keysless as KL    # noqa: E402


class Log(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.root)

    def test_dropped_only_beside_a_hard_stop(self):
        r = KL.log('route', 's1', 'fallback', 'dropped for age', root=self.root)
        self.assertNotIn('dropped', r['what'])
        r = KL.log('final', 's1', 'fallback', 'dropped: broken video', root=self.root)
        self.assertIn('dropped', r['what'])

    def test_unknown_station_or_result_refused(self):
        with self.assertRaises(ValueError):
            KL.log('nope', 's', 'pass', root=self.root)
        with self.assertRaises(ValueError):
            KL.log('score', 's', 'maybe', root=self.root)

    def test_events_read_back(self):
        KL.log('capture', 's1', 'pass', 'taken in', root=self.root)
        self.assertEqual(KL.events(self.root)[0][0], 'capture')


class Final(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.f = os.path.join(self.d, 'r.mp4')
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'lavfi', '-i', 'color=black:s=320x568:d=0.6', '-f', 'lavfi',
                        '-i', 'testsrc=s=320x568:d=11', '-f', 'lavfi', '-i', 'sine=f=440:d=11.6',
                        '-filter_complex', '[0:v][1:v]concat=n=2:v=1[v];[2:a]volume=-30dB[a]', '-map', '[v]', '-map',
                        '[a]', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac', self.f], check=True)

    def tearDown(self):
        shutil.rmtree(self.d)

    def test_black_lead_trimmed_and_quiet_body_lifted(self):
        r = FF.run(self.f, story=None, log=False)
        self.assertFalse(r['stop'])
        self.assertEqual(r['result'], 'fixed')
        self.assertIn('black lead-in', r['what'])
        self.assertIn('re-levelled', r['what'])
        c = FF.check(self.f)
        self.assertGreater(c['first_luma'], FF.BLACK)

    def test_garbage_is_broken_video(self):
        open(self.f, 'wb').write(b'not a video' * 100)
        r = FF.run(self.f, story=None, log=False)
        self.assertTrue(r['stop'])


if __name__ == '__main__':
    unittest.main()
