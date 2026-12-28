"""Copy edit, final viewing and risk (station line v2, stages 1 and 2, 14 Dec 2026)."""
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import copyedit as CE      # noqa: E402
import finalview as FV     # noqa: E402
import risk as RK          # noqa: E402

SID = '2026-12-14-studio-x-closing-ign'
SRC = ('Studio X, the developer behind Game Y, is shutting down. CEO Jane Doe confirmed the news in a post on LinkedIn '
       'on December 11. The game sold 2.5 million copies and peaked at 253,276 players.')


def make_root(label='تقرير', post='تقرير', line='سيغلق استوديو Studio X أبوابه، بحسب موقع IGN', switches=None):
    r = tempfile.mkdtemp()
    for d in ('jobs/live', 'jobs/done', 'newsroom/stories', 'newsroom/sources', 'ops', 'cards/2026-12'):
        os.makedirs(os.path.join(r, d))
    json.dump(dict({'copy_edit': True, 'final_viewing': True, 'risk_ping': True}, **(switches or {})),
              open(os.path.join(r, 'ops', 'cadence.json'), 'w'))
    job = {'name': 'studio-x-closing-ign', 'story': SID, 'template': 'trailer', 'label': label,
           'headline': 'سيغلق استوديو Studio X\nمطوّر Game Y', 'opener_hook': 'إغلاق Studio X',
           'lines': [[1, 2, [[line, {'size': 54}]]]], 'out': 'cards/2026-12/studio-x-closing-ign-reel-v1.mp4',
           'game': 'Game Y'}
    json.dump(job, open(os.path.join(r, 'jobs', 'live', 'studio-x-closing-ign.json'), 'w'), ensure_ascii=False)
    story = {'id': SID, 'game': 'Game Y', 'label': label, 'kind_news': 'news',
             'sources': [{'role': 'outlet', 'name': 'IGN', 'url': 'https://www.ign.com/x'}],
             'texts': {'instagram': f'{post}: سيغلق استوديو Studio X أبوابه\n\nالمصدر: IGN.', 'x': f'{post}: سيغلق Studio X',
                       'threads': f'{post}: سيغلق Studio X'}}
    json.dump(story, open(os.path.join(r, 'newsroom', 'stories', f'{SID}.json'), 'w'), ensure_ascii=False)
    json.dump({'story': SID, 'pages': [{'url': 'https://www.ign.com/x', 'role': 'outlet', 'text': SRC, 'chars': len(SRC)}]},
              open(os.path.join(r, 'newsroom', 'sources', f'{SID}.json'), 'w'))
    return r


