"""Station F, sound (Mohammad, 11 Dec 2026, Weekend rollout Block 1, F1 to F5).

The factory line's sound station: a Reel's sound fits its kind, never ships a trailer's effects under other moments'
shots, and plays at one loudness. It fixes what it finds and hands the job on; nothing here refuses a Reel, and the
four hard stops are unchanged.

F1. Charts, sales and numbers Reels always take our bed (`numbers_reel`): a trailer track in such a job is ignored
    (job "track" becomes "bed", "bed_reason" says why). Before the render, in render_job.run and render_job.check.
F2. When the audio split does not apply because the music is under 40% of the track stretch (tracksplit.MUSIC_MIN)
    and the trailer track runs under shots from other moments (sfxplan.out_of_sync), the trailer's mix is not shipped:
    one try on a music-led stretch of the same trailer (`music_led_stretch` reads the file's own audio for the window
    of the Reel's length that sounds least like effects; tracksplit runs once on it), then our bed, labelled
    sound:bed-auto (the render log's last line reads "render_job: sound: bed-auto:<flavour> (<why>)"). This takes the
    place of the sound ladder's steps b and c for that case only; every other case keeps the ladder as it was.
F3. Loudness evened to one standard on every Reel (`loudness`): one plain gain toward -14 LUFS (fulltrailer.LUFS),
    never past a -1 dBTP true peak, on the body only; the end card and its jingle (the last outro.CARD seconds) are
    untouched. Runs once the sound is final (after the split, the opener, the voice) on render_job.run, famitsu and
    breaking; the full-trailer lane already has its own pass to the same standard.
F4. Jobs marked full_trailer, voiced (voice_master, narration, voice_open) or music_only are exempt from F1 and F2 and
    keep their own rules (F3 still evens their loudness, except the full trailer, which has its own pass).
F5. The sound label comes from the render: qc.json "sound" is the render log's last "render_job: sound:" line
    (qc.sound_of), and serverpost.labels_for reads qc.json, never the job. With the station on, a qc.json with no sound
    falls back to the render-times entry's sound before the old default.

`decide(job, measured)` is the station's decision as a pure function (job + measured music share + stretch info ->
decision), replayed without media by `replay_case` (ops/replay/run.py sound). The render-side helpers (`plan`,
`after_split`, `loudness`) call it and record every outcome through templates/stations.py ("pass", "fixed: what",
"fallback: why", with the time) into job["stations"]["sound"].

Switch: ops/cadence.json "stations": {"sound": false}. Off, nothing here runs and the render is main's.
"""
import copy
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import stations as ST  # noqa: E402

STATION = 'sound'
MUSIC_MIN = 40.0               # tracksplit.MUSIC_MIN: % of the track stretch that must be music for the split
LUFS = -14.0                   # fulltrailer.LUFS: the one standard
TP_MAX = -1.0                  # true peak ceiling, dBTP
GAIN_MIN = 0.3                 # dB: a smaller correction is left alone (no re-encode for nothing)
CARD = 2.0                     # outro.CARD: the end card and its jingle, never touched
NUMBER_TEMPLATES = {'numbers', 'sales', 'chart', 'charts', 'sales_full', 'sales_reel', 'famitsu', 'famitsu_weekly'}
NUMBER_KINDS = {'numbers', 'sales', 'chart', 'charts', 'famitsu'}
ORDER = {'pass': 0, 'fixed': 1, 'fallback': 2}
SR_SCAN = 16000                # the stretch finder reads the trailer at 16 kHz mono
FRAME, HOP = 1024, 512
STEP_S = 0.5                   # candidate windows every half second
OVERLAP_MAX = 0.5              # a candidate may share at most half its length with the refused stretch
BETTER = 0.9                   # and must read at least 10% more music-led than it


def enabled(cadence=None):
    return ST.enabled(STATION, cadence)


# ------------------------------------------------------------------------------------------------------ the decision
def exempt(job):
    """F4: the jobs that keep their own sound rules; the reason, or ''."""
    if job.get('full_trailer'):
        return 'full trailer: its own sound'
    if job.get('voice_master') or job.get('narration') or job.get('voice_open'):
        return 'voiced: the voice is master'
    if job.get('music_only'):
        return 'music_only: its own rule (the music stem or the ladder)'
    return ''


