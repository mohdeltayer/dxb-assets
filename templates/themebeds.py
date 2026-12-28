"""Theme beds by kind of news on recorded instruments (card adv-20261226-to-p1-theme-real-instruments, 26 Dec 2026).

The house motif D F# A E as note lists, played through a sampled sound bank (GeneralUser GS). The arrangements are the
advisor's, note for note, as Mohammad approved them by ear (asset 5058645e on that card); here they take any length.

  LAUNCH out now · NUMBERS sales, charts, reviews · CALM interviews, business, guides · LIGHT prices, offers, updates
  LOW delays, setbacks, rumours, leaks · BREAKING · UNDER VOICE (2027, not mapped yet)
  ENERGETIC exciting games: hard rock and rock anthem in turn (28 Dec 2026). Which mood a story takes: TABLE below.
  Hijaz and retro stay the synthesised flavours of sonic.py.

One switch, ops/cadence.json "theme_recorded" (env THEME_RECORDED=1/0 for tests): anything but true is today's sound.
The bank is downloaded once, checked by its SHA-256 and cached; it is never committed. No bank or no player: today's
sound, with a line in the log, never a stopped render.

    python3 templates/themebeds.py fetch                      # the bank into the cache
    python3 templates/themebeds.py bed <mood> <secs> out.wav
    python3 templates/themebeds.py jingle <mood> out.wav
"""
import functools
import hashlib
import importlib.util
import json
import os
import random
import re
import sys
import urllib.request
import numpy as np
from pedalboard import Pedalboard, Reverb, HighpassFilter, Compressor, Limiter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = 48000
PREFIX = 'rec_'                                   # rec_launch, rec_low ... beside sonic.FLAVOURS
BANK_SHA = '9575028c7a1f589f5770fccc8cff2734566af40cd26ed836944e9a5152688cfe'
BANK_URL = 'https://raw.githubusercontent.com/mrbumpy409/GeneralUser-GS/684543d5e5efaef08d02be50dcda8d552478fa60/GeneralUser-GS.sf2'
PLAYER = 'tinysoundfont==0.3.7'
NAMES = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}


def bank_path():
    base = os.environ.get('DXB_CACHE') or os.path.expanduser('~/.cache/digi-sound')     # the render server keeps its cache
    return os.environ.get('THEME_BANK') or os.path.join(base, 'GeneralUser-GS.sf2')


def fetch():
    """The bank in the cache, checked by its SHA-256."""
    p = bank_path()
    if not _bank_ok(p):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        tmp = f'{p}.{os.getpid()}.part'
        with urllib.request.urlopen(BANK_URL, timeout=60) as r, open(tmp, 'wb') as f:
            f.write(r.read())
        if not _bank_ok(tmp):
            os.remove(tmp)
            raise RuntimeError('the sound bank does not match its SHA-256')
        os.replace(tmp, p)
    return p


_GOOD = set()


def _bank_ok(p):
    if p in _GOOD:
        return True
    try:
        with open(p, 'rb') as f:
            ok = hashlib.file_digest(f, 'sha256').hexdigest() == BANK_SHA
    except OSError:
        return False
    if ok:
        _GOOD.add(p)
    return ok


def on():
    env = os.environ.get('THEME_RECORDED')
    if env in ('0', '1'):
        return env == '1'
    try:
        with open(os.path.join(ROOT, 'ops', 'cadence.json'), encoding='utf-8') as f:
            return json.load(f).get('theme_recorded') is True
    except (OSError, ValueError):
        return False


@functools.lru_cache(maxsize=1)
def prepare():
    """Bring the player and the bank to a runner that lacks them. A failure is a line in the log, never a stopped render."""
    import subprocess
    try:
        if importlib.util.find_spec('tinysoundfont') is None:       # --no-deps: its audio-device extra is not needed
            subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--no-deps', '--timeout', '30', '--retries', '2',
                            PLAYER], check=True, timeout=120)
            importlib.invalidate_caches()
        fetch()
    except Exception as e:                        # noqa: BLE001
        print(f'themebeds: not prepared: {type(e).__name__}: {e}', flush=True)


def ready():
    """True when the bank and the player are here; says why not. On a runner it brings them first."""
    if os.environ.get('GITHUB_ACTIONS') == 'true':
        prepare()
    try:
        import tinysoundfont                      # noqa: F401
    except Exception as e:                        # noqa: BLE001
        why = f'player missing ({type(e).__name__})'
    else:
        if _bank_ok(bank_path()):
            return True
        why = 'sound bank missing or changed'
    print(f"themebeds: {why}: today's sound", flush=True)
    return False


def key(n):
    p = NAMES[n[0]]; r = n[1:]
    if r[0] == '#': p += 1; r = r[1:]
    elif r[0] == 'b': p -= 1; r = r[1:]
    return 12 * (int(r) + 1) + p


DUR = 1.0        # note-length scale for sustained notes
WET = 1.0        # reverb scale
TEMPO = 1.0
BODY = 16.4      # seconds of bed asked for; the arrangements read it when they lay their bars


def render(notes, secs, setup):
    """notes: (time, dur, chan, key, vel). setup: {chan: (bank, preset, pan)}."""
    import tinysoundfont
    s = tinysoundfont.Synth(samplerate=SR); sf = s.sfload(bank_path())
    for ch, (bank, pre, pan) in setup.items():
        s.program_select(ch, sf, bank, pre, bank == 128)
        s.control_change(ch, 10, pan)
        s.control_change(ch, 7, {BASS: 78, DR: 96}.get(ch, 124))
    ev = []
    for t, d, ch, k, v in notes:
        if ch != 9 and d > 0.25: d = max(0.2, d * DUR)
        ev.append((t, 1, ch, k, int(max(1, min(127, v))))); ev.append((t + d, 0, ch, k, 0))
    ev.sort(key=lambda e: (e[0], e[1]))
    out = []; pos = 0
    for t, on, ch, k, v in ev:
        n = int(t * SR) - pos
        if n > 0:
            out.append(np.frombuffer(bytes(s.generate(n)), dtype=np.float32).reshape(-1, 2).copy()); pos += n
        (s.noteon(ch, k, v) if on else s.noteoff(ch, k))
    n = int(secs * SR) - pos
    if n > 0:
        out.append(np.frombuffer(bytes(s.generate(n)), dtype=np.float32).reshape(-1, 2).copy())
    y = np.concatenate(out)[:int(secs * SR)].T
    return y


def finish(st, wet=0.14):
    return Pedalboard([HighpassFilter(40), Compressor(threshold_db=-18, ratio=2.0, attack_ms=20, release_ms=180),
                       Reverb(room_size=0.35 if WET == 1.0 else 0.2, wet_level=wet * WET, dry_level=0.92), Limiter(-1.0)])(st.astype(np.float32), SR)


GTR, GT2, BASS, LEAD, DR = 0, 1, 2, 3, 9
SETUP = {GTR: (0, 24, 44), GT2: (0, 24, 84), BASS: (0, 32, 64), LEAD: (0, 24, 64), DR: (128, 0, 64)}
GTR_MOTIF = ['D4', 'F#4', 'A4', 'E5']
CLAVE, MARACA = 75, 70

D = ['D3', 'A3', 'D4', 'F#4', 'A4', 'D5']
EB = ['Eb3', 'Bb3', 'Eb4', 'G4', 'Bb4', 'Eb5']
CM = ['C3', 'G3', 'C4', 'Eb4', 'G4', 'C5']


def strum(N, t, chord, dur, ch, vel, up=False, gap=0.012):
    order = list(reversed(chord[-4:])) if up else chord
    for i, nt in enumerate(order):
        N.append((t + i * gap, dur, ch, key(nt), vel * (0.8 if up else 1.0) * (0.92 + 0.08 * (i % 2))))