class CopyEdit(unittest.TestCase):
    def tearDown(self):
        shutil.rmtree(getattr(self, 'root', ''), ignore_errors=True)

    def test_interview_chip_on_a_closure_is_stopped(self):            # nWay, 14 Dec 2026
        self.root = make_root(label='حوار')
        c = CE.check(SID, self.root)
        self.assertEqual(c['event'], 'closure')
        self.assertTrue(any(f['kind'] == 'label' and f['text'] == 'حوار' for f in c['hard']))

    def test_report_label_on_a_closure_passes_the_table(self):
        self.root = make_root()
        self.assertEqual(CE.check(SID, self.root)['hard'], [])

    def test_official_needs_a_primary(self):
        self.root = make_root(label='رسمي', post='رسمي')
        self.assertTrue(any(f['kind'] == 'certainty' for f in CE.check(SID, self.root)['hard']))

    def test_number_not_in_source_is_flagged(self):
        self.root = make_root(line='باعت اللعبة 3 ملايين نسخة')
        flags = CE.check(SID, self.root)['flags']
        self.assertTrue(any(f['kind'] == 'number' for f in flags), flags)

    def test_rounded_number_and_scale_pass(self):
        self.root = make_root(line='تجاوزت 253 ألف لاعب وباعت 2.5 مليون نسخة')
        self.assertEqual([f for f in CE.check(SID, self.root)['flags'] if f['kind'] == 'number'], [])

    def test_approval_bound_to_words_and_voided_by_a_change(self):
        self.root = make_root()
        rec = CE.ingest(SID, {'claims': [{'claim': 'x'}], 'faults': [], 'flags': []}, 'reader-1', root=self.root)
        self.assertEqual(rec['state'], 'approved')
        self.assertEqual(CE.gate(SID, self.root)[0], 0)
        p = os.path.join(self.root, 'jobs', 'live', 'studio-x-closing-ign.json')
        j = json.load(open(p))
        j['headline'] = 'سيغلق استوديو Studio X\nمطوّر Game Y نهائيًا'
        json.dump(j, open(p, 'w'), ensure_ascii=False)
        code, why = CE.gate(SID, self.root)
        self.assertEqual(code, 3)
        self.assertIn('void', why)

    def test_mechanical_fix_applied_editorial_sent_back_then_held(self):
        self.root = make_root()
        bad = {'faults': [{'kind': 'spelling', 'field': 'headline', 'text': 'مطوّر Game Y', 'fix': 'مطوِّر Game Y'},
                          {'kind': 'unsupported', 'field': 'line1', 'text': 'أبوابه', 'why': 'not in the source'}]}
        r1 = CE.ingest(SID, bad, 'reader-1', root=self.root)
        self.assertEqual(r1['state'], 'sent_back')
        self.assertTrue(r1['rounds'][0]['mechanical_fixed'])
        self.assertIn('مطوِّر', json.load(open(os.path.join(self.root, 'jobs', 'live', 'studio-x-closing-ign.json')))['headline'])
        bad2 = {'faults': [bad['faults'][1]]}
        self.assertEqual(CE.ingest(SID, bad2, 'reader-2', root=self.root)['state'], 'sent_back')
        r3 = CE.ingest(SID, bad2, 'reader-3', root=self.root)
        self.assertEqual(r3['state'], 'held')
        self.assertEqual(CE.gate(SID, self.root)[0], 4)

    def test_same_reader_cannot_read_the_rewrite(self):
        self.root = make_root()
        CE.ingest(SID, {'faults': [{'kind': 'meaning', 'field': 'line1', 'text': 'x'}]}, 'reader-1', root=self.root)
        with self.assertRaises(SystemExit):
            CE.ingest(SID, {'faults': []}, 'reader-1', root=self.root)

    def test_switch_off_lets_everything_through(self):
        self.root = make_root(label='حوار', switches={'copy_edit': False})
        self.assertEqual(CE.gate(SID, self.root)[0], 0)


#: a stand-in Reel: its first 2.5 s carry the hook block (right edge on the text margin), the rest does not
COVER = "color=c=navy:s=1080x1920:d=6,drawbox=x=310:y=1070:w=600:h=270:color=0x28B6F6:t=fill:enable='lt(t,2.5)'"


class FinalViewing(unittest.TestCase):
    def setUp(self):
        self.root = make_root()
        self.mp4 = os.path.join(self.root, 'cards', '2026-12', 'studio-x-closing-ign-reel-v1.mp4')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', COVER, '-pix_fmt',
                        'yuv420p', self.mp4], check=True, timeout=60)
        CE.ingest(SID, {'faults': []}, 'reader-1', root=self.root)
        os.environ['FINALVIEW_DIR'] = ''

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def _view(self, viewer, by='viewer-1'):
        FV.readback(SID, self.mp4, os.path.join(self.root, 'fv'), self.root)
        os.environ['FINALVIEW_DIR'] = os.path.join(self.root, 'fv')
        return FV.ingest(SID, viewer, by, self.mp4, root=self.root)

    def test_no_approval_no_submit(self):
        self.assertEqual(FV.submit_gate(SID, self.mp4, self.root)[0], 3)

    def test_approval_bound_to_file_and_captions(self):
        self._view({'believes': ['Studio X is closing'], 'faults': []})
        RK.save({'story': SID, 'level': 'routine', 'why': 't'}, self.root)
        code, why, aid = FV.submit_gate(SID, self.mp4, self.root)
        self.assertEqual(code, 0, why)
        self.assertTrue(aid.startswith('fv-'))
        p = os.path.join(self.root, 'newsroom', 'stories', f'{SID}.json')
        s = json.load(open(p))
        s['texts']['x'] = 'تقرير: سيغلق Studio X غدًا'
        json.dump(s, open(p, 'w'), ensure_ascii=False)
        self.assertEqual(FV.submit_gate(SID, self.mp4, self.root)[0], 3)

    def test_a_reel_that_opens_on_its_body_is_sent_back(self):
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'color=c=navy:s=1080x1920:d=6', '-pix_fmt',
                        'yuv420p', self.mp4], check=True, timeout=60)
        rec = self._view({'believes': ['Studio X is closing'], 'faults': []})       # the viewer saw nothing wrong
        self.assertEqual(rec['state'], 'sent_back')
        self.assertIn('no hook block', json.dumps(rec, ensure_ascii=False))
        self.assertEqual(FV.submit_gate(SID, self.mp4, self.root)[0], 3)

    def test_a_fault_names_its_owner_and_nothing_is_fixed(self):
        rec = self._view({'faults': [{'kind': 'wrong_game', 'where': 'cover', 'text': 'Medal of Honor'}]})
        self.assertEqual(rec['state'], 'sent_back')
        self.assertEqual(rec['rounds'][-1]['faults'][0]['owner'], 'assets')

    def test_held_row_blocks_the_submit(self):
        self._view({'faults': []})
        with open(os.path.join(self.root, 'newsroom', 'serverpost.jsonl'), 'a') as f:
            f.write(json.dumps({'story': SID, 'state': 'held', 'note': 'held: test'}) + '\n')
        self.assertEqual(FV.submit_gate(SID, self.mp4, self.root)[0], 4)

    def test_superseded_version_is_never_submitted(self):
        self._view({'faults': []})
        old = os.path.join(self.root, 'cards', '2026-12', 'studio-x-closing-ign-reel-v0.mp4')
        shutil.copy(self.mp4, old)
        self.assertEqual(FV.submit_gate(SID, old, self.root)[0], 4)


