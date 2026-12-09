"""The three checks before a voiced Reel is scheduled (Mohammad, 6 Dec 2026: "the voice is the master").

  voicecheck.py <final.mp4> <take.mp3> <job.json>

a. the take is in the final file whole: the take is found in the Reel's sound by cross-correlation, then every
   half-second window of the take lines up with the Reel at that same offset (an unbroken, unshifted, unstretched take),
   and the take's own length is what the Reel carries (within 0.05 s); no silence inside the voice that is not in the take
b. each caption appears within 0.3 s of its first spoken word: caption on-times are read from the picture (the caption
   band changes) and compared with the job's caption times plus the lead
c. the last word ends before the end card begins (end card = the last outro.CARD seconds of the file)
d. (Mohammad, 7 Dec 2026) while he speaks everything else sits at least 18 dB under the voice: the take is fitted out of
   the Reel's sound at its measured offset and gain, and what is left is the music; the median gap over the speech
   frames under 15 dB fails
Since 7 Dec 2026 b reads the spoken words from the audio (the take's own word onsets, faster-whisper word starts moved
to the voice's onset after a pause; with no transcriber check b fails) placed at the take's
measured offset in the Reel, never the job's planned times, and the captions from the picture: the caption band's
stable runs, in order, one per caption. A caption that shows more than 0.3 s from its first spoken word, a count that
does not match, or a blank band over 0.3 s between two captions fails.
Prints VOICECHECK_JSON and exits 1 when any check fails. The fix is always the picture or the captions, never the audio.
"""
import json
import subprocess
import sys

import numpy as np

SR = 16000


def pcm(path, start=0.0, secs=None, highpass=True):
    cmd = ['ffmpeg', '-nostdin', '-v', 'error', '-ss', f'{start:.3f}', '-i', path] + (['-t', f'{secs:.3f}'] if secs else []) + \
          ['-vn', '-ac', '1', '-ar', str(SR)] + (['-af', 'highpass=f=300,lowpass=f=3800'] if highpass else []) + ['-f', 'f32le', '-']
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, dtype=np.float32)