def rumba():
    bpm = 112; beat = 60 / bpm; e = beat / 2; bar = 4 * beat; N = []
    prog = [D, EB, D, CM]
    hand = [('d', 100), ('s', 60), ('u', 70), ('u', 78), ('d', 92), ('s', 60), ('u', 70), ('u', 82)]
    rng = np.random.default_rng(4)
    bars = int(BODY / bar) + 1
    for b in range(bars):
        at = 0.05 + b * bar; ch = prog[b % 4]
        for i, (k, v) in enumerate(hand):
            c = D if (b % 4 == 3 and i >= 4) else ch
            t = at + i * e + rng.uniform(0, 0.006)
            for g, off in ((GTR, 0), (GT2, 0.006)):
                if k == 's':
                    strum(N, t + off, c, 0.045, g, v, gap=0.004)          # the damped slap of the hand
                else:
                    strum(N, t + off, c, e * (1.9 if k == 'd' else 1.1), g, v + rng.integers(-5, 6), up=(k == 'u'),
                          gap=0.013 if k == 'd' else 0.008)
            if k == 's':
                N.append((t, 0.1, DR, CONGA_M, 78))
        for p, v in ((0, 96), (3, 62), (4, 84)):
            N.append((at + p * e, 0.2, DR, CONGA_L, v))
        for p in (1, 3, 5, 6, 7):
            N.append((at + p * e + rng.uniform(0, 0.008), 0.1, DR, CLAP, 46 if p != 6 else 60))
        N.append((at, beat * 1.5, BASS, key(ch[0]) - 12, 96))
        N.append((at + 2.5 * beat, beat * 0.9, BASS, key(ch[0]) - 5, 78))
    for b0 in range(2, bars, 4):
        for k, nt in enumerate(GTR_MOTIF):
            N.append((0.05 + b0 * bar + k * beat, beat * (0.95 if k < 3 else 2.6), LEAD, key(nt), 112))
    for b0 in range(3, bars, 4):
        for k, nt in enumerate(('A4', 'G4', 'F#4', 'Eb4', 'D4')):
            N.append((0.05 + b0 * bar + 2 * beat + k * e * 0.8, e * 0.8, LEAD, key(nt), 96))
    return finish(render(N, BODY + 5.6, SETUP) * 0.5)


def latin():
    bpm = 104; beat = 60 / bpm; e = beat / 2; bar = 4 * beat; N = []
    prog = [(['D3', 'A3', 'C#4', 'F#4', 'A4'], 'D2', 'A2'), (['B2', 'F#3', 'A3', 'D4', 'F#4'], 'B1', 'F#2'),
            (['E3', 'B3', 'D4', 'G4', 'B4'], 'E2', 'B2'), (['A2', 'E3', 'G3', 'C#4', 'E4'], 'A1', 'E2')]
    comp = [1, 3, 4, 6, 7]; son = [(0, 0), (0, 3), (0, 6), (1, 2), (1, 4)]
    rng = np.random.default_rng(8)
    bars = int(BODY / bar) + 1
    for b in range(bars):
        at = 0.05 + b * bar; ch, r1, r5 = prog[b % 4]
        for i in comp:
            t = at + i * e + rng.uniform(0, 0.005)
            for k, nt in enumerate(ch[1:]):
                N.append((t + k * 0.004, beat * 1.2, GTR, key(nt), (88 if i in (1, 4) else 74) + rng.integers(-4, 5)))
        N.append((at, beat * 1.6, GTR, key(ch[0]), 92)); N.append((at + 2 * beat, beat * 1.6, GTR, key(ch[1]), 84))
        N.append((at, beat * 1.4, BASS, key(r1), 98)); N.append((at + 3 * e, beat * 0.9, BASS, key(r5), 84))
        N.append((at + 6 * e, beat * 0.9, BASS, key(r1) + 12, 80))
        for i in range(8):
            N.append((at + i * e + rng.uniform(0, 0.004), 0.08, DR, SHAKER, 62 if i % 2 == 0 else 44))
        for bb, p in son:
            if b % 2 == bb:
                N.append((at + p * e, 0.08, DR, CLAVE, 80))
        for p, k, v in ((1, CONGA_M, 60), (3, CONGA_O, 78), (5, CONGA_M, 58), (6, CONGA_L, 76), (7, CONGA_L, 70)):
            N.append((at + p * e, 0.15, DR, k, v))
    for b0 in range(2, bars, 4):
        for k, nt in enumerate(GTR_MOTIF):
            N.append((0.05 + b0 * bar + k * 1.5 * e, beat * (1.4 if k < 3 else 3.0), LEAD, key(nt), 110))
    return finish(render(N, BODY + 5.6, SETUP) * 0.5)


MOTIF = ['D', 'F#', 'A', 'E']           # our four notes; the last one an octave up
# channels: 2 is always the bass, 9 always the drum kit
RIM, CONGA_M, CONGA_O = 37, 62, 63
KICK, SNARE, HAT, OHAT, CRASH, CLAP, SHAKER, TAMB, TIMP_LO = 36, 38, 42, 46, 49, 39, 82, 54, 41
BONGO_H, CONGA_L, RIDE = 60, 64, 51
CH = {'D': ['D', 'F#', 'A'], 'Bm': ['B', 'D', 'F#'], 'G': ['G', 'B', 'D'], 'A': ['A', 'C#', 'E'], 'Em': ['E', 'G', 'B']}
PROG = ['D', 'Bm', 'G', 'A']


def k(n, o):
    return key(n + str(o))


def tones(ch, o):
    """Chord tones rising from the root in octave o."""
    out = []; last = -1
    for n in CH[ch]:
        v = k(n, o)
        while v <= last: v += 12
        out.append(v); last = v
    return out


def motif(N, ch, t0, step, o=4, vel=105, hold=2.5):
    for i, n in enumerate(MOTIF):
        N.append((t0 + i * step, step * (0.95 if i < 3 else hold), ch, k(n, o + (1 if i == 3 else 0)), vel))


def grid(bpm):
    beat = 60 / (bpm * TEMPO); bar = 4 * beat
    return beat, beat / 2, bar, int(BODY / bar) + 1


def launch():
    """Out now: a bright band. Brass, piano, bass and kit; glockenspiel carries the four notes."""
    S = {0: (0, 0, 50), 1: (0, 61, 78), 2: (0, 33, 64), 3: (0, 9, 64), 9: (128, 0, 64)}
    beat, e, bar, bars = grid(122); N = []
    for b in range(bars):
        at = 0.05 + b * bar; c = PROG[b % 4]; T = tones(c, 4)
        for i in range(8):
            N.append((at + i * e, 0.05, 9, HAT, 62 if i % 2 == 0 else 44))
        for p, v in ((0, 104), (3, 70), (4, 98)): N.append((at + p * e, 0.1, 9, KICK, v))
        for p in (2, 6): N.append((at + p * e, 0.1, 9, SNARE, 92)); N.append((at + p * e, 0.1, 9, CLAP, 50))
        if b % 4 == 0: N.append((at, 0.5, 9, CRASH, 80))
        for p in (0, 1.5, 3, 4, 5.5, 7): N.append((at + p * e, e * 0.8, 2, k(CH[c][0], 2), 96))
        for p in (1, 3, 5, 6.5):                                   # piano on the offbeats
            for n in T: N.append((at + p * e, e * 0.7, 0, n, 78))
        for p, d in ((0, 0.9), (2.5, 0.5)):                          # brass answers
            for n in T: N.append((at + p * e, e * d, 1, n + 12, 92 if p == 0 else 80))
    for b0 in range(2, bars, 4): motif(N, 3, 0.05 + b0 * bar, beat, o=5, vel=112)
    return finish(render(N, BODY + 5.6, S) * 0.5), S, (3, 5, 1)


