"""The sound station (Mohammad, 11 Dec 2026, Weekend rollout Block 1, F1 to F5; templates/station_sound.py).
Offline: the decision is pure; the loudness test builds a small clip with ffmpeg when it is installed."""
import json
import os
import shutil
import subprocess
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import station_sound as SS  # noqa: E402

TRAILER = {'track': ['t.mp4', 12.0], 'template': 'trailer', 'kind_news': 'reveal',
           'shots': [['t.mp4', 40.0, 3.0, None], ['t.mp4', 80.0, 3.0, None]]}
REFUSED = {'applied': False, 'music_pct': 18.5, 'reason': 'music only 18.5% of the track (< 40.0%)'}


def test_off_by_default():
    assert SS.enabled({"stations": {}}) is False
    assert SS.enabled({'stations': {'sound': True}}) is True


# ------------------------------------------------------------------------------------------------ F1, F4
@pytest.mark.parametrize('job', [{'template': 'numbers'}, {'story_class': 'numbers'}, {'kind': 'famitsu'},
                                 {'template': 'trailer', 'kind_news': 'sales'}, {'template': 'sales_full'}])
def test_numbers_reels(job):
    assert SS.numbers_reel(job)


def test_not_numbers():
    assert not SS.numbers_reel({'template': 'trailer', 'kind_news': 'reveal', 'story_class': 'trailer'})
    assert not SS.numbers_reel({'template': 'reviewscores', 'kind_news': 'reviews'})


def test_f1_numbers_with_a_track_takes_our_bed():
    job = dict(TRAILER, template='numbers', track_from_first_shot=True)
    d = SS.plan(job, log=lambda m: None)
    assert d['rule'] == 'F1' and d['action'] == 'bed' and d['result'] == 'fixed'
    assert job['track'] == 'bed' and job['track_ignored'] == ['t.mp4', 12.0] and 'station F1' in job['bed_reason']
    assert 'track_from_first_shot' not in job
    assert job['stations']['sound']['result'] == 'fixed'
    SS.plan(job, log=lambda m: None)                  # check, then run: one record, no second note
    assert len(job['sound_station']) == 2 and job['stations']['sound']['result'] == 'fixed'


def test_f1_numbers_already_on_bed_passes():
    d = SS.decide({'template': 'numbers', 'track': 'bed'})
    assert (d['rule'], d['action'], d['result']) == ('F1', 'keep', 'pass')


@pytest.mark.parametrize('key,val', [('full_trailer', {'file': 'x.mp4'}), ('voice_master', {'lead': 0.5}),
                                     ('narration', {'file': 'v.mp3'}), ('music_only', True)])
def test_f4_exempt_from_f1_and_f2(key, val):
    job = dict(TRAILER, template='numbers', **{key: val})
    assert SS.decide(job)['rule'] == 'F4'
    d = SS.decide(job, {'split': REFUSED, 'out_of_sync': 3})
    assert d['rule'] == 'F4' and d['action'] == 'keep'
    j = dict(job)
    SS.plan(j, log=lambda m: None)
    assert j['track'] == TRAILER['track']             # untouched


def test_other_jobs_untouched_before_render():
    d = SS.decide(dict(TRAILER))
    assert d['rule'] is None and d['action'] == 'keep'


# ------------------------------------------------------------------------------------------------ F2
def test_f2_keeps_the_ladder_for_other_cases():
    keep = lambda m: SS.decide(dict(TRAILER), m)['action'] == 'keep'
    assert keep({'split': {'applied': True, 'music_pct': 60.0}, 'out_of_sync': 2})
    assert keep({'split': {'applied': False, 'music_pct': 69.4,
                           'reason': 'music stem not clean (leftover 12.5% > 5.0%)'}, 'out_of_sync': 2})
    assert keep({'split': {'applied': False, 'reason': 'Cocktail Fork not installed here'}, 'out_of_sync': 2})
    assert keep({'split': REFUSED, 'out_of_sync': 0})   # every shot on the track's own seconds: its own sound
    assert SS.decide(dict(TRAILER, sfx_ok='measured: the stretch is score only'),
                     {'split': REFUSED, 'out_of_sync': 2})['action'] == 'keep'
    assert SS.decide(dict(TRAILER, track='bed'), {'split': REFUSED, 'out_of_sync': 2})['action'] == 'keep'


def test_f2_music_under_40_tries_one_stretch():
    d = SS.decide(dict(TRAILER), {'split': REFUSED, 'out_of_sync': 2})
    assert d['rule'] == 'F2' and d['action'] == 'try_stretch'
    leaky = {'applied': False, 'music_pct': 12.0, 'reason': 'music stem not clean (leftover 6.8% > 5.0%)'}
    assert SS.decide(dict(TRAILER), {'split': leaky, 'out_of_sync': 2})['action'] == 'try_stretch'


