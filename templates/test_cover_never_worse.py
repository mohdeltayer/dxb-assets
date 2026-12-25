"""Cover fix of 13 Dec 2026 (DokeV): the name on our ground is never a silent pass; a cover-only rebuild never goes down."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import opener as OP  # noqa: E402


def setUpModule():      # the old cover, kept for the undo of the hook-first opening (25 Dec 2026)
    os.environ['COVER_HOOK_FIRST'] = '0'


def tearDownModule():
    os.environ.pop('COVER_HOOK_FIRST', None)


def test_name_on_ground_detected():
    assert OP.name_on_ground({'cover_rung': '5: logo on our ground'})
    assert OP.name_on_ground({'cover_source': 'designed (logo on our ground)'})
    assert OP.name_on_ground({'cover_source': 'designed (fallback after a failed cover)'})
    assert not OP.name_on_ground({'cover_rung': '1: story art', 'cover_source': 'key art'})
    assert not OP.name_on_ground({'cover_rung': '4: trailer frame (own frame)', 'cover_source': 'own frame'})


def test_rung_order():
    assert OP.RUNG_RANK['picture'] > OP.RUNG_RANK['name'] > OP.RUNG_RANK['none']


def test_own_frame_cover_present():
    assert callable(OP.own_frame_cover) and callable(OP._reel_picture_rows)