def numbers():
    """Sales and charts: marimba climbing, plucked strings, a ticking clock; vibraphone carries the four notes."""
    S = {0: (0, 12, 48), 1: (0, 45, 80), 2: (0, 32, 64), 3: (0, 11, 64), 4: (0, 4, 64), 9: (128, 0, 64)}
    beat, e, bar, bars = grid(116); s = e / 2; N = []
    for b in range(bars):
        at = 0.05 + b * bar; c = PROG[b % 4]; T = tones(c, 4); up = T + [n + 12 for n in T] + [T[0] + 24]
        seq = [0, 1, 2, 3, 2, 3, 4, 5, 4, 5, 6, 5, 4, 3, 2, 1]        # sixteen steps that climb, like a chart
        for i, j in enumerate(seq): N.append((at + i * s, s * 0.9, 0, up[j], 70 + 3 * j + (10 if i % 4 == 0 else 0)))
        for p in range(4):
            for n in T[:2]: N.append((at + p * beat, 0.2, 1, n - 12, 82 if p in (0, 2) else 66))
        for n in T: N.append((at, bar * 0.98, 4, n, 46))
        N.append((at, beat * 1.8, 2, k(CH[c][0], 2), 92)); N.append((at + 2.5 * beat, beat, 2, k(CH[c][0], 2) + 7, 74))
        for i in range(16): N.append((at + i * s, 0.03, 9, HAT, 50 if i % 4 == 0 else 30))
        N.append((at, 0.1, 9, KICK, 84)); N.append((at + 2 * beat, 0.1, 9, 37, 60))
    for b0 in range(2, bars, 4): motif(N, 3, 0.05 + b0 * bar, beat, o=5, vel=108)
    return finish(render(N, BODY + 5.6, S) * 0.5), S, (3, 5, 0)


def calm():
    """Interviews, business, guides: piano, a string section far back, upright bass."""
    S = {0: (0, 0, 58), 1: (0, 48, 70), 2: (0, 32, 64), 3: (0, 0, 64), 9: (128, 0, 64)}
    beat, e, bar, bars = grid(78); N = []
    for b in range(bars):
        at = 0.05 + b * bar; c = PROG[b % 4]; T = tones(c, 3)
        pat = [T[0], T[2], T[1] + 12, T[2], T[0] + 12, T[2], T[1] + 12, T[2]]
        for i, n in enumerate(pat): N.append((at + i * e, e * 1.9, 0, n, 66 + (8 if i == 0 else 0)))
        for n in tones(c, 4): N.append((at, bar * 1.02, 1, n, 44))
        N.append((at, beat * 2, 2, k(CH[c][0], 2), 80)); N.append((at + 2 * beat, beat * 2, 2, k(CH[c][0], 2) + 7, 66))
    for b0 in range(1, bars, 4): motif(N, 3, 0.05 + b0 * bar, beat, o=5, vel=92, hold=3)
    return finish(render(N, BODY + 5.6, S) * 0.5, wet=0.2), S, (3, 5, 1)


def light():
    """Prices, offers, updates: plucked strings bouncing, glockenspiel, a whistle, shaker and claps."""
    S = {0: (0, 45, 50), 1: (0, 78, 80), 2: (0, 32, 64), 3: (0, 9, 64), 9: (128, 0, 64)}
    beat, e, bar, bars = grid(108); N = []
    for b in range(bars):
        at = 0.05 + b * bar; c = PROG[b % 4]; T = tones(c, 4)
        for p in (0, 2): N.append((at + p * beat, 0.25, 0, T[0] - 12, 92))
        for p in (1, 3, 3.5):
            for n in T: N.append((at + p * beat, 0.2, 0, n, 76))
        N.append((at, beat * 0.9, 2, k(CH[c][0], 2), 88)); N.append((at + 2 * beat, beat * 0.9, 2, k(CH[c][0], 2) + 7, 78))
        for i in range(8): N.append((at + i * e, 0.06, 9, SHAKER, 54 if i % 2 == 0 else 38))
        for p in (1, 3): N.append((at + p * beat, 0.1, 9, CLAP, 48))
        if b % 4 == 3:                                              # a little whistle answer at the turn
            for i, n in enumerate(('A', 'B', 'A', 'F#')): N.append((at + 2 * beat + i * e, e * 0.9, 1, k(n, 5), 70))
    for b0 in range(2, bars, 4): motif(N, 3, 0.05 + b0 * bar, beat, o=5, vel=84)
    return finish(render(N, BODY + 5.6, S) * 0.5), S, (3, 5, 0)


def low():
    """Delays, setbacks, rumours: slow and held back. Low piano, cello, shimmering strings far away, soft timpani."""
    S = {0: (0, 0, 60), 1: (0, 44, 72), 2: (0, 43, 64), 3: (0, 42, 56), 9: (128, 0, 64), 5: (0, 47, 64)}
    beat, e, bar, bars = grid(66); N = []
    prog = ['Bm', 'G', 'D', 'A']
    for b in range(bars):
        at = 0.05 + b * bar; c = prog[b % 4]; T = tones(c, 3)
        for n in tones(c, 4)[:2]: N.append((at, bar * 1.02, 1, n, 46))
        N.append((at, bar, 2, k(CH[c][0], 1), 70))
        N.append((at, beat * 3.5, 0, T[0] - 12, 70)); N.append((at + beat, beat * 3, 0, T[2], 54)); N.append((at + 2.5 * beat, beat * 1.5, 0, T[1] + 12, 50))
        if b % 2 == 0: N.append((at, 1.5, 5, k(CH[c][0], 2), 58))
    for b0 in range(1, bars, 4): motif(N, 3, 0.05 + b0 * bar, beat * 1.5, o=3, vel=66, hold=2)
    return finish(render(N, BODY + 5.6, S) * 0.5, wet=0.26), S, (3, 3, 1)


def breaking():
    """Breaking only: urgent strings, timpani, a brass call on the four notes, a bell."""
    S = {0: (0, 48, 50), 1: (0, 61, 78), 2: (0, 43, 64), 3: (0, 14, 64), 5: (0, 47, 64), 9: (128, 0, 64)}
    beat, e, bar, bars = grid(138); N = []
    prog = ['D', 'D', 'Bm', 'A']
    for b in range(bars):
        at = 0.05 + b * bar; c = prog[b % 4]; r = k(CH[c][0], 3)
        for i in range(8):                                          # the driving string figure
            N.append((at + i * e, e * 0.55, 0, r, 96 if i % 4 == 0 else 78)); N.append((at + i * e, e * 0.55, 0, r + 7, 70))
        N.append((at, bar, 2, k(CH[c][0], 1), 84))
        for p, v in ((0, 104), (3.5, 80)): N.append((at + p * beat, 0.6, 5, k(CH[c][0], 2), v))
        for i in range(8): N.append((at + i * e, 0.04, 9, HAT, 52))
        for p in (1, 3): N.append((at + p * beat, 0.1, 9, SNARE, 84))
        if b % 4 == 3:
            for q in range(8): N.append((at + 3 * beat + q * e / 4, 0.03, 9, SNARE, 50 + 7 * q))
        if b % 4 == 0: N.append((at, 2.0, 3, k('D', 4), 86)); N.append((at, 0.5, 9, CRASH, 76))
    for b0 in range(1, bars, 2):
        for o in (4, 5): motif(N, 1, 0.05 + b0 * bar, beat, o=o - 0, vel=104 if o == 4 else 84, hold=1.8)
    return finish(render(N, BODY + 5.6, S) * 0.5, wet=0.16), S, (1, 4, 1)


