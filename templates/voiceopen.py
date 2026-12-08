"""Mohammad's voice as the opening sound (Mohammad, 5 Dec 2026, D: "I am recording short voiced news clips. Prepare
the Reel templates to take my voice track as the opening sound, in place of the jingle, with the trailer's sound
lowered under it while I speak. No change until I send the first recording").

A job opts in with `"voice_open"`: a file name in uploads (fetched like footage, an item with `"kind": "voice"`), a
repo path (`live/voice/...`), or {"file": ..., "duck_db": 18, "gain_db": 0}. Then:
  - the opening card plays silence where the jingle was (opener.build reads `voice_open`);
  - after the opener is joined, the voice is laid from 0 s over the whole Reel, and the Reel's own sound (the trailer,
    or our bed) is pressed down under it by `duck_db` while he speaks (a sidechain compressor keyed on the voice) and
    comes back in the pauses; the picture is copied, never re-encoded.
A job without the key renders exactly as before. A voice file that is missing or fails to mix leaves the Reel as it
was rendered and says so (never a hold). The voice is processed first with templates/voice.py (notes/voice-guide.md).
"""
import json
import os
import shutil
import subprocess
import tempfile

DUCK_DB = 18.0


def spec(job, uploads, root):
    """(path, duck_db, gain_db) of the job's voice, or None."""
    v = job.get('voice_open')
    if not v:
        return None
    d = v if isinstance(v, dict) else {'file': v}
    f = str(d.get('file') or '')
    for p in (os.path.join(uploads, f), os.path.join(root, f), f):
        if f and os.path.isfile(p):
            return (p, float(d.get('duck_db', DUCK_DB)), float(d.get('gain_db', 0.0)), str(d.get('mode') or 'span'),
                    float(d.get('offset', 0.0)))
    print(f'voiceopen: voice file {f!r} not found; the Reel keeps its own opening sound', flush=True)
    return None


def _dur(p):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


RAMP = 0.6        # seconds the music takes to go down before the first sentence and back up after the last


def speech_span(voice):
    """(first speech start, last speech end) in the voice file, from ffmpeg silencedetect; None when it cannot tell."""
    r = subprocess.run(['ffmpeg', '-nostdin', '-i', voice, '-af', 'silencedetect=n=-40dB:d=0.3', '-f', 'null', '-'],
                       capture_output=True, text=True)
    import re
    starts = [float(x) for x in re.findall(r'silence_start: ([0-9.]+)', r.stderr)]
    ends = [float(x) for x in re.findall(r'silence_end: ([0-9.]+)', r.stderr)]
    dur = _dur(voice)
    a = ends[0] if starts and starts[0] < 0.05 and ends else 0.0
    b = starts[-1] if starts and (not ends or starts[-1] > ends[-1]) else dur
    return (a, b) if b > a else None


PAUSE_UP = 1.0     # narrated Reels (Mohammad, 7 Dec 2026): the music comes back up only in a pause longer than this
SPEECH_GAP = 23.0  # aimed this far under the voice while he speaks; the measured gap lands about 2 dB lower (the rule
#                    is 18 dB; voicecheck fails under 15)
SPEECH_RAMP = 0.25


def speech_runs(voice, pause=PAUSE_UP):
    """[(start, end)] of the voice's speech, joined across pauses shorter than `pause` seconds (silencedetect -40 dB)."""
    import re
    r = subprocess.run(['ffmpeg', '-nostdin', '-i', voice, '-af', f'silencedetect=n=-40dB:d={pause}', '-f', 'null', '-'],
                       capture_output=True, text=True)
    starts = [float(x) for x in re.findall(r'silence_start: ([0-9.]+)', r.stderr)]
    ends = [float(x) for x in re.findall(r'silence_end: ([0-9.]+)', r.stderr)]
    dur = _dur(voice)
    sil = list(zip(starts, ends + [dur] * (len(starts) - len(ends))))
    runs, t = [], 0.0
    for a, b in sil:
        if a > t + 0.05:
            runs.append((t, a))
        t = b
    if dur > t + 0.05:
        runs.append((t, dur))
    return runs


def _rms_db(path, start, secs, offset=0.0):
    """RMS level (dBFS) of `path` from `start` for `secs`, by ffmpeg astats."""
    import re
    r = subprocess.run(['ffmpeg', '-nostdin', '-ss', f'{max(0.0, start - offset):.3f}', '-t', f'{secs:.3f}', '-i', path,
                        '-af', 'aformat=channel_layouts=mono,astats=metadata=0:reset=0', '-f', 'null', '-'],
                       capture_output=True, text=True)
    m = re.findall(r'RMS level dB: (-?[0-9.]+|-inf)', r.stderr)
    try:
        return float(m[-1])
    except (IndexError, ValueError):
        return None


def _env_db(path, start=0.0, secs=None, sr=16000, hop=0.05):
    import numpy as np
    cmd = ['ffmpeg', '-nostdin', '-v', 'error', '-ss', f'{max(0.0, start):.3f}', '-i', path] + \
          (['-t', f'{secs:.3f}'] if secs else []) + ['-vn', '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-']
    x = np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, dtype=np.float32).astype(np.float64)
    h = int(hop * sr)
    return 20 * np.log10(np.sqrt(np.convolve(x ** 2, np.ones(h) / h, 'same'))[::h] + 1e-9)


