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


def test_option_c_two_places(monkeypatch):
    """Option C (advisor ruling, 14 Dec 2026): our text at the top by default; a face in the top third takes the one
    fixed lower place; never a free position."""
    import coverframe as CF
    calls = []

    def fake(path, win, mask, rect, boxes):
        calls.append(rect)
        hm = 0.25 if path == 'high' else 0.55
        return {'ok': True, 'why': [], 'character': True, 'subject': 'face', 'score': 1.0, 'box': None, 'head_mid': hm}
    monkeypatch.setattr(CF, 'judge', fake)
    layers = {'top': ('t.png', None, (0.1, 0.13, 0.9, 0.27)), 'low': ('l.png', None, (0.1, 0.40, 0.9, 0.54))}
    v = CF.judge2('high', (0, 0, 1, 1), layers, [])
    assert v['pos'] == 'low' and calls[-1] == layers['low'][2]
    v = CF.judge2('mid', (0, 0, 1, 1), layers, [])
    assert v['pos'] == 'top' and calls[-1] == layers['top'][2]
    v = CF.judge2('high', (0, 0, 1, 1), {'top': layers['top']}, [])   # no low place: the top one, never free
    assert v['pos'] == 'top'


def test_eyes_rule_withdrawn():
    import inspect
    import coverframe as CF
    assert 'eyes in the top 40%' not in inspect.getsource(CF.judge)
