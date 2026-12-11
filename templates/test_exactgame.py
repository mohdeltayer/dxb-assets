"""Footage resolves the exact game (Mohammad, 11 Dec 2026; templates/exactgame.py). Case: the new Ace Attorney game
revealed at The Game Awards took Steam app 787480 (Phoenix Wright: Ace Attorney Trilogy) and its brand movie."""
import datetime as dt
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exactgame as EG  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SEARCH = [{'id': 787480, 'name': 'Phoenix Wright: Ace Attorney Trilogy'},
          {'id': 2401970, 'name': 'Ace Attorney Investigations Collection'},
          {'id': 2187220, 'name': 'Apollo Justice: Ace Attorney Trilogy'}]
INFO = {787480: {'name': 'Phoenix Wright: Ace Attorney Trilogy', 'released': dt.date(2019, 4, 9), 'coming_soon': False},
        2401970: {'name': 'Ace Attorney Investigations Collection', 'released': dt.date(2024, 9, 6), 'coming_soon': False},
        111: {'name': 'Ace Attorney', 'released': dt.date(2019, 4, 9), 'coming_soon': False},
        222: {'name': 'Ace Attorney', 'released': None, 'coming_soon': True}}


def info(app):
    return INFO.get(int(app))


# the Ace Attorney v1 job as rendered (commit c33383de): the reveal on the Trilogy's brand movie
ACE_V1 = {'name': 'ace-attorney-new-game-announced-capcom-famitsu',
          'story': '2026-12-11-ace-attorney-new-game-announced-capcom-famitsu', 'game': 'Ace Attorney',
          'game_aliases': ['Ace Attorney', 'Phoenix Wright'], 'kind_news': 'reveal',
          'headline': 'إعلان لعبة Ace Attorney\nجديدة بالكامل', 'opener_hook': 'لعبة Ace Attorney جديدة\nمن مبتكر السلسلة',
          'footage': [{'file': 'ace-attorney-new-game-announced-capcom-famitsu-07-aa-brandmovie-en-esrb.mp4',
                       'steam': 787480, 'trailer': '07_AA_BrandMovie_EN_ESRB', 'start': 0, 'seconds': 120}],
          'shots': [['ace-attorney-new-game-announced-capcom-famitsu-07-aa-brandmovie-en-esrb.mp4', 0.0, 3.8, None]]}


import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def _station_on(monkeypatch, request):
    """These rules run only with the assets station on (ops/cadence.json "stations": {"assets": true})."""
    if request.node.name != 'test_off_switch':
        monkeypatch.setattr(EG, 'enabled', lambda: True)


def test_series_name_never_matches_an_older_title():
    assert not EG.name_match('Phoenix Wright: Ace Attorney Trilogy', 'Ace Attorney')
    assert not EG.name_match('Ace Attorney Investigations Collection', 'Ace Attorney', ['Phoenix Wright'])
    assert EG.pick(SEARCH, 'Ace Attorney', ['Phoenix Wright'], info_fn=info) is None


def test_exact_match_passes():
    assert EG.name_match('Phoenix Wright: Ace Attorney Trilogy', 'Phoenix Wright - Ace Attorney Trilogy')
    assert EG.name_match('ELDEN RING™', 'Elden Ring')
    assert EG.pick(SEARCH, 'Apollo Justice: Ace Attorney Trilogy', info_fn=info) == 2187220
    assert EG.pick(SEARCH, 'AA', ['Ace Attorney Investigations Collection'], info_fn=info) == 2401970


def test_reveal_rejects_an_older_dated_app():
    on = dt.date(2026, 12, 11)
    assert 'before the story' in EG.app_problem(INFO[111], 'Ace Attorney', (), True, on)
    assert EG.app_problem(INFO[222], 'Ace Attorney', (), True, on) is None          # coming soon: the new game
    assert EG.app_problem(INFO[111], 'Ace Attorney', (), False, on) is None         # not a new-game story
    items = [{'id': 111, 'name': 'Ace Attorney'}, {'id': 222, 'name': 'Ace Attorney'}]
    assert EG.pick(items, 'Ace Attorney', (), True, on, info_fn=info) == 222


def test_numerals_and_double_titles():
    assert EG.name_match('Crusader Kings III', 'Crusader Kings 3')
    assert EG.name_match('Attack on Titan 3 / A.O.T. 3', 'Attack on Titan 3')
    assert not EG.name_match('Dracula 2', 'Dracula') and not EG.name_match('Galactic Speed Legends', 'Speed Legends')


def test_sequel_is_not_a_dlc_of_its_base_game():
    b4b = {'name': 'Back 4 Blood', 'released': dt.date(2021, 10, 12), 'coming_soon': False}
    assert EG.app_problem(b4b, 'Back 4 Blood 2', (), False, dt.date(2026, 12, 8))


