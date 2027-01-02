"""Mohammad's own music pieces under a Reel, one continuous piece by the kind of news (card
prod-20261231-elevenlabs-music-samples, his yes to a test branch on 1 Jan 2027).

One switch, ops/cadence.json "news_music" (env NEWS_MUSIC=1/0 for tests), off: nothing here runs. On, for a Reel on our
own music, the finished Reel's sound is replaced from the first frame to the end card by ONE piece:
  serious   bad news, rumours and leaks, denials, breaking
  exciting  launches, dates, events, updates of action, shooter, racing, horror and fighting games
  everyday  the rest: interviews, business, numbers, offers, guides, calm games
No opening jingle; the end card keeps its jingle. Cover at -14 LUFS, under the lines -17 LUFS.

Left as they are: a Reel whose footage carries its own sound, a voice, a tribute, full-trailer mode, a series intro,
retro and Hijaz stories, and a job with "news_music": "off".
LICENCE: his ElevenLabs plan is Creator: never under a paid or promoted post ("paid": true keeps our own music).

The pieces are his and this repository is public, so they are never committed here. They live in the private desk
repository under music/news/ as <kind>-<n>.mp3 with pieces.json beside them, and `fetch` brings them to a cache:
    python3 templates/newsmusic.py fetch      # needs QUEUE_READ_TOKEN
Any missing piece, missing file or failed step: the Reel keeps the sound it was rendered with and the log says why.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = 48000
CARD = 2.0                     # outro.CARD, the end card with its jingle: never touched
COVER_LUFS, BODY_LUFS = -14.0, -17.0
RAMP, FADE, JOIN = 0.4, 0.8, 0.3            # seconds: cover level to body level, the end, a repeat's crossfade
KINDS = ('serious', 'exciting', 'everyday')
PREFIX = 'news_'
SERIOUS = {'breaking', 'bad', 'rumour', 'denial'}
REPO, FOLDER = 'mohdeltayer/dxb-queue', 'music/news'


def _cadence():
    try:
        with open(os.path.join(ROOT, 'ops', 'cadence.json'), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def on():
    env = os.environ.get('NEWS_MUSIC')
    return env == '1' if env in ('0', '1') else _cadence().get('news_music') is True


def folder():
    base = os.environ.get('DXB_CACHE') or os.path.expanduser('~/.cache/digi-sound')
    return os.environ.get('NEWS_MUSIC_DIR') or os.path.join(base, 'news-music')


def _get(path, raw=False):
    r = urllib.request.Request(f'https://api.github.com/repos/{REPO}/contents/{path}?ref={_cadence().get("news_music_ref") or "desk"}',
                               headers={'Authorization': 'Bearer ' + os.environ['QUEUE_READ_TOKEN'].strip(),
                                        'Accept': f'application/vnd.github{".raw" if raw else ""}+json'})
    with urllib.request.urlopen(r, timeout=30) as f:
        return f.read() if raw else json.load(f)


def fetch():
    """The folder's files into the cache; a file already here at the same size and id is not fetched again."""
    d = folder()
    os.makedirs(d, exist_ok=True)
    try:
        with open(os.path.join(d, '.have.json')) as f:
            have = json.load(f)
    except (OSError, ValueError):
        have = {}
    now = {}
    for e in _get(FOLDER):
        n = e['name']
        if not re.fullmatch(r'(?:%s)-\d+\.mp3|pieces\.json' % '|'.join(KINDS), n):
            continue
        p = os.path.join(d, n)
        if have.get(n) != e['sha'] or not os.path.exists(p):
            with open(p + '.part', 'wb') as f:
                f.write(_get(f'{FOLDER}/{n}', raw=True))
            os.replace(p + '.part', p)
        now[n] = e['sha']
    for n in set(have) - set(now):              # a piece he took out is never played again
        if os.path.exists(os.path.join(d, n)):
            os.remove(os.path.join(d, n))
    with open(os.path.join(d, '.have.json'), 'w') as f:
        json.dump(now, f)
    return sorted(now)


def takes(kind):
    d = folder()
    names = [n[:-4] for n in (os.listdir(d) if os.path.isdir(d) else []) if re.fullmatch(kind + r'-\d+\.mp3', n)]
    return sorted(names, key=lambda n: int(n.rsplit('-', 1)[1]))


