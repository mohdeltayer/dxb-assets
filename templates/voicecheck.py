"""The three checks before a voiced Reel is scheduled (Mohammad, 6 Dec 2026: "the voice is the master").

  voicecheck.py <final.mp4> <take.mp3> <job.json>

a. the take is in the final file whole: the take is found in the Reel's sound by cross-correlation, then every
   half-second window of the take lines up with the Reel at that same offset (an unbroken, unshifted, unstretched take),
   and the take's own length is what the Reel carries (within 0.05 s); no silence inside the voice that is not in the take
b. each caption appears within 0.3 s of its first spoken word: caption on-times are read from the picture (the caption
   band changes) and compared with the job's caption times plus the lead
c. the last word ends before the end card begins (end card = the last outro.CARD seconds of the file)
Prints VOICECHECK_JSON and exits 1 when any check fails. The fix is always the picture or the captions, never the audio.
"""
import json
import subprocess
import sys

import numpy as np

SR = 16000


def pcm(path, start=0.0, secs=None):
    cmd = ['ffmpeg', '-nostdin', '-v', 'error', '-ss', f'{start:.3f}', '-i', path] + (['-t', f'{secs:.3f}'] if secs else []) + \
          ['-vn', '-ac', '1', '-ar', str(SR), '-af', 'highpass=f=300,lowpass=f=3800', '-f', 'f32le', '-']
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


def caption_onsets(final, y0, y1, fps=20, end=None):
    """Times the caption band changes (a new caption drawn), from the picture."""
    cmd = ['ffmpeg', '-nostdin', '-v', 'error', '-i', final, '-t', f'{end:.3f}', '-vf',
           f'fps={fps},crop=iw:{y1 - y0}:0:{y0},scale=270:-1,format=gray', '-f', 'rawvideo', '-']
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    w = 270
    h = int(round((y1 - y0) * 270 / 1080))
    fr = np.frombuffer(raw, dtype=np.uint8)[: (len(raw) // (w * h)) * w * h].reshape(-1, h, w).astype(float)
    bright = (fr > 200).mean(axis=(1, 2))
    d = np.abs(np.diff((fr > 200).astype(float), axis=0)).mean(axis=(1, 2))
    return [round((i + 1) / fps, 2) for i in range(len(d)) if d[i] > 0.01 and (i == 0 or d[i - 1] <= 0.01)], bright


def main(final, take, jobp):
    job = json.load(open(jobp, encoding='utf-8'))
    vm = job.get('voice_master') or {}
    lead = float(vm.get('lead', 0.5))
    out = {'a': check_take(final, take, lead)}
    import outro
    card = float(getattr(outro, 'CARD', 2.0))
    body_end = dur(final) - card
    y0, y1 = 1225, 1375                    # the caption band above the fact and credit rows (measured on the first voiced Reel, 6 Dec)
    onsets, _ = caption_onsets(final, y0, y1, end=body_end)
    rows = []
    for a, b, text, *_ in job.get('captions') or []:
        want = lead + float(a)
        got = min(onsets, key=lambda t: abs(t - want)) if onsets else None
        rows.append({'caption': text.split('\n')[0], 'word_s': round(want, 2), 'shown_s': got,
                     'ok': got is not None and abs(got - want) <= 0.3})
    out['b'] = {'rows': rows, 'ok': all(r['ok'] for r in rows)}
    last = max(float(b) for b in [c[1] for c in job.get('captions') or [[0, 0]]])
    words_end = lead + float(vm.get('last_word_end', last - float(vm.get('tail', 1.0))))   # captions end on the tail
    out['c'] = {'last_word_end_s': round(words_end, 2), 'end_card_s': round(body_end, 2), 'ok': words_end < body_end}
    out['ok'] = all(out[k]['ok'] for k in 'abc')
    print('VOICECHECK_JSON: ' + json.dumps(out, ensure_ascii=False))
    return out['ok']


if __name__ == '__main__':
    sys.exit(0 if main(*sys.argv[1:4]) else 1)
