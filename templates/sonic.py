"""Digital Lounge sonic identity: a short jingle and a quiet background
bed built from the same four-note motif, all synthesised here, so the
music is original and owned (no library, no claims).

Every flavour keeps the motif's shape (four notes, rising, same timing)
and changes the mode, the instruments, the tempo and the rhythm:

    neon       everyday. D F# A E on glass bells.
    hijaz      regional. D Eb F# A on a plucked, oud-like string.
  occasions
    ramadan    hijaz, slow, oud and qanun, a soft frame drum.
    eid        hijaz, bright, oud with bells, the maqsum rhythm.
    halloween  D F A Eb, music box over a low drone, minor.
    christmas  the neon motif on glockenspiel; a soft celesta, one light
               shake of bells a bar (the busier first cut was distracting).
  post types
    stats      sales charts (Famitsu, Circana): fast, a kick and hats,
               sixteenth-note arpeggio that climbs like a counter.
    breaking   a repeated pulse and three pick-up notes before the motif.
    launch     out now and release dates: bright, a light beat.
    digest     the Friday weekly: neon with a soft beat, for under a voice.
    retro      "on this day" release anniversaries (Mohammad, 11 Oct 2026:
               "a little bit 8-bit, like an NES game"): the neon motif on a
               pulse-wave lead with its echo channel, a triangle bass, the
               closing chord as a fast arpeggio, dry like the console.

Retro is chip voices only: two pulse waves, a triangle, volume in 16
steps, a tonal triangle kick (no noise channel, same rule as below).

No noise swells and no saw pads (Mohammad, 28 Sep 2026): both read as a
whoosh or a plane. Percussion is tonal (sine and FM hits), never noise.

`jingle(style, path)` writes about 3.5 seconds at -14 LUFS.
`bed(style, path, bars=16)` writes a seamless loop at -18 LUFS; write it
as .wav, since mp3 pads the ends and clicks when looped.
`under(video, bed, out, jingle_path=None)` lays the bed under a video
with no sound of its own, closing on the jingle.
"""
import os
import subprocess
import numpy as np
from pedalboard import (Pedalboard, Reverb, LowpassFilter, HighpassFilter,
                        Compressor, Limiter, Chorus)

SR = 48000


def hz(note):
    """'D4' / 'Eb5' / 'F#3' -> Hz."""
    names = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
    n, rest = note[0], note[1:]
    acc = 0
    while rest and rest[0] in '#b':
        acc += 1 if rest[0] == '#' else -1
        rest = rest[1:]
    midi = 12 * (int(rest) + 1) + names[n] + acc
    return 440.0 * 2 ** ((midi - 69) / 12)


NEON = dict(motif=['D5', 'F#5', 'A5', 'E6'], chord=['D3', 'A3', 'D4', 'F#4', 'E5'],
            prog=[['D3', 'F#3', 'A3', 'E4'], ['B2', 'D3', 'F#3', 'A3'],
                  ['G2', 'B2', 'D3', 'F#3'], ['A2', 'C#3', 'E3', 'A3']])
HIJAZ = dict(motif=['D5', 'Eb5', 'F#5', 'A5'], chord=['D3', 'A3', 'D4', 'F#4', 'A4'],
             prog=[['D3', 'F#3', 'A3', 'D4'], ['Eb3', 'G3', 'Bb3', 'Eb4'],
                   ['D3', 'F#3', 'A3', 'D4'], ['C3', 'Eb3', 'G3', 'C4']])

# lead: the motif's voice; arp: the bed's arpeggio; drums: a pattern name;
# step: seconds between motif notes in the jingle; sixteenths: arp speed.
FLAVOURS = {
    'neon':      dict(NEON, lead='bell', arp='bell', bpm=96, step=0.16),
    'hijaz':     dict(HIJAZ, lead='oud', arp='oud', bpm=96, step=0.16),
    'ramadan':   dict(HIJAZ, lead='oud', arp='qanun', bpm=76, step=0.2, drums='daf_slow'),
    'eid':       dict(HIJAZ, chord=['D3', 'A3', 'D4', 'F#4', 'A4', 'D5'], lead='oud+bell',
                      arp='qanun', bpm=108, step=0.14, drums='maqsum'),
    'halloween': dict(motif=['D5', 'F5', 'A5', 'Eb6'], chord=['D2', 'A2', 'D3', 'F3', 'A3'],
                      prog=[['D3', 'F3', 'A3', 'D4'], ['Bb2', 'D3', 'F3', 'A3'],
                            ['G2', 'Bb2', 'D3', 'G3'], ['A2', 'C#3', 'E3', 'G3']],
                      lead='musicbox', arp='musicbox', bpm=84, step=0.2, drone='D2'),
    'christmas': dict(NEON, lead='glock+bell', arp='celesta', bpm=88, step=0.16, drums='sleigh_soft'),
    'stats':     dict(NEON, lead='bell', arp='bell', bpm=124, step=0.11, drums='pulse',
                      sixteenths=True, hits=True),
    'breaking':  dict(NEON, lead='bell', arp='pluck', bpm=112, step=0.12, drums='tick',
                      pickup=['A4', 'A4', 'A4']),
    'launch':    dict(NEON, lead='bell+glock', arp='bell', bpm=116, step=0.13, drums='light'),
    'digest':    dict(NEON, lead='bell', arp='bell', bpm=96, step=0.16, drums='soft'),
    'retro':     dict(NEON, lead='square', arp='square12', bpm=132, step=0.13, drums='chip',
                      chip=True, pattern=[0, 1, 2, 3, 2, 1, 2, 3]),
    # «الطريق إلى GTA VI» (Mohammad, 8 Nov 2026: "a new sonic.py flavour for it, our own motif, warm 80s synth feel,
    # nothing licensed"). The house motif D F# A E on a warm poly synth (two detuned pulse waves through a closing
    # filter, no saw and no noise, so it never reads as a whoosh), over the B minor turn the night-drive sound is
    # known for, with the motif's last two notes echoing back like a tape delay.
    'gtavi':     dict(NEON, prog=[['B2', 'D3', 'F#3', 'B3'], ['G2', 'B2', 'D3', 'G3'],
                                  ['D3', 'F#3', 'A3', 'D4'], ['A2', 'C#3', 'E3', 'A3']],
                      chord=['B2', 'F#3', 'B3', 'D4', 'F#4'],
                      lead='synth80', arp='synth80', bpm=100, step=0.15, drums='light', echo=True,
                      pattern=[0, 2, 1, 3, 2, 3, 1, 2]),
    # background beds for clips with no sound of their own (Mohammad, 1 Oct
    # 2026: the one bed under every still Reel had gone stale). Each keeps the
    # motif (it still surfaces every 8 bars) but changes the progression,
    # the instrument, the tempo and the arpeggio's shape. The jingle stays neon.
    'neon_b':    dict(NEON, prog=[['D3', 'F#3', 'A3', 'D4'], ['A2', 'C#3', 'E3', 'A3'],
                                  ['B2', 'D3', 'F#3', 'B3'], ['G2', 'B2', 'D3', 'G3']],
                      lead='marimba', arp='marimba', bpm=100, step=0.16, drums='light',
                      pattern=[0, 2, 1, 3, 2, 0, 3, 1]),
    'neon_c':    dict(NEON, prog=[['D3', 'F#3', 'A3', 'C#4'], ['G2', 'B2', 'D3', 'F#3']],
                      lead='vibes', arp='vibes', bpm=84, step=0.22, rate=4,   # step 0.22: the calmer jingle for reports (2 Dec 2026)
                      pattern=[0, 2, 3, 1]),
    'neon_d':    dict(NEON, prog=[['D3', 'F#3', 'A3', 'D4'], ['E3', 'G3', 'B3', 'E4'],
                                  ['G2', 'B2', 'D3', 'G3'], ['A2', 'C#3', 'E3', 'A3']],
                      lead='glock', arp='glock', bpm=104, step=0.16, drums='soft',
                      pattern=[0, 1, 2, 3, 3, 2, 1, 2]),
    'neon_e':    dict(NEON, prog=[['B2', 'D3', 'F#3', 'B3'], ['G2', 'B2', 'D3', 'G3'],
                                  ['D3', 'F#3', 'A3', 'D4'], ['A2', 'C#3', 'E3', 'A3']],
                      lead='pluck+bell', arp='pluck', bpm=92, step=0.16, drums='soft',
                      pattern=[0, 1, 2, 3, 2, 3, 1, 2]),
}