def speech_depth(video, voice, runs, offset, gain_db=0.0, gap=SPEECH_GAP, floor=18.0):
    """The cut (dB) that puts the Reel's own sound `gap` dB under the voice while he speaks, measured frame by frame the
    way voicecheck d measures it (50 ms frames where he speaks: median voice minus median music at the same seconds).
    Never less than `floor`."""
    import numpy as np
    if not runs:
        return floor
    try:
        ve = _env_db(voice) + gain_db
        me = _env_db(video, offset, len(ve) * 0.05)
        n = min(len(ve), len(me))
        ve, me = ve[:n], me[:n]
        sp = ve > ve.max() - 30
        need = float(np.median(me[sp]) - np.median(ve[sp]) + gap)
    except Exception:                            # noqa: BLE001
        return max(floor, gap)
    return round(max(floor, need), 1)


def mix(video, voice, duck_db=DUCK_DB, gain_db=0.0, mode='span', offset=0.0):
    """Lay `voice` from 0 s over `video` (in place), the Reel's sound ducked under it. Returns a note.
    mode 'span' (default, Mohammad, 5 Dec 2026: "the voice and the music goes off between sentences, it feels someone is
    muting and unmuting"): the music goes down once, over RAMP seconds, before the first sentence, stays at one steady
    level through every pause, and comes back after the last sentence. mode 'sidechain': the old ducking keyed on the
    voice, which lets the music swell in each pause."""
    tmp = tempfile.mkdtemp(prefix='voiceopen-')
    try:
        whole = _dur(video)                      # the voice padded with silence to the Reel's length, so the Reel's own
        span = speech_span(voice) if mode == 'span' else None
        runs = speech_runs(voice) if mode == 'speech' else None
        if runs:                                 # narrated Reels (Mohammad, 7 Dec 2026): down while he speaks, at least
            duck_db = speech_depth(video, voice, runs, offset, gain_db)   # 18 dB under the voice, up only in pauses
            d = 10 ** (-duck_db / 20.0)          # over 1 s and after the last word
            R = SPEECH_RAMP
            parts = [f"clip(min((t-{a + offset - R:.3f})/{R}\\,({b + offset + R:.3f}-t)/{R})\\,0\\,1)" for a, b in runs]
            inside = parts[0] if len(parts) == 1 else 'max(' + '\\,'.join(parts[:2]) + ')'
            for q in parts[2:]:
                inside = f'max({inside}\\,{q})'
            env = f"1-(1-{d:.5f})*{inside}"
            dl = int(round(offset * 1000))
            delay = f'adelay={dl}|{dl},' if dl else ''
            fc = (f"[1:a]aresample=48000,aformat=channel_layouts=stereo,volume={gain_db}dB,{delay}"
                  f"apad=whole_dur={whole:.3f}[vm];"
                  f"[0:a]aresample=48000,aformat=channel_layouts=stereo,volume=eval=frame:volume='{env}'[duck];"
                  f"[duck][vm]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]")
            out = os.path.join(tmp, 'voiced.mp4')
            subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', video, '-i', voice, '-filter_complex', fc,
                            '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
                            '-movflags', '+faststart', out], check=True)
            shutil.move(out, video)
            return (f'voice {os.path.basename(voice)} ({_dur(voice):.1f} s) over the Reel from {offset:.2f} s, the music '
                    f'{duck_db:.1f} dB down over {len(runs)} speech runs (up only in pauses over {PAUSE_UP:.0f} s and after '
                    f'the last word)')
        if span and offset:                      # the voice starts `offset` s into the Reel (voice master: the lead before
            span = (span[0] + offset, span[1] + offset)   # the first word); the take itself is never cut or stretched
        dl = int(round(offset * 1000))
        delay = f'adelay={dl}|{dl},' if dl else ''
        if span:
            a, b = max(0.0, span[0] - RAMP), span[1] + RAMP
            d = 10 ** (-duck_db / 20.0)
            env = f"1-(1-{d:.5f})*clip(min((t-{a:.3f})/{RAMP}\\,({b:.3f}-t)/{RAMP})\\,0\\,1)"
            fc = (f"[1:a]aresample=48000,aformat=channel_layouts=stereo,volume={gain_db}dB,{delay}"
                  f"apad=whole_dur={whole:.3f}[vm];"
                  f"[0:a]aresample=48000,aformat=channel_layouts=stereo,volume=eval=frame:volume='{env}'[duck];"
                  f"[duck][vm]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]")
        else:
            ratio = 20.0                         # hard ducking; the depth is set by the gain under the voice below
            fc = (f"[1:a]aresample=48000,aformat=channel_layouts=stereo,volume={gain_db}dB,"   # sound runs on after it
                  f"apad=whole_dur={whole:.3f},asplit=2[vk][vm];"
                  f"[0:a]aresample=48000,aformat=channel_layouts=stereo[bg];"
                  f"[bg][vk]sidechaincompress=threshold=0.003:ratio={ratio:.1f}:attack=15:release=450:knee=1:makeup=1[duck];"
                  f"[duck][vm]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]")
        out = os.path.join(tmp, 'voiced.mp4')
        subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', video, '-i', voice, '-filter_complex', fc,
                        '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
                        '-movflags', '+faststart', out], check=True)
        shutil.move(out, video)
        how = (f'held {duck_db:.0f} dB down from {span[0]:.1f} to {span[1]:.1f} s' if span else f'ducked {duck_db:.0f} dB')
        return f'voice {os.path.basename(voice)} ({_dur(voice):.1f} s) over the Reel, the music {how}'
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def apply(job, video, uploads, root):
    """The render's step: nothing without `voice_open`; never raises."""
    s = spec(job, uploads, root)
    if not s:
        return None
    try:
        note = mix(video, *s)
    except Exception as e:                      # noqa: BLE001  never a hold
        note = f'not mixed ({type(e).__name__}: {e}); the Reel keeps its own sound'
    print(f'voiceopen: {note}', flush=True)
    return note


if __name__ == '__main__':                      # voiceopen.py <video> <voice> [duck_db]
    import sys
    print(json.dumps(mix(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else DUCK_DB)))