def under_voice():
    """Under Mohammad's narration: held strings and a few harp notes, nothing that competes with a voice."""
    S = {0: (0, 48, 64), 1: (0, 46, 64), 2: (0, 32, 64), 3: (0, 46, 64), 9: (128, 0, 64)}
    beat, e, bar, bars = grid(70); N = []
    for b in range(bars):
        at = 0.05 + b * bar; c = PROG[b % 4]
        for n in tones(c, 3): N.append((at, bar * 1.03, 0, n, 42))
        N.append((at, bar, 2, k(CH[c][0], 2), 58))
        T = tones(c, 4); N.append((at + beat, beat * 2, 1, T[0], 50)); N.append((at + 3 * beat, beat * 2, 1, T[2], 46))
    motif(N, 3, 0.05 + 2 * bar, beat * 1.5, o=4, vel=66, hold=2)
    return finish(render(N, BODY + 5.6, S) * 0.42, wet=0.24), S, (3, 4, 1)


def jingle_notes(S, lead, o, kind):
    """The four notes on the mood's lead voice, then a landing chord. kind: 0 plain, 1 with a drum hit, 2 hijaz."""
    step = 0.15; dur = 3.6; ts = [0.1 + i * step for i in range(4)]; hit = ts[-1] + step; N = []
    notes = ['D', 'Eb', 'F#', 'A'] if kind == 2 else MOTIF
    for i, n in enumerate(notes):
        N.append((ts[i], step * 1.2 if i < 3 else 1.8, lead, k(n, o + (1 if (i == 3 and kind != 2) else 0)), 112))
    chord = [c for c in S if c not in (2, 9, lead)]
    for c in chord[:2]:
        for n in tones('D', 4 if S[c][1] not in (43, 47) else 3): N.append((hit, dur - hit - 0.2, c, n, 92))
    N.append((hit, 1.6, 2, key('D2'), 96))
    if kind == 1: N.append((hit, 0.2, 9, KICK, 100)); N.append((hit, 0.6, 9, CRASH, 70))
    if kind == 2: N.append((hit, 0.2, 9, CONGA_L, 100)); N.append((hit, 0.1, 9, TAMB, 70))
    return _fade(finish(render(N, dur, S) * 0.5, wet=0.2), dur - 1.1, dur)


def piano_pop():
    """Driving piano pop: piano eighths, bass, full kit, strings lifting in the second half."""
    S = {0: (0, 0, 54), 1: (0, 48, 76), 2: (0, 33, 64), 3: (0, 0, 64), 9: (128, 0, 64)}
    beat, e, bar, bars = grid(128); N = []
    for b in range(bars):
        at = 0.05 + b * bar; c = PROG[b % 4]; T = tones(c, 4)
        for i in range(8):
            v = 90 if i in (0, 3, 6) else 68
            for n in T: N.append((at + i * e, e * 0.75, 0, n, v))
            N.append((at + i * e, e * 0.8, 2, k(CH[c][0], 2), 96 if i % 2 == 0 else 78))
            N.append((at + i * e, 0.05, 9, HAT, 60 if i % 2 == 0 else 42))
        N.append((at, beat * 0.9, 0, k(CH[c][0], 2), 92)); N.append((at, beat * 0.9, 0, k(CH[c][0], 3), 84))
        for p in range(4): N.append((at + p * beat, 0.1, 9, KICK, 100 if p % 2 == 0 else 78))
        for p in (1, 3): N.append((at + p * beat, 0.1, 9, SNARE, 94))
        N.append((at + 3.5 * beat, 0.2, 9, OHAT, 54))
        if b % 4 == 0: N.append((at, 0.6, 9, CRASH, 78))
        if b >= 4:
            for n in T: N.append((at, bar * 0.95, 1, n + 12, 56))
        if b % 4 == 3:
            for q in range(4): N.append((at + 3 * beat + q * e / 2, 0.05, 9, SNARE, 60 + 10 * q))
    for b0 in range(2, bars, 4):
        for o in (5, 6): motif(N, 3, 0.05 + b0 * bar, beat, o=o, vel=108 if o == 5 else 84)
    return finish(render(N, BODY + 5.6, S) * 0.5), S, (3, 5, 1)


def adventure():
    """Orchestral adventure: galloping strings, horns and trumpet on the four notes, timpani and a marching snare."""
    S = {0: (0, 48, 50), 1: (0, 60, 78), 2: (0, 43, 64), 3: (0, 56, 64), 5: (0, 47, 64), 9: (128, 0, 64)}
    beat, e, bar, bars = grid(132); s = e / 2; N = []
    for b in range(bars):
        at = 0.05 + b * bar; c = PROG[b % 4]; T = tones(c, 3)
        for p in range(4):                                           # da, da-da: the gallop
            t = at + p * beat
            for n in (T[0], T[2]): N.append((t, e * 0.6, 0, n, 96));
            for q in (2, 3):
                for n in (T[1] + 12, T[2]): N.append((t + q * s, s * 0.7, 0, n, 74))
        for n in tones(c, 4): N.append((at, bar * 0.9, 1, n - 12, 62))
        N.append((at, beat * 1.8, 2, k(CH[c][0], 1), 92)); N.append((at + 2 * beat, beat * 1.8, 2, k(CH[c][0], 1), 84))
        for p, v in ((0, 104), (2.5, 82)): N.append((at + p * beat, 0.5, 5, k(CH[c][0], 2), v))
        for p in (1, 3):
            N.append((at + p * beat, 0.08, 9, SNARE, 90))
            for q in (2, 3): N.append((at + p * beat - (4 - q) * s / 1.0 + s * 2, 0.04, 9, SNARE, 52))
        if b % 4 == 0: N.append((at, 0.8, 9, CRASH, 80))
    for b0 in range(2, bars, 4):
        motif(N, 3, 0.05 + b0 * bar, beat, o=4, vel=112, hold=2.2)
        motif(N, 1, 0.05 + b0 * bar, beat, o=3, vel=96, hold=2.2)
    return finish(render(N, BODY + 5.6, S) * 0.5, wet=0.18), S, (3, 4, 1)


def synth_pop():
    """Modern synth pop: four-on-the-floor kick, bouncing synth bass, bright chord stabs, a plucked pattern, lead on the four notes."""
    S = {0: (0, 90, 54), 1: (0, 4, 78), 2: (0, 38, 64), 3: (0, 80, 64), 9: (128, 0, 64)}
    beat, e, bar, bars = grid(124); s = e / 2; N = []
    for b in range(bars):
        at = 0.05 + b * bar; c = PROG[b % 4]; T = tones(c, 4); r = k(CH[c][0], 2)
        for p in range(4):
            N.append((at + p * beat, 0.1, 9, KICK, 104))
            N.append((at + p * beat + e, 0.12, 9, OHAT, 52))
            N.append((at + p * beat, e * 0.8, 2, r, 100)); N.append((at + p * beat + e, e * 0.8, 2, r + 12, 84))
        for p in (1, 3): N.append((at + p * beat, 0.1, 9, CLAP, 86)); N.append((at + p * beat, 0.1, 9, SNARE, 60))
        for p in (0, 1.5, 3):
            for n in T: N.append((at + p * beat, e * 0.9, 0, n, 82))
        up = T + [T[0] + 12]
        for i in range(16): N.append((at + i * s, s * 0.8, 1, up[(i * 3) % 4] + 12, 58 + (10 if i % 4 == 0 else 0)))
        if b % 4 == 0: N.append((at, 0.6, 9, CRASH, 70))
        if b % 4 == 3:
            for q in range(8): N.append((at + 3 * beat + q * s / 2, 0.04, 9, SNARE, 44 + 7 * q))
    for b0 in range(2, bars, 4): motif(N, 3, 0.05 + b0 * bar, beat, o=5, vel=92, hold=2.2)
    return finish(render(N, BODY + 5.6, S) * 0.5), S, (3, 5, 1)


