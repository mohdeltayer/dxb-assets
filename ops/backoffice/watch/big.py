"""Big-story signal (Mohammad, 4 Dec 2026; case: Marvel's Iron Man, revealed 3 Dec about 20:00 Dubai, first traced by
the server as an ordinary 4Gamer item at 05:58).

Every digest item gets "big": true or false, and "big_reason" when true; big items are listed first. Big when any holds:
  1. three or more outlets carry the same story within two hours;
  2. the title names a franchise, publisher or platform holder on the watch list (newsroom/big-names.txt, editable);
  3. a first-party reveal, release date or price for a name on that list (the most specific reason is given).
An outlet story can be big without any first-party source. Whether an item reaches the breaking list is unchanged.
"""
import datetime as dt
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
NAMES_FILE = os.environ.get('WATCH_BIG_NAMES') or os.path.normpath(os.path.join(HERE, '..', '..', '..', 'newsroom', 'big-names.txt'))
WINDOW_H = 2
MIN_OUTLETS = 3
FIRST_PARTY = [
    ('release date', r'release date|launch(es|ing)? (on|in)|coming (on|in)|out (now|on)|available (now|on)|arrives? (on|in)'),
    ('price', r'\bprice\b|\$\d|€\d|£\d|pre-?order'),
    ('reveal', r'reveal|announce|official trailer|teaser|first look|world premiere|gameplay trailer|story trailer'),
]
_CACHE = {}


def names():
    try:
        st = os.stat(NAMES_FILE)
    except OSError:
        return []
    if _CACHE.get('mtime') != st.st_mtime:
        out, section = [], 'name'
        for ln in open(NAMES_FILE, encoding='utf-8'):
            ln = ln.split('#', 1)[0].strip()
            if re.fullmatch(r'\[(platform|name)\]', ln):
                section = ln[1:-1]
            elif ln:
                out.append((ln, re.compile(r'(?<![\w])' + re.escape(ln).replace(r'\ ', r'[\s\-]') + r'(?![\w])', re.I), section))
        out.sort(key=lambda n: -len(n[0]))          # longest first: "EA SPORTS FC" before "EA SPORTS"
        _CACHE.update(mtime=st.st_mtime, names=out)
    return _CACHE['names']


PLATFORM_NEWS = re.compile(r'\bprice\b|hardware|console|\bpro\b|showcase|state of play|\bdirect\b|game pass|ps plus|'
                           r'playstation plus|switch online|subscription|firmware|system update|store|outage|price|'
                           r'\bsales\b|layoffs?|acquir|studio|ceo|president', re.I)
TAG = re.compile(r'\s*[|\u2013\u2014-]\s*(PS5|PS4|PS VR2|PlayStation \w+|Xbox[\w |]*|Nintendo Switch[\w ]*|Switch 2)\s*(Games)?\s*$', re.I)


def named(title):
    """The first watch-list name the title carries, or None. A platform name counts only on platform news, and never
    from a channel's own tag at the end of a title ("| PS5 Games")."""
    t = TAG.sub('', title or '')
    for n, rx, section in names():
        if rx.search(t) and (section != 'platform' or PLATFORM_NEWS.search(t)):
            return n
    return None


def _t(s):
    try:
        return dt.datetime.fromisoformat(str(s).replace('Z', '+00:00'))
    except (TypeError, ValueError):
        return None


def outlets_within(items, hours=WINDOW_H):
    """The most distinct outlets whose reports fall inside one window of `hours`."""
    pts = sorted((t, i['source']) for i in items for t in [_t(i.get('published'))] if t)
    best = 0
    for k, (t0, _) in enumerate(pts):
        srcs = {s for t, s in pts[k:] if (t - t0).total_seconds() <= hours * 3600}
        best = max(best, len(srcs))
    return best


def mark_official(e):
    """An official (first-party) item: big when it names a watch-list name; a reveal, date or price says so."""
    n = named(e.get('title'))
    if not n:
        e['big'] = False
        return e
    kind = next((k for k, rx in FIRST_PARTY if re.search(rx, e.get('title') or '', re.I)), None)
    e['big'] = True
    e['big_reason'] = f'first-party {kind}: {n}' if kind else f'names {n} (watch list)'
    return e


def mark_group(g):
    """An outlet story: big when three or more outlets ran it within two hours, or its title names a watch-list name."""
    reasons = []
    k = outlets_within(g.get('items') or [])
    if k >= MIN_OUTLETS:
        reasons.append(f'{k} outlets within {WINDOW_H} hours')
    titles = [g.get('title') or ''] + [i.get('title') or '' for i in g.get('items') or []]
    n = next((x for x in (named(t) for t in titles) if x), None)
    if n:
        trailer = any(re.search(r'official .*trailer|reveal trailer|teaser', t, re.I) for t in titles)
        reasons.append(f'official trailer for {n}' if trailer else f'names {n} (watch list)')
    g['big'] = bool(reasons)
    if reasons:
        g['big_reason'] = '; '.join(reasons)
    return g


def order(rows, key_time):
    """Big first, each half kept in its own order."""
    return [r for r in rows if r.get('big')] + [r for r in rows if not r.get('big')]
