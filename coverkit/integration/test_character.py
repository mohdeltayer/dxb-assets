"""Mohammad, 20 Dec 2026: a picture cover needs a recognisable character with the head in frame."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aim  # noqa: E402


def person(x, y, w, h):
    return [{'box': [x, y, w, h], 'cls': 'person', 'score': 0.9}]


def test_whole_head_counts():
    assert aim.character_on(person(300, 300, 500, 900), 1.0, 0, 0)


def test_legs_off_the_bottom_still_count():
    assert aim.character_on(person(300, 900, 500, 1400), 1.0, 0, 0)


def test_head_cut_at_top_fails():
    assert not aim.character_on(person(300, -50, 500, 900), 1.0, 0, 0)


def test_cut_at_the_side_fails():
    assert not aim.character_on(person(-400, 300, 700, 900), 1.0, 0, 0)


def test_tiny_figure_fails():
    assert not aim.character_on(person(500, 500, 100, 200), 1.0, 0, 0)


def test_no_person_fails():
    assert not aim.character_on([{'box': [300, 300, 500, 900], 'cls': 'car', 'score': 0.9}], 1.0, 0, 0)


def test_rule_on_by_default():
    assert aim.CHARACTER_RULE is True