# The recorded-instrument moods (themebeds.py, 26 Dec 2026): only the jingle's timing lives here, for beats(); the notes
# and the sound are themebeds'. Reached only while ops/cadence.json "theme_recorded" is true.
for _m in ('launch', 'numbers', 'calm', 'light', 'low', 'breaking', 'under_voice', 'rumba', 'latin', 'piano_pop',
           'adventure', 'synth_pop', 'tropical', 'hard_rock', 'rock_anthem', 'riff_rock'):
    FLAVOURS['rec_' + _m] = dict(NEON, step=0.15)

# The everyday bed rotates through these, one per post, so a run of still
# Reels never repeats the same music; the jingle and the occasion and
# post-type flavours stay fixed.
EVERYDAY = ['neon', 'neon_b', 'neon_c', 'neon_d', 'neon_e']

# Palettes (Mohammad, 14 Oct 2026, from the Fire Emblem "Obelisk Chamber"
# mashup he sent as the reference: one theme, one tempo, one key and one
# loudness for five minutes, and only the arrangement changes, about every
# 50 to 60 seconds with a crossfade). A palette is one arrangement of the
# same motif and progression: the arpeggio's voice, what holds the chord
# (a sine pad, a string section, a chip bass or nothing), the drum pattern
# and the voice the motif surfaces in. `arrange()` walks a flavour's cycle
# of palettes, one every SECTION bars, so a long Reel's bed changes texture
# without changing tempo, key or level.
PALETTES = {
    'bells':    dict(arp='bell', pad='hold', drums=None, lead='bell'),
    'mallets':  dict(arp='marimba', pad='hold', drums='light', lead='glock'),
    'piano':    dict(arp='piano', pad=None, drums='soft', lead='piano', arp_lvl=1.2),
    'strings':  dict(arp='pluck', pad='strings', drums=None, lead='flute', rate=4, arp_lvl=0.7),
    'epiano':   dict(arp='epiano', pad='hold', drums='soft', lead='epiano'),
    'synth':    dict(arp='square12', pad='hold', drums='light', lead='bell', arp_lvl=0.8),
    'chip':     dict(arp='square12', pad='chip', drums='chip', lead='square', chip=True),
    'oud':      dict(arp='oud', pad='hold', drums='daf_slow', lead='oud'),
    'qanun':    dict(arp='qanun', pad='strings', drums=None, lead='oud', rate=4),
    'musicbox': dict(arp='musicbox', pad='hold', drums=None, lead='musicbox'),
    'celesta':  dict(arp='celesta', pad='strings', drums='sleigh_soft', lead='glock+bell'),
    'synth80':  dict(arp='synth80', pad='hold', drums='light', lead='synth80', arp_lvl=0.9),
}
SECTION = 8     # bars per palette (about 20 s at 96 bpm)
XFADE = 1       # bars of overlap at a change

# The cycle each flavour moves through; the first palette is the flavour's
# own look, so a short Reel (one section) sounds as it did before.
ARRANGE = {
    'neon':      ['bells', 'piano', 'strings', 'mallets', 'epiano'],
    'neon_b':    ['mallets', 'epiano', 'strings', 'bells', 'piano'],
    'neon_c':    ['epiano', 'strings', 'piano', 'bells'],
    'neon_d':    ['mallets', 'bells', 'piano', 'strings'],
    'neon_e':    ['piano', 'strings', 'epiano', 'mallets'],
    'stats':     ['synth', 'chip', 'bells', 'synth'],
    'breaking':  ['synth', 'piano', 'synth'],
    'launch':    ['bells', 'synth', 'mallets', 'bells'],
    'digest':    ['piano', 'strings', 'bells', 'epiano'],
    'retro':     ['chip'],
    'hijaz':     ['oud', 'qanun', 'strings', 'oud'],
    'ramadan':   ['oud', 'qanun', 'oud'],
    'eid':       ['qanun', 'oud', 'strings'],
    'halloween': ['musicbox', 'strings', 'musicbox'],
    'christmas': ['celesta', 'bells', 'strings', 'celesta'],
    'gtavi':     ['synth80', 'synth', 'synth80', 'epiano'],
}


