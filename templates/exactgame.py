"""Footage resolves the exact game, never the series (Mohammad, 11 Dec 2026).

Case: the Ace Attorney reveal at The Game Awards (11 Dec 2026, a new game with no title yet). Its "game" was "Ace
Attorney" and the footage was Steam app 787480 (Phoenix Wright: Ace Attorney Trilogy, an older game): every shot was
old-game footage with old English promo text burnt in, and nothing on screen said so.

Rules (autofixes; the four hard stops are unchanged):
1. A Steam app counts for a game only when its store name, normalised (lower case, letters and digits only), EQUALS the
   job's game name or one of its "game_aliases". A name that merely contains the game ("Ace Attorney" inside "Phoenix
   Wright: Ace Attorney Trilogy") is not a match.
2. A new-game story (a reveal, an announcement, a first trailer of a new game: `new_game_story`) never takes an app whose
   Steam release date is before the story date: that is an older game of the series.
3. For a new-game story older series footage is never a fallback: the reveal trailer, then the new game's official
   stills or key art, then the story goes out as a quick post only ("quick_only": true with "quick_only_reason").
4. Stand-in footage (an item with "stand_in"/"standin", or the job's "stand_in") carries an on-screen note (a credit or
   line naming it: «لقطات من X», «الصور: لعبة X») AND a caption line (the Instagram caption names X or says «لقطات»).
   Without both it is dropped at the assets station and the ladder above runs instead.
An item may be waived by eye with "exact_game_ok": true (the reason in "exact_game_why").

Switch: on only with the assets station (ops/cadence.json "stations": {"assets": true}); "footage_exact_game": false
turns this part off inside the station. Off, every function passes everything through as before.
"""
import datetime as dt
import functools
import json
import os
import re
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36'
STILL = ('.jpg', '.jpeg', '.png', '.webp')

NEW_KINDS = {'new_game', 'new game', 'first_trailer', 'first trailer'}
REVEAL_KINDS = {'reveal', 'announcement', 'announce', 'trailer', 'teaser', 'event', 'awards', 'update', 'news'} | NEW_KINDS
# a new game, not a new trailer or costume for a game already out
NEW_GAME = re.compile(
    r"\bnew game\b(?!\s*(?:plus|\+))|\bfirst trailer\b|"
    r"لعبة\s+جديدة|جديدة\s+بالكامل|لعبة\s+[A-Za-z0-9][A-Za-z0-9 :'&.\-]*\s+جديدة|أول\s+عرض\s+(?:رسمي\s+)?للعبة", re.I)
STANDIN_NOTE = re.compile(r'(?:ال)?لقطات\s*(?:من|:)|الصور\s*:|صور\s+من')


def enabled():
    """On only with the assets station (ops/cadence.json "stations": {"assets": true}, Weekend rollout Block 1, B2) and
    "footage_exact_game" not false. With the assets station off every function passes everything through as main did."""
    try:
        c = json.load(open(os.path.join(ROOT, 'ops', 'cadence.json'), encoding='utf-8'))
    except (OSError, ValueError):
        return False
    return bool((c.get('stations') or {}).get('assets')) and c.get('footage_exact_game') is not False


ROMAN = {'ii': '2', 'iii': '3', 'iv': '4', 'v': '5', 'vi': '6', 'vii': '7', 'viii': '8', 'ix': '9', 'x': '10',
         'xi': '11', 'xii': '12', 'xiii': '13', 'xiv': '14', 'xv': '15', 'xvi': '16'}


def norm(s):
    """Lower case, letters and digits only; a Roman numeral word reads as its digits («Crusader Kings III» = «3»)."""
    s = str(s or '').lower().replace('™', '').replace('®', '').replace('©', '')
    return ''.join(ROMAN.get(w, w) for w in re.findall(r'[a-z0-9]+', s))


def names(game, aliases=()):
    out = {norm(game)} | {norm(a) for a in (aliases or []) if a}
    return {n for n in out if n}


def app_names(app_name):
    """The store name, and each side of a «A / B» double title («Attack on Titan 3 / A.O.T. 3»)."""
    parts = [app_name] + (re.split(r'\s+/\s+', str(app_name)) if ' / ' in str(app_name or '') else [])
    return {norm(p) for p in parts if norm(p)}


def name_match(app_name, game, aliases=()):
    """True only for the exact game: the app's normalised name equals the game or an alias."""
    return bool(app_names(app_name) & names(game, aliases))


def base_of(app_name, game, aliases=()):
    """The app is the base game the story's name starts with (a DLC or edition story: «Hollow Knight: Silksong Sea of
    Sorrow» on Hollow Knight: Silksong). The known DLC case, credited as the base game; never for a new-game story,
    never a sequel («Back 4 Blood 2» is not a DLC of Back 4 Blood)."""
    n = norm(app_name)
    return len(n) >= 6 and any(g.startswith(n) and g != n and not g[len(n)].isdigit() for g in names(game, aliases))


