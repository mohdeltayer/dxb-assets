"""Theme beds on recorded instruments: off is today's sound; the map; same notes, same file; any length."""
import hashlib
import os
import sys
import tempfile
import unittest
from unittest import mock as M
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import opener as OP
import outro
import sonic
import themebeds as T

HAVE = T.ready()
JOBS = [({'label': 'متوفر الآن'}, 'launch'), ({'label': 'متوفر الآن', 'kind_news': 'offer'}, 'light'),
        ({'label': 'أرقام', 'certainty': 'reported'}, 'numbers'), ({'label': 'تقرير', 'kind_news': 'famitsu'}, 'numbers'),
        ({'label': 'التقييمات'}, 'numbers'), ({'label': 'حوار', 'kind_news': 'interview'}, 'calm'), ({'label': 'دليل'}, 'calm'),
        ({'label': 'تقرير', 'kind_news': 'news'}, 'calm'), ({'label': 'السعر'}, 'light'), ({'label': 'تحديث'}, 'light'),
        ({'label': 'تأجيل', 'certainty': 'reported'}, 'low'), ({'label': 'تسريب'}, 'low'), ({'label': 'شائعة'}, 'low'),
        ({'label': 'موعد الإصدار', 'certainty': 'unverified'}, 'low'), ({'label': 'رسمي', 'kind_news': 'layoffs'}, 'low'),
        ({'label': 'عاجل'}, 'breaking'), ({'label': 'موعد الإصدار', 'certainty': 'reported'}, 'calm'),
        ({'label': 'موعد الإصدار', 'certainty': 'confirmed'}, None), ({'label': 'نظرة أولى', 'certainty': 'confirmed'}, None),
        ({'label': 'في مثل هذا اليوم'}, None), ({'label': 'بالعربية'}, None)]


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


G = lambda label, kind, genre, **k: dict({'label': label, 'kind_news': kind, 'genre': genre, 'certainty': 'confirmed', 'track': 'bed'}, **k)
TABLE = [(G('السعر', 'offer', ['horror']), 'energetic'), (G('السعر', 'offer', ['puzzle']), 'light'),
         (G('موعد الإصدار', 'date', ['shooter']), 'energetic'), (G('موعد الإصدار', 'date', ['simulation']), 'launch'),
         (G('موعد الإصدار', 'date', ['shooter'], certainty='reported'), 'calm'),
         (G('أرقام', 'numbers', ['shooter'], headline='رقم قياسي للعبة'), 'energetic'), (G('أرقام', 'famitsu', ['shooter']), 'numbers'),
         (G('أرقام', 'sales', ['shooter']), 'numbers'), (G('حوار', 'interview', ['action']), 'calm'), (G('دليل', 'news', ['racing']), 'energetic'),
         (G('رسمي', 'news', ['shooter'], headline='لعبة Gundam ستتوقف أونلاين'), 'low'), (G('تأجيل', 'delay', ['horror']), 'low'),
         (G('عاجل', 'news', ['action']), 'breaking'), (G('في مثل هذا اليوم', 'anniversary', ['action']), 'retro'),
         (G('رسمي', 'regional', ['action']), 'gulf'), (G('رسمي', 'news', None), 'launch')]