def ledger_add(path):
    """Append one [key, bed] entry (written by render_job.sound_for on the server) to the bed ledger after the commit
    step's reset, so the rotation the server chose is committed with the render (adv-20261112-sound-by-code item 3)."""
    import json
    led_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'bed-ledger.json')
    try:
        ledger = json.load(open(led_path))
    except (OSError, ValueError):
        ledger = []
    key, bed = json.load(open(path))
    ledger = [e for e in ledger if e[0] != key] + [[key, bed]]
    json.dump(ledger[-200:], open(led_path, 'w'), indent=0)
    return key, bed


def rotate(key):
    """An everyday bed for a post, never the one used most recently: the
    ledger (assets/bed-ledger.json) remembers which bed each post got, so a
    re-render keeps its bed and a new post takes the bed rested longest
    (Mohammad, 1 Oct 2026: variety across the day, not a hash that can land
    on the same bed three times running)."""
    import json
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'bed-ledger.json')
    try:
        ledger = json.load(open(path))
    except (OSError, ValueError):
        ledger = []
    key = os.path.basename(str(key))
    for k, f in ledger:
        if k == key and f in EVERYDAY:
            return f
    last = {f: -1 for f in EVERYDAY}
    for i, (_, f) in enumerate(ledger):
        if f in last:
            last[f] = i
    pick = min(EVERYDAY, key=lambda f: (last[f], EVERYDAY.index(f)))
    ledger.append([key, pick])
    json.dump(ledger[-200:], open(path, 'w'), indent=0)
    return pick


def _times(F, at0):
    """Motif note times: even steps, or the flavour's own rhythm."""
    gaps = F.get('rhythm', [1, 1, 1])
    out, t = [at0], at0
    for g in gaps:
        t += F['step'] * g
        out.append(t)
    return out


def t_(dur):
    return np.arange(int(dur * SR)) / SR


def env(n, a=0.005, d=0.3, s=0.0, r=0.2):
    """Attack, exponential decay to sustain, release at the end."""
    t = np.arange(n) / SR
    e = np.where(t < a, t / max(a, 1e-6), s + (1 - s) * np.exp(-(t - a) / max(d, 1e-6)))
    rn = int(r * SR)
    if rn and rn < n:
        e[-rn:] *= np.linspace(1, 0, rn)
    return e


# ---- instruments ---------------------------------------------------------

def pluck(freq, dur, bright=0.5):
    """Karplus-Strong string: reads as a clean oud or harp pluck."""
    n = int(dur * SR)
    p = max(2, int(SR / freq))
    rng = np.random.default_rng(int(freq * 100))
    buf = rng.uniform(-1, 1, p)
    out = np.zeros(n)
    decay = 0.996
    for i in range(n):
        j = i % p
        out[i] = buf[j]
        buf[j] = decay * (bright * buf[j] + (1 - bright) * 0.5 * (buf[j] + buf[(j + 1) % p]))
    return out * env(n, a=0.002, d=dur, r=0.05)


def bell(freq, dur, ratio=2.0, index=2.2):
    """FM glass bell."""
    t = t_(dur)
    mod = index * np.exp(-t / 0.35) * np.sin(2 * np.pi * freq * ratio * t)
    return np.sin(2 * np.pi * freq * t + mod) * env(len(t), a=0.003, d=0.6, r=0.1)


def glock(freq, dur):
    """Glockenspiel: a pure tone with the bar's inharmonic partials."""
    t = t_(dur)
    x = (np.sin(2 * np.pi * freq * t)
         + 0.45 * np.sin(2 * np.pi * freq * 2.76 * t) * np.exp(-t / 0.12)
         + 0.2 * np.sin(2 * np.pi * freq * 5.4 * t) * np.exp(-t / 0.05))
    return x * env(len(t), a=0.001, d=0.7, r=0.08)


def musicbox(freq, dur):
    """Music box tine, slightly out of tune and wavering: the Halloween voice."""
    t = t_(dur)
    wob = 1 + 0.004 * np.sin(2 * np.pi * 5.5 * t)
    ph = 2 * np.pi * np.cumsum(freq * wob) / SR
    x = np.sin(ph) + 0.3 * np.sin(3.02 * ph) * np.exp(-t / 0.08)
    return x * env(len(t), a=0.001, d=0.45, r=0.08)


def marimba(freq, dur):
    """Wooden bar: a short FM knock with a fourth-partial ring."""
    t = t_(dur)
    mod = 1.4 * np.exp(-t / 0.05) * np.sin(2 * np.pi * freq * 4 * t)
    return np.sin(2 * np.pi * freq * t + mod) * env(len(t), a=0.002, d=0.35, r=0.08)


def vibes(freq, dur):
    """Vibraphone: a soft sine with the motor's slow tremolo."""
    t = t_(dur)
    trem = 1 - 0.25 * (0.5 + 0.5 * np.sin(2 * np.pi * 5.0 * t))
    x = np.sin(2 * np.pi * freq * t) + 0.18 * np.sin(2 * np.pi * freq * 4 * t) * np.exp(-t / 0.2)
    return x * trem * env(len(t), a=0.004, d=1.0, r=0.15)


# ---- chip voices (retro) ------------------------------------------------

def _steps(e):
    """The console's 4-bit volume: an envelope in 16 steps."""
    return np.round(e * 15) / 15