def kind(job):
    """(kind, why); kind None: the Reel keeps the sound it has (retro, Hijaz, a voice)."""
    import themebeds as TB
    r, t = TB.row(job), TB.tone(job)
    if r in ('old', 'gulf', 'narrated') or r == 'arabic' and TB.choose(job)[0] == 'gulf':
        return None, f'row {r} keeps its own sound'
    if r in SERIOUS:
        return 'serious', f'row {r}'
    if 'energetic' in TB.TABLE[r] and t != 'calm':
        return 'exciting', f'row {r}, {t} game'
    return 'everyday', f'row {r}, {t} game'


def keeps(job):
    """Why this Reel keeps the sound it was rendered with, or None."""
    if not on():
        return 'switch off'
    if job.get('news_music') in ('off', False):
        return 'the job says off'
    if job.get('track') != 'bed':               # no track: the shots play their own sound
        return "the footage's own sound"
    for k in ('voice', 'voice_open', 'voice_master', 'narration', 'tribute', 'full_trailer', 'paid'):
        if job.get(k):
            return f'the job has {k}'
    return 'the job has intro' if job.get('intro') is not None else None


def _past(path=None):
    try:
        with open(path or os.path.join(ROOT, 'templates', 'assets', 'render-times.json'), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


def _take_of(e):
    m = re.match(r'bed:%s(\w+)_(\d+)\b' % PREFIX, str(e.get('sound') or ''))
    return f'{m[1]}-{m[2]}' if m else None


def pick(job, k, times=None):
    """The kind's piece that played longest ago (never: first). The story's own earlier renders do not count, so a
    re-render keeps its piece."""
    import themebeds as TB
    names = takes(k)
    if not names:
        return None
    me, last = TB._story(job.get('out') or job.get('name')), {}
    for i, e in enumerate(_past(times)):
        if _take_of(e) and TB._story(e.get('name')) != me:
            last[_take_of(e)] = i
    return min(names, key=lambda n: (last.get(n, -1), names.index(n)))


def label(take):
    return f'bed:{PREFIX}{take.replace("-", "_")}'


# ------------------------------------------------------------------------------------------------ sound
def _read(path):
    r = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-i', path, '-vn', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-'],
                       capture_output=True, check=True, timeout=120)
    return np.frombuffer(r.stdout, '<f4').reshape(-1, 2).astype('float64')


def lufs(x):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostdin', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-af', 'ebur128',
                        '-f', 'null', '-'], input=x.astype('<f4').tobytes(), capture_output=True, check=True, timeout=120)
    return float(r.stderr.decode().rsplit('Summary:', 1)[1].split('I:', 1)[1].split()[0])


def _ramp(n, up=True):
    w = np.sin(np.linspace(0, np.pi / 2, n))[:, None]
    return w if up else w[::-1]


def arrange(x, n, cover, how=None):
    """`n` samples of the piece `x` under a cover of `cover` seconds. `how` (pieces.json):
      start   seconds into the file where it begins (without it: leading near silence is skipped)
      enters  where the band comes in, `gap` the quiet point before it: the gap is shortened so it enters on the cut
      loop    where a repeat comes back in, for a Reel longer than the piece; end: where the piece's own ending starts"""
    how = how or {}
    s = lambda t: int(round(float(t) * SR))
    if 'start' in how:
        a = s(how['start'])
    else:
        loud = np.flatnonzero(np.abs(x).max(1) > 0.01)
        a = max(0, int(loud[0]) - s(0.012)) if len(loud) else 0
    b = s(how['end']) if 'end' in how else len(x)
    y = x[a:b].copy()
    if a:
        k = s(0.008)
        y[:k] *= _ramp(k)
    if 'enters' in how:
        g, f = s(how['enters']) - a - s(cover), s(0.15)
        c = s(how.get('gap', 0)) - a
        if g > 0 and c > 0 and c + g + f <= s(how['enters']) - a:
            y = np.concatenate([y[:c], y[c:c + f] * _ramp(f, False) + y[c + g:c + g + f] * _ramp(f), y[c + g + f:]])
    f = s(JOIN)
    again = x[s(how.get('loop', how.get('enters', a / SR))):b]
    if len(again) <= 2 * f:
        raise ValueError('the piece is too short to repeat')
    while len(y) < n:
        y = np.concatenate([y[:-f], y[-f:] * _ramp(f, False) + again[:f] * _ramp(f), again[f:]])
    return y[:n]