def tropical():
    """Sunny and light on its feet: steel drums on the melody, marimba on the offbeats, bass, shaker, congas."""
    S = {0: (0, 12, 50), 1: (0, 114, 76), 2: (0, 33, 64), 3: (0, 114, 64), 9: (128, 0, 64)}
    beat, e, bar, bars = grid(112); s = e / 2; N = []
    ans = [('F#', 5), ('A', 5), ('B', 5), ('A', 5), ('F#', 5), ('E', 5), ('D', 5)]
    for b in range(bars):
        at = 0.05 + b * bar; c = PROG[b % 4]; T = tones(c, 4); r = k(CH[c][0], 2)
        for p in range(4):
            for n in T: N.append((at + p * beat + e, e * 0.7, 0, n, 80))          # marimba on every "and"
        for p, n, v in ((0, r, 98), (1.5, r + 7, 80), (2, r + 12, 88), (3, r + 7, 80)): N.append((at + p * beat, beat * 0.7, 2, n, v))
        for i in range(16): N.append((at + i * s, 0.04, 9, SHAKER, 56 if i % 4 == 0 else (44 if i % 2 == 0 else 30)))
        N.append((at, 0.1, 9, KICK, 92)); N.append((at + 2 * beat, 0.1, 9, KICK, 84))
        for p in (1.5, 3): N.append((at + p * beat, 0.08, 9, RIM, 76))
        for p, kk, v in ((0.5, CONGA_M, 56), (1, CONGA_O, 72), (2.5, CONGA_M, 56), (3, CONGA_L, 72), (3.5, CONGA_L, 64)):
            N.append((at + p * beat, 0.15, 9, kk, v))
    for b0 in range(1, bars, 4):
        motif(N, 3, 0.05 + b0 * bar, beat, o=5, vel=104, hold=1.6)
    for b0 in range(3, bars, 4):
        for i, (n, o) in enumerate(ans):
            N.append((0.05 + b0 * bar + i * e, e * (0.9 if i < 6 else 3), 1, k(n, o), 92))
    return finish(render(N, BODY + 5.6, S) * 0.5), S, (3, 5, 0)


# ---- energetic: three rock takes on distorted guitars (card adv-20261228-to-p1-energetic-mood-and-music-table) --------
TOM_H, TOM_M, TOM_L = 50, 47, 43


def amp(st, drive=14.0):
    """A guitar amp and cabinet in software: more gain, then the fizz above 5 kHz and the mud below 90 Hz taken off."""
    from pedalboard import Distortion, LowpassFilter, PeakFilter
    return Pedalboard([HighpassFilter(90), Distortion(drive_db=drive), PeakFilter(160, gain_db=4, q=0.7),
                       PeakFilter(3200, gain_db=-4, q=0.9), LowpassFilter(4200), LowpassFilter(4800),
                       Compressor(threshold_db=-14, ratio=3, attack_ms=5, release_ms=120)])(st.astype(np.float32), SR)


def power(N, t, d, root, ch, vel):
    for n in (root, root + 7, root + 12): N.append((t, d, ch, n, vel))


def human(N, seed, t=0.009, v=7):
    """A player's hand: each note a few milliseconds early or late and a little harder or softer."""
    r = random.Random(seed)
    return [(max(0, a + r.uniform(-t, t)), d, ch, n, max(1, min(127, int(vel + r.uniform(-v, v))))) for a, d, ch, n, vel in N]


def mix(G, R, S_g, S_r, drive, lead, S_l):
    secs = BODY + 5.6
    y = amp(render(G, secs, S_g), drive) * 0.34 + render(R, secs, S_r) * 0.85
    return finish(y + amp(render(lead, secs, S_l), drive - 4) * 0.26, wet=0.10)


def rock_jingle():
    """The four notes as the band plays them: lead guitar in two octaves through the amp, then one open power chord (no
    third: through an amp a full chord turns to mud) with clean bass, kick and cymbal, dying away like a real one."""
    dur, step = 3.6, 0.15
    ts = [0.1 + i * step for i in range(4)]
    hit = ts[-1] + step
    G, R, L = [], [], []
    for i, n in enumerate(MOTIF):
        up = 1 if i == 3 else 0
        for o, v in ((5, 116), (4, 100)):
            L.append((ts[i], step * 0.95 if i < 3 else 1.5, 3, k(n, o + up), v))
        R.append((ts[i], step * 0.9, 2, k('D', 1), 96))
        R.append((ts[i], 0.08, 9, SNARE, 70 + 12 * i))
    for ch in (0, 1):
        power(G, hit, 2.4, k('D', 2), ch, 116)
    R += [(hit, 2.4, 2, k('D', 1), 108), (hit, 0.2, 9, KICK, 116), (hit, 1.8, 9, CRASH, 100)]
    g = amp(render(G, dur, {0: (0, 30, 20), 1: (0, 29, 108)}), 10.0) * 0.34
    lead = amp(render(L, dur, {3: (0, 29, 64)}), 6.0) * 0.40
    r = render(R, dur, {2: (0, 34, 64), 9: (128, 0, 64)}) * 0.85
    t = np.arange(g.shape[1]) / SR
    ring = np.exp(-np.maximum(0, t - hit - 0.15) / 0.75)     # the amp holds a chord flat; a struck one dies away
    return _fade(finish(g * ring + lead * np.exp(-np.maximum(0, t - hit) / 0.6) + r, wet=0.22), dur - 1.1, dur)


ROCK_END = {0: (0, 30, 64), 9: (128, 0, 64)}, (0, 4, 1)      # the closing four notes on the distorted guitar


def hard_rock():
    """Hard rock, a step slower and wider: open power chords ringing, a muted riff between them, big drums, lead guitar on the four notes."""
    S_g = {0: (0, 30, 20), 1: (0, 29, 108)}; S_l = {3: (0, 30, 64)}; S_r = {2: (0, 34, 64), 9: (128, 0, 64)}
    beat, e, bar, bars = grid(134); s = e / 2; G = []; R = []; L = []
    for b in range(bars):
        at = 0.05 + b * bar; c = PROG[b % 4]; r = k(CH[c][0], 2)
        for ch in (0, 1):
            power(G, at, beat * 1.4, r, ch, 116)                        # the chord rings
            for i in (3, 4, 5):                                         # muted eighths answer it
                power(G, at + i * e, e * 0.45, r, ch, 86)
            power(G, at + 3 * beat, e * 0.9, r + (5 if b % 2 == 0 else 7), ch, 104)
            power(G, at + 3.5 * beat, e * 0.9, r, ch, 104)
        for i in range(8): R.append((at + i * e, e * 0.85, 2, r - 12, 100 if i % 2 == 0 else 82))
        for p in (0, 2, 2.5): R.append((at + p * beat, 0.1, 9, KICK, 108))
        for p in (1, 3): R.append((at + p * beat, 0.12, 9, SNARE, 112))
        for i in range(8): R.append((at + i * e, 0.05, 9, RIDE if b >= 4 else HAT, 64 if i % 2 == 0 else 46))
        if b % 4 == 0: R.append((at, 0.9, 9, CRASH, 98))
        if b % 4 == 3:
            for q, d in enumerate((SNARE, TOM_H, TOM_M, TOM_L)): R.append((at + 3 * beat + q * e / 2, 0.08, 9, d, 96))
    for b0 in range(2, bars, 4):
        motif(L, 3, 0.05 + b0 * bar, beat, o=5, vel=118, hold=2.4)
        motif(L, 3, 0.05 + b0 * bar, beat, o=4, vel=96, hold=2.4)      # doubled an octave below, as two guitars would
    return mix(G, R, S_g, S_r, 12.0, L, S_l), *ROCK_END


