"""Wiring (17 Dec 2026): the kit's checks in the render and the submit gate, inert in shadow, a fault only in enforce."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import live  # noqa: E402


class Wiring(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.root = Path(self.t.name)
        (self.root / 'ops').mkdir()
        (self.root / 'newsroom').mkdir()
        self.black = self.root / 'black.mp4'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'color=black:s=1080x1920:d=1', '-c:v',
                        'libx264', str(self.black)], check=True)

    def tearDown(self):
        self.t.cleanup()

    def set(self, v):
        (self.root / 'ops' / 'cadence.json').write_text(json.dumps({'cover_kit': v} if v else {}))

    def test_absent_is_shadow_and_records_only(self):
        self.set(None)
        r = live.render_check({'game': 'X', 'hook': 'صدرت اللعبة\nاليوم'}, self.black, self.root)
        self.assertEqual(r['mode'], 'shadow')
        self.assertFalse(r['pass'])
        self.assertTrue((self.root / 'black-coverkit.json').exists())
        self.assertEqual(live.post_check('s', 'v1', self.root, d=self.root / 'no-auth')[0], 0)
        self.assertIn('"would": 3', (self.root / 'newsroom' / 'coverkit-shadow.jsonl').read_text())

    def test_off_does_nothing(self):
        self.set('off')
        self.assertIsNone(live.render_check({'game': 'X'}, self.black, self.root))
        self.assertEqual(live.post_check('s', 'v1', self.root), (0, 'cover kit off'))

    def test_enforce_faults(self):
        self.set('enforce')
        r = live.render_check({'name': 'x', 'game': 'X', 'hook': 'صدرت اللعبة\nاليوم'}, self.black, self.root)
        self.assertFalse(r['pass'])                 # the render goes on; the fault is recorded, never raised
        self.assertTrue(r['fault'])
        self.assertIn('"job": "x"', (self.root / 'newsroom' / 'coverkit-faults.jsonl').read_text())
        self.assertEqual(live.post_check('s', 'v1', self.root, d=self.root / 'no-auth')[0], 3)

    def test_unreadable_config_never_enforces(self):
        (self.root / 'ops' / 'cadence.json').write_text('{bad')
        self.assertEqual(live.mode(self.root), 'shadow')


if __name__ == '__main__':
    unittest.main()
