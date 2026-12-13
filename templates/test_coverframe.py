"""The one cover frame (13 Dec 2026): windows, cut letters at 9:16 and 3:4, our text clear of lettering."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image  # noqa: E402
import coverframe as CF  # noqa: E402


def _img(tmp, w, h):
    p = os.path.join(tmp, f'i{w}x{h}.png')
    Image.new('RGB', (w, h), (90, 90, 90)).save(p)
    return p


def test_windows_landscape_and_cap(tmp_path):
    wins, k = CF.windows(_img(str(tmp_path), 1920, 1080), 2.15)
    assert wins and abs(k - 1920 / 1080) < 0.01 and all(z <= 2.15 for _, z in wins) and any(w[1] > 0 for w, _ in wins)
    wins, k = CF.windows(_img(str(tmp_path), 1280, 720), 2.15)
    assert wins == [] and k > 2.15                 # a 720p frame needs 2.67x: never past the cap


def test_windows_portrait_slides_down(tmp_path):
    wins, k = CF.windows(_img(str(tmp_path), 900, 1800), 2.15)
    assert wins and all(z <= 2.15 for _, z in wins)


def test_letters_cut_and_on_text():
    win = (0.2, 0.0, 0.52, 1.0)
    rect = (0.1, 0.1, 0.9, 0.3)
    assert 'letters cut by the 9:16 edge' in CF.letter_problems([(0.5, 0.6, 0.6, 0.65)], win, rect)
    assert CF.letter_problems([(0.6, 0.6, 0.7, 0.65)], win, rect) == []            # wholly out
    assert 'our text on lettering in the picture' in CF.letter_problems([(0.3, 0.15, 0.4, 0.2)], win, rect)
    assert CF.letter_problems([(0.3, 0.6, 0.4, 0.65)], win, rect) == []            # whole, clear of our text


def test_grid_cut():
    import reel
    g1 = (reel.GRID_TOP + reel.W * 4 // 3) / reel.H
    assert 'letters cut by the 3:4 grid crop' in CF.letter_problems([(0.3, g1 - 0.01, 0.4, g1 + 0.01)],
                                                                    (0, 0, 1, 1), (0.1, 0.1, 0.9, 0.3))


def test_switch_default_off():
    assert CF.one_frame() is False
