"""The hook-first opening, the default for every Reel (25 Dec 2026), and the undo that returns the old cover."""
import os
import shutil
import subprocess
import tempfile
import unittest
import unittest.mock as M

import emptyground as EG
import hookfirst as HF
import hookpick as HP
import opener as OP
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
        self.assertFalse(R.cover_apart({'cover_in_video': False}))     # hook-first on: one look, no per-job way out
        with M.patch.dict(os.environ, COVER_HOOK_FIRST='0'):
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

    def test_without_the_key_the_approved_hook_gives_the_words(self):
        sp = HF.spec({'headline': 'خبر طويل', 'hook': 'لعبة Big Hops\nعلى Switch 2'})
        self.assertEqual((sp['block'], sp['line']), ('لعبة Big Hops', 'على Switch 2'))

    def test_the_undo(self):
        with M.patch.dict(os.environ, COVER_HOOK_FIRST='0'):
            self.assertIsNone(HF.spec(self.J))
            self.assertEqual(HF.problems({'hook_first': 'x'}), [])
        with M.patch.dict(os.environ, COVER_HOOK_FIRST='1'), M.patch.object(HP, 'build', return_value='hf') as b:
            for f in (OP.build, OP.safe_cover, OP.fallback_cover):
                self.assertEqual(f(self.J, 'u', 'v'), 'hf')            # no path leads to the old cover
            self.assertEqual(b.call_count, 3)

    def test_two_rows_and_no_line(self):
        lay = HF.layout({'hook_first': {'block': 'توسعة Echo of Dawn قادمة قريبًا'}})
        self.assertEqual((len(lay['rows']), lay['line']), (2, ''))
        self.assertEqual(' '.join(lay['rows']), 'توسعة Echo of Dawn قادمة قريبًا')   # no word dropped

    def test_words_that_do_not_fit_never_stop_the_reel(self):
        j = {'hook': 'لعبة Big Hops\nعلى Switch 2', 'hook_first': {'block': 'لعبة ' + 'Metroid Ravenous ' * 3}}
        HP.settle(j)
        self.assertEqual(HF.spec(j)['block'], 'لعبة Big Hops')

    def test_a_hook_too_long_for_any_form_gives_the_short_name(self):
        long_ = 'لعبة Grand Theft Auto VI متوسط 99 للعبة GTA VI من 153 مراجعة للنقاد حول العالم'
        sp = HF.spec({'headline': long_, 'hook': long_, 'game': 'Grand Theft Auto VI', 'game_short': 'GTA VI'})
        self.assertEqual((sp['block'], sp['line']), ('لعبة GTA VI', ''))

    def test_every_kind_of_reel_gets_the_opening(self):
        for j in ({}, {'opener': False}, {'kind': 'breaking'}, {'voice_master': {}, 'voice_open': {'file': 'a.mp3'}}):
            self.assertTrue(R.cover_first(dict(j)), j)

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


class CoverOnly(unittest.TestCase):
    def test_a_hook_first_opening_is_found(self):
        d = tempfile.mkdtemp()
        try:
            a = os.path.join(d, 'a.mp4')
            subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-f', 'lavfi', '-i', 'smptebars=s=270x480:r=30:d=2.5', '-f', 'lavfi',
                            '-i', 'color=c=white:s=270x480:r=30:d=2', '-filter_complex',
                            "[0:v]drawbox=x=20:y=290:w=230:h=160:color=orange:t=fill:enable='gt(t,0.4)',setsar=1,format=yuv420p[x];"
                            '[1:v]setsar=1,format=yuv420p[y];[x][y]concat=n=2:v=1[v]', '-map', '[v]', a], check=True)
            self.assertAlmostEqual(R.old_cover_end(a), 2.5, delta=0.1)
        finally:
            shutil.rmtree(d)