def slip_view(slip, kind=None):
    """A slip seen as a job for these rules."""
    return {'kind_news': slip.get('kind') or kind, 'headline': slip.get('headline'), 'hook': slip.get('hook'),
            'spoken': slip.get('spoken'), 'story': slip.get('id'), 'new_game': slip.get('new_game'),
            'texts': {'instagram': slip.get('instagram'), 'x': slip.get('x')}, 'update': slip.get('update'),
            'game': slip.get('game'), 'game_aliases': slip.get('game_aliases')}


def _texts(job):
    t = job.get('texts') if isinstance(job.get('texts'), dict) else {}
    upd = job.get('update') if isinstance(job.get('update'), dict) else {}
    return ' '.join(str(x or '') for x in (job.get('headline'), job.get('opener_hook'), job.get('hook'),
                                           job.get('hook_short'), job.get('spoken'), job.get('title'),
                                           t.get('instagram'), t.get('x'), upd.get('new')))


def new_game_story(job):
    """A reveal, an announcement or a first trailer of a NEW game (not a new trailer or update for a game already out)."""
    if job.get('new_game') is not None:
        return bool(job['new_game'])
    kind = str(job.get('kind_news') or job.get('kind') or '').strip().lower()
    if kind in NEW_KINDS:
        return True
    if kind and kind not in REVEAL_KINDS:
        return False
    return bool(NEW_GAME.search(_texts(job)))


def story_date(job):
    for v in (job.get('story'), job.get('name')):
        m = re.match(r'(\d{4}-\d\d-\d\d)', str(v or ''))
        if m:
            return dt.date.fromisoformat(m.group(1))
    for fmt in ('%d %b %Y', '%d %B %Y', '%Y-%m-%d'):
        try:
            return dt.datetime.strptime(str(job.get('date') or '').strip(), fmt).date()
        except ValueError:
            continue
    return None


def parse_release(d):
    """Steam's release_date block -> (date or None, coming_soon)."""
    d = d or {}
    s = str(d.get('date') or '').strip()
    for fmt in ('%d %b, %Y', '%b %d, %Y', '%d %B, %Y', '%B %d, %Y', '%d %b %Y'):
        try:
            return dt.datetime.strptime(s, fmt).date(), bool(d.get('coming_soon'))
        except ValueError:
            continue
    return None, bool(d.get('coming_soon'))


def _get(url, timeout=20):
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=timeout) as r:
        return r.read().decode('utf-8', 'replace')


@functools.lru_cache(maxsize=256)
def app_info(appid):
    """{'name', 'released' (date or None), 'coming_soon', 'type'} from Steam's store API; None when unreadable."""
    try:
        d = json.loads(_get(f'https://store.steampowered.com/api/appdetails?appids={int(appid)}&cc=us&l=en'))
        data = (d.get(str(int(appid))) or {}).get('data') or {}
    except Exception:                               # noqa: BLE001
        return None
    if not data:
        return None
    rel, soon = parse_release(data.get('release_date'))
    return {'name': data.get('name') or '', 'released': rel, 'coming_soon': soon, 'type': data.get('type')}


def app_problem(info, game, aliases=(), new_game=False, on=None):
    """None when the app is the exact game (and, for a new-game story, not out before the story date); else the reason."""
    if not info:
        return None                                 # unreadable: the caller's own checks decide, as before
    if not name_match(info.get('name'), game, aliases) and (new_game or not base_of(info.get('name'), game, aliases)):
        return f"Steam app «{info.get('name')}» is not the game «{game}» (series or other game, not an exact name match)"
    rel = info.get('released')
    if new_game and on and rel and not info.get('coming_soon') and rel < on:
        return (f"Steam app «{info.get('name')}» came out {rel.isoformat()}, before the story ({on.isoformat()}): "
                'an older game of the series, never the footage of a new-game story')
    return None


def pick(items, game, aliases=(), new_game=False, on=None, info_fn=None):
    """The first store-search item that is the exact game (and passes the new-game date rule); None otherwise."""
    info_fn = info_fn or app_info
    for it in items or []:
        if not name_match(it.get('name'), game, aliases):
            continue
        if new_game and on:
            if app_problem(info_fn(it.get('id')), game, aliases, True, on):
                continue
        return it.get('id')
    return None


def new_game_pick(items, game, aliases=(), on=None, info_fn=None):
    """A new game revealed without its full title («Ace Attorney», 11 Dec 2026): the store item whose name STARTS with
    the series name («Ace Attorney: Next Chapter») and that is not out before the story (coming soon, no date, or dated
    on or after it). Never an older game of the series; the first such item only, a game (not a soundtrack or demo)."""
    info_fn = info_fn or app_info
    keys = names(game, aliases)
    for it in items or []:
        n = norm(it.get('name'))
        if not any(n.startswith(k) and n != k for k in keys if len(k) >= 4):
            continue
        if re.search(r'\b(demo|soundtrack|ost|artbook|dlc|music|bundle|pack)\b', str(it.get('name') or ''), re.I):
            continue
        inf = info_fn(it.get('id'))
        if not inf or (inf.get('type') not in (None, 'game')):
            continue
        rel = inf.get('released')
        if inf.get('coming_soon') or rel is None or (on and rel >= on):
            return it.get('id')
    return None