def numbers_reel(job):
    """F1: a charts, sales or numbers Reel (the template, the story class, the Famitsu kind, or the news kind)."""
    t = str(job.get('template') or '').lower()
    return (t in NUMBER_TEMPLATES or str(job.get('story_class') or '').lower() == 'numbers'
            or job.get('kind') == 'famitsu' or str(job.get('kind_news') or '').lower() in NUMBER_KINDS)


def trailer_track(job):
    tr = job.get('track')
    return isinstance(tr, (list, tuple)) and len(tr) >= 2 and isinstance(tr[0], str) and tr[0] != 'bed'


def _music_pct(split):
    """The measured music share of a refused split: its own figure, else the step a record the ladder kept."""
    for r in (split or {}, (split or {}).get('step_a') or {}):
        v = r.get('music_pct')
        if isinstance(v, (int, float)):
            return float(v)
    m = re.search(r'music only ([\d.]+)%', str((split or {}).get('reason') or ''))
    return float(m.group(1)) if m else None


def decide(job, measured=None):
    """The station's decision, pure: no file, no clock, no network.

    measured (None before the render): {"split": tracksplit's record of the first try (applied, music_pct, reason),
    "out_of_sync": the number of footage shots off the track's own seconds, "stretch": the music-led candidate
    ({"start", "end", "score", "ref_score"}) or {"none": why}, "retry": tracksplit's record of the one try on it}.
    Returns {"rule": "F1"|"F2"|"F4"|None, "action": "keep"|"bed"|"try_stretch"|"stretch"|"bed-auto", "result":
    "pass"|"fixed"|"fallback", "what": str, "label": the sound label it leads to or None (unchanged)}."""
    out = lambda rule, action, result, what, label=None: {'rule': rule, 'action': action, 'result': result,
                                                          'what': what, 'label': label}
    ex = exempt(job)
    if ex:
        return out('F4', 'keep', 'pass', 'exempt, ' + ex)
    if numbers_reel(job):
        if trailer_track(job):
            return out('F1', 'bed', 'fixed', 'numbers Reel: our bed, the trailer track %s ignored' % job['track'][0], 'bed')
        return out('F1', 'keep', 'pass', 'numbers Reel on our bed', 'bed')
    if measured is None:
        return out(None, 'keep', 'pass', '')
    split = measured.get('split') or {}
    if not trailer_track(job) or split.get('applied'):
        return out(None, 'keep', 'pass', '')
    music = _music_pct(split)
    if music is None or music >= MUSIC_MIN:
        return out(None, 'keep', 'pass', '')              # refused for another reason: the ladder as it was
    oos = int(measured.get('out_of_sync') or 0)
    if oos <= 0:
        return out(None, 'keep', 'pass', 'music %.1f%% but every shot on the track\'s own seconds' % music)
    if job.get('sfx_ok') and len(str(job['sfx_ok']).strip()) >= 10:
        return out(None, 'keep', 'pass', 'sfx_ok: %s' % str(job['sfx_ok'])[:80])
    head = 'music %.1f%% of the track (< %.0f%%) under %d shot(s) from other moments' % (music, MUSIC_MIN, oos)
    st, retry = measured.get('stretch'), measured.get('retry')
    if isinstance(st, dict) and st.get('none'):
        return out('F2', 'bed-auto', 'fallback', '%s; no music-led stretch: %s; our bed' % (head, st['none']), 'bed-auto')
    if isinstance(retry, dict) and isinstance(st, dict):
        at = '%.1f s' % float(st.get('start', 0.0))
        if retry.get('applied'):
            return out('F2', 'stretch', 'fixed', '%s; music-led stretch at %s (music %s%%)' % (head, at, retry.get('music_pct')),
                       'trailer')
        return out('F2', 'bed-auto', 'fallback', '%s; the stretch at %s refused (%s); our bed'
                   % (head, at, retry.get('reason') or 'not applied'), 'bed-auto')
    return out('F2', 'try_stretch', 'fixed', head + '; one try on a music-led stretch, then our bed', 'trailer|bed-auto')


