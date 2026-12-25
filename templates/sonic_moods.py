"""Theme music by kind of news: SAMPLES ONLY (card adv-20261225-to-p1-theme-by-news-kind-samples, 25 Dec 2026).

Nothing live imports this file. It builds 20 second samples: about 16.4 s of bed, then the jingle. Every mood keeps the
house motif D F# A E and the key of D. Everything is synthesised here or in sonic.py; no recording, no sample library.

    python3 templates/sonic_moods.py <out dir> [mood ...]

New: DRIVE (three takes), LIGHT, LOW, UNDER-VOICE, and CALM as piano with strings. Existing moods come from sonic.arrange
and sonic.jingle unchanged. The house rule of 28 Sep 2026 allows tonal percussion only; DRIVE takes 1 and 2 break it on
purpose, because the card asks for real drums (snare and hats need short noise). Take 3 keeps the rule.
"""
import os
import sys
import numpy as np
from scipy.signal import lfilter, butter, sosfilt
from pedalboard import (Pedalboard, Reverb, LowpassFilter, HighpassFilter, Compressor, Limiter, Distortion, Delay,
                        PeakFilter, Chorus)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sonic as S

SR, hz, place, t_ = S.SR, S.hz, S.place, S.t_
MOTIF = S.NEON['motif']                              # D5 F#5 A5 E6
BODY, TOTAL = 16.4, 20.0


# ---- guitar: a tuned plucked string, then an amplifier -------------------------------------------------------------
def string(freq, dur, bright=0.55, sustain=0.996, pick=0.13, seed=1, mute=0.0):
    """Karplus-Strong with a fractional delay, so it plays in tune, and a pick position. mute: 0 open to 1 palm muted."""
    n = int(dur * SR)
    damp = 0.5 * (1 - bright) + 0.35 * mute           # loop low-pass: more = darker, shorter
    g = sustain - 0.03 * mute
    d = SR / freq - damp
    P = int(d); fr = d - P
    rng = np.random.default_rng(seed)
    x = np.zeros(n)
    ex = rng.uniform(-1, 1, P)
    k = max(1, int(P * pick))
    ex = ex - np.roll(ex, k)                          # the comb of picking near the bridge
    ex = lfilter([0.6, 0.4], [1], ex)
    x[:min(P, n)] = ex[:min(P, n)]
    taps = np.convolve([1 - damp, damp], [1 - fr, fr]) * g
    a = np.zeros(P + 3); a[0] = 1; a[P:P + 3] -= taps
    y = lfilter([1], a, x)
    y -= y.mean()
    r = int(0.012 * SR)
    if n > r:
        y[-r:] *= np.linspace(1, 0, r)
    return y / (np.max(np.abs(y)) + 1e-9)


def bend(y, rate=5.4, cents=16, start=0.25):
    """Finger vibrato that arrives late, by resampling."""
    n = len(y); t = np.arange(n) / SR
    dev = (2 ** (cents / 1200) - 1) / (2 * np.pi * rate) * SR
    pos = np.arange(n) + dev * np.sin(2 * np.pi * rate * t) * np.clip((t - start) / 0.3, 0, 1)
    return np.interp(pos, np.arange(n), y)


def amp(x, drive=24, low=95, high=4600, mid=2.5):
    """Tight low end in, soft clipping, then a speaker cabinet's range."""
    b = Pedalboard([HighpassFilter(low), PeakFilter(900, 3, 0.7), Distortion(drive_db=drive),
                    HighpassFilter(80), PeakFilter(420, -4, 0.9), PeakFilter(2300, mid, 0.8),
                    LowpassFilter(high), LowpassFilter(high * 1.15), LowpassFilter(high * 1.3)])
    return b(x.astype(np.float32), SR)


# ---- drums ---------------------------------------------------------------------------------------------------------
def _hp(x, f):
    return sosfilt(butter(4, f, 'highpass', fs=SR, output='sos'), x)


def kick(v=1.0):
    return v * S._mix(S._drop(165, 52, 0.022, 0.16, 0.38), 0.25 * S._drop(2600, 900, 0.004, 0.006, 0.02))