def square(freq, dur, duty=0.25, decay=0.35, vib=True):
    """NES pulse channel: a pulse wave, stepped volume, and a late vibrato
    on long notes, as the sound drivers of the time did."""
    t = t_(dur)
    f = freq * (1 + (0.006 * np.sin(2 * np.pi * 6 * t) * np.clip((t - 0.18) / 0.1, 0, 1) if vib else 0 * t))
    ph = np.cumsum(f) / SR
    x = np.where(ph % 1 < duty, 1.0, -1.0) - (2 * duty - 1)
    return x * _steps(env(len(t), a=0.002, d=decay, s=0.25, r=0.04)) * 0.5


def triangle(freq, dur, decay=None):
    """NES triangle channel: a 32-step triangle, no volume control, so it
    gates on and off (an optional decay stands in for a short note)."""
    t = t_(dur)
    ph = (freq * t) % 1
    x = np.round((1 - 4 * np.abs(ph - 0.5)) * 7.5) / 7.5
    g = np.ones(len(t)) if decay is None else _steps(np.exp(-t / decay))
    g[-int(0.01 * SR):] = 0
    return x * g * 0.6


def chipkick():
    """Triangle pitch drop: the tonal kick of NES drivers."""
    t = t_(0.12)
    ph = np.cumsum(180 * np.exp(-t / 0.025) + 45) / SR
    x = np.round((1 - 4 * np.abs(ph % 1 - 0.5)) * 7.5) / 7.5
    return x * np.where(t < 0.1, 1.0, 0.0)


def voice(name, freq, dur):
    if '+' in name:
        a, b = name.split('+')
        return voice(a, freq, dur) * 0.75 + voice(b, freq * 2, dur) * 0.2
    return {'bell': lambda: bell(freq, dur),
            'oud': lambda: pluck(freq, dur, bright=0.6),
            'qanun': lambda: pluck(freq, dur, bright=0.3),
            'pluck': lambda: pluck(freq, dur, bright=0.45),
            'glock': lambda: glock(freq, dur),
            'musicbox': lambda: musicbox(freq, dur),
            'celesta': lambda: bell(freq, dur, ratio=4.0, index=0.6),
            'marimba': lambda: marimba(freq, dur),
            'vibes': lambda: vibes(freq, dur),
            'square': lambda: square(freq, dur),
            'square12': lambda: square(freq, dur, duty=0.125, decay=0.12, vib=False),
            'triangle': lambda: triangle(freq, dur),
            'piano': lambda: piano(freq, dur),
            'epiano': lambda: epiano(freq, dur),
            'flute': lambda: flute(freq, dur),
            'synth80': lambda: synth80(freq, dur)}[name]()


def synth80(freq, dur):
    """Warm 80s poly synth (the GTA VI series voice, 8 Nov 2026): two pulse waves detuned a few cents, built from
    odd harmonics only (band-limited, no aliasing), whose upper partials die away like a closing low-pass filter.
    No saw and no noise, so nothing reads as a whoosh."""
    t = t_(dur)
    x = np.zeros(len(t))
    for det, ph in ((0.9965, 0.0), (1.0035, 0.7)):
        f = freq * det
        for k in range(1, 14, 2):
            if f * k > 9000:
                break
            x += np.sin(2 * np.pi * f * k * t + ph * k) / k * np.exp(-t * (k - 1) / 1.4)
    return 0.55 * x * env(len(t), a=0.012, d=0.5, s=0.35, r=0.12)


def piano(freq, dur):
    """Struck string: stretched partials that die faster the higher they are."""
    t = t_(dur)
    out = np.zeros(len(t))
    for h, a in ((1, 1.0), (2, 0.5), (3, 0.25), (4, 0.12), (5, 0.07), (6, 0.04)):
        out += a * np.sin(2 * np.pi * freq * h * (1 + 0.0004 * h * h) * t) * np.exp(-t * (1.2 + 0.6 * h))
    return out * env(len(t), a=0.003, d=1.2, r=0.15) / 1.8


def epiano(freq, dur):
    """Tine piano: a soft FM bell with a short click at the front."""
    t = t_(dur)
    idx = 1.6 * np.exp(-t / 0.35)
    out = np.sin(2 * np.pi * freq * t + idx * np.sin(2 * np.pi * freq * t)) * env(len(t), a=0.004, d=0.9, r=0.1)
    out += 0.2 * np.sin(2 * np.pi * freq * 4 * t) * np.exp(-t / 0.08)
    return out * 0.8


def flute(freq, dur):
    """Breathless flute: a sine with a slow onset and a little vibrato."""
    t = t_(dur)
    vib = 1 + 0.006 * np.sin(2 * np.pi * 5.5 * t) * np.minimum(1, t / 0.6)
    ph = 2 * np.pi * np.cumsum(freq * vib) / SR
    out = np.sin(ph) + 0.18 * np.sin(2 * ph) + 0.06 * np.sin(3 * ph)
    return out * env(len(t), a=0.08, d=1.6, s=0.5, r=0.25) * 0.9


def strings(notes, dur, attack=0.7, release=0.8):
    """Sustained string section: three detuned sine stacks a note, slow bow
    attack, slow vibrato. Sines, not saws, so it never reads as a whoosh."""
    t = t_(dur)
    out = np.zeros(len(t))
    vib = 1 + 0.003 * np.sin(2 * np.pi * 5.0 * t) * np.minimum(1, t / 1.2)
    for nt in notes:
        f = hz(nt)
        for det in (-3, 0, 3):                  # cents
            ph = 2 * np.pi * np.cumsum(f * 2 ** (det / 1200) * vib) / SR
            out += np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.15 * np.sin(3 * ph)
    out /= max(1, len(notes)) * 3
    return out * np.minimum(1, t / attack) ** 2 * np.clip((dur - t) / release, 0, 1)


def warm(notes, dur, attack=0.05, decay=1.1):
    """Sine chord that fades on its own: the jingle's closing chord."""
    t = t_(dur)
    out = np.zeros(len(t))
    for nt in notes:
        f = hz(nt)
        out += np.sin(2 * np.pi * f * t) + 0.25 * np.sin(4 * np.pi * f * t)
    out /= max(1, len(notes))
    return out * np.minimum(1, t / attack) * np.exp(-t / decay)