class Table(unittest.TestCase):
    def setUp(self):
        p = M.patch.dict(os.environ, THEME_TABLE='1', THEME_RECORDED='1'); p.start(); self.addCleanup(p.stop)

    def test_rows_and_tone(self):
        for job, want in TABLE:
            self.assertEqual(T.choose(job)[0], want, job)
        self.assertLessEqual({m for r in T.TABLE.values() for m in r} - {'gulf', 'retro', 'energetic'} | set(T.ENERGETIC_TAKES), set(T.MOODS))

    def test_rock_never_under_bad_news_or_a_rumour(self):
        for label, kind, cert in (('رسمي', 'layoffs', 'confirmed'), ('شائعة', 'news', 'unverified'), ('تسريب', 'leak', 'unverified'),
                                  ('موعد الإصدار', 'date', 'unverified'), ('رسمي', 'shutdown', 'official'), ('تقرير', 'news', 'reported')):
            self.assertNotEqual(T.choose(G(label, kind, ['shooter', 'horror'], certainty=cert))[0], 'energetic', (label, kind))

    def test_takes_turns_and_a_rerender_keeps_its_take(self):
        import json
        with tempfile.TemporaryDirectory() as d:
            p, past, got = f'{d}/t.json', [], []
            for i in range(6):
                job = {'out': f'story{i}-reel-v1.mp4'}
                json.dump(past, open(p, 'w')); a = T.rested(T.ENERGETIC_TAKES, job, p); got.append(a)
                past.append({'name': job['out'], 'sound': f'bed:rec_{a} (why)'})
                json.dump(past, open(p, 'w'))
                self.assertEqual(T.rested(T.ENERGETIC_TAKES, {'out': f'story{i}-reel-v2.mp4'}, p), a)
            self.assertEqual(got, ['hard_rock', 'rock_anthem'] * 3)

    def test_the_footages_own_sound_and_the_switch_off_are_as_before(self):
        with M.patch.object(T, 'ready', return_value=True):
            for job, _ in TABLE:
                now = OP.flavour(dict(job, track=[{'url': 'x'}]))
                with M.patch.dict(os.environ, THEME_TABLE='0'):
                    self.assertEqual(OP.flavour(job), now)


class Map(unittest.TestCase):
    def setUp(self):                                             # the map before the table: its undo
        p = M.patch.dict(os.environ, THEME_TABLE='0'); p.start(); self.addCleanup(p.stop)

    def test_every_label_and_kind(self):
        for job, want in JOBS:
            self.assertEqual(T.mood(job), want, job)

    def test_off_or_missing_is_todays_sound(self):
        for job, _ in JOBS:
            today = OP.flavour_today(job)
            for env, ready in (({'THEME_RECORDED': '0'}, True), ({'THEME_RECORDED': '1'}, False)):
                with M.patch.dict(os.environ, env), M.patch.object(T, 'ready', return_value=ready):
                    self.assertEqual(OP.flavour(job), today)
        with M.patch.dict(os.environ):
            os.environ['THEME_RECORDED'] = ''                         # empty (a test run's default): the setting on file
            import json
            with open(os.path.join(T.ROOT, 'ops', 'cadence.json'), encoding='utf-8') as f:
                self.assertEqual(T.on(), json.load(f)['theme_recorded'])

    def test_on_takes_the_mood_and_leaves_retro_and_hijaz(self):
        with M.patch.dict(os.environ, THEME_RECORDED='1'), M.patch.object(T, 'ready', return_value=True):
            for job, want in JOBS:
                self.assertEqual(OP.flavour(job), 'rec_' + want if want else OP.flavour_today(job))

    def test_every_mood_has_its_timing_and_a_wrong_bank_is_refused(self):
        for m in T.MOODS:
            self.assertAlmostEqual(sonic.beats('rec_' + m)[1], 0.7)
        with tempfile.NamedTemporaryFile() as f:
            f.write(b'not the bank'); f.flush()
            with M.patch.dict(os.environ, THEME_BANK=f.name):
                self.assertFalse(T.ready())


@unittest.skipUnless(HAVE, 'the sound bank is not here')
class Sound(unittest.TestCase):
    def test_same_file_twice_and_the_right_level_and_length(self):
        with tempfile.TemporaryDirectory() as d:
            for m, secs in (('low', 9), ('numbers', 33)):
                a, b = sonic.bed('rec_' + m, f'{d}/a.wav', secs=secs), sonic.bed('rec_' + m, f'{d}/b.wav', secs=secs)
                self.assertEqual(sha(a), sha(b))
                self.assertAlmostEqual(outro._dur(a), secs + 2, delta=0.02)
                self.assertAlmostEqual(sonic._lufs(a), -18, delta=1.0)
            j = sonic.jingle('rec_low', f'{d}/j.wav')
            self.assertAlmostEqual(sonic._lufs(j), -14, delta=1.0)
            import finalfile as F                                     # room for the last levelling pass
            self.assertLess(F.loudness(a)[1], T.BED_PEAK + 0.5)
            self.assertLess(F.loudness(j)[1], T.JINGLE_PEAK + 0.5)


if __name__ == '__main__':
    unittest.main()