# ------------------------------------------------------------------------------------------------------ the record
def record(job, d):
    """One combined entry per render: the worst result, every rule's note; the job's "stations" via stations.stamp."""
    if not d or (d.get('result') == 'pass' and not d.get('what') and job.get('sound_station')):
        return job
    notes = job.setdefault('sound_station', [])
    note = {k: d[k] for k in ('rule', 'result', 'what') if d.get(k) is not None}
    if note in notes:                                  # the same step twice (check, then run): one note
        return job
    notes.append(note)
    worst = max((n.get('result', 'pass') for n in notes), key=lambda r: ORDER.get(r, 0))
    what = '; '.join(('%s %s' % (n['rule'], n['what'])) if n.get('rule') else n['what'] for n in notes if n.get('what'))
    ST.stamp(job, STATION, worst, what)
    return job


# ------------------------------------------------------------------------------------------------------ F1 (render side)
def plan(job, log=print):
    """Before the render: F4 and F1. Mutates the job (track to our bed for a numbers Reel); returns the decision."""
    d = decide(job)
    if d['action'] == 'bed':
        job['track_ignored'] = job['track']
        job['track'] = 'bed'
        job['bed_reason'] = 'numbers Reel: our bed, the trailer track ignored (station F1)'
        job.pop('track_from_first_shot', None)
        log('render_job: sound station F1: %s' % d['what'])
    record(job, d)
    return d


# ------------------------------------------------------------------------------------------------------ F2 (render side)
def features(a, sr=SR_SCAN):
    """Per frame (FRAME/HOP at sr): rms, normalised spectral flux and spectral flatness of a mono float array. Effects
    (hits, blasts, whooshes) read as high flux, noise-like flatness and a jumpy level; a score reads as steady and
    tonal. Pure numpy."""
    import numpy as np
    a = np.asarray(a, dtype=np.float32)
    if a.size < FRAME:
        return np.zeros(0), np.zeros(0), np.zeros(0)
    n = 1 + (a.size - FRAME) // HOP
    idx = np.arange(FRAME)[None, :] + HOP * np.arange(n)[:, None]
    fr = a[idx] * np.hanning(FRAME).astype(np.float32)[None, :]
    mag = np.abs(np.fft.rfft(fr, axis=1)) + 1e-9
    rms = np.sqrt(np.mean(fr ** 2, axis=1))
    diff = np.maximum(0.0, np.diff(mag, axis=0, prepend=mag[:1]))
    flux = diff.sum(axis=1) / mag.sum(axis=1)
    flat = np.exp(np.mean(np.log(mag), axis=1)) / np.mean(mag, axis=1)
    return rms, flux, flat


def window_score(rms, flux, flat, i0, i1):
    """Lower reads more music-led; None for a window that is mostly silent."""
    import numpy as np
    r = rms[i0:i1]
    if r.size == 0:
        return None
    ref = float(rms.max()) or 1e-9
    quiet = float(np.mean(r < ref * 10 ** (-40 / 20)))
    if quiet > 0.3:
        return None
    cv = float(np.std(r) / (np.mean(r) + 1e-9))
    return float(np.mean(flux[i0:i1]) + np.mean(flat[i0:i1]) + 0.5 * cv)


def pick_stretch(rms, flux, flat, length, exclude, sr=SR_SCAN):
    """The window of `length` seconds that reads most music-led, away from the refused stretch `exclude` (start, end).
    Returns {"start", "end", "score", "ref_score"} or {"none": why}. Pure."""
    fps = sr / HOP
    nwin = int(round(length * fps))
    total = len(rms) / fps
    if nwin <= 0 or len(rms) < nwin:
        return {'none': 'the trailer (%.1f s) is shorter than the Reel body (%.1f s)' % (total, length)}
    ex0, ex1 = exclude
    ref = window_score(rms, flux, flat, int(ex0 * fps), int(ex0 * fps) + nwin)
    best = None
    t = 0.0
    while t + length <= total + 1e-6:
        shared = max(0.0, min(t + length, ex1) - max(t, ex0))
        if shared <= OVERLAP_MAX * length:
            s = window_score(rms, flux, flat, int(t * fps), int(t * fps) + nwin)
            if s is not None and (best is None or s < best[0]):
                best = (s, t)
        t += STEP_S
    if best is None:
        return {'none': 'no other stretch of the Reel\'s length with sound in it'}
    if ref is not None and best[0] > ref * BETTER:
        return {'none': 'no stretch reads more music-led than the refused one (%.3f against %.3f)' % (best[0], ref)}
    return {'start': round(best[1], 2), 'end': round(best[1] + length, 2), 'score': round(best[0], 4),
            'ref_score': None if ref is None else round(ref, 4)}