def hold(notes, dur, attack=0.4, release=0.6):
    """Sustained sine chord for the bed: no saw buzz, no swell."""
    t = t_(dur)
    out = np.zeros(len(t))
    for nt in notes:
        f = hz(nt)
        out += np.sin(2 * np.pi * f * t) + 0.2 * np.sin(4 * np.pi * f * t)
    out /= max(1, len(notes))
    return out * np.minimum(1, t / attack) * np.clip((dur - t) / release, 0, 1)


def sub(freq, dur):
    t = t_(dur)
    f = freq * (1 + 0.6 * np.exp(-t / 0.05))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), a=0.002, d=0.5, r=0.1)


# ---- percussion, all tonal ----------------------------------------------

def _drop(f0, f1, tau, decay, dur):
    t = t_(dur)
    f = f1 + (f0 - f1) * np.exp(-t / tau)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), a=0.001, d=decay, r=0.02)


def _mix(a, b):
    out = np.zeros(max(len(a), len(b)))
    out[:len(a)] += a
    out[:len(b)] += b
    return out


def kick():
    return _drop(150, 48, 0.03, 0.14, 0.4)


def dum():
    """Frame drum, low stroke."""
    return _mix(_drop(140, 78, 0.02, 0.2, 0.45), 0.2 * _drop(260, 200, 0.01, 0.05, 0.1))


def tak():
    """Frame drum, rim stroke: a short pitched knock."""
    t = t_(0.08)
    return np.sin(2 * np.pi * 520 * t + 1.5 * np.sin(2 * np.pi * 830 * t)) * env(len(t), a=0.0005, d=0.025, r=0.01)


def hat():
    """Metallic tick from inharmonic FM, not noise."""
    t = t_(0.06)
    return np.sin(2 * np.pi * 6200 * t + 3 * np.sin(2 * np.pi * 6200 * 1.41 * t)) * env(len(t), a=0.0005, d=0.012, r=0.01)


def sleigh():
    """A shake of small bells: three detuned metallic ticks."""
    out = np.zeros(int(0.12 * SR))
    for k, f in enumerate((5200, 6100, 7300)):
        t = t_(0.1)
        s = np.sin(2 * np.pi * f * t + 2 * np.sin(2 * np.pi * f * 1.37 * t)) * env(len(t), a=0.0005, d=0.03, r=0.01)
        place(out, s * 0.5, k * 0.012)
    return out


# Per bar, as (instrument, position in eighths, level).
PATTERNS = {
    'daf_slow': [(dum, 0, 0.5), (tak, 3, 0.25), (tak, 5, 0.18)],
    'maqsum':   [(dum, 0, 0.55), (tak, 1, 0.3), (tak, 3, 0.3), (dum, 4, 0.5), (tak, 6, 0.3)],
    'sleigh_soft': [(sleigh, 0, 0.12), (sleigh, 4, 0.07)],
    'pulse':    [(kick, i, 0.6) for i in (0, 2, 4, 6)] + [(hat, i, 0.12) for i in (1, 3, 5, 7)],
    'tick':     [(kick, 0, 0.5), (kick, 4, 0.35)] + [(hat, i / 2, 0.08 if i % 4 else 0.13) for i in range(16)],
    'light':    [(kick, 0, 0.45), (kick, 4, 0.4), (tak, 2, 0.18), (tak, 6, 0.18)] + [(hat, i, 0.07) for i in (1, 3, 5, 7)],
    'soft':     [(kick, 0, 0.3), (kick, 4, 0.25), (hat, 2, 0.05), (hat, 6, 0.05)],
    'chip':     [(chipkick, 0, 0.5), (chipkick, 3, 0.35), (chipkick, 4, 0.5)],
}


def place(buf, sig, at):
    i = int(at * SR)
    if i >= len(buf):
        return
    end = min(len(buf), i + len(sig))
    buf[i:end] += sig[:end - i]


# ---- output --------------------------------------------------------------

def _lufs(path):
    out = subprocess.run(['ffmpeg', '-hide_banner', '-i', path, '-af', 'ebur128', '-f', 'null', '-'],
                         capture_output=True, text=True).stderr
    return float(out.rsplit('I:', 1)[1].split('LUFS')[0])


def _write(st, path, loud=-16):
    """Stereo float array (2, n) -> file at a static gain to `loud` LUFS.
    Static, not ffmpeg's dynamic loudnorm, so a loop's ends still meet."""
    import wave
    st = st / (np.max(np.abs(st)) + 1e-9) * 0.5
    tmp = path + '.raw.wav'
    with wave.open(tmp, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(st.T, -1, 1) * 32767).astype('<i2').tobytes())
    gain = loud - _lufs(tmp)
    cmd = ['ffmpeg', '-y', '-v', 'error', '-i', tmp, '-af',
           f'volume={gain:.2f}dB,alimiter=limit=0.84:level=false', '-ar', str(SR)]
    cmd += (['-c:a', 'libmp3lame', '-b:a', '192k'] if path.endswith('.mp3') else [])
    subprocess.run(cmd + [path], check=True)
    os.remove(tmp)
    return path


def _stereo(y, mix=0.1):
    st = np.stack([y, y]).astype(np.float32)
    return Pedalboard([Chorus(rate_hz=0.3, depth=0.15, mix=mix)])(st, SR)


def _fx(room):
    return Pedalboard([HighpassFilter(35), LowpassFilter(9000),
                       Reverb(room_size=room, wet_level=0.28, dry_level=0.8),
                       Compressor(threshold_db=-16, ratio=2.5), Limiter(-1.0)])


# ---- jingle and bed ------------------------------------------------------

def beats(style):
    """(motif note times, chord time) in seconds from the jingle's start,
    so an end card can move on the notes."""
    F = FLAVOURS[style]
    step, at0 = F['step'], 0.1
    if F.get('pickup'):
        at0 += len(F['pickup']) * step * 0.8 + step * 0.4
    if F.get('roll'):
        at0 += 0.12
    ts = _times(F, at0)
    return ts, ts[-1] + step


