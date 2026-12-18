"""Key art and logo cover for stories with no face cover; no guest or collab trailers on a cover (18 Dec 2026)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aim  # noqa: E402


def test_guest_and_outfit_trailers_skipped():
    mv = [{'name': 'SF6_TIFA_Gameplaytrailer_Multi_EN_ESRB_HD_Steam'}, {'name': 'SF6_Outfit4_Honda_EN'},
          {'name': 'SF6_Year4_Announce_Multi_EN'}, {'name': 'Street Fighter 6 - Launch Trailer'},
          {'name': 'Street Fighter 6 - Story Mode Overview'}]
    got = {m['name'] for m in aim.pick_movies(mv, 2, game='Street Fighter 6')}
    assert got == {'Street Fighter 6 - Launch Trailer', 'Street Fighter 6 - Story Mode Overview'}
    ed = [{'name': 'SF6_Ed_GamePlay_Trailer_Multi_EN'}, {'name': 'SF6_Launch_AvailableNow_Multi_EN'},
          {'name': 'SF6 Official Gameplay Trailer'}]
    assert [m['name'] for m in aim.pick_movies(ed, 3, game='Street Fighter 6')] == [
        'SF6_Launch_AvailableNow_Multi_EN', 'SF6 Official Gameplay Trailer']


def test_oldest_when_no_launch_trailer():
    mv = [{'name': 'Tekken 8 x Collab Trailer'}, {'name': 'Gameplay 2'}, {'name': 'Gameplay 1'}]
    assert [m['name'] for m in aim.pick_movies(mv, 2)] == ['Gameplay 1', 'Gameplay 2']


def test_scene_never_from_trailer_frames():
    assert aim.SCENE_FROM_FRAMES is False


def test_logo_cover_is_a_fallback(tmp_path):
    from PIL import Image
    lg = Image.new('RGBA', (600, 200), (0, 0, 0, 0))
    lg.paste((255, 255, 255, 255), (20, 20, 580, 180))
    d = aim.logo_cover(lg, tmp_path / 'c.png')
    assert d['fallback'] == 'logo cover' and d['source'] == 'logo cover'
    im = Image.open(tmp_path / 'c.png')
    assert im.size == (1080, 1920)
    bx, by, bw, bh = aim.SCENE['detailContain']
    assert im.getpixel((bx + bw // 2, by + bh // 2))[0] > 200        # the logo sits in the detail box
    assert im.getpixel((540, 1250)) == aim.GROUND or sum(im.getpixel((540, 1250))) < 200   # the headline area is ground


def test_flat_grey_placeholder_refused(tmp_path):
    import pytest
    from PIL import Image
    grey = Image.new('RGBA', (600, 200), (128, 128, 128, 255))
    assert aim.flat_placeholder(grey)
    with pytest.raises(ValueError, match='placeholder'):
        aim.logo_cover(grey, tmp_path / 'g.png')
    white = Image.new('RGBA', (600, 200), (0, 0, 0, 0))
    white.paste((255, 255, 255, 255), (20, 20, 580, 180))
    assert not aim.flat_placeholder(white)                  # a flat white logo on a transparent ground is a logo


def test_logo_naming_another_title():
    assert aim.logo_names_other({'project', 'survival'}, 'Wild Wild Eden') == 'project survival'
    assert aim.logo_names_other({'project', 'survival'}, 'Project Survival') == ''
    assert aim.logo_names_other({'wild', 'eden'}, 'Wild Wild Eden') == ''
    assert aim.logo_names_other({'xqzt'}, 'Wild Wild Eden') == ''          # one word or nothing clear: passes
    assert aim.logo_names_other({'hades'}, 'Hades II') == ''