def rock_anthem():
    """Stadium rock: one big chord a bar left to ring, a second guitar picking the chord's notes, a stomping beat, lead guitar on the four notes."""
    S_g = {0: (0, 30, 20), 1: (0, 29, 108)}; S_l = {3: (0, 30, 64)}; S_r = {2: (0, 34, 64), 9: (128, 0, 64)}
    beat, e, bar, bars = grid(122); G = []; R = []; L = []
    for b in range(bars):
        at = 0.05 + b * bar; c = PROG[b % 4]; r = k(CH[c][0], 2)
        power(G, at, bar * 0.95, r, 0, 114)
        power(G, at + 2.5 * beat, beat * 1.4, r, 0, 100)
        arp = [r + 12, r + 19, r + 24, r + 19, r + 28, r + 24, r + 19, r + 24]
        for i, n in enumerate(arp): G.append((at + i * e, e * 1.6, 1, n, 92 if i % 2 else 102))
        for p, d in ((0, 1.4), (1.5, 0.45), (2, 1.4), (3.5, 0.45)): R.append((at + p * beat, d * beat, 2, r - 12, 102))
        for p in (0, 1.5, 2): R.append((at + p * beat, 0.1, 9, KICK, 110))
        for p in (1, 3): R.append((at + p * beat, 0.12, 9, SNARE, 114))
        for i in range(4): R.append((at + i * beat, 0.05, 9, OHAT if b >= 4 and i == 3 else HAT, 66))
        if b % 2 == 0: R.append((at, 0.9, 9, CRASH, 96))
        if b % 4 == 3:
            for q, d in enumerate((TOM_H, TOM_M, TOM_L, TOM_L)): R.append((at + 3 * beat + q * e / 2, 0.08, 9, d, 98))
    for b0 in range(2, bars, 4):
        motif(L, 3, 0.05 + b0 * bar, beat, o=5, vel=118, hold=2.6)
    return mix(human(G, 1), human(R, 2, 0.006, 6), S_g, S_r, 12.0, human(L, 3, 0.006, 4), S_l), *ROCK_END


def riff_rock():
    """Riff rock: guitars and bass play one low riff together, chords punch in on the accents, a swinging shuffle on the drums, lead guitar on the four notes."""
    S_g = {0: (0, 30, 20), 1: (0, 30, 108)}; S_l = {3: (0, 29, 64)}; S_r = {2: (0, 34, 64), 9: (128, 0, 64)}
    beat, e, bar, bars = grid(138); G = []; R = []; L = []
    steps = [(0, 0, 1.0), (1, 0, 0.5), (1.5, 3, 0.5), (2, 5, 1.0), (3, 3, 0.5), (3.5, 0, 0.5)]   # root, root, b3, 4, b3, root
    for b in range(bars):
        at = 0.05 + b * bar; c = PROG[b % 4]; r = k(CH[c][0], 2)
        for p, iv, d in steps:
            for ch in (0, 1): G.append((at + p * beat, d * beat * 0.9, ch, r + iv, 108)); G.append((at + p * beat, d * beat * 0.9, ch, r + iv + 12, 96))
            R.append((at + p * beat, d * beat * 0.9, 2, r + iv - 12, 104))
        if b % 2 == 1:
            for ch in (0, 1): power(G, at + 3 * beat, beat * 0.9, r + 7, ch, 112)
        for p in (0, 2, 2.5): R.append((at + p * beat, 0.1, 9, KICK, 108))
        for p in (1, 3): R.append((at + p * beat, 0.12, 9, SNARE, 112))
        for i in range(8): R.append((at + i * e, 0.05, 9, RIDE, 70 if i % 2 == 0 else 44))
        if b % 4 == 0: R.append((at, 0.9, 9, CRASH, 98))
        if b % 4 == 3:
            for q, d in enumerate((SNARE, SNARE, TOM_M, TOM_L)): R.append((at + 3 * beat + q * e / 2, 0.08, 9, d, 96))
    for b0 in range(2, bars, 4):
        motif(L, 3, 0.05 + b0 * bar, beat, o=5, vel=118, hold=2.4)
    return mix(human(G, 4), human(R, 5, 0.006, 6), S_g, S_r, 12.0, human(L, 6, 0.006, 4), S_l), *ROCK_END


def _guitar_jingle(spanish):
    step = 0.15; dur = 3.6; ts = [0.1 + k * step for k in range(4)]; hit = ts[-1] + step; N = []
    for k, nt in enumerate(GTR_MOTIF):
        N.append((ts[k], step * 1.2 if k < 3 else 1.6, LEAD, key(nt), 115))
    for r in range(3 if spanish else 1):
        strum(N, hit + r * 0.09, D, dur - hit - 0.2, GTR, 108 - 14 * r, gap=0.022 if r == 0 else 0.012)
    N.append((hit, 0.2, DR, CONGA_L, 100)); N.append((hit, 0.1, DR, CLAP if spanish else CLAVE, 70))
    N.append((hit, 1.5, BASS, key('D2'), 100))
    return _fade(finish(render(N, dur, SETUP) * 0.5, wet=0.2), dur - 1.1, dur)


def _fade(st, a, b):
    """Silence after b, with a fade from a."""
    n = st.shape[1]
    g = np.ones(n)
    i, j = int(a * SR), min(n, int(b * SR))
    g[i:j] = np.linspace(1, 0, j - i) ** 1.5
    g[j:] = 0
    return st * g


TIGHT = (0.55, 0.45, 1.08)                        # shorter held notes, less reverb, 8% more tempo: the set he accepted
MOODS = {'launch': (launch, TIGHT), 'numbers': (numbers, TIGHT), 'calm': (calm, TIGHT), 'light': (light, TIGHT),
         'low': (low, TIGHT), 'breaking': (breaking, TIGHT), 'under_voice': (under_voice, TIGHT),
         # the six candidates for the energetic mood, with the settings they were rendered with
         'rumba': (rumba, (1.0, 1.0, 1.0)), 'latin': (latin, (1.0, 1.0, 1.0)), 'piano_pop': (piano_pop, (1.0, 0.5, 1.0)),
         'adventure': (adventure, (1.0, 0.5, 1.0)), 'synth_pop': (synth_pop, (1.0, 0.5, 1.0)),
         'tropical': (tropical, (1.0, 0.5, 1.0)),
         # the energetic mood he chose, 28 Dec 2026, as rendered in the takes he heard
         **{n: (f, (1.0, 0.45, 1.0)) for n, f in (('hard_rock', hard_rock), ('rock_anthem', rock_anthem), ('riff_rock', riff_rock))}}
ROCK = ('hard_rock', 'rock_anthem', 'riff_rock')
ENERGETIC = None                                  # his pick goes here; None keeps today's sound for that mood