def jingle(style, path):
    """About 3.5 s: optional pick-up, the motif, a chord that fades."""
    if style.startswith('rec_'):
        import themebeds
        return themebeds.jingle(style, path)
    F = FLAVOURS[style]
    if F.get('chip'):
        return _chip_jingle(F, path)
    dur = 3.6
    buf = np.zeros(int(dur * SR))
    step = F['step']
    at0 = 0.1
    for k, nt in enumerate(F.get('pickup', [])):
        place(buf, voice('pluck', hz(nt), 0.25) * 0.5, at0 + k * step * 0.8)
    if F.get('pickup'):
        at0 += len(F['pickup']) * step * 0.8 + step * 0.4
    if F.get('roll'):                     # a quick strum of the chord's top into the motif
        for k, nt in enumerate(F['chord'][2:5]):
            place(buf, pluck(hz(nt), 0.4, bright=0.5) * 0.18, at0 + k * 0.035)
        at0 += 0.12
    ts = _times(F, at0)
    for k, nt in enumerate(F['motif']):
        at = ts[k]
        place(buf, voice(F['lead'], hz(nt), 1.2) * 0.7, at)
        if F.get('harmony'):
            place(buf, voice(F['lead'], hz(F['harmony'][k]), 1.2) * 0.38, at)
        if F['lead'] in ('bell', 'bell+glock'):
            place(buf, pluck(hz(nt) / 2, 0.8, bright=0.3) * 0.4, at)
        if F.get('hits'):
            place(buf, kick() * 0.5, at)
    hit = ts[-1] + step
    if F.get('echo'):                     # the last two notes answer, softer, after the chord lands
        for k, nt in enumerate(F['motif'][2:]):
            place(buf, voice(F['lead'], hz(nt), 0.9) * 0.22, hit + 0.32 + k * step)
    place(buf, warm(F['chord'], dur - hit) * 0.5, hit)
    place(buf, sub(hz('D2'), 1.0) * 0.55, hit)
    top = F['chord'][-1]
    place(buf, (glock(hz(top) * 2, 1.4) if 'glock' in F['lead'] else
                musicbox(hz(top) * 2, 1.4) if F['lead'] == 'musicbox' else
                bell(hz(top) * 2, 1.6, ratio=3.5, index=1.2)) * 0.2, hit + 0.02)
    drums = F.get('drums')
    if drums in ('daf_slow', 'maqsum'):
        place(buf, dum() * 0.6, hit)
        place(buf, tak() * 0.3, hit - step / 2)
    elif drums == 'sleigh_soft':
        place(buf, sleigh() * 0.15, hit)
    elif drums in ('pulse', 'tick', 'light'):
        place(buf, kick() * 0.7, hit)
    if F.get('drone'):
        place(buf, hold([F['drone'], F['drone'][0] + '3'], dur, attack=0.3, release=0.8) * 0.3, 0)
    y = _stereo(_fx(0.55)(buf.astype(np.float32), SR))
    fade = int(0.4 * SR)
    y[:, -fade:] *= np.linspace(1, 0, fade)
    return _write(y, path, loud=-14)


def _chip_jingle(F, path):
    """The retro jingle: the same motif and timing as neon (so the end card
    lights on the same notes), on a 25% pulse with a quieter 12.5% echo an
    eighth behind it, a triangle bass, and the chord played the way NES
    music held a chord: one channel cycling D F# A E at frame speed."""
    dur = 3.6
    buf = np.zeros(int(dur * SR))
    step = F['step']
    ts = _times(F, 0.1)
    for k, nt in enumerate(F['motif']):
        place(buf, square(hz(nt), step * 1.6, vib=False) * 0.55, ts[k])
        place(buf, square(hz(nt), step * 1.6, duty=0.125, vib=False) * 0.18, ts[k] + step / 2)
        place(buf, triangle(hz(['D3', 'D3', 'A2', 'A2'][k]), step * 0.9, decay=0.08) * 0.7, ts[k])
    hit = ts[-1] + step
    ring = dur - hit
    t = t_(ring)
    notes = [hz(n) for n in ('D5', 'F#5', 'A5', 'E6')]
    idx = (t * 30).astype(int) % len(notes)          # two frames a note at 60 Hz
    f = np.array(notes)[idx]
    ph = np.cumsum(f) / SR
    arp = (np.where(ph % 1 < 0.25, 1.0, -1.0) + 0.5) * _steps(np.exp(-t / 0.7)) * 0.4
    place(buf, arp, hit)
    place(buf, square(hz('D6'), 1.4, duty=0.125, decay=0.5) * 0.2, hit)
    place(buf, triangle(hz('D2'), 1.1) * 0.8, hit)
    place(buf, chipkick() * 0.7, hit)
    fx = Pedalboard([HighpassFilter(30), LowpassFilter(11000),
                     Reverb(room_size=0.15, wet_level=0.08, dry_level=0.95), Limiter(-1.0)])
    y = _stereo(fx(buf.astype(np.float32), SR), mix=0.0)
    fade = int(0.4 * SR)
    y[:, -fade:] *= np.linspace(1, 0, fade)
    return _write(y, path, loud=-14)


