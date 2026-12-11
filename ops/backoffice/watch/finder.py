"""Footage finder (Mohammad, 4 Dec 2026; case: Marvel's Iron Man's official trailer sat on IGN's video page as a clean
4K file from 21:00 Dubai, and 12 hours later there was still no Reel).

For every big item and every trailer story in the digest the server looks for the official copy, in this order, and
attaches the result to the item as "footage":
  1. the publisher's own page (a first-party item's page): its MP4 files, a vertical cut first;
  2. IGN's video page (the item itself, or an IGN Videos item for the same game): the largest file, 4K where offered;
  3. Steam (the store search, accepted only when the app's name matches the game);
  4. the Nintendo and PlayStation store pages (by the game's slug). Xbox store pages carry no direct file: not searched.
Each entry: link, resolution, length, from (publisher | ign | steam | nintendo | playstation), and for the copy that was
checked: the decode check (ffmpeg, whole file) and the logo check (frames sampled across the file, read for an outlet's
name and for a fixed corner bug). A copy with a third-party logo, bug or sting through the picture is not used; a bumper
at the start or end is cut around ("trim": [from, to] seconds). A logo is never cropped or blurred out. Nothing found:
"footage": "none". Detection only for YouTube: a YouTube page is never downloaded.

Pure Python plus ffmpeg, ffprobe and tesseract (no PIL), so it runs in the watch's own venv. Results are cached per item
in the watch's state folder; each digest spends at most BUDGET seconds and leaves the rest as "pending".
"""
import datetime as dt
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATES = os.path.normpath(os.path.join(HERE, '..', '..', '..', 'templates'))
sys.path.insert(0, TEMPLATES)

BUDGET = float(os.environ.get('WATCH_FOOTAGE_BUDGET') or 240)   # seconds per digest
VERIFY_MAX = 3                 # copies downloaded and checked per item at most
ALT_MAX = 4                    # entries kept per item
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36'
OUTLET_MARK = re.compile(r'\b(IGN|GAMESPOT|GAMETRAILERS|GAMEINFORMER|POLYGON|KOTAKU|EUROGAMER|PCGAMER|GAMESRADAR|'
                         r'GAMERANT|PUSHSQUARE|NINTENDOLIFE|PUREXBOX|GEMATSU|4GAMER|FAMITSU|DESTRUCTOID|VGC)\b', re.I)
TRAILER = re.compile(r'\btrailer\b|\bteaser\b|gameplay reveal|world premiere|first look', re.I)
CACHE_DAYS = 3


def wanted(e):
    """Big items and trailer stories get a footage search."""
    titles = [e.get('title') or ''] + [i.get('title') or '' for i in e.get('items') or []]
    return bool(e.get('big')) or any(TRAILER.search(t) for t in titles)


def game_of(title):
    """The game's name from a headline: the part before the trailer words, a separator or a colon."""
    t = (title or '').strip()
    t = re.split(r'\s+[|–—]\s+|\s+-\s+', t)[0]
    t = re.split(r'\s*(?:\bofficial\b|\breveal(?:ed|s)?\b|\bannounce\w*|\btrailer\b|\bteaser\b|\brelease date\b|'
                 r'\bis coming\b|\bgets\b|\barrives\b|\blaunches\b|\bout now\b)', t, flags=re.I)[0]
    t = re.sub(r'[:\s]+$', '', t).strip(' -:|')
    return t if 2 <= len(t) <= 80 else ''


def _norm(s):
    return re.sub(r'[^a-z0-9]+', ' ', (s or '').lower().replace("'s", 's')).strip()


def _slug(s):
    return re.sub(r'[^a-z0-9]+', '-', (s or '').lower().replace("'", '')).strip('-')


def _get(url, timeout=30):
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=timeout) as r:
        return r.read().decode('utf-8', 'replace')


def _probe(src, referer=None):
    import footage as FT
    return FT.probe(src, referer)


# ---------------------------------------------------------------------------------------------------- where to look

def publisher(url):
    """MP4 files on a first-party page (never a YouTube page)."""
    if not url or re.search(r'youtube\.com|youtu\.be|x\.com|twitter\.com', url):
        return []
    try:
        html = _get(url)
    except Exception:                                   # noqa: BLE001
        return []
    urls = list(dict.fromkeys(urllib.parse.urljoin(url, u) for u in re.findall(r'["\'(]([^"\'()\s]+?\.mp4)(?:\?[^"\'()\s]*)?["\')]', html)))
    return [{'from': 'publisher', 'probe': u, 'job': {'file': 'publisher-%d.mp4' % i, 'url': u}} for i, u in enumerate(urls[:6])]


