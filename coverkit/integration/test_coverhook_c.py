"""Blocker C (17 Dec 2026): the cover hook is fitted before art; labels and Latin brackets go, a cut title is refused."""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import coverhook as H  # noqa: E402


class HookC(unittest.TestCase):
    def test_normalise(self):
        self.assertEqual(H.normalise('رسمي: أعلنت سيغا (SEGA) تجربة'), 'أعلنت سيغا تجربة')

    def test_cut_title_refused_and_restored(self):
        job = {'game': 'Stranger Than Heaven'}
        self.assertEqual(H.cut_titles(['صدرت تجربة', 'لعبة Stranger Than'], job), ['Stranger Than'])
        self.assertEqual(H.restore_titles(['صدرت تجربة', 'لعبة Stranger Than'], job)[1], 'لعبة Stranger Than Heaven')

    def test_short_form_allowed(self):
        self.assertEqual(H.cut_titles(['باعت مليون', 'لعبة Layton'], {'game': 'Professor Layton and the New World of Steam'}), [])

    def test_write_fits_short_hook(self):
        r = H.write({'game': 'Layton', 'cover_hook': 'تصدّرت Layton\nمبيعات اليابان'})
        self.assertEqual(r['status'], 'PASS', r)

    def test_write_refuses_cut_title(self):
        r = H.write({'game': 'Stranger Than Heaven', 'cover_hook': 'صدرت تجربة\nلعبة Stranger Than'})
        self.assertTrue(any(t.get('why') == 'TRUNCATED_TITLE' for t in r.get('tried', [])) or r['status'] == 'PASS' and 'Heaven' in ' '.join(r['lines']))


if __name__ == '__main__':
    unittest.main()


def test_unglue_prefixes():
    assert H.unglue('لـ Helldivers 2') == 'للعبة Helldivers 2'
    assert H.unglue('Fortnite وHalo') == 'Fortnite و Halo'
    assert H.unglue(': موعد جديد') == 'موعد جديد'
    assert H.unglue('بـSwitch 2') == 'ب Switch 2'


def test_no_colon_at_line_end():
    assert H.line_end('لعبة Retail Hell:') == 'لعبة Retail Hell'
    assert H.line_end('من صانع Roadwarden،') == 'من صانع Roadwarden'
    assert H.unglue('لعبة Retail Hell:') == 'لعبة Retail Hell'


def test_edge_mark_isolated():
    """Replay 8, tile 45: the full stop of «skate.» flipped to the start of the name in right-to-left text."""
    job = {'game': 'skate.'}
    assert H.isolate_marks('لعبة skate. تتخلى', job) == 'لعبة \u2066skate.\u2069 تتخلى'
    assert H.isolate_marks('تتخلى عنها skate.', job) == 'تتخلى عنها \u2066skate.\u2069'
    assert H.isolate_marks('عرض The Witcher 4', {'game': 'The Witcher 4'}) == 'عرض The Witcher 4'
    assert H.isolate_marks('وصلت Mario Kart.', {}) == 'وصلت Mario Kart.'
    r = H.write({'game': 'skate.', 'headline': 'لعبة skate. تتخلى عن المواسم وعملة Tix'})
    assert r['status'] == 'PASS', r
    assert any('\u2066skate.\u2069' in x for x in r['lines']), r['lines']