def music_led_stretch(path, length, exclude):
    """Read the trailer's audio (ffmpeg, 16 kHz mono) and pick the music-led candidate."""
    import numpy as np
    try:
        raw = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-i', path, '-vn', '-ac', '1', '-ar', str(SR_SCAN),
                              '-f', 'f32le', '-'], capture_output=True, check=True, timeout=60).stdout
    except (OSError, subprocess.SubprocessError) as e:
        return {'none': 'the trailer\'s audio could not be read (%s)' % type(e).__name__}
    a = np.frombuffer(raw, dtype=np.float32)
    if not a.size:
        return {'none': 'the trailer has no sound'}
    return pick_stretch(*features(a), length, exclude)


def _dur(path):
    try:
        r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path],
                           capture_output=True, text=True, timeout=30)
        return float(r.stdout.strip())
    except (OSError, subprocess.SubprocessError, ValueError):
        return 0.0


def after_split(job, video, starts, xf, rec, uploads, bed_fn, ladder=None, log=print, budget_s=120):
    """F2 after the first audio split. Returns the record that replaces the split's (and the ladder's), or None when
    the station leaves the case to the existing path."""
    import sfxplan as SF
    import tracksplit as TS
    oos = len(SF.out_of_sync(job, starts)) if trailer_track(job) and not rec.get('applied') else 0
    d = decide(job, {'split': rec, 'out_of_sync': oos})
    if d['action'] != 'try_stretch':
        if d['rule'] not in ('F1', 'F4') and d['what']:
            record(job, d)
        return None
    body = max(0.5, _dur(video) - CARD)
    f, s0 = job['track'][0], float(job['track'][1])
    st = music_led_stretch(uploads + f, body, (s0, s0 + body))
    retry = None
    if not st.get('none'):
        j2 = dict(job, track=[f, st['start']] + list(job['track'][2:]))
        keep = TS.TIMEOUT
        TS.TIMEOUT = min(keep, budget_s)               # one try, inside the station's budget
        try:
            retry = TS.apply(j2, video, starts, xf, uploads)
        finally:
            TS.TIMEOUT = keep
        log('render_job: sound station F2: stretch %.2f to %.2f s of %s: %s' % (
            st['start'], st['end'], f, 'applied' if retry.get('applied') else 'not applied (%s)' % retry.get('reason')))
    d = decide(job, {'split': rec, 'out_of_sync': oos, 'stretch': st, 'retry': retry})
    record(job, d)
    if ladder:
        ladder('sound', 'reel', 'f2', d['what'])
    if d['action'] == 'stretch':
        job['track'] = [f, st['start']] + list(job['track'][2:])
        log('render_job: sound: trailer (station F2: %s)' % d['what'])
        return dict(retry, station='F2', step_a=rec, stretch=st)
    pick = bed_fn(job, video, 'trailer sound refused: ' + d['what'])
    flavour = str(pick).split(':', 1)[-1]
    job['bed_auto'] = True
    log('render_job: sound: bed-auto:%s (station F2: %s)' % (flavour, d['what']))
    return dict(rec, station='F2', ladder='bed-auto', fallback='bed-auto:' + flavour, stretch=st,
                **({'retry': retry} if retry else {}))


# ------------------------------------------------------------------------------------------------------ F3
def gain_for(i, tp):
    """One plain gain toward LUFS, never past the true-peak ceiling. Pure."""
    return round(min(LUFS - float(i), TP_MAX - float(tp)), 2)