def ign_pages(e, game, db):
    pages = []
    for u in [e.get('url')] + [i.get('url') for i in e.get('items') or []]:
        if u and re.match(r'https://www\.ign\.com/videos/', u):
            pages.append(u)
    if game and db is not None:
        since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=3)).isoformat()
        gw = set(_norm(game).split())
        for r in db.execute("SELECT title, url FROM items WHERE source=? AND first_seen>=?", ('IGN Videos', since)):
            if gw and gw <= set(_norm(r['title']).split()) and re.search(r'official', r['title'], re.I):
                pages.append(r['url'])
    return list(dict.fromkeys(pages))[:2]


NEW_GAME = re.compile(r'\bnew game\b(?!\s*(?:plus|\+))|\bfirst trailer\b|\bannounce[sd]?\b|\breveal(?:s|ed)?\b|world premiere', re.I)


def steam_app(game, title='', on=None):
    """The Steam app that IS this game: the store name equals it (exact game rule, 11 Dec 2026: «Ace Attorney» had taken
    Phoenix Wright: Ace Attorney Trilogy). On a reveal or announcement title an app out before the item's date is an
    older game of the series: no match (the publisher page, IGN and the store pages are still searched)."""
    if not game:
        return None
    try:
        d = json.loads(_get('https://store.steampowered.com/api/storesearch/?' +
                            urllib.parse.urlencode({'term': game, 'cc': 'us', 'l': 'en'})))
    except Exception:                                   # noqa: BLE001
        return None
    try:
        import exactgame as EG
    except Exception:                                   # noqa: BLE001
        EG = None
    if EG is None or not EG.enabled():                  # off switch: the old containment match
        g = _norm(game)
        for it in d.get('items', [])[:5]:
            n = _norm(it.get('name'))
            if n == g or (g in n and len(g) >= 0.6 * len(n)):
                return it.get('id')
        return None
    reveal = bool(NEW_GAME.search(title or ''))
    return EG.pick(d.get('items', [])[:5], game, (), reveal, on or dt.datetime.now(dt.timezone.utc).date())


def candidates(e, db=None):
    import footage as FT
    game = game_of(e.get('title') or '') or next((game_of(i.get('title')) for i in e.get('items') or [] if game_of(i.get('title'))), '')
    name = _slug(game)[:40] or 'watch'
    out, looked = [], []
    if e.get('source_kind') == 'official':
        looked.append('publisher page')
        out += publisher(e.get('url'))
    for p in ign_pages(e, game, db):
        looked.append('IGN ' + p)
        try:
            out += [dict(c, **{'from': 'ign', 'page': p}) for c in FT.ign(p, name)]
        except Exception:                               # noqa: BLE001
            pass
    app = steam_app(game, ' '.join([e.get('title') or ''] + [i.get('title') or '' for i in e.get('items') or []]))
    looked.append(f'Steam ({"app " + str(app) if app else "no match for " + repr(game)})')
    if app:
        try:
            out += [dict(c, **{'from': 'steam'}) for c in FT.steam(app, name)]
        except Exception:                               # noqa: BLE001
            pass
    if game:
        for url, fn, frm in ((f'https://www.nintendo.com/us/store/products/{_slug(game)}-switch-2/', FT.nintendo, 'nintendo'),
                             (f'https://www.nintendo.com/us/store/products/{_slug(game)}-switch/', FT.nintendo, 'nintendo'),
                             (f'https://www.playstation.com/en-us/games/{_slug(game)}/', FT.playstation, 'playstation')):
            try:
                got = fn(url, name)
            except Exception:                           # noqa: BLE001
                got = []
            if got:
                looked.append(url)
                out += [dict(c, **{'from': frm, 'page': url}) for c in got]
    return game, out, looked


# ----------------------------------------------------------------------------------------------------------- checks

def _gray(path, t, w=192, h=108):
    r = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-ss', f'{max(0.0, t):.2f}', '-i', path, '-frames:v', '1',
                        '-vf', f'scale={w}:{h},format=gray', '-f', 'rawvideo', '-'], capture_output=True, timeout=60)
    return r.stdout if len(r.stdout) == w * h else None


def _words(path, t, tmp):
    if not shutil.which('tesseract'):
        return None
    png = os.path.join(tmp, 'ocr.png')
    subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-ss', f'{max(0.0, t):.2f}', '-i', path, '-frames:v', '1',
                    '-vf', 'scale=1280:-2', png], capture_output=True, timeout=60)
    if not os.path.exists(png):
        return []
    r = subprocess.run(['tesseract', png, '-', '--psm', '11', 'tsv'], capture_output=True, text=True, timeout=60)
    out = []
    for ln in r.stdout.splitlines()[1:]:
        c = ln.split('\t')
        if len(c) == 12 and c[11].strip() and float(c[10] or -1) >= 55:
            out.append(c[11].strip())
    return out