def test_f2_outcomes():
    st = {'start': 60.0, 'end': 75.0, 'score': 0.3}
    d = SS.decide(dict(TRAILER), {'split': REFUSED, 'out_of_sync': 2, 'stretch': st,
                                  'retry': {'applied': True, 'music_pct': 71.0}})
    assert (d['action'], d['result'], d['label']) == ('stretch', 'fixed', 'trailer')
    d = SS.decide(dict(TRAILER), {'split': REFUSED, 'out_of_sync': 2, 'stretch': st,
                                  'retry': {'applied': False, 'reason': 'music only 22% of the track (< 40.0%)'}})
    assert (d['action'], d['result'], d['label']) == ('bed-auto', 'fallback', 'bed-auto')
    d = SS.decide(dict(TRAILER), {'split': REFUSED, 'out_of_sync': 2, 'stretch': {'none': 'too short'}})
    assert (d['action'], d['label']) == ('bed-auto', 'bed-auto') and 'too short' in d['what']


def _tone_and_hits(sr=SS.SR_SCAN):
    import numpy as np
    rng = np.random.default_rng(1)
    t = np.arange(int(20 * sr)) / sr
    hits = 0.03 * rng.standard_normal(len(t))         # ambience under the hits
    for k in range(0, len(t), sr // 4):               # effects: noise bursts four times a second
        hits[k:k + sr // 20] += rng.standard_normal(min(sr // 20, len(t) - k))
    music = 0.3 * np.sin(2 * np.pi * 220 * t) + 0.2 * np.sin(2 * np.pi * 330 * t)
    return np.concatenate([hits, music]).astype('float32')


def test_pick_stretch_finds_the_music():
    a = _tone_and_hits()
    st = SS.pick_stretch(*SS.features(a), 8.0, (0.0, 8.0))
    assert not st.get('none') and st['start'] >= 20.0 and st['score'] < st['ref_score']


def test_pick_stretch_none():
    a = _tone_and_hits()
    assert SS.pick_stretch(*SS.features(a[:SS.SR_SCAN * 5]), 8.0, (0.0, 8.0)).get('none')
    import numpy as np
    music = _tone_and_hits()[20 * SS.SR_SCAN:]
    st = SS.pick_stretch(*SS.features(np.concatenate([music, music])), 8.0, (0.0, 8.0))
    assert st.get('none') and 'more music-led' in st['none']   # nothing reads better than the refused stretch


def test_after_split_bed_auto_and_label(monkeypatch, capsys):
    import sfxplan as SF
    import tracksplit as TS
    monkeypatch.setattr(SF, 'out_of_sync', lambda job, starts: [1, 2])
    monkeypatch.setattr(SS, '_dur', lambda p: 14.0)
    monkeypatch.setattr(SS, 'music_led_stretch', lambda p, length, ex: {'start': 50.0, 'end': 62.0, 'score': 0.2})
    monkeypatch.setattr(TS, 'apply', lambda job, *a: {'applied': False, 'reason': 'music only 30% of the track (< 40.0%)'})
    beds = []

    def bed(job, video, why):
        beds.append(why)
        job['track'], job['sound'] = 'bed', 'launch'
        print('render_job: sound: bed:launch (%s)' % why)
        return 'bed:launch'
    job = dict(TRAILER)
    rec = SS.after_split(job, 'v.mp4', [0, 3], 0.3, dict(REFUSED), '/u/', bed)
    out = capsys.readouterr().out.strip().splitlines()
    assert rec['fallback'] == 'bed-auto:launch' and beds and job['bed_auto']
    assert out[-1].startswith('render_job: sound: bed-auto:launch (station F2')
    assert job['stations']['sound']['result'] == 'fallback'
    import qc
    sound = out[-1][len('render_job: sound: '):]
    import serverpost as SP
    assert 'sound:bed-auto' in SP.labels_for(job, {}, {'sound': sound})          # F5: the label from the render
    assert qc.sound_of(job).startswith('bed-auto:')                              # and with no log, the job's mark


def test_after_split_stretch_applied(monkeypatch, capsys):
    import sfxplan as SF
    import tracksplit as TS
    monkeypatch.setattr(SF, 'out_of_sync', lambda job, starts: [1])
    monkeypatch.setattr(SS, '_dur', lambda p: 14.0)
    monkeypatch.setattr(SS, 'music_led_stretch', lambda p, length, ex: {'start': 50.0, 'end': 62.0, 'score': 0.2})
    seen = []
    monkeypatch.setattr(TS, 'apply', lambda job, *a: seen.append(job['track']) or {'applied': True, 'music_pct': 70.0})
    job = dict(TRAILER)
    rec = SS.after_split(job, 'v.mp4', [0, 3], 0.3, dict(REFUSED), '/u/', lambda *a: 'bed:x')
    assert seen == [['t.mp4', 50.0]] and rec['applied'] and job['track'] == ['t.mp4', 50.0]
    assert capsys.readouterr().out.strip().splitlines()[-1].startswith('render_job: sound: trailer (station F2')


def test_after_split_leaves_other_cases(monkeypatch):
    import sfxplan as SF
    monkeypatch.setattr(SF, 'out_of_sync', lambda job, starts: [])
    assert SS.after_split(dict(TRAILER), 'v.mp4', [0], 0.3, dict(REFUSED), '/u/', None) is None


# ------------------------------------------------------------------------------------------------ F3
def test_gain_for():
    assert SS.gain_for(-20.0, -10.0) == 6.0
    assert SS.gain_for(-10.0, -2.0) == -4.0
    assert SS.gain_for(-20.0, -3.0) == 2.0            # never past -1 dBTP


def _clip(path):
    # 6 s body: a quiet tone; then 2 s "end card": a louder tone at its own level
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'color=c=black:s=64x64:r=30:d=8',
                    '-f', 'lavfi', '-i', 'sine=frequency=440:sample_rate=48000:duration=6',
                    '-f', 'lavfi', '-i', 'sine=frequency=660:sample_rate=48000:duration=2',
                    '-filter_complex', '[1:a]volume=-26dB[b];[2:a]volume=-8dB[c];[b][c]concat=n=2:v=0:a=1,'
                    'aformat=channel_layouts=stereo[a]', '-map', '0:v', '-map', '[a]', '-c:v', 'libx264',
                    '-c:a', 'aac', '-b:a', '160k', '-shortest', path], check=True)