def steam_search(game, aliases=(), new_game=False, on=None):
    """The Steam app that IS the game, by the store search (exact name; for a new-game story not out before it; a new
    game revealed under its series name takes the series' unreleased app, `new_game_pick`)."""
    import urllib.parse
    try:
        d = json.loads(_get('https://store.steampowered.com/api/storesearch/?' +
                            urllib.parse.urlencode({'term': game, 'cc': 'us', 'l': 'en'})))
    except Exception:                               # noqa: BLE001
        return None
    items = d.get('items', [])[:8]
    return pick(items, game, aliases, new_game, on) or (new_game_pick(items, game, aliases, on) if new_game else None)


def job_aliases(job):
    a = job.get('game_aliases') or []
    return [a] if isinstance(a, str) else list(a)


# ------------------------------------------------------------------------------------------------- stand-in footage

def standin_of(job, item):
    v = item.get('stand_in') or item.get('standin')
    if v:
        return v if isinstance(v, str) else (item.get('game') or 'stand-in')
    if job.get('stand_in') and not item.get('own'):
        return job['stand_in'] if isinstance(job['stand_in'], str) else 'stand-in'
    return None


def _screen_texts(job):
    out = [str(job.get('credit') or '')]
    for c in job.get('credits') or []:
        if isinstance(c, (list, tuple)) and len(c) > 2 and isinstance(c[2], str):
            out.append(c[2])
    for ln in job.get('lines') or []:
        out.append(json.dumps(ln, ensure_ascii=False))
    return ' '.join(out)


def standin_ok(job, item):
    """(on-screen note, caption line) for a stand-in item."""
    x = standin_of(job, item)
    if not x:
        return True, True
    want = norm(x) if x != 'stand-in' else ''
    scr = _screen_texts(job)
    t = job.get('texts') if isinstance(job.get('texts'), dict) else {}
    cap = str(t.get('instagram') or job.get('caption') or '')
    def names_it(s):
        return bool(STANDIN_NOTE.search(s)) and (not want or want in norm(s))
    return names_it(scr), names_it(cap) or (bool(want) and want in norm(cap) and bool(re.search(r'لقطات|الصور|صور', cap)))


# ------------------------------------------------------------------------------------------------ the assets station

def _is_video(item):
    return not str(item.get('file', '')).lower().endswith(STILL) and item.get('kind') not in ('voice', 'keyart')


def problems(job, info_fn=None):
    """[(index, reason)] for footage items the assets station drops: a Steam item that is not the exact game on a
    new-game story or is out before it, and stand-in footage without its on-screen note and caption line."""
    if not enabled():
        return []
    info_fn = info_fn or app_info
    game, al = job.get('game') or '', job_aliases(job)
    ng, on = new_game_story(job), story_date(job)
    out = []
    for i, it in enumerate(job.get('footage') or []):
        if not isinstance(it, dict) or it.get('exact_game_ok'):
            continue
        sx = standin_of(job, it)
        if sx:
            note, cap = standin_ok(job, it)
            if not (note and cap):
                miss = ' and '.join(w for w, ok in (('the on-screen note', note), ('the caption line', cap)) if not ok)
                out.append((i, f'stand-in footage ({sx}) without {miss}'))
            continue
        if it.get('steam') and ng and game and not it.get('game'):
            why = app_problem(info_fn(it['steam']), game, al, True, on)
            if why:
                out.append((i, why))
    return out


def apply(job, info_fn=None, warn=None):
    """The assets station's autofix. Drops the items `problems` names; their shots move onto what is left (the
    new game's official stills or key art first). With nothing left the job is marked "quick_only" with the reason, and
    the Reel is never built on old footage. Returns the list of reasons (empty: nothing changed)."""
    bad = problems(job, info_fn)
    if not bad:
        return []
    reasons = [r for _, r in bad]
    drop = {job['footage'][i].get('file') for i, _ in bad}
    keep = [it for it in job.get('footage') or [] if it.get('file') not in drop]
    job['footage'] = keep
    job['exact_game'] = {'dropped': sorted(x for x in drop if x), 'why': reasons}
    vids = [it for it in keep if _is_video(it)]
    stills = [it for it in keep if not _is_video(it) and it.get('kind') != 'voice']
    target = [it['file'] for it in (vids or stills)]
    if not target:
        job['quick_only'] = True
        job['quick_only_reason'] = ('no footage of the game itself: ' + '; '.join(reasons) +
                                    '. The reveal trailer and the new game\'s official stills were not found: quick post only')
        if warn:
            warn('exact game', job['quick_only_reason'])
        return reasons
    k = 0
    for sh in job.get('shots') or []:
        if isinstance(sh, list) and sh and sh[0] in drop:
            sh[0] = target[k % len(target)]
            if not vids:
                sh[1] = None
            k += 1
    if isinstance(job.get('track'), list) and job['track'] and job['track'][0] in drop:
        job['track'] = 'bed'
        job['bed_reason'] = 'the footage was not the game itself (exact game rule, 11 Dec 2026)'
    if warn:
        warn('exact game', '; '.join(reasons) + f': shots moved to {", ".join(target)}')
    return reasons