def measure(path, end):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostdin', '-t', '%.3f' % end, '-i', path, '-vn', '-af',
                        'loudnorm=I=%s:TP=%s:LRA=20:print_format=json' % (LUFS, TP_MAX), '-f', 'null', '-'],
                       capture_output=True, text=True, timeout=120)
    return json.loads(r.stderr[r.stderr.rindex('{'):r.stderr.rindex('}') + 1])


def loudness(job, video, log=print):
    """F3: the body evened to LUFS with one plain gain, the end card (last CARD seconds) untouched. Returns a record."""
    if job.get('full_trailer'):
        d = {'rule': 'F3', 'result': 'pass', 'what': 'full trailer: its own loudness pass at %s LUFS' % LUFS}
        record(job, d)
        return d
    total = _dur(video)
    body = total - CARD
    if body <= 0.5:
        d = {'rule': 'F3', 'result': 'pass', 'what': 'no body to even'}
        record(job, d)
        return d
    try:
        m = measure(video, body)
        i, tp = float(m['input_i']), float(m['input_tp'])
    except (OSError, subprocess.SubprocessError, ValueError, KeyError) as e:
        d = {'rule': 'F3', 'result': 'pass', 'what': 'loudness not measured (%s); the sound as rendered' % type(e).__name__}
        record(job, d)
        return d
    if i != i or i < -70:                              # nan or silence
        d = {'rule': 'F3', 'result': 'pass', 'what': 'no sound to even'}
        record(job, d)
        return d
    g = gain_for(i, tp)
    rec = {'rule': 'F3', 'input_i': i, 'input_tp': tp, 'gain_db': g, 'target': LUFS, 'card_untouched_from': round(body, 3)}
    if abs(g) < GAIN_MIN:
        rec.update(result='pass', what='body %.1f LUFS, within %.1f dB of %s' % (i, GAIN_MIN, LUFS))
        record(job, rec)
        return rec
    tmp = os.path.splitext(video)[0] + '-loud.mp4'
    subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', video, '-map', '0:v', '-map', '0:a',
                    '-c:v', 'copy', '-af', "volume=%.2fdB:enable='lt(t,%.3f)'" % (g, body),
                    '-c:a', 'aac', '-b:a', '160k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart', tmp],
                   check=True, timeout=300)
    os.replace(tmp, video)
    rec.update(result='fixed', what='body %.1f LUFS, %.1f dBTP: one gain of %+.2f dB toward %s LUFS (end card untouched)'
               % (i, tp, g, LUFS))
    record(job, rec)
    log('render_job: sound station F3: ' + rec['what'])
    return rec


# ------------------------------------------------------------------------------------------------------ F5
def rendered_sound(out):
    """The sound the render-times entry of this Reel carries (written from the render log at commit), or None."""
    try:
        led = json.load(open(os.path.join(HERE, 'assets', 'render-times.json'), encoding='utf-8'))
    except (OSError, ValueError):
        return None
    name = os.path.basename(str(out or ''))
    for e in reversed(led):
        if isinstance(e, dict) and e.get('name') == name and isinstance(e.get('sound'), str):
            return e['sound']
    return None


def label_of(sound):
    """The Publer sound label word of a rendered sound string, the way serverpost.labels_for cuts it."""
    return (re.split(r'[:\s(]', str(sound or '').strip()) or [''])[0] or None


# ------------------------------------------------------------------------------------------------------ replay
_TIMES = {}


def _times_entry(name):
    if not _TIMES:
        try:
            for e in json.load(open(os.path.join(HERE, 'assets', 'render-times.json'), encoding='utf-8')):
                if isinstance(e, dict) and e.get('name'):
                    _TIMES[e['name']] = e
        except (OSError, ValueError):
            _TIMES['_'] = {}
    return _TIMES.get(name) or {}


def measured_from_render(job, entry):
    """What the render measured, from its render-times entry: the first split's record and whether the trailer track
    ran under other moments (the ladder ran only when sfxplan.guard found such shots)."""
    a = entry.get('audio_split') or {}
    if not a:
        return None
    split = dict(a.get('step_a') or a)
    if a.get('ladder') or a.get('fallback'):
        split['applied'] = False
        split.setdefault('music_pct', a.get('music_pct'))
        m = re.search(r'under (\d+) shot', str(entry.get('sound') or ''))
        oos = int(m.group(1)) if m else 1           # the guard's own count when the log kept it
    else:
        oos = 0
    return {'split': split, 'out_of_sync': oos}