def snare(v=1.0, seed=3):
    t = t_(0.24)
    tone = 0.7 * np.sin(2 * np.pi * 188 * t) * np.exp(-t / 0.05) + 0.4 * np.sin(2 * np.pi * 332 * t) * np.exp(-t / 0.035)
    wires = _hp(np.random.default_rng(seed).normal(0, 1, len(t)), 1500) * np.exp(-t / 0.055) * 0.42
    return v * (tone + wires)


def hat(v=1.0, seed=5, open_=False):
    t = t_(0.22 if open_ else 0.06)
    return v * _hp(np.random.default_rng(seed).normal(0, 1, len(t)), 7000) * np.exp(-t / (0.07 if open_ else 0.014)) * 0.4


def tick(v=1.0):
    return v * S.hat() * 0.8


# ---- finishing -----------------------------------------------------------------------------------------------------
def stereo(l, r=None):
    return np.stack([l, l if r is None else r]).astype(np.float32)


def master(st, room=0.25, wet=0.12, top=12000):
    return Pedalboard([HighpassFilter(38), Compressor(threshold_db=-16, ratio=2.5, attack_ms=12, release_ms=140),
                       Reverb(room_size=room, wet_level=wet, dry_level=0.92), LowpassFilter(top), Limiter(-1.0)])(st, SR)


def fade(st, a, b):
    """Silence after b, with a fade from a."""
    n = st.shape[1]; g = np.ones(n)
    i, j = int(a * SR), min(n, int(b * SR))
    g[i:j] = np.linspace(1, 0, j - i) ** 1.5; g[j:] = 0
    return st * g


def norm(st, path, loud):
    S._write(st, path, loud=loud)
    import soundfile as sf
    y, _ = sf.read(path)
    return y.T


def join(bed, jing, out, at=BODY):
    """Bed at -18 LUFS, jingle at -14, as on a Reel; 20 seconds; mp3."""
    import subprocess
    b, j = norm(bed, out + '.b.wav', -18), norm(jing, out + '.j.wav', -14)
    n = int(TOTAL * SR); y = np.zeros((2, n))
    b = fade(b, at - 0.25, at + 0.55)
    y[:, :min(n, b.shape[1])] += b[:, :n]
    i = int(at * SR); m = min(n - i, j.shape[1]); y[:, i:i + m] += j[:, :m]
    y[:, -int(0.12 * SR):] *= np.linspace(1, 0, int(0.12 * SR))
    peak = np.max(np.abs(y))
    if peak > 0.89:
        y *= 0.89 / peak
    import soundfile as sf
    sf.write(out + '.wav', y.T, SR, subtype='PCM_16')
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', out + '.wav', '-c:a', 'libmp3lame', '-b:a', '192k', out + '.mp3'], check=True)
    for s in ('.b.wav', '.j.wav'):
        os.remove(out + s)
    return out + '.mp3'


def blank(sec=TOTAL + 2):
    return np.zeros(int(sec * SR))


# ---- DRIVE ---------------------------------------------------------------------------------------------------------
ROOTS = [('D2', 'A2', 'D3'), ('B1', 'F#2', 'B2'), ('G1', 'D2', 'G2'), ('A1', 'E2', 'A2')]


def power(notes, dur, seed, mute=0.0, bright=0.6):
    y = np.zeros(int(dur * SR))
    for k, nt in enumerate(notes):
        place(y, string(hz(nt), dur, bright=bright, seed=seed * 7 + k, mute=mute) * (1, 0.8, 0.6)[k], k * 0.004)
    return y