def _corner_bug(frames, w=192, h=108):
    """A fixed overlay in a corner: pixels that do not change while the picture does, with edges in them."""
    if len(frames) < 4:
        return None
    n = len(frames)
    def tstd(idx):
        vals = []
        for p in idx:
            col = [f[p] for f in frames]
            vals.append(statistics.pstdev(col))
        return sum(vals) / len(vals)
    allpx = list(range(0, w * h, 37))
    glob = tstd(allpx)
    if glob < 12:
        return None                                    # a still or slow picture: nothing to compare against
    cw, ch = int(w * 0.2), int(h * 0.2)
    for name, (x0, y0) in (('top left', (0, 0)), ('top right', (w - cw, 0)), ('bottom left', (0, h - ch)),
                           ('bottom right', (w - cw, h - ch))):
        idx = [y * w + x for y in range(y0, y0 + ch) for x in range(x0, x0 + cw)]
        if tstd(idx) > 3:
            continue
        avg = [sum(f[p] for f in frames) / n for p in idx]
        grad = sum(abs(avg[k] - avg[k + 1]) for k in range(len(avg) - 1) if (k + 1) % cw) / len(avg)
        if grad > 6 and sum(avg) / len(avg) > 20:
            return name
    return None


def logo_check(path, dur, tmp):
    """{'ok', 'trim' or None, 'why'}: an outlet's name or a fixed corner bug through the picture rejects the copy; an
    outlet's name only in the first or last seconds is a bumper, cut around."""
    mids = [dur * k / 9 for k in range(2, 8)]
    frames = [f for f in (_gray(path, t) for t in mids) if f]
    bug = _corner_bug(frames)
    if bug:
        return {'ok': False, 'trim': None, 'why': f'a fixed logo or bug in the {bug} corner'}
    hits = {}
    for t in [0.4, 1.2, 2.2, 3.5] + mids[::2] + [dur - 3.0, dur - 1.6, dur - 0.5]:
        if 0 <= t <= dur:
            w = _words(path, t, tmp)
            if w is None:
                break
            m = [x for x in w if OUTLET_MARK.search(x)]
            if m:
                hits[round(t, 2)] = m[0]
    mid_hit = [t for t in hits if 4.0 < t < dur - 3.5]
    if mid_hit:
        return {'ok': False, 'trim': None, 'why': f'"{hits[mid_hit[0]]}" on screen at {mid_hit[0]} s'}
    a = max([t for t in hits if t <= 4.0], default=None)
    b = min([t for t in hits if t >= dur - 3.5], default=None)
    if a is None and b is None:
        return {'ok': True, 'trim': None, 'why': None if shutil.which('tesseract') else 'tesseract missing: corner bug only'}
    trim = [round((a + 1.0) if a is not None else 0.0, 2), round((b - 1.0) if b is not None else dur, 2)]
    return {'ok': True, 'trim': trim, 'why': 'bumper cut: ' + ', '.join(f'"{v}" at {k} s' for k, v in hits.items())}


def verify(c, tmp, deadline):
    """Download the copy once, decode it in full, run the logo check."""
    dst = os.path.join(tmp, 'v.mp4')
    try:
        if c['from'] == 'steam':
            subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', c['probe'], '-t', '180', '-c', 'copy', dst],
                           check=True, timeout=max(30, deadline - time.time()))
        else:
            hdr = {'User-Agent': UA}
            if c['job'].get('referer'):
                hdr['Referer'] = c['job']['referer']
            with urllib.request.urlopen(urllib.request.Request(c['probe'], headers=hdr), timeout=120) as r, open(dst, 'wb') as fh:
                while True:
                    b = r.read(1 << 20)
                    if not b:
                        break
                    fh.write(b)
                    if time.time() > deadline:
                        raise TimeoutError('the footage budget ran out mid-download')
        err = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-i', dst, '-f', 'null', '-'], capture_output=True,
                             text=True, timeout=max(30, deadline - time.time() + 60)).stderr.strip().splitlines()
        c['decode_clean'] = not err
        if err:
            c['decode_note'] = f'{len(err)} decode errors, first: {err[0][:100]}'
        p = _probe(dst)
        dur = p.get('duration') or c.get('length') or 0
        lg = logo_check(dst, dur, tmp) if dur else {'ok': True, 'trim': None, 'why': 'no duration read'}
        c['logo'] = lg
        c['checked'] = True
    except Exception as e:                              # noqa: BLE001  a copy that cannot be read is skipped, not fatal
        c['checked'], c['check_note'] = False, f'{type(e).__name__}: {str(e)[:120]}'
    finally:
        if os.path.exists(dst):
            os.remove(dst)
    return c