def _section(F, P, bars, b0, nbars, buf, beat, bar):
    """Place one palette's bars [b0, b0 + nbars) of the flavour into buf."""
    for b in range(b0, b0 + nbars):
        chord = F['prog'][(b // 2) % len(F['prog'])]
        at = b * bar
        pad = P.get('pad')
        if pad == 'chip':                 # triangle bass on eighths, root and octave, no pads
            for e in range(8):
                f = hz(chord[0]) * (2 if e % 2 else 1)
                place(buf, triangle(f, beat / 2 * 0.9, decay=0.15) * 0.5, at + e * beat / 2)
        elif b % 2 == 0:
            if pad == 'hold':
                place(buf, hold(chord, 2 * bar + 0.5) * 0.3, at)
            elif pad == 'strings':
                place(buf, strings(chord, 2 * bar + 0.6) * 0.3, at)
            place(buf, sub(hz(chord[0]) / 2, 1.5) * (0.18 if pad is None else 0.25), at)
        lvl = P.get('arp_lvl', 1.0)
        if F.get('sixteenths') and P['arp'] in ('bell', 'square12'):
            order = [0, 1, 2, 3, 0, 1, 2, 3, 1, 2, 3, 0, 1, 2, 3, 3]
            for i, o in enumerate(order):
                f = hz(chord[o]) * (4 if i >= 8 and o == 0 else 2)
                place(buf, voice(P['arp'], f, 0.3) * (0.13 if i % 4 == 0 else 0.08) * lvl, at + i * beat / 4)
        else:
            pat, rate = F.get('pattern', [0, 1, 2, 3, 2, 1, 2, 3]), P.get('rate', F.get('rate', 8))
            for e in range(rate):
                nt = chord[pat[e % len(pat)]]
                place(buf, voice(P['arp'], hz(nt) * 2, 0.5 if rate == 8 else 0.9) *
                      (0.16 if e % 2 == 0 else 0.10) * lvl, at + e * 4 * beat / rate)
        for inst, pos, l in PATTERNS.get(P.get('drums'), []):
            place(buf, inst() * l, at + pos * beat / 2)
    for bm in range(b0 + 4, b0 + nbars, 8):      # the motif, bar 5 of each 8
        for k, nt in enumerate(F['motif']):
            place(buf, voice(P['lead'], hz(nt), 1.0) * 0.22, bm * bar + k * beat / 2)


def _palette(F):
    """The flavour's own look as a palette, for the loop and for a cycle that starts on it."""
    return dict(arp=F['arp'], pad='chip' if F.get('chip') else 'hold', drums=F.get('drums'), lead=F['lead'])


def arrange(style, path, secs):
    """A bed for a clip of `secs`: the flavour's motif and progression at one
    tempo and one level throughout, the arrangement moving through the
    flavour's palette cycle one every SECTION bars, each change a XFADE-bar
    overlap in which the old palette fades out as the new one fades in
    (Mohammad, 14 Oct 2026: a long video's music should change a little so
    it does not become noisy). A clip shorter than a section hears one
    palette, as before."""
    F = FLAVOURS[style]
    beat = 60 / F['bpm']
    bar = 4 * beat
    cycle = ARRANGE.get(style) or [None]
    nsec = max(1, int(np.ceil((secs + 1.0) / (SECTION * bar))))
    total = nsec * SECTION * bar
    n = int((total + 3.0) * SR)
    mix = np.zeros(n)
    for si in range(nsec):
        name = cycle[si % len(cycle)]
        P = PALETTES[name] if name else _palette(F)
        b0 = si * SECTION
        nb = SECTION + (XFADE if si < nsec - 1 else 0)     # run XFADE bars into the next section
        buf = np.zeros(n)
        _section(F, P, SECTION, b0, nb, buf, beat, bar)
        t0, t1 = b0 * bar, (b0 + nb) * bar
        xf = int(XFADE * bar * SR)
        core = buf[int(t0 * SR):int(t1 * SR) - xf]           # one level for every palette (the reference holds its loudness)
        rms = np.sqrt((core ** 2).mean()) + 1e-9
        buf *= 0.12 / rms
        g = np.ones(n)
        if si > 0:                                           # fade in over the first bar
            a = int(t0 * SR)
            g[:a] = 0; g[a:a + xf] = np.linspace(0, 1, xf)
        if si < nsec - 1:                                    # fade out over the overlap bar
            z = int(t1 * SR)
            g[z - xf:z] = np.linspace(1, 0, xf); g[z:] = 0
        mix += buf * g
    chip = all((PALETTES[c].get('chip') if c else F.get('chip')) for c in cycle)
    if F.get('drone'):
        place(mix, hold([F['drone'], F['drone'][0] + '3'], total + 0.5, attack=1.0, release=0.5) * 0.18, 0)
    fx = Pedalboard([LowpassFilter(7000), HighpassFilter(40),
                     Reverb(room_size=0.15 if chip else 0.7, wet_level=0.08 if chip else 0.3,
                            dry_level=0.95 if chip else 0.7),
                     Compressor(threshold_db=-18, ratio=2), Limiter(-1.0)])
    y = _stereo(fx(mix.astype(np.float32), SR), mix=0.0 if chip else 0.08)
    return _write(y[:, :int((secs + 2.0) * SR)], path, loud=-18)


def bed(style, path, bars=16, secs=None):
    """Seamless loop: held chords, a quiet arpeggio, the flavour's rhythm,
    and the motif every 8 bars (bars 5, 13, ...). With `secs` the bed is
    arranged for a clip of that length instead (see arrange)."""
    if style.startswith('rec_'):
        import themebeds
        return themebeds.bed(style, path, secs or 40.0)
    if secs:
        return arrange(style, path, secs)
    F = FLAVOURS[style]
    beat = 60 / F['bpm']
    bar = 4 * beat
    length = bars * bar
    buf = np.zeros(int((length + 3.0) * SR))
    for b in range(bars):
        chord = F['prog'][(b // 2) % len(F['prog'])]
        at = b * bar
        if F.get('chip'):                 # triangle bass on eighths, root and octave, no pads
            for e in range(8):
                f = hz(chord[0]) * (2 if e % 2 else 1)
                place(buf, triangle(f, beat / 2 * 0.9, decay=0.15) * 0.5, at + e * beat / 2)
        elif b % 2 == 0:
            place(buf, hold(chord, 2 * bar + 0.5) * 0.3, at)
            place(buf, sub(hz(chord[0]) / 2, 1.5) * 0.25, at)
        if F.get('sixteenths'):
            # climbing like a counter: up the chord and an octave over it
            order = [0, 1, 2, 3, 0, 1, 2, 3, 1, 2, 3, 0, 1, 2, 3, 3]
            for i, o in enumerate(order):
                f = hz(chord[o]) * (4 if i >= 8 and o == 0 else 2)
                place(buf, voice(F['arp'], f, 0.3) * (0.13 if i % 4 == 0 else 0.08), at + i * beat / 4)
        else:
            pat, rate = F.get('pattern', [0, 1, 2, 3, 2, 1, 2, 3]), F.get('rate', 8)
            for e in range(rate):
                nt = chord[pat[e % len(pat)]]
                place(buf, voice(F['arp'], hz(nt) * 2, 0.5 if rate == 8 else 0.9) *
                      (0.16 if e % 2 == 0 else 0.10), at + e * 4 * beat / rate)
        for inst, pos, lvl in PATTERNS.get(F.get('drums'), []):
            place(buf, inst() * lvl, at + pos * beat / 2)
    for b0 in range(4, bars, 8):
        for k, nt in enumerate(F['motif']):
            place(buf, voice(F['lead'], hz(nt), 1.0) * 0.22, b0 * bar + k * beat / 2)
    if F.get('drone'):
        place(buf, hold([F['drone'], F['drone'][0] + '3'], length + 0.5, attack=1.0, release=0.5) * 0.18, 0)
    fx = Pedalboard([LowpassFilter(7000), HighpassFilter(40),
                     Reverb(room_size=0.15 if F.get('chip') else 0.7, wet_level=0.08 if F.get('chip') else 0.3,
                            dry_level=0.95 if F.get('chip') else 0.7),
                     Compressor(threshold_db=-18, ratio=2), Limiter(-1.0)])
    y = _stereo(fx(buf.astype(np.float32), SR), mix=0.0 if F.get('chip') else 0.08)
    n = int(length * SR)
    loop = y[:, :n].copy()
    loop[:, :y.shape[1] - n] += y[:, n:]  # wrap the tail so the loop is seamless
    return _write(loop, path, loud=-18)


def under(video, bed_path, out, level_db=-2, jingle_path=None):
    """Bed under a silent video: looped, trimmed and faded to its length.
    With `jingle_path` the jingle closes the clip, the bed fading out
    under it."""
    d = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                              '-of', 'csv=p=0', video], capture_output=True, text=True).stdout)
    cmd = ['ffmpeg', '-y', '-v', 'error', '-i', video, '-stream_loop', '-1', '-i', bed_path]
    if jingle_path:
        j = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                                  '-of', 'csv=p=0', jingle_path], capture_output=True, text=True).stdout)
        at = max(0.0, d - j)
        fc = (f'[1:a]volume={level_db}dB,afade=t=in:d=0.4,afade=t=out:st={max(0, at - 0.3):.2f}:d=1.0,'
              f'atrim=0:{d:.2f}[b];[2:a]adelay={int(at * 1000)}:all=1[j];'
              f'[b][j]amix=inputs=2:duration=first:normalize=0[a]')
        cmd += ['-i', jingle_path, '-filter_complex', fc, '-map', '0:v', '-map', '[a]']
    else:
        af = f'volume={level_db}dB,afade=t=in:d=0.4,afade=t=out:st={max(0, d - 1.2):.2f}:d=1.2'
        cmd += ['-map', '0:v', '-map', '1:a', '-af', af]
    subprocess.run(cmd + ['-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-t', f'{d:.2f}',
                          '-movflags', '+faststart', out], check=True)
    return out