def _play(name, secs):
    """(bed, jingle) as float stereo, before levelling."""
    global DUR, WET, TEMPO, BODY
    fn, (DUR, WET, TEMPO) = MOODS[name]
    BODY = float(secs)
    try:
        got = fn()
        if isinstance(got, tuple):
            bed, setup, (lead, o, kind) = got
            if name in ROCK:
                return bed, rock_jingle
            return bed, lambda: jingle_notes(setup, lead, o, kind)
        return got, lambda: _guitar_jingle(name == 'rumba')
    finally:
        BODY = 16.4


def _name(style):
    return style[len(PREFIX):] if style.startswith(PREFIX) else style


def _level(st, path, loud, peak):
    """A file at `loud` LUFS whose true peak stays under `peak` dBFS. Recorded hits stand 13 to 16 dB over the loudness,
    today's synth beds about 9; the Final file station raises a finished Reel to -14 LUFS only as far as its peak allows,
    so without this a Reel on these beds went out about 4 dB quieter. Only the hits are touched (a look-ahead limiter at
    four times the rate); the gain is a plain one."""
    import subprocess
    import sonic
    import soundfile as sf
    raw = path + '.lv.wav'
    st = st / (np.max(np.abs(st)) + 1e-9) * 0.5
    sf.write(raw, st.T, SR, subtype='FLOAT')
    try:
        gain = loud - sonic._lufs(raw)
        for _ in range(3):
            af = (f'volume={gain:.3f}dB,aresample={SR * 4},alimiter=limit={10 ** (peak / 20):.5f}:attack=4:release=60:level=false,'
                  f'aresample={SR}')
            subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-i', raw, '-af', af, '-c:a']
                           + (['libmp3lame', '-b:a', '192k'] if path.endswith('.mp3') else ['pcm_s16le']) + [path], check=True)
            off = loud - sonic._lufs(path)
            if abs(off) < 0.15:
                break
            gain += off
    finally:
        os.remove(raw)
    return path


BED_PEAK, JINGLE_PEAK = -4.0, -6.0                # the bed is laid 2 dB lower (outro.append), so both meet at -6


def bed(style, path, secs=40.0):
    """The mood's bed for a clip of `secs`, two seconds longer, at -18 LUFS like every bed. Same notes, same file."""
    y, _ = _play(_name(style), secs)
    return _level(y[:, :int((secs + 2.0) * SR)], path, -18, BED_PEAK)


def jingle(style, path):
    """The four notes on the mood's own lead voice, at -14 LUFS, timed as sonic.beats says, so the end card moves on them."""
    _, j = _play(_name(style), 4.0)
    return _level(j(), path, -14, JINGLE_PEAK)


# ---- which mood a story takes ---------------------------------------------------------------------------------------
# The label first, the kind of news where it says more than the label. ENERGETIC, retro and Hijaz are answered by None.
LABEL_MOOD = {'متوفر الآن': 'launch', 'متاح الآن': 'launch', 'صدر': 'launch',
              'أرقام': 'numbers', 'إحصائيات': 'numbers', 'إنجاز': 'numbers', 'التقييمات': 'numbers',
              'حوار': 'calm', 'دليل': 'calm', 'رأي': 'calm', 'تقرير': 'calm',
              'السعر': 'light', 'تحديث': 'light',
              'تأجيل': 'low', 'شائعة': 'low', 'تسريب': 'low',
              'نظرة أولى': 'energetic', 'موعد الإصدار': 'energetic', 'جديد': 'energetic', 'رسمي': 'energetic',
              'فعالية': 'energetic'}
KIND_MOOD = {}
for _m, _ks in {'numbers': 'sales results numbers famitsu record records milestone players charts reviews',
                'light': 'offer deal price', 'low': 'delay cancelled cancellation closure layoffs shutdown apology rumour leak',
                'calm': 'interview business guide'}.items():
    KIND_MOOD.update({k: _m for k in _ks.split()})


def mood_by_kind(job):
    """The map before the table (26 Dec 2026), kept as its undo: ops/cadence.json "theme_table" false."""
    import certainty as CT
    import opener as OP
    old = OP.flavour_today(job)
    if old in ('retro', 'hijaz'):
        return None
    if old == 'breaking' or CT.stated(job) == 'breaking':
        return 'breaking'
    if job.get('tribute'):
        return 'calm'
    if CT.derive(job) == 'unverified':
        return 'low'
    kinds = [str(job.get(k) or '').lower() for k in ('kind_news', 'kind')]
    m = next((KIND_MOOD[k] for k in kinds if k in KIND_MOOD), None) or LABEL_MOOD.get(str(job.get('label') or '').strip(), 'energetic')
    if m in ('launch', 'energetic') and CT.unsure(job):
        return 'calm'                             # a report never sounds like a confirmed launch (2 Dec 2026)
    return ENERGETIC if m == 'energetic' else m


# ---- the table: which of our moods each kind of news may use, and the game's tone (Mohammad, 28 Dec 2026) -------------
# card adv-20261228-to-p1-energetic-mood-and-music-table. The first option is the calmer game's; "energetic" is for an
# exciting game; two options with no tone between them take turns. None: today's sound (gulf is Hijaz, retro 8-bit).
TABLE = {'breaking': ('breaking',), 'announcement': ('launch', 'energetic'), 'date': ('launch', 'energetic'),
         'first_look': ('launch', 'energetic'), 'out_now': ('launch', 'energetic'), 'update': ('light', 'energetic'),
         'offer': ('light', 'energetic'), 'demo': ('light', 'energetic'), 'numbers': ('numbers',),
         'record': ('numbers', 'energetic'), 'reviews': ('numbers', 'calm'), 'comparison': ('numbers', 'calm'),
         'interview': ('calm',), 'people': ('calm',), 'business': ('calm',), 'report': ('calm',), 'denial': ('calm',),
         'rumour': ('low', 'calm'), 'bad': ('low',), 'event': ('launch', 'energetic'), 'mods': ('light', 'energetic'),
         'arabic': ('gulf', 'light'), 'gulf': ('gulf',), 'old': ('retro',), 'guide': ('calm', 'energetic'),
         'look_ahead': ('launch', 'light'), 'recap': ('light', 'calm'), 'narrated': ('under_voice',)}
ENERGETIC_TAKES = ('hard_rock', 'rock_anthem')            # riff_rock is left out: he did not like it on the Tarkov Reel
EXCITING = {'horror', 'thriller', 'action', 'shooter', 'fighting', 'racing', 'action-adventure', 'fps', 'battle royale',
            'survival horror', 'hack and slash', 'soulslike'}
CALM_GAMES = {'simulation', 'puzzle', 'visual novel', 'family', 'cozy', 'farming', 'narrative', 'board', 'casual', 'educational',
              'point and click', 'life sim', 'multi'}      # with an exciting genre beside it, both fit and they take turns
ROW_KIND = {}
for _r, _ks in {'bad': 'delay cancelled cancellation closure layoffs shutdown apology outage breach security lawsuit death',
                'rumour': 'rumour rumor leak', 'record': 'record records milestone',
                'numbers': 'sales results numbers famitsu players charts', 'reviews': 'review reviews',
                'comparison': 'comparison versus', 'offer': 'offer deal price free', 'demo': 'demo beta playtest test',
                'interview': 'interview statement', 'people': 'people person hire', 'business': 'business acquisition',
                'denial': 'denial', 'mods': 'mod mods', 'recap': 'recap weekly', 'look_ahead': 'look_ahead lookahead releases',
                'guide': 'guide explainer spotlight', 'update': 'update patch', 'event': 'event show collab',
                'date': 'date release_date', 'out_now': 'release launch out_now', 'first_look': 'trailer teaser reveal'}.items():
    ROW_KIND.update({k: _r for k in _ks.split()})