def _mean_db(path, ss, t):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-ss', str(ss), '-t', str(t), '-i', path, '-af', 'volumedetect',
                        '-f', 'null', '-'], capture_output=True, text=True)
    return float(r.stderr.split('mean_volume:')[1].split('dB')[0])


@pytest.mark.skipif(not shutil.which('ffmpeg'), reason='ffmpeg not installed')
def test_loudness_evens_the_body_and_leaves_the_card(tmp_path):
    v = str(tmp_path / 'r.mp4')
    _clip(v)
    card0 = _mean_db(v, 6.3, 1.4)
    job = {}
    rec = SS.loudness(job, v, log=lambda m: None)
    assert rec['result'] == 'fixed' and rec['gain_db'] > 5
    m = SS.measure(v, 6.0)
    assert abs(float(m['input_i']) - SS.LUFS) < 1.5 or float(m['input_tp']) > SS.TP_MAX - 0.6
    assert abs(_mean_db(v, 6.3, 1.4) - card0) < 0.5   # the end card and its jingle at their own level
    assert job['stations']['sound']['result'] == 'fixed'


def test_loudness_full_trailer_is_its_own():
    rec = SS.loudness({'full_trailer': {'file': 'x'}}, 'nope.mp4', log=lambda m: None)
    assert rec['result'] == 'pass' and 'own loudness' in rec['what']


# ------------------------------------------------------------------------------------------------ record, replay
def test_record_keeps_the_worst():
    job = {}
    SS.record(job, {'rule': 'F1', 'result': 'pass', 'what': 'numbers Reel on our bed'})
    SS.record(job, {'rule': 'F2', 'result': 'fallback', 'what': 'no stretch; our bed'})
    SS.record(job, {'rule': 'F3', 'result': 'fixed', 'what': 'gain +3 dB'})
    e = job['stations']['sound']
    assert e['result'] == 'fallback' and 'F1' in e['what'] and 'F3' in e['what'] and e['at']


def test_replay_published_numbers_and_unchanged():
    case = {'job': 'x', 'out': 'cards/2026-12/x-reel-v1.mp4'}
    r = SS.replay_case(case, dict(TRAILER, template='numbers'), {})
    assert r['rule'] == 'F1' and r['applies'] and not r['drops']
    r = SS.replay_case(case, dict(TRAILER), {})
    assert not r['applies'] and r['expect_met'] is None and r['sound_after'] == r['sound_before']


def test_replay_named_famitsu_november():
    p = os.path.join(SS.ROOT, 'jobs', 'done', 'famitsu-november-chart-ocarina-688k-gta-vi-249k.json')
    if not os.path.exists(p):
        pytest.skip('job not in this checkout')
    job = json.load(open(p, encoding='utf-8'))
    r = SS.replay_case({'case': 'Famitsu November sound', 'job': job['name'], 'reel': job['out']}, job, {})
    assert r['expect_met'] is True and r['action'] == 'bed'