# ---- game skin stings (advisor, 20 Oct 2026) -------------------------------------------------------------------
# A short sting at the cut into a skinned Reel's first line (reel(..., skin=)): the house motif's notes in the kit's
# voice, tonal, never noise, no saw. scifi: a two-note glassy synth blip; fantasy: a harp-like pluck of the motif.
STINGS = ('scifi', 'fantasy')


def sting(kit, path):
    """Write the kit's sting (about 0.6 s, stereo) to `path` and return it."""
    if kit not in STINGS:
        raise ValueError(f'no sting for {kit!r}: {", ".join(STINGS)}')
    m = NEON['motif']                                     # D F# A E: the house motif
    if kit == 'scifi':
        dur = 0.7
        buf = np.zeros(int(dur * SR))
        place(buf, 0.6 * bell(hz('D6'), 0.22, ratio=3.5, index=1.4), 0.0)
        place(buf, 0.7 * bell(hz('A6'), 0.40, ratio=3.5, index=1.1), 0.075)
        place(buf, 0.25 * np.sin(2 * np.pi * hz('D4') * t_(0.30)) * env(int(0.30 * SR), a=0.004, d=0.12, r=0.08), 0.0)
        st = Pedalboard([HighpassFilter(120), Reverb(room_size=0.25, wet_level=0.18, dry_level=0.9),
                         Limiter(-1.0)])(_stereo(buf, 0.25), SR)
    else:
        dur = 1.1
        buf = np.zeros(int(dur * SR))
        for i, n in enumerate(m[:3] + [m[0][:-1] + str(int(m[0][-1]) + 1)]):   # D F# A, then the D above, rolled like a harp
            place(buf, (0.75 - 0.08 * i) * pluck(hz(n), 0.9 - 0.1 * i, bright=0.35), 0.055 * i)
        st = Pedalboard([HighpassFilter(90), LowpassFilter(7000), Reverb(room_size=0.6, wet_level=0.32, dry_level=0.8),
                         Limiter(-1.0)])(_stereo(buf, 0.15), SR)
    return _write(st, path, loud=-20)


if __name__ == '__main__':
    import sys
    if sys.argv[1:2] == ['ledger-add']:         # python3 sonic.py ledger-add <bed.json> (the render's commit step)
        print('bed ledger:', ledger_add(sys.argv[2]))
        sys.exit()
    out = sys.argv[1] if len(sys.argv) > 1 else '.'
    os.makedirs(out, exist_ok=True)
    if '--arrange' in sys.argv:                 # python3 sonic.py <dir> --arrange 60 [flavour ...]
        secs = float(sys.argv[sys.argv.index('--arrange') + 1])
        names = [a for a in sys.argv[2:] if a in FLAVOURS] or list(ARRANGE)
        for s in names:
            arrange(s, f'{out}/digi-bed-{s}-{int(secs)}s.mp3', secs)
            print(s, ' > '.join(ARRANGE.get(s, [s])[:int(np.ceil((secs + 1) / (SECTION * 4 * 60 / FLAVOURS[s]['bpm'])))]))
        sys.exit()
    for s in FLAVOURS:
        jingle(s, f'{out}/digi-jingle-{s}.mp3')
        bed(s, f'{out}/digi-bed-{s}.wav')
        print(s)