def _sound_after(before, d):
    """The sound the station leads to, from the rendered one (labels only: offline there is no audio)."""
    if d['rule'] == 'F1':
        return before if label_of(before) == 'bed' and d['action'] != 'bed' else 'bed:stats (numbers Reel: our bed, station F1)'
    if d['rule'] == 'F2':
        return {'try_stretch': 'trailer|bed-auto', 'stretch': 'trailer', 'bed-auto': 'bed-auto'}.get(d['action'], before)
    return before


def replay_case(case, job, story):
    """ops/replay/run.py: the station's decision on the job as rendered, from the render's own measures. drops is
    always False: the sound station never stops a Reel. A published Reel outside F1 and F2 must keep its sound."""
    if not job:
        return {'result': 'pass', 'what': 'no job file', 'expect_met': None, 'applies': False, 'drops': False}
    name = os.path.basename(str(case.get('out') or case.get('reel') or job.get('out') or ''))
    entry = _times_entry(name)
    before = entry.get('sound')
    j = copy.deepcopy(job)
    d0 = decide(j)
    d = d0 if d0['rule'] in ('F1', 'F4') else decide(j, measured_from_render(j, entry))
    after = _sound_after(before, d)
    applies = d['rule'] in ('F1', 'F2')
    result = d['result'] if applies else 'pass'
    what = '%s%s | rendered %s -> %s' % ((d['rule'] + ' ') if d['rule'] else '', d['what'] or d['action'],
                                       label_of(before) or 'unknown', label_of(after) or 'unknown')
    met = None
    if case.get('case'):
        met, why = named_expect(case, job, d, before)
        what += ' | ' + why
    elif not applies and after != before:              # outside F1 and F2 the sound must not change
        met = False
    return {'result': result, 'what': what[:900], 'expect_met': met, 'applies': applies or bool(case.get('case')),
            'drops': False, 'rule': d['rule'], 'action': d['action'], 'sound_before': before, 'sound_after': after}


NAMED_EXPECT = {
    'Famitsu November sound': {'rule': 'F1', 'action': 'bed'},
    'KOTOR leaked trailer v1': {'rule': 'F5'},
}


def named_expect(case, job, d, before):
    """(met, why) for a named case: the expected rule and action (case "expect_rule" / "expect_action", or
    NAMED_EXPECT), and for KOTOR v1 the label from the render (F5) plus the full-trailer job untouched (F4)."""
    exp = dict(NAMED_EXPECT.get(case.get('case'), {}))
    if case.get('expect_rule') is not None or 'expect_rule' in case:
        exp['rule'] = case.get('expect_rule')
    if case.get('expect_action'):
        exp['action'] = case['expect_action']
    if exp.get('rule') == 'F5':
        import serverpost as SP
        lab = [x for x in SP.labels_for(job, {}, {'sound': before}) if x.startswith('sound:')]
        now = {}
        try:
            now = json.load(open(os.path.join(ROOT, 'jobs', 'done', case['job'] + '.json'), encoding='utf-8'))
        except (OSError, ValueError, KeyError, TypeError):
            pass
        ft = decide(now) if now.get('full_trailer') else None
        ok = lab == ['sound:' + label_of(before)] and label_of(before) != 'trailer' and \
            (ft is None or (ft['rule'] == 'F4' and ft['action'] == 'keep'))
        return ok, 'label %s from the rendered sound %r (F5)%s' % (
            lab, before, '; the full-trailer job is exempt (F4)' if ft else '')
    ok = (exp.get('rule', d['rule']) == d['rule']) and (exp.get('action', d['action']) == d['action'])
    return ok, 'expected %s %s, got %s %s' % (exp.get('rule'), exp.get('action', ''), d['rule'], d['action'])


if __name__ == '__main__':                     # station_sound.py <job.json>: the decision before the render
    j = json.load(open(sys.argv[1], encoding='utf-8'))
    print(json.dumps(decide(j), ensure_ascii=False))