ROW_LABEL = {'متوفر الآن': 'out_now', 'متاح الآن': 'out_now', 'صدر': 'out_now', 'أرقام': 'numbers', 'إحصائيات': 'numbers',
             'إنجاز': 'record', 'التقييمات': 'reviews', 'مقارنة': 'comparison', 'حوار': 'interview', 'تصريح': 'interview',
             'دليل': 'guide', 'رأي': 'guide', 'تقرير': 'report', 'نفي': 'denial', 'السعر': 'offer', 'تحديث': 'update',
             'تجربة': 'demo', 'ديمو': 'demo', 'تأجيل': 'bad', 'شائعة': 'rumour', 'تسريب': 'rumour', 'نظرة أولى': 'first_look',
             'موعد الإصدار': 'date', 'فعالية': 'event', 'جديد': 'announcement', 'رسمي': 'announcement'}
# A desk files some bad news as plain "news" (the Gundam online shutdown, 28 Dec 2026): the headline is read as well.
BAD_WORDS = re.compile('ستتوقف|سيتوقف|تتوقف|يتوقف|توقف (?:خدم|خواد|اللعبة|لعبة|دعم)|إيقاف|إغلاق|تغلق|يغلق|ستغلق|تسريح|تأجيل|تأجّل|تؤجل|يؤجل|'
                       'إلغاء|تلغي|يلغي|أُلغي|ألغت|وفاة|رحيل|اختراق|نهاية (?:خدم|الخدم|دعم)|انتهاء (?:خدم|الخدم|دعم)|اعتذار|'
                       'يعتذر|تعتذر|دعوى|تحذير|تنبيه|عطل|فضيحة|استقال|إفلاس|خسائر')


def _words(job):
    op = job.get('opener') if isinstance(job.get('opener'), dict) else {}
    return ' '.join(' '.join(str(v or '').split()) for v in (job.get('headline'), job.get('hook'), job.get('hook_short'),
                                                             job.get('opener_hook'), op.get('hook'), job.get('title')))


def row(job):
    """The table's row for a story: bad news first, then the kind of news where it says more than the label."""
    import certainty as CT
    import opener as OP
    old, text = OP.flavour_today(job), _words(job)
    label = str(job.get('label') or '').strip()
    kinds = [str(job.get(k) or '').lower() for k in ('kind_news', 'kind')]
    if job.get('voice_master'):
        return 'narrated'
    if old == 'breaking' or CT.stated(job) == 'breaking':
        return 'breaking'
    if old == 'retro':
        return 'old'
    if job.get('tribute'):
        return 'people'
    r = next((ROW_KIND[k] for k in kinds if k in ROW_KIND), None)
    if 'bad' in (r, ROW_LABEL.get(label)) or (label != 'دليل' and BAD_WORDS.search(text)):
        return 'bad'
    if 'rumour' in (r, ROW_LABEL.get(label)) or CT.derive(job) == 'unverified':
        return 'rumour'
    if label == 'بالعربية' or 'arabic' in kinds or job.get('arabic'):
        return 'arabic'
    if old == 'hijaz' and not (label == 'دليل' and 'guide' in kinds):
        return 'gulf'
    if 'list' in kinds or job.get('template') == 'list':
        for w, x in (('مبيع|إيراد|الأعلى|أرقام', 'numbers'), ('بصوت عربي|العربية|بالعربي', 'arabic'), (r'قادمة|إصدارات|\bتصدر', 'look_ahead'),
                     ('حصاد|ملخص|أبرز|الأسبوع الماضي', 'recap')):
            if re.search(w, text):
                return x
        return 'event' if label == 'فعالية' else 'guide'
    if r in (None, 'numbers') and label in ('أرقام', 'إحصائيات', 'إنجاز', '') and 'famitsu' not in kinds and re.search('قياسي', text):
        return 'record'
    r = r or ROW_LABEL.get(label) or 'announcement'
    if 'energetic' in TABLE[r] and TABLE[r][0] == 'launch' and CT.unsure(job):
        return 'report'                           # a report never sounds like a confirmed launch (2 Dec 2026)
    return r


def tone(job):
    """'exciting', 'both' or 'calm', from the job's genre field."""
    g = job.get('genre') or []
    g = {str(x).strip().lower().replace('_', ' ') for x in (g if isinstance(g, (list, tuple)) else re.split('[,/]', str(g)))}
    return 'calm' if not g & EXCITING else 'both' if g & CALM_GAMES else 'exciting'


def _story(name):
    return re.sub(r'(-reel)?(-v\d+)?(\.mp4)?$', '', os.path.basename(str(name or '')))


def rested(names, job, times=None):
    """Of `names`, the one that played longest ago (never: first), from the renders on record; the story's own earlier
    renders do not count, so a re-render keeps its music."""
    try:
        with open(times or os.path.join(ROOT, 'templates', 'assets', 'render-times.json'), encoding='utf-8') as f:
            past = json.load(f)
    except (OSError, ValueError):
        past = []
    me, last = _story(job.get('out') or job.get('name')), {}
    for i, e in enumerate(past):
        m = re.match(r'bed:(\w+)', str(e.get('sound') or ''))
        if m and _story(e.get('name')) != me:
            last[m[1]] = i
    seen = lambda n: max((last.get(x, -1) for x in (('hijaz',) if n == 'gulf' else [PREFIX + t for t in ENERGETIC_TAKES]
                                                    if n == 'energetic' else (PREFIX + n,))), default=-1)
    return min(names, key=lambda n: (seen(n), names.index(n)))


def choose(job):
    """(mood, take, why) by the table; mood gulf or retro: today's sound plays."""
    r, t = row(job), tone(job)
    names = TABLE[r]
    if len(names) == 1:
        m, why = names[0], f'row {r}'
    elif 'energetic' in names and t != 'both':
        m = 'energetic' if t == 'exciting' else names[0]
        why = f'row {r}, {t} game ({", ".join(map(str, job.get("genre") or [])) if isinstance(job.get("genre"), list) else job.get("genre") or "no genre"})'
    else:
        m = rested(names, job)
        why = f'row {r}, {" and ".join(names)} both fit: the one rested longest'
    return m, rested(ENERGETIC_TAKES, job) if m == 'energetic' else m, why


def own_music(job):
    """False when the footage's own sound plays: the actual audio comes first and the table does not apply to it."""
    t = job.get('track')
    return not t or t == 'bed'


def table_on():
    env = os.environ.get('THEME_TABLE')
    if env in ('0', '1'):
        return env == '1'
    try:
        with open(os.path.join(ROOT, 'ops', 'cadence.json'), encoding='utf-8') as f:
            return json.load(f).get('theme_table') is True
    except (OSError, ValueError):
        return False


def mood(job):
    """The flavour's name without its prefix, or None where today's sound stays (retro, Hijaz)."""
    if not table_on() or not own_music(job):
        return mood_by_kind(job)
    m, take, why = choose(job)
    line = f'themebeds: mood {m}, take {take}: {why}'
    if line not in _SAID:
        _SAID.add(line)
        print(line, flush=True)
    return None if m in ('gulf', 'retro') else take


_SAID = set()


def style_for(job, today):
    """The flavour a Reel takes: rec_<mood> when the switch is on and everything is here, else `today`."""
    if not on():
        return today
    m = mood(job)
    if m is None and table_on() and own_music(job):
        return 'hijaz' if choose(job)[0] == 'gulf' else 'retro'
    return PREFIX + m if m and ready() else today


if __name__ == '__main__':
    cmd = sys.argv[1]
    print(fetch() if cmd == 'fetch' else bed(sys.argv[2], sys.argv[4], float(sys.argv[3])) if cmd == 'bed'
          else jingle(sys.argv[2], sys.argv[3]))