def drive_bed(take):
    bpm = {1: 132, 2: 120}[take]; beat = 60 / bpm; bar = 4 * beat
    L, R, lead, bass, dr = (blank() for _ in range(5))
    # the riff, in eighths: (position, length, muted)
    riff = ([(0, 1.5, 0), (1.5, .5, 1), (2, .5, 1), (2.5, .5, 1), (3, 1.5, 0), (4.5, .5, 1), (5, .5, 1), (5.5, .5, 1), (6, 1, 0), (7, 1, 0)]
            if take == 1 else [(0, 1, 0), (1, 1, 1), (2, 1, 1), (3, 1, 0), (4, 1, 1), (5, 1, 1), (6, 2, 0)])
    rng = np.random.default_rng(11)
    bars = int(BODY / bar) + 1
    for b in range(bars):
        ch = ROOTS[(b // 1) % 4]; at = b * bar
        for i, (p, ln, mu) in enumerate(riff):
            d = ln * beat / 2 * (0.95 if not mu else 0.8)
            for buf, sd in ((L, 1), (R, 2)):
                j = at + p * beat / 2 + rng.uniform(0, 0.006)
                place(buf, power(ch if not mu else ch[:2], d, sd * 100 + i, mute=0.8 * mu) * (0.9 if not mu else 0.75), j)
            place(bass, string(hz(ch[0]) * (1 if hz(ch[0]) > 45 else 2), d, bright=0.35, seed=i, mute=0.3 * mu), at + p * beat / 2)
        for e in range(8):
            place(dr, hat(0.55 if e % 2 else 0.8, seed=e, open_=(e == 7 and b % 4 == 3)), at + e * beat / 2 + rng.uniform(0, 0.003))
        for p, v in ((0, 1), (3, .7), (4, .95)) if take == 1 else ((0, 1), (4, .95), (5, .5)):
            place(dr, kick(v), at + p * beat / 2)
        for p in (2, 6):
            place(dr, snare(0.95, seed=b * 8 + p), at + p * beat / 2)
        if b % 4 == 3:
            for q in range(4):
                place(dr, snare(0.35 + 0.15 * q, seed=90 + q), at + (7 + q / 4) * beat / 2)
    for b0 in range(1, bars, 4):                          # the motif, sung by the lead, from bar 2
        for k, nt in enumerate(MOTIF):
            d = beat * (1 if k < 3 else 3.2)
            place(lead, bend(string(hz(nt) / 2, d, bright=0.75, sustain=0.9985, seed=20 + k)), b0 * bar + k * beat)
    dr_, hi = {1: 27, 2: 15}[take], {1: 4600, 2: 5200}[take]
    gl, gr = amp(L * 0.5, dr_, high=hi), amp(R * 0.5, dr_, high=hi)
    ld = amp(lead * 0.6, dr_ - 4, low=180, high=5200, mid=3)
    ld = Pedalboard([Delay(beat * 0.75, 0.25, 0.22)])(ld, SR)
    bs = Pedalboard([Distortion(8), LowpassFilter(900)])((bass * 0.5).astype(np.float32), SR)
    u = lambda x: x / (np.sqrt(np.mean(x[:int(BODY * SR)] ** 2)) + 1e-9)
    gl, gr, ld, bs, d = u(gl), u(gr), u(ld), u(bs), u(dr.astype(np.float32))
    mono = 0.62 * ld + 0.6 * bs + 0.95 * d
    return master(stereo(0.72 * gl + 0.18 * gr + mono, 0.72 * gr + 0.18 * gl + mono) * 0.09, wet=0.1)


def drive_jingle(take):
    step = 0.13; dur = 3.6; ts = [0.1 + k * step for k in range(4)]; hit = ts[-1] + step
    lead, L, R, dr = (np.zeros(int(dur * SR)) for _ in range(4))
    for k, nt in enumerate(MOTIF):
        d = step * 1.15 if k < 3 else dur - ts[3] - 0.05
        place(lead, bend(string(hz(nt) / 2, d, bright=0.78, sustain=0.9988, seed=40 + k), start=0.4), ts[k])
        place(dr, snare(0.4 + 0.12 * k, seed=k), ts[k])
    for buf, sd in ((L, 5), (R, 6)):
        place(buf, power(('D2', 'A2', 'D3'), dur - hit, sd, bright=0.65), hit)
    place(dr, kick(1.1), hit); place(dr, hat(1.0, open_=True), hit)
    dd = {1: 25, 2: 15}[take]
    ld, gl, gr = amp(lead * 0.6, dd - 4, low=180, high=5200, mid=3), amp(L * 0.5, dd), amp(R * 0.5, dd)
    bell = np.zeros(len(lead)); place(bell, S.bell(hz('E6') * 1.0, 1.6, ratio=3.5, index=1.0) * 0.10, hit + 0.02)
    m = 0.8 * ld + 0.5 * dr + bell
    y = master(stereo(0.6 * gl + 0.15 * gr + m, 0.6 * gr + 0.15 * gl + m) * 0.5, wet=0.16)
    return fade(y, dur - 1.1, dur)


def drive3_bed():
    """The honest alternative: no guitar claim. A driven synth lead and tight plucks; tonal drums only."""
    bpm = 126; beat = 60 / bpm; bar = 4 * beat
    arp, lead, bass, dr = (blank() for _ in range(4)); bars = int(BODY / bar) + 1
    for b in range(bars):
        ch = ROOTS[b % 4]; at = b * bar
        for e in range(16):
            nt = (ch[2], ch[2], ch[1], ch[2])[e % 4]
            place(arp, string(hz(nt) * 2, beat / 4 * 0.9, bright=0.6, seed=e, mute=0.35) * (1 if e % 4 == 0 else 0.6), at + e * beat / 4)
        for e in range(8):
            f = hz(ch[0]) * (1 if hz(ch[0]) > 45 else 2)
            place(bass, S.synth80(f, beat / 2 * 0.9), at + e * beat / 2)
            place(dr, tick(0.5 if e % 2 else 0.25), at + e * beat / 2)
        for p in range(0, 8, 2):
            place(dr, kick(0.9), at + p * beat / 2)
        for p in (2, 6):
            place(dr, S.tak() * 0.6, at + p * beat / 2); place(dr, S._drop(330, 185, 0.01, 0.06, 0.16) * 0.7, at + p * beat / 2)
    for b0 in range(1, bars, 4):
        for k, nt in enumerate(MOTIF):
            d = beat * (1 if k < 3 else 3.2)
            place(lead, bend(S.synth80(hz(nt), d), cents=12), b0 * bar + k * beat)
    ld = Pedalboard([Distortion(10), LowpassFilter(5200), Delay(beat * 0.75, 0.25, 0.22)])((lead * 0.6).astype(np.float32), SR)
    ar = Pedalboard([Distortion(9), LowpassFilter(5600)])((arp * 0.5).astype(np.float32), SR)
    u = lambda x: x / (np.sqrt(np.mean(x[:int(BODY * SR)] ** 2)) + 1e-9)
    m = 0.75 * u(ld) + 0.6 * u(ar) + 0.55 * u(bass) + 0.9 * u(dr)
    return master(Pedalboard([Chorus(rate_hz=0.4, depth=0.15, mix=0.15)])(stereo(m) * 0.09, SR), wet=0.12)


# ---- the quieter moods ---------------------------------------------------------------------------------------------
def pizz(f, v=1.0):
    return v * S.pluck(f, 0.22, bright=0.3)


def light_bed():
    bpm = 116; beat = 60 / bpm; bar = 4 * beat; y = blank(); bars = int(BODY / bar) + 1
    prog = [['D3', 'F#3', 'A3', 'D4'], ['G2', 'B2', 'D3', 'G3'], ['E3', 'G3', 'B3', 'E4'], ['A2', 'C#3', 'E3', 'A3']]
    hop = [(0, 0), (1.5, 2), (2, 3), (3.5, 1), (5, 2), (5.5, 3), (7, 2)]          # short notes with gaps
    for b in range(bars):
        ch = prog[b % 4]; at = b * bar
        for p, i in hop:
            place(y, S.marimba(hz(ch[i]) * 2, 0.35) * 0.30, at + p * beat / 2)
        for p in (0, 4):
            place(y, pizz(hz(ch[0]), 0.55), at + p * beat / 2)
        for p in (1, 3, 5, 7):
            place(y, pizz(hz(ch[2]) * 2, 0.16) + pizz(hz(ch[3]) * 2, 0.12), at + p * beat / 2)
            place(y, tick(0.10), at + p * beat / 2)
        place(y, S.kick() * 0.30, at); place(y, S.tak() * 0.12, at + 2 * beat)
    for b0 in range(1, bars, 4):
        for k, nt in enumerate(MOTIF):
            place(y, S.marimba(hz(nt), 0.4) * 0.34 + S.glock(hz(nt), 0.4) * 0.12, b0 * bar + k * beat / 2)
    return master(stereo(y) * 0.5, room=0.3, wet=0.12, top=9000)


def light_jingle():
    dur, step = 3.6, 0.14; y = np.zeros(int(dur * SR)); ts = [0.1 + k * step for k in range(4)]; hit = ts[-1] + step
    for k, nt in enumerate(MOTIF):
        place(y, S.marimba(hz(nt), 0.6) * 0.6 + S.glock(hz(nt), 0.6) * 0.18, ts[k]); place(y, pizz(hz(nt) / 4, 0.4), ts[k])
    for k, nt in enumerate(('D3', 'A3', 'D4', 'F#4', 'E5')):
        place(y, S.marimba(hz(nt), 1.2) * 0.3, hit + k * 0.02)
    place(y, S.warm(['D3', 'A3', 'D4', 'F#4'], dur - hit, decay=0.7) * 0.25, hit); place(y, S.kick() * 0.4, hit)
    return fade(master(stereo(y) * 0.5, room=0.45, wet=0.2, top=9000), dur - 0.9, dur)


def low_bed():
    """One low note, long space, the motif slow and an octave down over B minor. No drums."""
    bpm = 66; beat = 60 / bpm; bar = 4 * beat; y = blank(); bars = int(BODY / bar) + 1
    prog = [['B2', 'F#3', 'B3'], ['G2', 'D3', 'B3'], ['D3', 'A3', 'D4'], ['A2', 'E3', 'B3']]
    for b in range(bars):
        ch = prog[b % 4]; at = b * bar
        place(y, S.strings(ch, bar + 1.2, attack=1.4, release=1.3) * 0.15, at)
        place(y, S.piano(hz(ch[0]), 3.2) * 0.34, at)
        if b != 1:
            place(y, S.piano(hz(ch[2]) * 2, 2.2) * 0.20, at + 2.5 * beat)
    for k, nt in enumerate(MOTIF):
        place(y, S.piano(hz(nt) / 2, 3.0) * 0.48, 1 * bar + k * beat)
    return master(stereo(y) * 0.5, room=0.8, wet=0.28, top=5000)


def low_jingle():
    dur, step = 3.6, 0.24; y = np.zeros(int(dur * SR)); ts = [0.1 + k * step for k in range(4)]; hit = ts[-1] + step
    for k, nt in enumerate(MOTIF):
        place(y, S.piano(hz(nt) / 2, 2.4) * 0.55, ts[k])
    place(y, S.warm(['B2', 'F#3', 'D4'], dur - hit, attack=0.12, decay=1.2) * 0.4, hit)
    place(y, S.piano(hz('B2'), dur - hit) * 0.35, hit)
    return fade(master(stereo(y) * 0.5, room=0.75, wet=0.26, top=5500), dur - 1.0, dur)


def calm_bed():
    bpm = 88; beat = 60 / bpm; bar = 4 * beat; F = S.FLAVOURS['digest']; bars = int(BODY / bar) + 1; y = blank()
    P = dict(arp='piano', pad='strings', drums=None, lead='piano', arp_lvl=1.3)
    S._section(F, P, 8, 0, bars, y, beat, bar)
    for k, nt in enumerate(MOTIF):
        place(y, S.piano(hz(nt), 1.6) * 0.30, 1 * bar + k * beat)
    return master(stereo(y) * 0.5, room=0.6, wet=0.22, top=7000)


def calm_jingle():
    dur, step = 3.6, 0.2; y = np.zeros(int(dur * SR)); ts = [0.1 + k * step for k in range(4)]; hit = ts[-1] + step
    for k, nt in enumerate(MOTIF):
        place(y, S.piano(hz(nt), 1.8) * 0.6, ts[k])
    place(y, S.strings(['D3', 'A3', 'D4', 'F#4'], dur - ts[2], attack=0.5, release=1.0) * 0.4, ts[2])
    place(y, S.piano(hz('D3'), dur - hit) * 0.4, hit)
    return fade(master(stereo(y) * 0.5, room=0.6, wet=0.24, top=8000), dur - 0.9, dur)


def under_bed():
    """For narration: slow chords, a soft low pulse, the motif once. The chords sit above a man's
    voice (300 to 750 Hz), so a phone still plays them, and the band that carries consonants (1.5 to 4 kHz) is held back."""
    bpm = 80; beat = 60 / bpm; bar = 4 * beat; y = blank(); bars = int(BODY / bar) + 1
    prog = [['D4', 'A4', 'F#5'], ['D4', 'B4', 'F#5'], ['D4', 'B4', 'G5'], ['E4', 'A4', 'C#5']]
    low = ['D2', 'B1', 'G1', 'A1']
    for b in range(bars):
        ch = prog[b % 4]; at = b * bar
        place(y, S.hold(ch, bar + 0.6, attack=0.7, release=0.7) * 0.32, at)
        for p in (0, 2):
            place(y, S.sub(hz(low[b % 4]), 0.9) * 0.16, at + p * beat)
        for p in (1, 3):
            place(y, S.epiano(hz(ch[1]), 0.8) * 0.07, at + p * beat)
    for k, nt in enumerate(MOTIF):
        place(y, S.epiano(hz(nt), 1.4) * 0.16, 2 * bar + k * beat)
    y = Pedalboard([PeakFilter(200, -5, 0.8), PeakFilter(2400, -8, 0.5)])(y.astype(np.float32), SR)
    return master(stereo(y) * 0.5, room=0.5, wet=0.18, top=6000)


def existing(style, out):
    import soundfile as sf
    S.arrange(style, out + '.e.wav', BODY); S.jingle(style, out + '.f.wav')
    b, j = sf.read(out + '.e.wav')[0].T, sf.read(out + '.f.wav')[0].T
    for s in ('.e.wav', '.f.wav'):
        os.remove(out + s)
    return b, j


MOODS = {
    '01-drive-take-1': lambda o: (drive_bed(1), drive_jingle(1)),
    '01-drive-take-2': lambda o: (drive_bed(2), drive_jingle(2)),
    '01-drive-take-3': lambda o: (drive3_bed(), S_jingle80()),
    '02-launch': lambda o: existing('launch', o),
    '03-numbers': lambda o: existing('stats', o),
    '04-calm': lambda o: (calm_bed(), calm_jingle()),
    '05-light': lambda o: (light_bed(), light_jingle()),
    '06-low': lambda o: (low_bed(), low_jingle()),
    '07-breaking': lambda o: existing('breaking', o),
    '08-retro': lambda o: existing('retro', o),
    '09-hijaz': lambda o: existing('hijaz', o),
    '10-under-voice': lambda o: (under_bed(), calm_jingle()),
    '11-everyday-today': lambda o: existing('neon', o),
}


def S_jingle80():
    dur, step = 3.6, 0.13; y = np.zeros(int(dur * SR)); ts = [0.1 + k * step for k in range(4)]; hit = ts[-1] + step
    for k, nt in enumerate(MOTIF):
        place(y, S.synth80(hz(nt), 0.35 if k < 3 else 2.2) * 0.6, ts[k]); place(y, kick(0.4), ts[k])
    for nt in ('D3', 'A3', 'D4', 'F#4'):
        place(y, S.synth80(hz(nt), dur - hit) * 0.16, hit)
    place(y, S.sub(hz('D2'), 1.0) * 0.5, hit); place(y, kick(1.0), hit)
    y = Pedalboard([Distortion(6), LowpassFilter(5500)])((y * 0.5).astype(np.float32), SR)
    return fade(master(stereo(y), wet=0.18), dur - 1.0, dur)


if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for m in (sys.argv[2:] or MOODS):
        o = os.path.join(out, m); b, j = MOODS[m](o)
        print(join(b, j, o), flush=True)
