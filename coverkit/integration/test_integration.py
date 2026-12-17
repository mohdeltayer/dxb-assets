"""Integration tests on mock destinations (cover kit v1.3, steps 1, 2, 4, 8, 10). Spy renderer, mock Buffer transport.
Only an approved, current, claimed job may start exactly one render and one send. Run: python test_integration.py"""
import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import flags as F          # noqa: E402
import authority as A      # noqa: E402
import claims as C         # noqa: E402
import gate as G           # noqa: E402
import coverhook as H      # noqa: E402
from newsroom import Ledger, BEFORE, AFTER  # noqa: E402
import approval            # noqa: E402

STORY, REV, GEN = '2026-12-16-test-story', 'r1', 'session-generator'


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


class Spy:
    def __init__(self, fail=None, kind='render'):
        self.calls, self.fail, self.kind = [], fail, kind

    def __call__(self, *a):
        self.calls.append(a)
        if self.fail:
            raise self.fail
        return {'mp4': 'f' * 64} if self.kind == 'render' else f'remote-{len(self.calls)}'


class Base(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.d = Path(self.t.name)
        self.ledger = Ledger(self.d / 'ledger.sqlite')
        cfg = self.d / 'cadence.json'
        cfg.write_text(json.dumps({'cover_kit': 'enforce', 'copy_edit': True, 'final_viewing': True,
                                   'stations': {k: True for k in ('capture', 'route', 'brief', 'assets', 'text_fit', 'duplicate', 'date', 'sound', 'final')}}))
        self.cfg = cfg
        self.flags = F.readback(cfg, GEN)
        self.cover = self.d / 'cover.png'
        self.cover.write_bytes(b'released cover bytes')
        self.release = {'released': True, 'renderEligible': True, 'status': 'PASS', 'exitCode': 0, 'revision': REV,
                        'storyId': STORY, 'generatorSession': GEN, 'cover': str(self.cover),
                        'hashes': {'still': sha(self.cover)}}
        # bare repo shared by the two senders
        self.bare = self.d / 'claims.git'
        subprocess.run(['git', 'init', '-q', '--bare', str(self.bare)], check=True)
        self.claims = self.clone('p1')

    def tearDown(self):
        self.t.cleanup()

    def clone(self, name):
        c = self.d / name
        subprocess.run(['git', 'clone', '-q', str(self.bare), str(c)], check=True, capture_output=True)
        return C.GitClaims(c)

    def before(self, rev=REV, reviewer='session-reviewer', skip=(), fail=()):
        for s in BEFORE:
            if s in skip:
                continue
            actor = reviewer if s in ('copy_fact', 'cover_view') else GEN
            extra = {'still': self.release['hashes']['still']} if s == 'cover_release' else {}
            v = 'BLOCK' if s in fail else 'PASS'
            self.ledger.event(STORY, rev, s, v, actor, 0, '' if v == 'PASS' else 'failed', **extra)

    def after(self, mp4='f' * 64, final='PASS'):
        for s in AFTER:
            actor = 'session-viewer' if s == 'final_view' else GEN
            self.ledger.event(STORY, REV, s, final if s == 'final_view' else 'PASS', actor, 0,
                              '' if (s != 'final_view' or final == 'PASS') else 'final viewing failed', mp4=mp4)

    def delivery(self, mp4='f' * 64):
        return {'status': 'PASS', 'exitCode': 0, 'revision': REV, 'mp4Sha256': mp4, 'offsetMs': 0, 'holdMs': 1000,
                'coverSha256': self.release['hashes']['still']}


class Flags(Base):
    def test_readback_reports_what_was_read(self):
        f = self.flags
        self.assertTrue(f['readOK'])
        self.assertEqual(f['configHash'], sha(self.cfg))
        self.assertTrue(f['bootId'])
        self.assertTrue(all(f['effective'].values()))

    def test_worker_without_config_cannot_pass(self):
        f = F.readback(self.d / 'missing.json', GEN)
        self.assertFalse(f['readOK'])
        self.assertFalse(any(f['effective'].values()))
        self.before()
        with self.assertRaisesRegex(ValueError, 'no live feature-switch readback'):
            self.ledger.reserve_render(STORY, REV, f, self.release)

    def test_unexpected_config_is_not_read_ok(self):
        f = F.readback(self.cfg, GEN, expected_hash='0' * 64)
        self.assertFalse(f['readOK'])

    def test_shadow_default_keeps_kit_stations_off(self):
        cfg = self.d / 'shadow.json'
        cfg.write_text(json.dumps({'copy_edit': True, 'final_viewing': True, 'stations': {'capture': True}}))
        f = F.readback(cfg, GEN)
        self.assertEqual(f['mode'], 'shadow')
        self.assertFalse(any(f['effective'][s] for s in F.KIT_STATIONS))
        self.before()
        with self.assertRaisesRegex(ValueError, 'disabled'):
            self.ledger.reserve_render(STORY, REV, f, self.release)

    def test_live_repo_config_reads(self):
        f = F.readback(generator_session=GEN)
        self.assertTrue(f['readOK'], f.get('error'))
        self.assertEqual(f['mode'], 'shadow')   # nothing in ops/cadence.json turns the kit on


class Authority(Base):
    def test_server_refuses_self_review_and_detects_tamper(self):
        r = A.selftest(self.d / 'auth')
        self.assertTrue(all(r.values()), r)

    def test_secret_never_inside_checkout(self):
        with self.assertRaises(ValueError):
            A.init(HERE / 'should-not-exist')

    def test_signed_record_feeds_release(self):
        d = self.d / 'auth2'
        A.init(d)
        A.sign(STORY, REV, 'write', GEN, 'PASS', d=d, now=100)
        A.sign(STORY, REV, 'copy_fact', 'session-copy', 'PASS', d=d, now=110, _proof=A._PROVEN)
        A.sign(STORY, REV, 'build', GEN, 'PASS', d=d, now=120)
        A.sign(STORY, REV, 'cover_view', 'session-judge', 'PASS', d=d, now=130, _proof=A._PROVEN)   # proof path: test_authority_b
        rec = A.record_for_release(STORY, REV, 'routine', 'session-judge', 'a' * 64, d=d, now=140)
        self.assertEqual(rec['generatorSession'], GEN)
        self.assertEqual(rec['judgeSession'], 'session-judge')
        self.assertEqual(len({rec['copyEvent'], rec['buildEvent'], rec['viewEvent']}), 3)

    def test_unsigned_write_is_detected(self):
        d = self.d / 'auth3'
        A.init(d)
        A.sign(STORY, REV, 'write', GEN, 'PASS', d=d)
        with sqlite3.connect(d / 'ledger.sqlite') as db:   # a session writing the ledger directly, no secret
            db.execute("INSERT INTO entries VALUES(2,?,?,'cover_view','session-gen-alias','PASS',1,'{}','x','y')", (STORY, REV))
        self.assertFalse(A.verify(d)[0])
        with self.assertRaises(PermissionError):
            A.record_for_release(STORY, REV, 'routine', 'x', 'a' * 64, d=d)


class Render(Base):
    def test_approved_current_job_renders_once(self):
        self.before()
        spy = Spy()
        G.start_render(self.ledger, STORY, REV, self.flags, self.release, spy)
        self.assertEqual(len(spy.calls), 1)

    def test_self_approval_blocks(self):
        self.before(reviewer=GEN)
        spy = Spy()
        with self.assertRaisesRegex(ValueError, 'builder cannot review'):
            G.start_render(self.ledger, STORY, REV, self.flags, self.release, spy)
        self.assertEqual(spy.calls, [])

    def test_stale_approval_from_old_revision(self):
        self.before(rev='r0')
        spy = Spy()
        with self.assertRaises(ValueError):
            G.start_render(self.ledger, STORY, REV, self.flags, self.release, spy)
        self.assertEqual(spy.calls, [])

    def test_changed_revision(self):
        self.before()
        rel = dict(self.release, revision='r2')
        with self.assertRaisesRegex(ValueError, 'wrong story or revision'):
            G.start_render(self.ledger, STORY, REV, self.flags, rel, Spy())

    def test_changed_cover_after_release(self):
        self.before()
        self.cover.write_bytes(b'edited after release')
        with self.assertRaises(ValueError):
            G.start_render(self.ledger, STORY, REV, self.flags, self.release, Spy())

    def test_manual_rerender_needs_reason(self):
        self.before()
        spy = Spy()
        G.start_render(self.ledger, STORY, REV, self.flags, self.release, spy)
        with self.assertRaisesRegex(ValueError, 're-render needs a reason'):
            G.start_render(self.ledger, STORY, REV, self.flags, self.release, spy)
        G.start_render(self.ledger, STORY, REV, self.flags, self.release, spy, reason='cover soft; rebuild')
        self.assertEqual(len(spy.calls), 2)
        tl = self.ledger.story(STORY)['events']
        self.assertEqual([e['reason'] for e in tl if e['station'] == 'render_start'], ['first render', 'cover soft; rebuild'])

    def test_worker_killed_mid_render(self):
        self.before()
        self.ledger.reserve_render(STORY, REV, self.flags, self.release)   # started, then the worker died
        spy = Spy()
        with self.assertRaisesRegex(ValueError, 'render already in flight'):
            G.start_render(self.ledger, STORY, REV, self.flags, self.release, spy, reason='worker died')
        self.assertEqual(spy.calls, [])


class Send(Base):
    def ready(self, final='PASS'):
        self.before()
        G.start_render(self.ledger, STORY, REV, self.flags, self.release, Spy())
        self.after(final=final)

    def test_one_send_per_destination(self):
        self.ready()
        bus = Spy(kind='send')
        r = G.send(self.ledger, self.claims, STORY, REV, self.flags, self.delivery(), bus, 'instagram', 'the_digilounge', 't', 'a1', 'p1')
        self.assertTrue(r['sent'])
        with self.assertRaises(Exception):
            G.send(self.ledger, self.claims, STORY, REV, self.flags, self.delivery(), bus, 'instagram', 'the_digilounge', 't', 'a1', 'p1')
        self.assertEqual(len(bus.calls), 1)

    def test_instagram_offset_zero_present_and_absent_elsewhere(self):
        ig = json.dumps(G.buffer_payload('instagram', 'a', 't'))
        self.assertIn('"thumbnailOffset": 0', ig)
        for p in ('x', 'threads'):
            self.assertNotIn('thumbnailOffset', json.dumps(G.buffer_payload(p, 'a', 't')))
        with self.assertRaises(ValueError):
            G.buffer_payload('instagram', 'a', 't', 400)

    def test_failed_final_viewing_never_sends(self):
        self.ready(final='BLOCK')
        bus = Spy(kind='send')
        with self.assertRaises(ValueError):
            G.send(self.ledger, self.claims, STORY, REV, self.flags, self.delivery(), bus, 'instagram', 'acct', 't', 'a', 'p1')
        self.assertEqual(bus.calls, [])

    def test_wrong_video_never_sends(self):
        self.ready()
        bus = Spy(kind='send')
        with self.assertRaisesRegex(ValueError, 'wrong or unverified video'):
            G.send(self.ledger, self.claims, STORY, REV, self.flags, self.delivery(mp4='e' * 64), bus, 'instagram', 'acct', 't', 'a', 'p1')
        self.assertEqual(bus.calls, [])

    def test_buffer_outage_is_uncertain_and_not_retried(self):
        self.ready()
        bus = Spy(fail=ConnectionError('Buffer down'), kind='send')
        r = G.send(self.ledger, self.claims, STORY, REV, self.flags, self.delivery(), bus, 'x', 'acct', 't', 'a', 'p1')
        self.assertIsNone(r['sent'])
        self.assertEqual(self.claims.read(STORY, 'x', 'acct')['state'], 'UNCERTAIN')
        ok = Spy(kind='send')
        with self.assertRaises(Exception):   # the reservation stands: a retry cannot re-send
            G.send(self.ledger, self.claims, STORY, REV, self.flags, self.delivery(), ok, 'x', 'acct', 't', 'a', 'p1')
        self.assertEqual(ok.calls, [])
        # reconcile from what Buffer shows: one match settles it, none holds it for a person
        rec = self.claims.reconcile(STORY, 'x', 'acct', lambda *a: [{'id': 'buf-77'}], stale_s=0)
        self.assertEqual((rec['state'], rec['external']), ('SUBMITTED', 'buf-77'))

    def test_uncertain_with_no_match_is_held(self):
        self.ready()
        G.send(self.ledger, self.claims, STORY, REV, self.flags, self.delivery(), Spy(fail=TimeoutError(), kind='send'), 'threads', 'acct', 't', 'a', 'p1')
        self.assertEqual(self.claims.reconcile(STORY, 'threads', 'acct', lambda *a: [], stale_s=0)['state'], 'HELD')

    def test_shadow_mode_never_calls_buffer(self):
        self.ready()
        shadow = dict(self.flags, mode='shadow')
        bus = Spy(kind='send')
        self.assertEqual(G.send(self.ledger, self.claims, STORY, REV, shadow, self.delivery(), bus, 'instagram', 'a', 't', 'a', 'p1')['reason'], 'shadow')
        self.assertEqual(bus.calls, [])


class Claims(Base):
    def test_palworld_two_senders_one_post(self):
        """15-16 Dec: two senders posted the Palworld Reel twice. With one shared claim, the second stands down."""
        story = '2026-12-15-palworld-side-by-side-update'
        p2 = self.clone('p2')
        won1, _ = self.claims.claim(story, 'instagram', 'the_digilounge', 'r1', 'm', 'p1-buffer')
        won2, rec = p2.claim(story, 'instagram', 'the_digilounge', 'r1', 'm', 'legacy-publer')
        self.assertTrue(won1)
        self.assertFalse(won2)
        self.assertEqual(rec['actor'], 'p1-buffer')

    def test_race_exactly_one_wins(self):
        a, b = self.clone('ra'), self.clone('rb')
        for g in (a, b):
            g._sync()
        story = '2026-12-16-race'
        r1 = a.claim(story, 'threads', 'acct', 'r1', 'm', 'A')[0]
        r2 = b.claim(story, 'threads', 'acct', 'r1', 'm', 'B')[0]
        self.assertEqual(sorted([r1, r2]), [False, True])

    def test_non_canonical_story_refused(self):
        with self.assertRaises(ValueError):
            self.claims.claim('Palworld Reel', 'instagram', 'acct', 'r1', 'm', 'x')


class Corrections(Base):
    def cbs(self, outcome):
        return {s: (lambda n, o=outcome: o) for s in G.STEPS}

    def test_three_then_quarantine_this_story_only(self):
        db = self.d / 'state' / 'corrections.sqlite'
        db.parent.mkdir()
        job = self.d / 'job'
        job.mkdir()
        res = G.correct(self.ledger, STORY, REV, job, self.cbs('RETRY'), GEN, db)
        self.assertEqual((res['attempts'], res['state']), (3, 'quarantined'))
        other = G.correct(self.ledger, '2026-12-16-other', REV, job, self.cbs('PASS'), GEN, db)
        self.assertEqual(other['state'], 'corrected')
        again = G.correct(self.ledger, STORY, REV, job, self.cbs('PASS'), GEN, db)   # no fourth attempt, ever
        self.assertEqual(again['attempts'], 3)

    def test_count_survives_restart_and_rewrite_counts(self):
        db = self.d / 'state' / 'c.sqlite'
        db.parent.mkdir()
        job = self.d / 'job'
        job.mkdir()
        calls = []

        def crash(n):
            calls.append(n)
            raise RuntimeError('worker killed')
        G.correct(self.ledger, STORY, REV, job, {'reposition': crash, 'alternate': crash, 'layout_or_copy': crash}, GEN, db)
        # a fresh process: the spent attempt is not refunded
        n = sqlite3.connect(db).execute('SELECT n FROM budget WHERE story=?', (STORY,)).fetchone()[0]
        self.assertEqual(n, 1)
        tl = [e for e in self.ledger.story(STORY)['events'] if e['station'] == 'correction']
        self.assertTrue(any(e['verdict'] == 'ERROR' for e in tl))

    def test_db_inside_job_folder_refused(self):
        job = self.d / 'job'
        job.mkdir()
        with self.assertRaises(ValueError):
            G.correct(self.ledger, STORY, REV, job, self.cbs('PASS'), GEN, job / 'c.sqlite')


class Owner(Base):
    def test_pending_owner_response_holds_release(self):
        now = time.time()
        live = {'storyId': STORY, 'revision': REV, 'generatorSession': GEN, 'judgeSession': 'j', 'copySession': 'c',
                'copyEvent': 'e1', 'buildEvent': 'e2', 'viewEvent': 'e3', 'judgePrincipal': 'j', 'risk': 'risky',
                'receiptSha256': 'h', 'active': True, 'copyAt': now - 50, 'builtAt': now - 40, 'viewedAt': now - 30,
                'expiresAt': now + 600, 'copyApproved': True, 'viewApproved': True, 'ownerNotifiedAt': now - 600}
        receipt = {k: live[k] for k in ('storyId', 'revision', 'generatorSession', 'judgeSession', 'copySession',
                                         'copyEvent', 'buildEvent', 'viewEvent', 'judgePrincipal', 'risk')}
        receipt.update(decision='APPROVED', hashes={'still': 's'}, reviewer='j', kind='independent-ai', viewedStill='s', cleared={})
        job = {'storyId': STORY, 'generatorSession': GEN, 'risk': 'risky', 'badge': {'text': 'تقرير'}}
        why = approval.decide(job, {'status': 'PASS', 'issues': [], 'hashes': {'still': 's'}}, receipt, live, 'h', REV, {}, now)
        self.assertEqual(why, 'WAIT_30_MIN')


class Hook(unittest.TestCase):
    def test_fit_and_feedback(self):
        ok = H.run({'hook': 'بطلة جديدة\nتنضم إلى الفريق'})
        self.assertEqual(ok['status'], 'PASS')
        bad = H.run({'hook': 'حفل The Game Awards\nيسجّل 5.77 مليون مشاهد'})
        self.assertEqual(bad['status'], 'BLOCK')
        self.assertTrue(any(r.get('overflowX') for r in bad['feedback']))

    def test_latin_first_line_blocks(self):
        r = H.run({'hook': 'GTA VI تتصدر\nقائمة المبيعات'})
        self.assertEqual(r['reason'], 'ARABIC_FIRST')

    def test_rewrite_that_changes_a_fact_goes_back(self):
        self.assertTrue(H.fact_change(['تبيع 5 ملايين', 'نسخة من Pragmata'], ['تبيع 3 ملايين', 'نسخة من Pragmata']))
        self.assertFalse(H.fact_change(['تبيع 5 ملايين', 'نسخة من Pragmata'], ['Pragmata تبيع', '5 ملايين نسخة']))


if __name__ == '__main__':
    unittest.main(verbosity=2)