class TwoChecks(unittest.TestCase):
    """24 Dec 2026: the copy edit reads both texts, and a text that does not fit is caught before the render."""
    OK = {'block': 'توسعة Steelslayer', 'line': 'مجانًا في 2027'}

    def bad(self, **k):
        return [f for f, _, _ in HF.problems({'label': 'رسمي', 'hook_first': dict(self.OK, **k)})]

    def test_problems(self):
        self.assertEqual(HF.problems({'headline': 'x'}), [])
        self.assertEqual(self.bad(), [])
        self.assertEqual(self.bad(block='توسعة Dragon Quest Monsters The Withered World'), ['hook_first_block'])
        self.assertEqual(self.bad(line='متوفرة مجانًا لكل اللاعبين على جميع المنصات يوم 14 فبراير 2027'), ['hook_first_line'])
        self.assertEqual(self.bad(block='Steelslayer'), ['hook_first_block'])
        self.assertEqual(self.bad(line=''), [])                    # the block alone is allowed (25 Dec 2026)
        self.assertEqual(self.bad(block='أ\nب\nج'), ['hook_first_block'])
        self.assertTrue(HF.problems({'hook_first': 'توسعة'}))

    def test_the_estimate_without_the_font(self):
        with M.patch.object(HF, 'layout', side_effect=FileNotFoundError('no font')):
            self.assertEqual(self.bad(), [])
            self.assertEqual(self.bad(block='إضافة Echoes of Spencer', line='في Resident Evil يوم 19 مارس'), [])
            self.assertEqual(self.bad(block='توسعة Dragon Quest Monsters The Withered World'), ['hook_first_block'])

    def test_the_copy_edit_reads_both(self):
        import copyedit as CE
        j = {'headline': 'خبر', 'label': 'رسمي'}
        a, b = CE.texts(j, {}), CE.texts(dict(j, hook_first=self.OK), {})
        self.assertNotIn('hook_first_block', a)
        self.assertEqual((b['hook_first_block'], b['hook_first_line']), (self.OK['block'], self.OK['line']))
        c = CE.texts(dict(j, hook_first=dict(self.OK, line='مجانًا في 2028')), {})
        self.assertNotEqual(CE.text_hash(b), CE.text_hash(c))      # a changed word needs a new approval


class Pick(unittest.TestCase):
    """Where the block goes and which picture wins, with the detectors' answers given."""
    J = {'label': 'رسمي', 'hook_first': {'block': 'لعبة Zelda', 'line': 'تصدر 5 مارس'}}

    def setUp(self):
        import random
        from PIL import Image
        self.d = tempfile.mkdtemp()
        random.seed(1)
        self.p = os.path.join(self.d, 'a.png')
        Image.effect_noise((108, 192), 90).convert('RGB').resize((1080, 1920)).save(self.p)

    def tearDown(self):
        shutil.rmtree(self.d)

    def judge(self, faces=(), people=(), text=(), tier=1):
        import framepick as FP
        det = {'faces': list(faces), 'face': None, 'boxes': [list(b) + [0, 0.9] for b in people], 'text': list(text)}
        c = {'path': self.p, 'tier': tier, 'kind': 'official still', 'file': 'a.png', 't': None, 'url': None}
        with M.patch.object(FP, 'detect', return_value=[det]), M.patch.object(FP, 'words', return_value=[]):
            return HP.judge(c, HP.places_for(self.J), 1080, 1920)

    def test_low_when_clear(self):
        self.assertEqual(self.judge(faces=[(0.4, 0.2, 0.6, 0.32)], people=[(0.2, 0.18, 0.8, 0.9)])[2], HF.BOTTOM)

    def test_moves_off_a_face_and_a_title(self):
        for k in ({'faces': [(0.3, 0.6, 0.7, 0.75)]}, {'text': [(0.1, 0.62, 0.9, 0.76)]}):
            s, fo, foot, why, m = self.judge(**k)
            self.assertLess(foot, HF.BOTTOM, k)
            self.assertFalse(m['covers'], k)

    def test_a_low_face_ends_clear_of_the_text_and_its_shade(self):
        for y in (0.5, 0.55, 0.6, 0.66):
            why = self.judge(faces=[(0.4, y, 0.6, y + 0.12)], people=[(0.2, y - 0.02, 0.8, 1.0)])[3]
            self.assertFalse([w for w in why if 'shade' in w or 'covers a face' in w], (y, why))

    def test_a_face_beats_none_and_a_title_loses(self):
        plain = self.judge()[0]
        self.assertGreater(self.judge(faces=[(0.4, 0.2, 0.6, 0.32)], people=[(0.2, 0.18, 0.8, 0.9)])[0], plain)
        self.assertLess(self.judge(text=[(0.1, 0.2, 0.9, 0.35)])[0], plain)

    def named(self, opener=None, **own):
        """pick() on a named picture and a better-scored trailer frame; the file it takes."""
        m = {'title': False, 'covers': False, 'face': False, 'figure': False, 'scale': 1, 'zoom': 1.0, 'ytop': 0.3}
        marks = {'mine.png': (-5.0, dict(m, **own)), 'trailer.mp4': (41.0, dict(m, face=True, figure=True)),
                 'art.png': (30.0, dict(m, figure=True))}
        cs = [{'path': self.p, 'tier': t, 'kind': 'x', 'file': f, 't': None, 'url': None} for f, t in
              (('mine.png', 0), ('trailer.mp4', 2)) + ((('art.png', 1),) if own.pop('art', None) else ())]
        with M.patch.object(HP, 'candidates', return_value=cs), M.patch.object(HP, 'printed', side_effect=lambda ps: [[] for _ in ps]), \
                M.patch.object(HP, 'judge', side_effect=lambda c, *a: (marks[c['file']][0], 0.5, 1470, [], marks[c['file']][1])):
            import framepick as FP
            with M.patch.object(FP, 'detect', return_value=[]), M.patch.object(FP, 'unbar', side_effect=lambda p: p), \
                    M.patch.object(FP, 'recent_covers_all', return_value=[]):
                return HP.pick(dict(self.J, opener=opener or {}), self.d, self.d)[0]['file']

    def test_cover_fixed_holds_the_named_picture(self):             # Starward, 25 Dec: a clean portrait of Nanoha was dropped
        self.assertEqual(self.named(), 'trailer.mp4')
        for own in ({}, {'art': True}, {'title': True}):
            self.assertEqual(self.named({'cover_fixed': True}, **own), 'mine.png', own)

    def test_no_picture_at_all_still_opens_hook_first(self):
        j = dict(self.J, game='Zelda')
        with M.patch.object(HP, 'candidates', return_value=[]), M.patch.object(OP, 'logo_file', return_value=None):
            p, note, c = HP.picture(j, self.d, self.d)
        self.assertTrue(os.path.exists(p) and c is None)
        self.assertFalse(OP.name_on_ground(j))                       # nothing sends it back to the old ladder


