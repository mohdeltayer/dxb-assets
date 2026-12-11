"""The assets station (Mohammad, 11 Dec 2026, Weekend rollout Block 1, B1 to B8; templates/station_assets.py).
Offline: no network (net=False and stubbed lookups)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import station_assets as SA  # noqa: E402


def test_off_by_default():
    assert SA.enabled() is False
    assert SA.enabled({'stations': {'assets': True}}) is True


def test_famitsu_rows_each_their_own_art():
    job = {'kind': 'famitsu', 'rows': [
        {'rank': 1, 'title': 'DQM', 'shot': ['a.jpg', [0.3, 0.6]], 'alts': ['a1.jpg', 'a2.jpg']},
        {'rank': 2, 'title': 'DQM', 'shot': ['a.jpg', [0.3, 0.6]], 'alts': ['a1.jpg', 'a2.jpg']},
        {'rank': 3, 'title': 'MHW', 'shot': ['b.jpg', [0.5, 0.7]]}]}
    res, what = SA.run(job, net=False)
    shots = [r['shot'][0] for r in job['rows']]
    assert res == 'fixed' and len(set(shots)) == 3 and shots[1] == 'a1.jpg'
    assert 'a1.jpg' not in job['rows'][0]['alts']        # the frame check never takes another row's picture
    assert job['stations']['assets']['result'] == 'fixed'


def test_list_beat_takes_its_own_game():
    job = {'template': 'list', 'name': 'r', 'footage': [{'file': 'w4.mp4', 'game': 'The Witcher 4'},
                                                       {'file': 'dusk.mp4', 'game': 'The Duskbloods'}],
           'shots': [['dusk.mp4', 0, 3, None], ['dusk.mp4', 10, 3, None], ['dusk.mp4', 20, 3, None]],
           'lines': [[1, 1, [['ستصدر The Witcher 4 في 2028.', {}]]], [2, 2, [['ستصدر The Duskbloods في مارس.', {}]]]]}
    notes = []
    moved, dropped = SA.list_beats(job, notes)
    assert moved == 1 and job['shots'][1][0] == 'w4.mp4' and job['shots'][2][0] == 'dusk.mp4'


def test_list_beat_without_a_picture_is_left_out():
    job = {'template': 'list', 'footage': [{'file': 'dusk.mp4', 'game': 'The Duskbloods'}],
           'shots': [['dusk.mp4', 0, 3, None], ['tga-logo.png', 0, 3, None], ['dusk.mp4', 20, 3, None]],
           'lines': [[1, 1, [['ستصدر Injustice 3 في أبريل.', {}]]], [2, 2, [['ستصدر The Duskbloods في مارس.', {}]]]],
           'credits': [[1, 1, 'البند 1 من 2'], [2, 2, 'البند 2 من 2']]}
    SA.list_beats(job, [])
    assert len(job['shots']) == 2 and job['lines'] == [[1, 1, [['ستصدر The Duskbloods في مارس.', {}]]]]
    assert job['credits'] == [[1, 1, 'البند 1 من 1']]


def test_still_used_twice_moves():
    job = {'footage': [{'file': 'a.jpg'}, {'file': 'b.jpg'}],
           'shots': [['a.jpg', None, 3, 0.5], ['a.jpg', None, 3, 0.5]]}
    assert SA.distinct_images(job, []) == 1 and [s[0] for s in job['shots']] == ['a.jpg', 'b.jpg']


def test_scale_cap_and_band():
    capped, showcase, fixes = SA.scale_plan({'layout': 'showcase'}, {'small.mp4': (352, 198, 198),
                                                                     'hd.mp4': (1920, 1080, 1080)})
    assert showcase and capped['small.mp4'] == 2.0 and round(capped['hd.mp4'], 2) == 0.56 and fixes
    capped, showcase, _ = SA.scale_plan({}, {'lb.mp4': (1280, 720, 534)})
    assert showcase and capped['lb.mp4'] < 2.0              # a 9:16 crop past 2x takes the band, never the crop


def test_subjects_skip_companies_events_and_server_moves():
    assert SA.subjects({'kind_news': 'update', 'game': 'Marvel Rivals',
                        'headline': 'سينضم Dracula الجمعة\nإلى Marvel Rivals'}) == ['Dracula']
    assert SA.subjects({'kind_news': 'update', 'game': 'Umamusume: Pretty Derby',
                        'headline': 'تنتقل لعبة Umamusume\nإلى AWS بعد اختراق'}) == []
    assert SA.subjects({'kind_news': 'reveal', 'game': 'Dogs vs Robots',
                        'headline': 'تكشف Tender Claws عن\nلعبة Dogs vs Robots'}) == []
    assert SA.subjects({'kind_news': 'event', 'game': 'Mass Effect', 'headline': 'شاحنة جديدة في TGA'}) == []


def test_first_shot_never_an_outlets_picture():
    job = {'game': 'Dogs vs Robots', 'footage': [
        {'file': 'trailer.mp4', 'steam': 5493330, 'trailer': 'Announcement Trailer'},
        {'file': 'newart-0.jpg', 'url': 'https://static.gameinformer.com/x/DOTD26_Key Art.png.webp'}],
        'shots': [['newart-0.jpg', None, 3.0, 0.5], ['trailer.mp4', 18.0, 3.8, None]]}
    assert SA.official_first(job, []) and job['shots'][0][0] == 'trailer.mp4'


def test_standin_gets_note_and_caption_line(monkeypatch):
    job = {'game': 'Valve', 'stand_in': 'Counter-Strike 2', 'footage': [{'file': 'cs2.mp4', 'steam': 730}],
           'credits': [[0, 5, 'المصدر: GameDiscoverCo']], 'texts': {'instagram': 'محاكمة Valve\n\n#ألعاب #أخبار_الألعاب'}}
    SA.standin_notes(job, {}, [])
    assert 'لقطات من Counter-Strike 2' in job['credits'][0][2]
    assert job['texts']['instagram'].endswith('#ألعاب #أخبار_الألعاب')
    assert 'اللقطات من Counter-Strike 2.' in job['texts']['instagram']
    assert SA.EG.standin_ok(job, job['footage'][0]) == (True, True)


def test_edition_is_the_game():
    assert SA.edition_of('Sea of Thieves: 2026 Edition', 'Sea of Thieves')
    assert not SA.edition_of('Injustice 2', 'Injustice 3')
