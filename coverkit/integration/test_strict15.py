"""Replay 15 (Mohammad, 21 Dec 2026): dark, small, cut and false characters are refused."""
from PIL import Image, ImageDraw

import aim


def person(x, y, w, h, score=0.9):
    return [{'box': [x, y, w, h], 'cls': 'person', 'score': score}]


def test_small_character_refused():
    # 300 x 800 = 11.6% of the canvas: recognisable under replay 14's 8%, too small now
    assert not aim.character_on(person(390, 400, 300, 800), 1.0, 0, 0)
    assert aim.character_on(person(290, 400, 500, 1000), 1.0, 0, 0)


def test_head_near_top_refused():
    assert not aim.character_on(person(290, 30, 500, 1200), 1.0, 0, 0)
    assert aim.character_on(person(290, 80, 500, 1200), 1.0, 0, 0)


def test_wide_box_head_may_be_cut_refused():
    # a box wider than the canvas: its middle 70% runs off the sides
    assert not aim.character_on(person(-340, 300, 1760, 1300), 1.0, 0, 0)


def test_false_persons_dropped():
    size = (1920, 1080)
    assert not aim.real_person({'box': [700, 560, 500, 520], 'cls': 'person', 'score': 0.9}, size)   # hands from the bottom
    assert not aim.real_person({'box': [700, 200, 300, 600], 'cls': 'person', 'score': 0.45}, size)  # weak hit
    assert aim.real_person({'box': [700, 100, 400, 980], 'cls': 'person', 'score': 0.9}, size)       # a standing figure


def test_dark_character_refused():
    plate = Image.new('RGB', (1080, 1920), (30, 30, 30))
    d = person(290, 300, 500, 1200)
    assert 'dark' in aim.character_dark(plate, d, 1.0, 0, 0)
    lit = plate.copy()
    dr = ImageDraw.Draw(lit)
    dr.rectangle([290, 300, 790, 1500], fill=(150, 140, 130))
    for i in range(0, 500, 20):
        dr.line([290 + i, 300, 290 + i, 480], fill=(240, 230, 220) if i % 40 else (40, 40, 40), width=8)
    assert aim.character_dark(lit, d, 1.0, 0, 0) == ''


def test_face_head_margin():
    plate = Image.new('RGB', (1080, 1920), (120, 120, 120))
    face = [{'box': [430, 40, 200, 220]}]   # crown runs off the top: 40 - 0.6 * 220 < 24
    why = aim.plate_problems(plate, face, 1.0, 0, 0, 'solo')
    assert any('head cut' in w for w in why)
    ok = [{'box': [430, 500, 200, 220]}]
    assert not any('head cut' in w for w in aim.plate_problems(plate, ok, 1.0, 0, 0, 'solo'))