class FirstFrame(unittest.TestCase):
    """The cover shows the block only: a chip or a line on the first frame stops the render (25 Dec 2026)."""
    def job(self, **k):
        return dict({'label': 'حوار', 'certainty': 'confirmed', 'hook_first': {'block': 'لعبة Zelda', 'line': 'تصدر 5 مارس'},
                     '_hf': {'foot': HF.BOTTOM}}, **k)

    def grounds(self):
        import random
        from PIL import Image
        random.seed(3)
        yield 'dark', Image.new('RGB', (1080, 1920), (20, 20, 30))
        yield 'white', Image.new('RGB', (1080, 1920), (250, 250, 250))
        yield 'blue', Image.new('RGB', (1080, 1920), (41, 182, 246))
        yield 'busy', Image.effect_noise((108, 192), 90).convert('RGB').resize((1080, 1920))

    def shot(self, ground, job, t):
        im = ground.convert('RGBA')
        im.alpha_composite(HF.frame(job, t))
        return im.convert('RGB')

    def test_the_block_alone_passes_on_any_picture(self):
        for line in ('تصدر 5 مارس', ''):
            for n, g in self.grounds():
                j = self.job(hook_first={'block': 'لعبة Zelda', 'line': line})
                self.assertEqual(HF.extras(j, self.shot(g, j, 0), self.shot(g, j, 1.2)), [], (n, line))

    def test_the_settled_opening_as_the_first_frame_is_caught(self):
        for n, g in self.grounds():
            j = self.job()
            self.assertEqual(HF.extras(j, self.shot(g, j, 1.2), self.shot(g, j, 1.2)), ['line', 'chip'], n)

    def test_each_part_alone_is_caught(self):
        g = next(self.grounds())[1]
        j = self.job()
        for part, other in (('chip', self.job(hook_first=dict(j['hook_first'], line=''), _hf={'foot': HF.BOTTOM})), ('line', self.job(label=None))):
            lay = HF.layout(j)
            with M.patch.object(HF, 'layout', return_value=lay):
                f = g.convert('RGBA')
                f.alpha_composite(HF.frame(other if part == 'line' else j, 1.2, lay if part == 'line' else dict(lay, line='')))
            self.assertEqual(HF.extras(j, f.convert('RGB'), self.shot(g, j, 1.2)), [part])

    def test_a_faulty_reel_stops_the_render_and_is_never_a_warning(self):
        import softgate as SG
        d = tempfile.mkdtemp()
        try:
            j, g = self.job(), next(self.grounds())[1]
            for bad in (False, True):
                a, b, v = f'{d}/a.png', f'{d}/b.png', f'{d}/{bad}.mp4'
                self.shot(g, j, 1.2 if bad else 0).save(a)
                self.shot(g, j, 1.2).save(b)
                subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-loop', '1', '-t', '0.2', '-r', '30', '-i', a, '-loop', '1',
                                '-t', '1.5', '-r', '30', '-i', b, '-filter_complex', 'concat=n=2:v=1', '-pix_fmt', 'yuv420p', v], check=True)
                if bad:
                    with self.assertRaises(HF.CoverShowsMore):
                        R.first_frame_block(j, v)
                    with self.assertRaises(SystemExit):
                        SG.guarded('opener', R.first_frame_block, j, v)
                else:
                    self.assertTrue(HF.check_first(j, v))
            self.assertIsNone(HF.check_first(self.job(_hf=None), v))    # no opening was built: nothing to read
            with M.patch.dict(os.environ, COVER_HOOK_FIRST='0'):
                self.assertIsNone(HF.check_first(j, v))                 # the old cover has its chip and lines by design
        finally:
            shutil.rmtree(d)


if __name__ == '__main__':
    unittest.main()