def dur(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


def xcorr_offset(a, b):
    """Where b (the take) sits inside a (the Reel), in samples, by FFT cross-correlation."""
    n = 1 << (len(a) + len(b)).bit_length()
    c = np.fft.irfft(np.fft.rfft(a, n) * np.conj(np.fft.rfft(b, n)), n)
    return int(np.argmax(c[:len(a)]))


def check_take(final, take, lead):
    a, b = pcm(final), pcm(take)
    off = xcorr_offset(a, b) / SR
    win, bad = int(0.5 * SR), []
    for k in range(0, len(b) - win, win):
        seg = b[k:k + win]
        if np.sqrt(np.mean(seg ** 2)) < 0.01:      # a pause in the take itself
            continue
        o = int(off * SR) + k
        ref = a[max(0, o - 400):o + win + 400]
        c = np.correlate(ref, seg, 'valid')
        shift = (int(np.argmax(np.abs(c))) - 400) / SR if len(c) else 9
        if abs(shift) > 0.01:
            bad.append({'take_s': round(k / SR, 2), 'shift_s': round(shift, 3)})
    take_len = dur(take)
    return {'offset_s': round(off, 3), 'lead_s': lead, 'take_s': round(take_len, 3),
            'carried_s': round(min(take_len, dur(final) - off), 3), 'misaligned_windows': bad,
            'ok': abs(off - lead) <= 0.05 and not bad and abs(min(take_len, dur(final) - off) - take_len) <= 0.05}


def band_runs(final, y0, y1, fps=20, end=None, start=0.0):
    t0 = float(start)
    """[(start, end)] of the caption band's stable text runs, in order, from the picture: frames whose white-text mask
    barely changes from the frame before form a run; runs with no text are dropped; a run shorter than 0.25 s is a fade."""
    w = 270
    h = int(round((y1 - y0) * 270 / 1080))
    cmd = ['ffmpeg', '-nostdin', '-v', 'error', '-ss', f'{t0:.3f}', '-i', final, '-t', f'{end - t0:.3f}', '-vf',
           f'fps={fps},crop=iw:{y1 - y0}:0:{y0},scale={w}:{h},format=gray', '-f', 'rawvideo', '-']   # the size given:
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout              # -1 rounded it differently
    fr = np.frombuffer(raw, dtype=np.uint8)[: (len(raw) // (w * h)) * w * h].reshape(-1, h, w)
    m = (fr > 215)
    ink = m.mean(axis=(1, 2))
    runs, start = [], None
    for i in range(len(m)):
        same = i > 0 and np.logical_xor(m[i], m[i - 1]).mean() < 0.004
        if start is None:
            start = i
        elif not same:
            runs.append((start, i))
            start = i
    if start is not None:
        runs.append((start, len(m)))
    def alike(i, j):                             # the same caption: the text masks overlap (fades and the picture
        u = np.logical_or(m[i], m[j]).sum()      # behind change the edges, not the words)
        return u == 0 or np.logical_and(m[i], m[j]).sum() / u > 0.6
    out = []
    for a, b in runs:
        if b - a < 0.25 * fps or ink[a:b].mean() < 0.002:
            continue
        mid = (a + b) // 2
        if out and alike(mid, out[-1][2]):
            out[-1] = (out[-1][0], b, out[-1][2])   # the same caption after a flicker or a fade
            continue
        out.append((a, b, mid))
    g = fr > 120                                 # a caption counts as shown once half its letters are up, fades
    shown = []                                   # included (the white mask above only finds the settled frames)
    def present(M):
        tot = max(1, int(M.sum()))
        return lambda i: np.logical_and(g[i], M).sum() / tot if M.any() else 1.0
    for k, (a, b, mid) in enumerate(out):
        lo = out[k - 1][2] if k else 0
        hi = out[k + 1][2] if k + 1 < len(out) else len(m) - 1
        # only the letters this caption does not share with its neighbour count (a short right-aligned line sits where
        # the longer line before it was; Fire Emblem «يضيف Anna» read as shown 1.3 s early, 7 Dec 2026)
        pin = present(np.logical_and(m[mid], ~(g[lo] if k else np.zeros_like(m[mid]))))
        pout = present(np.logical_and(m[mid], ~(g[hi] if k + 1 < len(out) else np.zeros_like(m[mid]))))
        i0 = next((i for i in range(lo, mid + 1) if pin(i) >= 0.5), a)
        i1 = next((i for i in range(hi, mid - 1, -1) if pout(i) >= 0.5), b - 1)
        shown.append([i0, i1 + 1])
    for k in range(len(shown) - 1):              # a caption is up until the next one shows
        shown[k][1] = min(shown[k][1], shown[k + 1][0])
    return [(round(t0 + a / fps, 2), round(t0 + b / fps, 2)) for a, b in shown], ink


def spoken_onsets(take, job):
    """The first word of each caption phrase, in take seconds, read from the take's own audio."""
    import narrate as N
    n = job.get('narration') or {}
    phrases = [c[2] for c in job.get('captions') or []] or [str(p) for p in n.get('phrases') or []]
    words = N.heard(take)
    src = 'audio (transcriber + voice onset)'
    if not words:                                # never an estimate (Mohammad, 7 Dec 2026): no transcriber, no pass
        return None, 'no word times from the audio (transcriber missing): check b fails'
    times, _ = N.phrase_times(phrases, take, None, heard_words=words, vscript=N.voice_script(job))
    return [a for a, _ in times], src


def music_gap(final, take, offset):
    """(voice dB, music dB, median gap dB, share of speech frames under 15 dB) while he speaks: the take is fitted out
    of the Reel's sound at its offset (least squares gain), the rest is the music."""
    a, b = pcm(final, highpass=False), pcm(take, highpass=False)
    o = int(round(offset * SR))
    seg = a[o:o + len(b)].astype(np.float64)
    b = b[:len(seg)].astype(np.float64)
    g = float(np.dot(seg, b) / max(1e-9, np.dot(b, b)))
    r = seg - g * b
    h = int(0.05 * SR)
    env = lambda x: 20 * np.log10(np.sqrt(np.convolve(x ** 2, np.ones(h) / h, 'same'))[::h] + 1e-9)
    ve, me = env(g * b), env(r)
    sp = ve > ve.max() - 30                      # the frames where he speaks
    gap = ve[sp] - me[sp]
    return (round(float(np.median(ve[sp])), 1), round(float(np.median(me[sp])), 1), round(float(np.median(gap)), 1),
            round(float((gap < 15).mean()), 2))


def main(final, take, jobp):
    job = json.load(open(jobp, encoding='utf-8'))
    vm = job.get('voice_master') or {}
    lead = float(vm.get('lead', 0.5)) + float(vm.get('cover_s', 0.0))   # the cover sits ahead of the body (7 Dec 2026)
    out = {'a': check_take(final, take, lead)}
    off = out['a']['offset_s']
    import outro
    card = float(getattr(outro, 'CARD', 2.0))
    body_end = dur(final) - card
    y0, y1 = int(vm.get('band_y0', 1280)), int(vm.get('band_y1', 1450))   # the caption rows under the trailer (7 Dec 2026)
    runs, _ = band_runs(final, y0, y1, end=body_end, start=float(vm.get('cover_s', 0.0)))   # the cover's hook is not a caption
    words, src = spoken_onsets(take, job)
    caps = job.get('captions') or []
    rows = []
    for k, c in enumerate(caps):
        want = round(off + words[k], 2) if words else None
        got = runs[k] if k < len(runs) else None
        rows.append({'caption': c[2].split('\n')[0], 'spoken_s': want, 'shown_s': got[0] if got else None,
                     'until_s': got[1] if got else None,
                     'delta_s': round(got[0] - want, 2) if got and want is not None else None,
                     'ok': bool(got and want is not None and abs(got[0] - want) <= 0.3)})
    gaps = [round(runs[k + 1][0] - runs[k][1], 2) for k in range(min(len(runs), len(caps)) - 1)]
    out['b'] = {'words_from': src, 'captions': len(caps), 'shown': len(runs), 'rows': rows,
                'blank_between_s': gaps, 'ok': bool(words) and len(runs) == len(caps) and all(r['ok'] for r in rows)
                and all(g <= 0.3 for g in gaps)}
    last = max([float(c[1]) for c in caps] or [0.0])
    words_end = lead + float(vm.get('last_word_end', last - float(vm.get('tail', 1.0))))
    out['c'] = {'last_word_end_s': round(words_end, 2), 'end_card_s': round(body_end, 2), 'ok': words_end < body_end}
    v, m, g, low = music_gap(final, take, off)
    out['d'] = {'voice_db': v, 'music_db': m, 'gap_db': g, 'share_under_15': low, 'ok': g >= 15.0}
    out['ok'] = all(out[k]['ok'] for k in 'abcd')
    print('VOICECHECK_JSON: ' + json.dumps(out, ensure_ascii=False))
    return out['ok']


if __name__ == '__main__':
    sys.exit(0 if main(*sys.argv[1:4]) else 1)