def entry(c):
    out = {'link': c['job'].get('url') or c.get('probe'), 'from': c['from'],
           'resolution': f"{c.get('width')}x{c.get('height')}" if c.get('width') else None,
           'length': c.get('duration'), 'job': c['job']}
    for k in ('page', 'decode_clean', 'decode_note', 'checked', 'check_note'):
        if c.get(k) is not None:
            out[k] = c[k]
    if c.get('logo'):
        out['logo'] = 'clean' if c['logo']['ok'] and not c['logo']['trim'] else c['logo']['why']
        if c['logo'].get('trim'):
            out['trim'] = c['logo']['trim']
    return out


def find(e, db=None, deadline=None):
    """The "footage" value for item `e`: a list of entries, best first, or "none"."""
    deadline = deadline or time.time() + BUDGET
    game, cands, looked = candidates(e, db)
    for c in cands:
        try:
            c.update(_probe(c['probe'], c['job'].get('referer')))
        except Exception:                               # noqa: BLE001
            c['bad'] = True
    order = {'publisher': 0, 'ign': 1, 'steam': 2, 'nintendo': 3, 'playstation': 4}
    vertical = lambda c: bool(c.get('height') and c.get('width') and c['height'] > c['width'])
    cands = [c for c in cands if not c.get('bad') and c.get('height')]
    cands.sort(key=lambda c: (not (c['from'] == 'publisher' and vertical(c)), order[c['from']], -(c.get('height') or 0),
                              -(c.get('duration') or 0)))
    if not cands:
        return 'none', {'game': game, 'looked': looked}
    tmp = tempfile.mkdtemp(prefix='finder-')
    good, rejected = [], []
    try:
        for c in cands[:VERIFY_MAX]:
            if time.time() > deadline:
                break
            verify(c, tmp, deadline)
            if c.get('checked') and (c.get('decode_clean') is False or not c['logo']['ok']):
                rejected.append({'link': c['job'].get('url'), 'from': c['from'],
                                 'why': c.get('decode_note') or c['logo']['why']})
                continue
            if c.get('checked'):
                good.append(c)
                break
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    rest = [c for c in cands if c not in good and not any(r['link'] == c['job'].get('url') for r in rejected)]
    entries = [entry(c) for c in good + rest][:ALT_MAX]
    if not entries:
        return 'none', {'game': game, 'looked': looked, 'rejected': rejected}
    return entries, {'game': game, 'looked': looked, 'rejected': rejected}


# ------------------------------------------------------------------------------------------------- digest plumbing

def _key(e):
    return e.get('url') or e.get('title')


def attach(payload, db, state_dir, budget=None):
    """Give every big item and trailer story in an hourly payload its "footage" (cached per item)."""
    path = os.path.join(state_dir, 'footage-cache.json')
    try:
        cache = json.load(open(path))
    except (OSError, ValueError):
        cache = {}
    now = time.time()
    cache = {k: v for k, v in cache.items() if now - v.get('at', 0) < CACHE_DAYS * 86400}
    deadline = now + (budget or BUDGET)
    rows = list(payload.get('official') or []) + list(payload.get('outlets') or [])
    rows.sort(key=lambda e: (not e.get('big'),))
    done = 0
    for e in rows:
        if not wanted(e):
            continue
        k = _key(e)
        hit = cache.get(k)
        if hit and (hit['footage'] != 'none' or now - hit['at'] < 3 * 3600):   # "none" is looked for again after 3 h
            e['footage'], e['footage_meta'] = hit['footage'], hit.get('meta')
            continue
        if time.time() > deadline:
            e['footage'] = 'pending'
            continue
        try:
            fo, meta = find(e, db, deadline)
        except Exception as ex:                         # noqa: BLE001  the digest never waits on a page
            fo, meta = 'pending', {'error': f'{type(ex).__name__}: {str(ex)[:120]}'}
        e['footage'], e['footage_meta'] = fo, meta
        if fo != 'pending':
            cache[k] = {'footage': fo, 'meta': meta, 'at': time.time()}
            done += 1
    try:
        os.makedirs(state_dir, exist_ok=True)
        json.dump(cache, open(path, 'w'), ensure_ascii=False)
    except OSError:
        pass
    return done


if __name__ == '__main__':                            # finder.py "<title>" [url]  (a one-off look, prints the result)
    item = {'title': sys.argv[1], 'url': sys.argv[2] if len(sys.argv) > 2 else None,
            'source_kind': 'official' if len(sys.argv) > 3 and sys.argv[3] == 'official' else 'outlet', 'big': True}
    fo, meta = find(item, None)
    print(json.dumps({'footage': fo, 'meta': meta}, ensure_ascii=False, indent=1))