class Risk(unittest.TestCase):
    def tearDown(self):
        shutil.rmtree(getattr(self, 'root', ''), ignore_errors=True)

    def test_closure_is_risky_and_posts_after_30_minutes(self):
        self.root = make_root()
        lvl, why = RK.classify(SID, self.root)
        self.assertEqual(lvl, 'risky')
        self.assertEqual(RK.clear(SID, self.root)[0], 3)                 # no card yet
        rec = RK.record(SID, self.root)
        rec['card'] = {'id': 'c1', 'created_at': RK.iso(RK.now() - dt.timedelta(minutes=31))}
        RK.save(rec, self.root)
        self.assertEqual(RK.clear(SID, self.root)[0], 0)

    def test_hold_answer_holds_and_exceptional_has_no_timer(self):
        self.root = make_root()
        rec = RK.set_level(SID, self.root)
        rec['level'] = 'exceptional'
        rec['card'] = {'id': 'c1', 'created_at': RK.iso(RK.now() - dt.timedelta(hours=5))}
        RK.save(rec, self.root)
        self.assertEqual(RK.clear(SID, self.root)[0], 3)
        rec['answer'] = {'choice': 'hold'}
        RK.save(rec, self.root)
        self.assertEqual(RK.clear(SID, self.root)[0], 4)

    def test_card_is_an_approval_with_post_and_hold(self):
        self.root = make_root()
        d = RK.card(SID, [{'claim': 'Studio X is closing', 'evidence': 'is shutting down'}], root=self.root)
        self.assertEqual(d['kind'], 'approval')
        self.assertEqual(d['options'], ['Post', 'Hold'])
        self.assertIn('deadline', d)


class LineHook(unittest.TestCase):
    def test_build_waits_for_the_copy_edit(self):
        import line as L
        root = make_root()
        old = CE.ROOT
        try:
            CE.ROOT = root
            CE.gate.__defaults__ = (root,)
            ok, why = L.Build().ready({'job': os.path.join(root, 'jobs', 'live', 'studio-x-closing-ign.json')})
            self.assertFalse(ok)
            self.assertIn('copy edit', why)
        finally:
            CE.ROOT = old
            CE.gate.__defaults__ = (old,)
            shutil.rmtree(root, ignore_errors=True)


if __name__ == '__main__':
    unittest.main()


def test_mechanical_fix_never_applied_twice(tmp_path):
    import json as _j
    import copyedit as CE
    jp, sp = tmp_path / 'j.json', tmp_path / 's.json'
    jp.write_text(_j.dumps({'a': 'تصدر الإضافة'}, ensure_ascii=False))
    sp.write_text(_j.dumps({'x': 'تصدر الإضافة', 'y': 'وستصدر الإضافة'}, ensure_ascii=False))
    for _ in range(3):
        CE._apply_fix(str(jp), str(sp), 'x', 'تصدر الإضافة', 'ستصدر الإضافة')
    s = _j.loads(sp.read_text())
    assert s == {'x': 'ستصدر الإضافة', 'y': 'وستصدر الإضافة'}
    assert _j.loads(jp.read_text()) == {'a': 'ستصدر الإضافة'}


def test_risk_ignores_privacy_policy_footer():
    import risk
    assert not risk.EXCEPTIONAL.search('Trademarks are property of their owners.\nPrivacy Policy\n| Legal')
    assert risk.EXCEPTIONAL.search('a breach of player privacy')