def test_dlc_story_keeps_its_base_game():
    base = {'name': 'Hollow Knight: Silksong', 'released': dt.date(2025, 9, 4), 'coming_soon': False}
    assert EG.app_problem(base, 'Hollow Knight: Silksong Sea of Sorrow', (), False, dt.date(2026, 11, 28)) is None
    assert EG.app_problem(base, 'Hollow Knight: Silksong Sea of Sorrow', (), True, dt.date(2026, 11, 28))


def test_new_game_story_signals():
    assert EG.new_game_story({'kind_news': 'reveal', 'headline': 'إعلان لعبة Ace Attorney\nجديدة بالكامل'})
    assert EG.new_game_story({'kind_news': 'first_trailer'})
    assert not EG.new_game_story({'kind_news': 'reveal', 'headline': 'شخصية جديدة في Street Fighter 6'})
    assert not EG.new_game_story({'kind_news': 'update', 'spoken': 'يضيف التحديث وضع New Game Plus'})
    assert not EG.new_game_story({'kind_news': 'date', 'headline': 'لعبة جديدة'})


def test_ace_attorney_job_goes_quick_only():
    job = json.loads(json.dumps(ACE_V1))
    assert EG.new_game_story(job) and EG.story_date(job) == dt.date(2026, 12, 11)
    assert EG.problems(job, info_fn=info)
    EG.apply(job, info_fn=info)
    assert job['quick_only'] and 'Phoenix Wright' in job['quick_only_reason'] and job['footage'] == []


def test_reveal_keeps_the_new_games_stills():
    job = {'story': '2026-12-11-x', 'game': 'Ace Attorney', 'kind_news': 'reveal', 'headline': 'لعبة Ace Attorney جديدة',
           'footage': [{'file': 'old.mp4', 'steam': 787480}, {'file': 'new-keyart.jpg', 'kind': 'still'}],
           'shots': [['old.mp4', 3.0, 2.5, None], ['new-keyart.jpg', None, 3.0, 0.5]], 'track': ['old.mp4', 0.0]}
    EG.apply(job, info_fn=info)
    assert not job.get('quick_only') and [s[0] for s in job['shots']] == ['new-keyart.jpg'] * 2 and job['track'] == 'bed'


def test_stand_in_needs_note_and_caption():
    job = {'game': 'Valve', 'stand_in': 'Counter-Strike 2', 'footage': [{'file': 'cs2.mp4', 'steam': 730}],
           'credits': [[0, 5, 'المصدر: GameDiscoverCo · اللقطات: Valve']], 'texts': {'instagram': 'محاكمة Valve'}}
    assert EG.problems(job, info_fn=info)
    job['credits'][0][2] = 'المصدر: GameDiscoverCo · لقطات من Counter-Strike 2'
    assert EG.problems(job, info_fn=info)                   # the caption still says nothing
    job['texts']['instagram'] = 'محاكمة Valve\n\nاللقطات من Counter-Strike 2.'
    assert EG.problems(job, info_fn=info) == []
    job['texts']['instagram'] = 'محاكمة Valve'
    EG.apply(job, info_fn=info)
    assert job['quick_only']


def test_off_switch(monkeypatch):
    job = json.loads(json.dumps(ACE_V1))
    assert EG.enabled() is False                            # the assets station is off in ops/cadence.json
    assert EG.problems(job, info_fn=info) == []
    monkeypatch.setattr(EG, 'enabled', lambda: False)
    assert EG.problems(job, info_fn=info) == []


def test_new_game_pick_takes_the_unreleased_app():
    items = [{'id': 5785190, 'name': 'Ace Attorney: Next Chapter'}] + SEARCH
    inf = dict(INFO)
    inf[5785190] = {'name': 'Ace Attorney: Next Chapter', 'released': None, 'coming_soon': True, 'type': 'game'}
    on = dt.date(2026, 12, 11)
    assert EG.pick(items, 'Ace Attorney', (), True, on, info_fn=lambda a: inf.get(int(a))) is None
    assert EG.new_game_pick(items, 'Ace Attorney', (), on, info_fn=lambda a: inf.get(int(a))) == 5785190
    assert EG.new_game_pick(SEARCH, 'Ace Attorney', (), on, info_fn=lambda a: inf.get(int(a))) is None


def test_slip_source_rejected_for_a_reveal(monkeypatch):
    import slip as S
    monkeypatch.setattr(EG, 'app_info', info)
    sl = {'id': '2026-12-11-ace-attorney-new-game', 'game': 'Ace Attorney', 'game_aliases': ['Phoenix Wright'],
          'label': 'رسمي', 'kind': 'reveal', 'headline': 'إعلان لعبة Ace Attorney\nجديدة بالكامل', 'footage': 'steam:787480'}
    r = {'candidates': [{'name': '07_AA_BrandMovie_EN_ESRB', 'job': {'steam': 787480}, 'library': True}]}
    keep, notes, rejected, ng = S.exact_footage(sl, r)
    assert keep == [] and rejected and ng and 'not the game' in notes[0]