def level(y, cover):
    """Cover at COVER_LUFS, the rest at BODY_LUFS, a short ramp on the cut, a fade into the end card, peaks under -1 dB once encoded."""
    n, c, r = len(y), int(cover * SR), int(RAMP * SR)
    g2 = BODY_LUFS - lufs(y[c:])
    g1 = COVER_LUFS - lufs(y[:c]) if cover >= 0.5 else g2        # ebur128 needs 0.4 s
    g = np.full(n, g2)
    if cover >= 0.5:
        g[:c - r // 2] = g1
        g[c - r // 2:c - r // 2 + r] = np.linspace(g1, g2, r)
    y = y * (10 ** (g / 20))[:, None]
    f = int(FADE * SR)
    y[-f:] *= np.cos(np.linspace(0, np.pi / 2, f))[:, None]
    if np.abs(y).max() > 0.79:                     # leaves about 1 dB for the AAC encoder
        y = np.where(np.abs(y) > 0.62, np.sign(y) * (0.62 + 0.17 * np.tanh((np.abs(y) - 0.62) / 0.17)), y)
    return y, round(float(g1), 1), round(float(g2), 1)


def _dur(path):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=duration', '-of',
                                 'csv=p=0', path], capture_output=True, text=True, check=True).stdout.strip().strip(','))


def _how(take):
    try:
        with open(os.path.join(folder(), 'pieces.json'), encoding='utf-8') as f:
            return json.load(f).get(take) or {}
    except (OSError, ValueError):
        return {}


def put(video, take, cover):
    """The piece from the first frame to the end card; picture copied, end card's sound kept. Returns a record."""
    old = _read(video)
    j = int(round((_dur(video) - CARD) * SR))
    if j < 3 * SR or j >= len(old):
        raise ValueError('the Reel is too short for a piece')
    y, g1, g2 = level(arrange(_read(os.path.join(folder(), take + '.mp3')), j, cover, _how(take)), cover)
    tail = old[j:].copy()
    k = int(0.01 * SR)
    tail[:k] *= _ramp(k)
    tmp = tempfile.mkdtemp(prefix='newsmusic-')
    try:
        out = os.path.join(tmp, 'new.mp4')
        subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', video, '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-',
                        '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out],
                       input=np.concatenate([y, tail]).astype('<f4').tobytes(), check=True, timeout=300)
        if abs(_dur(out) - _dur(video)) > 0.05:
            raise ValueError('the length changed')
        shutil.move(out, video)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return {'piece': take, 'cover_s': round(cover, 2), 'cover_gain': g1, 'body_gain': g2, 'card_from': round(j / SR, 3)}


def lay(job, video, cover):
    """The whole step on a finished Reel. Returns the record when a piece was laid, else None; never stops a render."""
    why = keeps(job)
    if why:
        if why != 'switch off':
            print(f'newsmusic: kept as rendered: {why}', flush=True)
        return None
    try:
        k, why = kind(job)
        take = k and pick(job, k)
        if not take:
            print(f'newsmusic: kept as rendered: {why if not k else "no piece for " + k}', flush=True)
            return None
        rec = dict(put(video, take, cover), kind=k, why=why)
    except Exception as e:                        # noqa: BLE001  the Reel as rendered is always a good Reel
        print(f'newsmusic: kept as rendered: {type(e).__name__}: {e}', flush=True)
        return None
    print('newsmusic: ' + json.dumps(rec), flush=True)
    print(f'render_job: sound: {label(take)} ({k}: {why})', flush=True)      # the last such line is qc.json's sound
    return rec


def relay(name, video, cover, times=None):
    """A cover rebuilt on a finished Reel that carries a piece: the same piece again, so no jingle comes back."""
    import themebeds as TB
    e = next((e for e in reversed(_past(times)) if TB._story(e.get('name')) == TB._story(name)), None)
    take = e and _take_of(e)
    if not take:
        return None
    try:
        rec = put(video, take, cover)
    except Exception as x:                        # noqa: BLE001
        print(f'newsmusic: the new cover keeps its jingle: {type(x).__name__}: {x}', flush=True)
        return None
    print('newsmusic: again after the new cover: ' + json.dumps(rec), flush=True)
    return rec


if __name__ == '__main__':
    if sys.argv[1:] == ['fetch']:
        print('newsmusic: ' + (', '.join(fetch()) if on() else 'switch off, nothing fetched'))
    else:
        sys.exit('usage: newsmusic.py fetch')
