"""Station B, assets (Mohammad, 11 Dec 2026, Weekend rollout Block 1, B1 to B8).

The factory line's first station: the pictures of a Reel are the right game, the news itself, never twice, never
enlarged past 2x. It fixes what it finds and hands the job on; every finding is an autofix or a step down the
ladder, never a new refusal. The four hard stops are unchanged.

B1. Before "no official picture" is recorded, the story's own primary page is read (publisher article, store or
    marketplace page) and its official images are taken; an outlet page that carries the press text is followed one
    hop to the official pages it links (minecraft.net, a store page). A YouTube-only trailer does not end the search.
B2. Right game only (templates/exactgame.py): the exact game, never the series; a new game never resolves to an older
    game's store page; a person's or hero's name is never a game title (a footage item added for «Dracula» or
    «Orion» is dropped, and kept art whose Steam app is another game is skipped). Each story builds in a clean
    workspace: a file left by another story under the same name is fetched again (render_job.fetch, `.src` stamp).
B3. No image twice in one Reel: a still used by two shots moves to an unused one; Famitsu rows each get their own art
    (an unused alt, never another row's picture).
B4. List and roundup Reels: each beat is a pair (line + its own picture), checked before render; a shot showing another
    game than its line names moves to that game's own footage; a beat with no picture of its game is left out.
B5. The picture shows the news: when the headline names something new (a character, a collaboration, a DLC, a new
    game), the cover and the first shot show it (an item that shows it, the primary page's official image, or the
    game's own Steam trailer named for it). With no official picture of it anywhere the story goes out as a quick post
    and the Reel waits ("quick_only"), never built on unrelated or older footage.
B6. Ladder: official trailer, official stills, key art, logo cover. Never "hold for footage".
B7. No footage shot or cover enlarged past 2x: the band layout's picture is capped at 2x (reel.SHOW_MAX_ZOOM), a still
    that would need more than 2x to fill 9:16 takes the band layout, and a split cover past 2x gives way to the single
    cover (opener).
B8. Stand-in footage carries the on-screen note and the caption line (exactgame.standin_ok), or the ladder runs.

Switch: ops/cadence.json "stations": {"assets": false} (templates/stations.py). Off, nothing here runs and the render
is main's. Outcome: stations.stamp(job, 'assets', ...) into job["stations"].

Replay: replay_case(case, job, story) runs the same logic offline on the job as rendered (network only to Steam's
store API and the story's pages, cached under ops/replay/cache/net), with the render's own source sizes from
templates/assets/render-times.json for B7.
"""
import copy
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import exactgame as EG      # noqa: E402
import stations as ST       # noqa: E402

MAX_FILL = 2.0
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36'
STILL = ('.jpg', '.jpeg', '.png', '.webp')
VIDEO = ('.mp4', '.mov', '.mkv', '.webm', '.m4v')
OFFICIAL_HOSTS = ('nintendo.com', 'nintendo.co.jp', 'playstation.com', 'blog.playstation.com', 'xbox.com',
                  'news.xbox.com', 'store.steampowered.com', 'steamstatic.com', 'rockstargames.com', 'ea.com',
                  'ubisoft.com', 'square-enix-games.com', 'square-enix.com', 'capcom.com', 'capcom-games.com',
                  'bandainamcoent.com', 'sega.com', 'hoyoverse.com', 'bethesda.net', 'blizzard.com', 'epicgames.com',
                  'minecraft.net', 'mojang.com', 'marvelrivals.com', 'gran-turismo.com', 'konami.com', 'atlus.com',
                  'gamespress.com', 'businesswire.com', 'prnewswire.com', 'globenewswire.com', 'netease.com',
                  'thegameawards.com', 'activision.com', 'callofduty.com', 'riotgames.com', 'leagueoflegends.com',
                  'pokemon.com', 'nintendo.co.uk', 'warnerbrosgames.com', 'devolverdigital.com', 'annapurna.com')
NOT_IMAGE = re.compile(r'icon|logo|favicon|avatar|sprite|badge|placeholder|spinner|pixel|tracking|1x1|emoji', re.I)
NEWS_KINDS = {'update', 'reveal', 'dlc', 'announcement', 'announce', 'trailer', 'teaser', 'collab', 'collaboration',
              'season', 'event', 'new_game', 'first_trailer', 'character'}
LIST_TEMPLATES = {'list', 'roundup'}
_NET = {'cache': None, 'timeout': 12}


def enabled(cadence=None):
    return ST.enabled('assets', cadence)


def b5_wait(cadence=None):
    """B5 to the letter for a new character, collaboration or DLC with no official picture of it anywhere: the Reel
    waits and the quick post goes out (ops/cadence.json "assets_b5_wait", off: the Reel goes out on the base game,
    credited, as the 28 Nov trailer-news rule says). A new game with nothing of its own always waits."""
    try:
        c = cadence if cadence is not None else json.load(open(os.path.join(ROOT, 'ops', 'cadence.json'), encoding='utf-8'))
    except (OSError, ValueError):
        return False
    return c.get('assets_b5_wait') is True


# ------------------------------------------------------------------------------------------------------- network
def _get(url, timeout=None):
    """Text of a URL; in replay a disk cache under ops/replay/cache/net (a miss is fetched once, then kept)."""
    import urllib.request
    c = _NET['cache']
    p = os.path.join(c, hashlib.sha1(url.encode()).hexdigest() + '.txt') if c else None
    if p and os.path.exists(p):
        txt = open(p, encoding='utf-8').read()
        if txt.startswith('\x00ERR'):
            raise OSError('cached failure')
        return txt
    try:
        req = urllib.request.Request(url, headers={'User-Agent': UA})
        with urllib.request.urlopen(req, timeout=timeout or _NET['timeout']) as r:
            txt = r.read(1500000).decode('utf-8', 'replace')
    except Exception:
        if p:
            os.makedirs(c, exist_ok=True)
            open(p, 'w', encoding='utf-8').write('\x00ERR')
        raise
    if p:
        os.makedirs(c, exist_ok=True)
        open(p, 'w', encoding='utf-8').write(txt)
    return txt


def _host(url):
    m = re.match(r'https?://([^/]+)', str(url or ''))
    return m.group(1).lower() if m else ''


def official(url):
    h = _host(url)
    return bool(h) and any(h == o or h.endswith('.' + o) for o in OFFICIAL_HOSTS)


def _images(html, base):
    """Official pictures a page carries: og/twitter images first, then large <img> files on the page's own host."""
    import urllib.parse
    out = []
    for prop in ('og:image', 'og:image:url', 'twitter:image'):
        for m in re.finditer(r'<meta[^>]+(?:property|name)=["\']' + re.escape(prop) + r'["\'][^>]*>', html, re.I):
            c = re.search(r'content=["\']([^"\']+)', m.group(0))
            if c:
                out.append(urllib.parse.urljoin(base, c.group(1).replace('&amp;', '&')))
    for m in re.finditer(r'<img[^>]+(?:data-src|src)=["\']([^"\']+\.(?:jpe?g|png|webp)(?:\?[^"\']*)?)["\']', html, re.I):
        u = urllib.parse.urljoin(base, m.group(1).replace('&amp;', '&'))
        if official(u) or _host(u) == _host(base):
            out.append(u)
    seen, keep = set(), []
    for u in out:
        if u.startswith('http') and u not in seen and not NOT_IMAGE.search(u.split('?')[0].rsplit('/', 1)[-1]):
            seen.add(u)
            keep.append(u)
    return keep


def primary_pages(job, story):
    """The story's own pages: its primary and official sources, the job's source page; YouTube and X never count."""
    pages = []
    for s in (story or {}).get('sources') or []:
        if isinstance(s, dict) and s.get('role') in ('primary', 'official', None) and s.get('url'):
            pages.append(s['url'])
    for k in ('primary_url', 'source_url', 'footage_source'):
        v = job.get(k)
        if isinstance(v, str) and v.startswith('https://') and not v.endswith(VIDEO):
            pages.append(v)
    return [p for p in dict.fromkeys(pages) if not re.search(r'youtube\.com|youtu\.be|//x\.com|twitter\.com', p)]


def primary_images(job, story, limit=6):
    """B1: [(image url, page url)] from the story's primary pages: an official page's own images; an outlet page that
    carries the press text is followed one hop to the official pages it links (never the outlet's own pictures)."""
    import urllib.parse
    out = []
    for page in primary_pages(job, story)[:3]:
        try:
            html = _get(page)
        except Exception:                           # noqa: BLE001
            continue
        if official(page):
            out += [(u, page) for u in _images(html, page)]
        hops = []
        for m in re.finditer(r'href=["\'](https?://[^"\'#]+)["\']', html):
            u = urllib.parse.urljoin(page, m.group(1))
            if official(u) and u != page and not re.search(r'\.(?:jpe?g|png|webp|css|js)(?:\?|$)', u) \
                    and not re.search(r'/(?:privacy|legal|terms|support|account|login|cookies?)\b', u):
                hops.append(u)
        for u in list(dict.fromkeys(hops))[:4 if not official(page) else 2]:
            try:
                out += [(i, u) for i in _images(_get(u), u)[:3]]
            except Exception:                       # noqa: BLE001
                continue
        if len(out) >= limit:
            break
    seen, keep = set(), []
    for u, p in out:
        if u not in seen:
            seen.add(u)
            keep.append((u, p))
    def size(u):                                    # the largest first (a 616 px capsule reads soft at 1080)
        m = re.search(r'(\d{3,4})x(\d{3,4})', u)
        if m:
            return int(m.group(1))
        return 1900 if re.search(r'hero|header|og|key.?art|1920|2560|3840', u, re.I) else 1000
    keep.sort(key=lambda x: -size(x[0]))
    return [k for k in keep if size(k[0]) >= 600][:limit]


# ------------------------------------------------------------------------------------------------------- helpers
def _is_video(it):
    return str(it.get('file', '')).lower().endswith(VIDEO) and it.get('kind') not in ('voice',)


def _is_still(it):
    return str(it.get('file', '')).lower().endswith(STILL)


def _foot(job):
    return [it for it in job.get('footage') or [] if isinstance(it, dict) and it.get('file')]


def _same(a, b):
    a, b = EG.norm(a), EG.norm(b)
    return bool(a and b) and (a == b or (min(len(a), len(b)) >= 5 and (a in b or b in a)))


def _names(job):
    al = EG.job_aliases(job)
    return [x for x in [job.get('game'), job.get('game_short')] + al if x]


def _own(job, it):
    """The item is the story's own game (no other game named on it)."""
    g = it.get('game')
    return not g or any(_same(g, n) for n in _names(job))


def drop_items(job, files, why, notes):
    """Drop footage items by file; their shots move to the job's remaining own-game video, else its stills."""
    files = {f for f in files if f}
    if not files:
        return
    job['footage'] = [it for it in job.get('footage') or [] if it.get('file') not in files]
    keep = _foot(job)
    vids = [it['file'] for it in keep if _is_video(it) and _own(job, it)] or [it['file'] for it in keep if _is_video(it)]
    stills = [it['file'] for it in keep if _is_still(it)]
    target = vids or stills
    k = 0
    for sh in job.get('shots') or []:
        if isinstance(sh, list) and sh and sh[0] in files and target:
            sh[0] = target[k % len(target)]
            if not vids:
                sh[1] = None
            k += 1
    if isinstance(job.get('track'), list) and job['track'] and job['track'][0] in files:
        job['track'] = [vids[0], 0.0] if vids else 'bed'
        if not vids:
            job['bed_reason'] = 'the footage was not the game itself (assets station, 11 Dec 2026)'
    if isinstance(job.get('ground_footage'), list) and job['ground_footage'] and job['ground_footage'][0] in files:
        job.pop('ground_footage')
    for c in job.get('credits') or []:                  # the credit no longer names a game that is not shown
        if isinstance(c, list) and len(c) > 2 and isinstance(c[2], str):
            for f in files:
                g = next((n for n in [why.get(f)] if n), None)
                if g:
                    c[2] = re.sub(r'\s*(?:·\s*)?و?لقطات من\s*' + re.escape(g), '', c[2]).replace(' و ' + g, '')
    notes.append('dropped ' + ', '.join(sorted(files)))


def _info(app):
    try:
        return EG.app_info(app)
    except Exception:                               # noqa: BLE001
        return None


# ------------------------------------------------------------------------------------------------------- B2
def wrong_game_items(job):
    """{file: game} for footage items added for a name that is not a game of this story: a hero or person read as a
    game (no longer in render_job.games_named), or a Steam app whose name is not that game."""
    out = {}
    try:
        import render_job as RJ
        named = RJ.games_named(job)
    except Exception:                               # noqa: BLE001
        named = None
    sp = str(job.get('spoken') or '')
    single = bool(job.get('game')) and job.get('template') not in LIST_TEMPLATES
    for it in _foot(job):
        g = it.get('game')
        if not g or _own(job, it) or it.get('exact_game_ok'):
            continue
        hero = single and named is not None and re.search(re.escape(g), sp, re.I) and not any(_same(g, n) for n in named)
        if hero:
            out[it['file']] = g
            continue
        if it.get('steam'):
            inf = _info(it['steam'])
            if inf and not (EG.name_match(inf.get('name'), g) or EG.base_of(inf.get('name'), g)
                            or edition_of(inf.get('name'), g)):
                out[it['file']] = g
    return out


def bad_kept_art(job):
    """Kept key art (templates/assets/game-art.json) whose Steam app is another game: skipped on the cover."""
    try:
        import framepick as FP
        picks = FP.recall(job.get('game'), ['keyart'])
    except Exception:                               # noqa: BLE001
        return []
    bad = []
    for p in picks:
        m = re.search(r'/steam/apps/(\d+)/', str(p.get('url') or ''))
        if not m:
            continue
        inf = _info(m.group(1))
        if inf and not any(EG.name_match(inf.get('name'), n) or EG.base_of(inf.get('name'), n) or edition_of(inf.get('name'), n)
                           for n in _names(job)):
            bad.append(p['url'])
    return bad


def standin_notes(job, story, notes):
    """B8: stand-in footage carries its on-screen note and its caption line. A named stand-in missing either gets it
    written (the credit «لقطات من X»; the caption line «اللقطات من X.» before the source line, added at schedule time
    by freshness.caption from job["assets_caption_note"]); an unnamed one is left to the ladder (exactgame)."""
    done = set()
    for it in _foot(job):
        x = EG.standin_of(job, it)
        if not x or x == 'stand-in' or x in done:
            continue
        note, cap = EG.standin_ok(job, it)
        if not note:
            line = f'لقطات من {x}'
            cr = [c for c in job.get('credits') or [] if isinstance(c, list) and len(c) > 2 and isinstance(c[2], str)]
            if cr:
                for c in cr:
                    c[2] = c[2].rstrip() + ' · ' + line
            else:
                job['credit'] = (str(job.get('credit') or '').rstrip() + ' · ' + line).strip(' ·')
            notes.append(f'on-screen note «{line}» added')
        if not cap:
            line = f'اللقطات من {x}.'
            job['assets_caption_note'] = line
            t = job.setdefault('texts', {}) if isinstance(job.get('texts', {}), dict) else {}
            if t.get('instagram') and line not in t['instagram']:
                import freshness as FR
                t['instagram'] = FR.caption(t['instagram'], {'assets_caption_note': line})
            notes.append(f'caption line «{line}» added')
        done.add(x)


# ------------------------------------------------------------------------------------------------------- B5
def edition_of(app_name, game):
    """«Sea of Thieves: 2026 Edition» is Sea of Thieves: the game's own name and an edition word after it."""
    a, g = EG.norm(app_name), EG.norm(game)
    return len(g) >= 4 and a.startswith(g) and bool(re.fullmatch(
        r'(?:\d{4})?(?:edition|remastered|definitive|complete|goty|deluxe|gameoftheyear|enhanced|anniversary)*'
        r'(?:edition)?', a[len(g):]))


NEW_WORDS = re.compile(r'شخصي|ينضم|سينضم|تنضم|ستنضم|انضم|تصل|يصل|ستصل|سيصل|حزم|تعاون|محتوى|توسع|إضاف|أزياء|زي |'
                       r'عرض|تريلر|موسم|تكشف|يكشف|كشف|إعلان|أعلن|بطل|بطلة|خريطة|طور|نمط|وضع جديد|جديد|collab|DLC', re.I)


EVENTS = re.compile(r'^(TGA|The Game Awards|Game Awards|Summer Game Fest|SGF|State of Play|Nintendo Direct|Direct|'
                    r'Xbox Games Showcase|Showcase|Gamescom|Opening Night Live|ONL|Tokyo Game Show|TGS|BAFTA|E3|'
                    r'Day of the Devs|Wholesome Direct|PlayStation Showcase|Golden Joystick Awards|DICE)$', re.I)


PLATFORM = re.compile(r'^(PC|Steam|PS[45]|PS5 Pro|PlayStation|Xbox|Switch|Switch 2|Nintendo|Mac|iOS|Android|DLC|VR|'
                      r'Game Pass|Epic|GOG|Series|One|Plus|Pro|AI)$', re.I)


def subjects(job, story=None):
    """The new thing the headline names besides the game (a character, a collaboration, a DLC), or the game itself on
    a new-game story. [] when the headline names nothing new."""
    kind = str(job.get('kind_news') or job.get('kind') or '').lower()
    if EG.new_game_story(job):
        return [job.get('game')] if job.get('game') else []
    if kind not in NEWS_KINDS:
        return []
    txt = ' '.join(str(job.get(k) or '') for k in ('headline', 'opener_hook')).replace('\n', ' ')
    if not NEW_WORDS.search(txt):                   # the headline says something new arrives (not a server move)
        return []
    txt = re.sub(r'\([^)]*\)', ' ', txt)
    comp = {EG.norm(c) for c in re.findall(r'\(([A-Za-z][^)]*)\)', str(job.get('spoken') or ''))}
    for c in list(job.get('companies') or []) + list((story or {}).get('companies') or []):
        c = c.get('name') if isinstance(c, dict) else c
        if isinstance(c, str):
            comp |= {EG.norm(x) for x in re.findall(r'[A-Za-z][A-Za-z0-9 &.\-]+', c)} | {EG.norm(c)}
    comp |= {EG.norm(m) for m in re.findall(r"([A-Za-z][A-Za-z0-9&.' \-]+?)\s+عن\b", txt)}   # «تكشف X عن»: X the company
    comp |= {EG.norm(c) for c in re.split(r'[,،/]| و ', str(job.get('source') or '')) if c.strip()}
    out = []
    for m in re.finditer(r"[A-Za-z][A-Za-z0-9&'’.\-]*(?:[ :][A-Za-z0-9&'’.\-]+)*", txt):
        n = m.group(0).strip(' :.-')
        if len(n) < 3 or PLATFORM.match(n) or any(_same(n, g) or EG.norm(n) in EG.norm(g) for g in _names(job)):
            continue
        if re.fullmatch(r'[IVX]+|\d+', n) or EG.norm(n) in comp or EVENTS.match(n):
            continue
        out.append(n)
    return list(dict.fromkeys(out))


def shows(it, subj, job=None):
    if it.get('subject') is True and it.get('kind') == 'keyart':
        return True
    s = EG.norm(subj)
    f = str(it.get('file') or '')
    jn = str((job or {}).get('name') or '')
    if jn and f.startswith(jn):                     # the file name carries the story's own slug, not what it shows
        f = f[len(jn):]
    hay = EG.norm(' '.join([f] + [str(it.get(k) or '') for k in ('trailer', 'url', 'note', 'game', 'shows')]))
    return bool(s) and len(s) >= 3 and s in hay


def _shot_len(job, i, d=3.0):
    sh = (job.get('shots') or [None])[i] if job.get('shots') else None
    return float(sh[2]) if isinstance(sh, list) and len(sh) > 2 and isinstance(sh[2], (int, float)) else d


def subject_first(job, story, notes, net=True):
    """B5 + B1 + B6: cover and first shot show the news. Returns 'ok', 'fixed', or 'quick' (nothing official of it)."""
    subj = subjects(job, story)
    if not subj or job.get('template') in LIST_TEMPLATES or job.get('kind') == 'famitsu':
        return 'ok'
    items = _foot(job)
    ng = EG.new_game_story(job)
    hit = [it for it in items if any(shows(it, s, job) for s in subj) or (ng and it.get('steam') and
           (_info(it['steam']) or {}).get('name') and not EG.app_problem(_info(it['steam']), job.get('game'),
                                                                         EG.job_aliases(job), True, EG.story_date(job)))
           or (ng and it.get('own_trailer'))]
    if ng and not hit:
        hit = [it for it in items if _is_video(it) and not it.get('steam') and _own(job, it)]   # publisher's own file
    if hit:
        first = hit[0]
        sh0 = (job.get('shots') or [[None]])[0]
        if job.get('shots') and sh0[0] != first['file']:
            job['shots'][0] = [first['file'], (float(first.get('start') or 0) + 2.0) if _is_video(first) else None,
                               _shot_len(job, 0), 0.5]
            notes.append(f'first shot on {first["file"]} (shows {subj[0]})')
            _mark_subject(job, first)
            return 'fixed'
        _mark_subject(job, first)
        return 'ok'
    if not net:
        return 'ok'
    # the ladder: the game's own Steam trailer named for the subject, the new game's own app, then the primary page
    vid = None
    app = None
    if ng:
        app = EG.steam_search(job.get('game'), EG.job_aliases(job), True, EG.story_date(job))
    else:
        app = next((int(it['steam']) for it in items if it.get('steam') and _own(job, it)), None)
    if app:
        try:
            import footage as FT
            name = re.sub(r'[^a-z0-9]+', '-', str(job.get('name') or 'job').lower())[:60]
            vids = FT.steam(app, name)
            pick = next((v for v in vids if ng or any(shows({'trailer': v['name']}, s) for s in subj)), None)
            if pick:
                vid = dict(pick['job'], game=job.get('game') if ng else pick['job'].get('game'), own_trailer=True,
                           shows=', '.join(subj))
        except Exception as e:                      # noqa: BLE001
            notes.append(f'Steam app {app} not read: {type(e).__name__}')
    if vid:
        job.setdefault('footage', []).append(vid)
        if job.get('shots'):
            job['shots'][0] = [vid['file'], 3.0, _shot_len(job, 0), 0.5]
        notes.append(f'first shot on Steam app {app} «{vid["trailer"]}» (shows {subj[0]})')
        if ng:                                      # older series footage is never the new game's: the shots move on it
            for sh in job.get('shots') or []:
                if isinstance(sh, list) and sh and not any(it.get('file') == sh[0] and (it is vid or shows(it, subj[0]))
                                                           for it in _foot(job)):
                    sh[0], sh[1] = vid['file'], max(3.0, float(sh[1] or 0))
        return 'fixed'
    imgs = primary_images(job, story)
    rel = [(u, p) for u, p in imgs if any(EG.norm(s) in EG.norm(u + p) for s in subj)] or imgs
    if rel:
        name = re.sub(r'[^a-z0-9]+', '-', str(job.get('name') or 'job').lower())[:60]
        new = []
        for k, (u, p) in enumerate(rel[:3]):
            ext = os.path.splitext(u.split('?')[0])[1].lower()
            it = {'file': f'{name}-primary-{k}{ext if ext in STILL else ".jpg"}', 'url': u, 'page': p,
                  'note': f'official image of the news from its primary page ({p})', 'shows': ', '.join(subj)}
            if k == 0:
                it.update(kind='keyart', subject=True)
            new.append(it)
        job.setdefault('footage', []).extend(new)
        if job.get('shots'):
            job['shots'][0] = [new[0]['file'], None, _shot_len(job, 0), 0.5]
        if ng:                                      # never the series' older footage around the new game's stills
            for sh in job.get('shots') or []:
                if isinstance(sh, list) and sh and sh[0] not in {n['file'] for n in new}:
                    if any(it.get('file') == sh[0] and it.get('steam') and EG.app_problem(
                            _info(it['steam']), job.get('game'), EG.job_aliases(job), True, EG.story_date(job))
                           for it in _foot(job)):
                        sh[0], sh[1] = new[len(sh) % len(new)]['file'], None
        notes.append(f'first shot and cover on {len(new)} official image(s) from the primary page {rel[0][1]}')
        return 'fixed'
    return 'quick'


def _mark_subject(job, it):
    if _is_still(it) and it.get('kind') != 'keyart':
        it['kind'] = 'keyart'
    if it.get('kind') == 'keyart':
        it['subject'] = True


def official_first(job, notes):
    """The cover and the first shot are never another outlet's picture (9 Dec 2026 rule, B2/B5): a first shot on a
    still fetched from an outlet's page moves to the game's own official item (its trailer or an official image)."""
    shots = job.get('shots') or []
    if not shots or not isinstance(shots[0], list):
        return False
    it0 = next((it for it in _foot(job) if it['file'] == shots[0][0]), None)
    if not it0 or not _is_still(it0) or official(it0.get('url')) or not it0.get('url'):
        return False
    alt = next((it for it in _foot(job) if _own(job, it) and (it.get('steam') or official(it.get('url')))
                and it is not it0), None)
    if not alt:
        return False
    shots[0] = [alt['file'], None if _is_still(alt) else float(alt.get('start') or 0) + 3.0, _shot_len(job, 0), 0.5]
    notes.append(f'first shot on the official {alt.get("trailer") or alt["file"]}, not an outlet\'s picture '
                 f'({_host(it0.get("url"))})')
    return True


# ------------------------------------------------------------------------------------------------------- B4
def _line_text(ln):
    try:
        return ' '.join(t[0] if isinstance(t, (list, tuple)) else str(t) for t in ln[2])
    except Exception:                               # noqa: BLE001
        return json.dumps(ln, ensure_ascii=False)


def list_beats(job, notes):
    """B4: each beat (line i over shots a..b) shows the game its line names. Returns (moved, dropped)."""
    if job.get('template') not in LIST_TEMPLATES or not job.get('lines') or not job.get('shots'):
        return 0, 0
    foot = [it for it in _foot(job) if it.get('game')]
    moved, drop = 0, []
    for li, ln in enumerate(job['lines']):
        if not (isinstance(ln, list) and len(ln) > 2 and isinstance(ln[0], int)):
            continue
        txt = _line_text(ln).replace('\n', ' ')
        named = sorted(((m.start(), it) for it in foot
                        for m in [re.search(re.escape(it['game']).replace(r'\ ', r'\s+'), txt, re.I)
                                  or (re.search(re.escape(re.split(r'[:\-]', it['game'])[0].strip()), txt, re.I)
                                      if len(re.split(r'[:\-]', it['game'])[0].strip()) >= 6 else None)
                                  or next((mm for mm in [re.search(re.escape(it['game'].split(' Remake')[0]), txt, re.I)]
                                           if 'Remake' in it['game'] and mm), None)] if m), key=lambda x: x[0])
        if not named:
            continue
        want = named[0][1]
        for si in range(ln[0], min(ln[1], len(job['shots']) - 1) + 1):
            sh = job['shots'][si]
            cur = next((it for it in _foot(job) if it['file'] == sh[0]), None)
            if cur and cur.get('game') and _same(cur['game'], want['game']):
                continue
            if cur and not cur.get('game') and not _is_video(cur) and not _is_still(cur):
                continue
            used = {tuple(s[:2]) for s in job['shots'] if isinstance(s, list)}
            start = None if _is_still(want) else float(want.get('start') or 0) + 6.0 + 4.0 * moved
            while start is not None and (want['file'], start) in used:
                start += 4.0
            sh[0], sh[1] = want['file'], start
            if len(sh) > 3:
                sh[3] = 0.5 if _is_still(want) else None
            moved += 1
        if not any(_same(it['game'], want['game']) for it in foot):
            drop.append(li)
    # a beat whose line names a game that has no picture in the job: left out (never shown on a logo)
    games = [it['game'] for it in foot]
    for li, ln in enumerate(job['lines']):
        if not (isinstance(ln, list) and len(ln) > 2 and isinstance(ln[0], int)):
            continue
        txt = _line_text(ln)
        lat = [m.group(0) for m in re.finditer(r"[A-Z][A-Za-z0-9&'’:\-]*(?:\s+[A-Za-z0-9&'’:\-]+)*", txt)]
        lat = [n for n in lat if len(n) >= 4 and not PLATFORM.match(n)]
        shot_files = {job['shots'][si][0] for si in range(ln[0], min(ln[1], len(job['shots']) - 1) + 1)}
        logo_only = shot_files and all(re.search(r'logo|card|cards/', f, re.I) for f in shot_files)
        if lat and not any(_same(n, g) or EG.norm(n) in EG.norm(g) or EG.norm(g) in EG.norm(n) for n in lat for g in games) \
                and logo_only:
            drop.append(li)
    dropped = 0
    for li in sorted(set(drop), reverse=True):
        dropped += _drop_beat(job, li)
    if moved:
        notes.append(f'{moved} list shot(s) moved onto the game their line names')
    if dropped:
        notes.append(f'{dropped} beat(s) without an official picture of their game left out')
    return moved, dropped


def _drop_beat(job, li):
    ln = job['lines'][li]
    a, b = ln[0], ln[1]
    n = b - a + 1
    del job['shots'][a:b + 1]
    del job['lines'][li]
    for x in job['lines']:
        if isinstance(x, list) and isinstance(x[0], int) and x[0] > b:
            x[0] -= n
            x[1] -= n
    cr = []
    for c in job.get('credits') or []:
        if isinstance(c, list) and isinstance(c[0], int):
            if a <= c[0] and c[1] <= b:
                continue
            if c[0] > b:
                c[0] -= n
                c[1] -= n
        cr.append(c)
    if job.get('credits') is not None:
        job['credits'] = cr
    total = sum(1 for c in cr if isinstance(c, list) and len(c) > 2 and re.search(r'\d+\s*من\s*\d+', str(c[2])))
    k = 0
    for c in cr:
        if isinstance(c, list) and len(c) > 2 and re.search(r'\d+\s*من\s*\d+', str(c[2])):
            k += 1
            c[2] = re.sub(r'\d+\s*من\s*\d+', f'{k} من {total}', c[2], count=1)
    return 1


# ------------------------------------------------------------------------------------------------------- B3
def distinct_images(job, notes):
    """B3: no image twice. Famitsu rows: each row's own art (an unused alt). Stills used by two shots: the second moves
    to an unused still. Returns the number of changes."""
    n = 0
    rows = job.get('rows') if isinstance(job.get('rows'), list) else []
    used = set()
    for r in rows:
        if not isinstance(r, dict) or not isinstance(r.get('shot'), list) or not r['shot']:
            continue
        f = r['shot'][0]
        if f in used:
            alt = next((a for a in r.get('alts') or [] if a not in used), None)
            if alt:
                r['shot'] = [alt] + list(r['shot'][1:])
                r['alts'] = [a for a in r.get('alts') or [] if a != alt]
                notes.append(f'row {r.get("rank")}: its own art {alt} (was {f}, shown on an earlier row)')
                n += 1
            else:
                notes.append(f'row {r.get("rank")}: no unused art for {str(r.get("title")).replace(chr(10), " ")}')
        used.add(r['shot'][0])
    for r in rows:                                   # the frame check's alternatives never take another row's picture
        if isinstance(r, dict) and r.get('alts'):
            mine = r['shot'][0] if isinstance(r.get('shot'), list) and r['shot'] else None
            r['alts'] = [a for a in r['alts'] if a not in used or a == mine]
    stills = [it['file'] for it in _foot(job) if _is_still(it)]
    seen = set()
    for sh in job.get('shots') or []:
        if not (isinstance(sh, list) and sh and str(sh[0]).lower().endswith(STILL)):
            continue
        if sh[0] in seen:
            alt = next((s for s in stills if s not in seen and s not in {x[0] for x in job['shots'] if isinstance(x, list)}), None)
            if alt:
                notes.append(f'still {sh[0]} shown twice: the second shot on {alt}')
                sh[0] = alt
                n += 1
        seen.add(sh[0])
    return n


MIN_REEL_S = 8.0          # under this much story the Reel gives way to the quick post (Mohammad, 12 Dec 2026)


def _src(it):
    """Where a still can be read before the fetch: its URL, else its repo path."""
    u = it.get('url')
    if isinstance(u, str) and u.startswith('http'):
        return u
    r = it.get('repo') or it.get('path')
    if isinstance(r, str):
        p = r if os.path.isabs(r) else os.path.join(ROOT, r)
        return p if os.path.exists(p) else None
    return None


def _remap(job, keep):
    """Shots kept by index; lines and credits follow; a line whose shots are all gone leaves with them."""
    new = {old: i for i, old in enumerate(keep)}
    job['shots'] = [job['shots'][i] for i in keep]
    for key in ('lines', 'credits'):
        out = []
        for x in job.get(key) or []:
            if not (isinstance(x, list) and len(x) > 1 and isinstance(x[0], int) and isinstance(x[1], int)):
                out.append(x)
                continue
            ks = [new[i] for i in range(x[0], x[1] + 1) if i in new]
            if not ks:
                continue
            out.append([ks[0], ks[-1]] + list(x[2:]))
        if job.get(key) is not None:
            job[key] = out


def same_art(job, story, notes, fallback, net=True):
    """B3 by what the picture shows (Mohammad, 12 Dec 2026): two stills of the same artwork (another crop, size, colour
    grade or edition, with or without the logo; templates/samepic.py) are one picture. The first shot of an artwork
    keeps it; a later shot of the same artwork takes, in order, an unused still of another artwork, an official image
    of the story's primary page (B1) that shows another artwork, a stretch of the job's own official video; with none
    the shot leaves and the Reel is shorter (a line whose shots are all gone leaves with them). Under MIN_REEL_S of
    story the Reel gives way to the quick post. Returns the number of changes."""
    shots = job.get('shots') or []
    items = {it['file']: it for it in _foot(job) if _is_still(it)}
    still_idx = [i for i, sh in enumerate(shots) if isinstance(sh, list) and sh and sh[0] in items]
    if len(still_idx) < 2 and not any(f not in {shots[i][0] for i in still_idx} for f in items):
        return 0
    try:
        import samepic as SP
    except Exception as e:                          # noqa: BLE001
        notes.append(f'same-artwork check not run: {type(e).__name__}')
        return 0
    files = list(items)
    pics = {f: SP.Pic(_src(items[f])) if _src(items[f]) else None for f in files}
    readable = [f for f in files if pics[f] is not None and pics[f].ok]
    gs, _ = SP.groups([pics[f] for f in readable])
    group = {}
    for k, g in enumerate(gs):
        for i in g:
            group[readable[i]] = k
    for f in files:                                 # unreadable stills stand alone, by file
        group.setdefault(f, 'f:' + f)
    used_groups, used_pics, n, drop = set(), [], 0, []
    on_shot = {shots[i][0] for i in still_idx}
    b1 = None
    vids = [it['file'] for it in _foot(job) if _is_video(it)]
    vid_k = 0

    def new_art(pic):
        return pic is not None and pic.ok and not any(SP.same(pic, u)[0] for u in used_pics)
    for i in still_idx:
        f = shots[i][0]
        g = group[f]
        if g not in used_groups:
            used_groups.add(g)
            if pics.get(f) is not None:
                used_pics.append(pics[f])
            continue
        alt = next((s for s in files if group[s] not in used_groups and s not in on_shot), None)
        if alt:
            notes.append(f'{f} is the same artwork as an earlier still: the shot takes {alt}')
            shots[i][0] = alt
            on_shot.add(alt)
            used_groups.add(group[alt])
            if pics.get(alt) is not None:
                used_pics.append(pics[alt])
            n += 1
            continue
        if b1 is None:
            b1 = primary_images(job, story, limit=14) if net else []
        took = None
        while b1:
            u, page = b1.pop(0)
            if re.search(r'[?&](?:fit|resize|w|width)=', u):
                u = u.split('?')[0]                 # the full picture, not the page's thumbnail of it
            if any(u == x.get('url') for x in _foot(job)):
                continue
            p = SP.Pic(u)
            if p.ok and (max(p.size) < 1000 or min(p.size) < 500):
                continue                            # an avatar, an icon or a thumbnail is not a picture of the story
            if new_art(p):
                took = (u, page, p)
                break
        if took:
            u, page, p = took
            name = f"{job.get('name') or 'story'}-b1-{len(used_pics)}.jpg"
            job.setdefault('footage', []).append({'file': name, 'url': u, 'kind': 'still',
                                                  'note': f'official image of the story\'s primary page {page} (B1)'})
            notes.append(f'{f} is the same artwork as an earlier still: the shot takes the primary page image {u}')
            shots[i][0] = name
            used_pics.append(p)
            n += 1
            continue
        if vids:
            v = vids[vid_k % len(vids)]
            start = 2.0 + 4.0 * (vid_k // len(vids))
            vid_k += 1
            notes.append(f'{f} is the same artwork as an earlier still: the shot takes the official video {v} at {start:.0f} s')
            shots[i] = [v, start] + list(shots[i][2:3]) + [[[0.0, 0.5]]]
            n += 1
            continue
        drop.append(i)
    if drop:
        keep = [i for i in range(len(shots)) if i not in drop]
        before = len(job.get('lines') or [])
        _remap(job, keep)
        lost = before - len(job.get('lines') or [])
        notes.append(f'{len(drop)} shot(s) of an artwork already shown left out (no other official picture or video)'
                     + (f'; {lost} line(s) went with them' if lost else '') + ': the Reel is shorter')
        n += len(drop)
    secs = sum(float(sh[2]) for sh in job.get('shots') or [] if isinstance(sh, list) and len(sh) > 2
               and isinstance(sh[2], (int, float)))
    if drop and secs < MIN_REEL_S:
        job['quick_only'] = True
        job['quick_only_reason'] = (f'one distinct official picture and nothing else official: {secs:.1f} s of story, '
                                    f'under {MIN_REEL_S:.0f} s; the story goes out as a quick post, not a Reel')
        fallback.append(job['quick_only_reason'])
    job['distinct_pictures'] = len(used_pics) + len({group[sh[0]] for sh in job.get('shots') or []
                                                     if isinstance(sh, list) and sh and str(group.get(sh[0], '')).startswith('f:')})
    return n


# ------------------------------------------------------------------------------------------------------- B7
def scale_plan(job, sizes):
    """B7 on known source sizes {file: (width, height, rows)}: (body scales after the cap, fixes). The band layout's
    picture is capped at 2x; a 9:16 crop past 2x takes the band layout; the cover's footage crop past 2x is whole."""
    showcase = job.get('layout') == 'showcase' or job.get('showcase_fit') in ('full', 'hero') or bool(job.get('full_trailer'))
    fixes, out = [], {}
    for f, (w, h, rows) in sizes.items():
        rows = rows or h
        fill = 1920 / rows if rows else None
        if w and h and f.lower().endswith(STILL):
            fill = max(1080 / w, 1920 / h)
        band = 1080 / w if w else None
        if not showcase and fill and fill > MAX_FILL:
            showcase = True                         # rule 10 (10 Dec 2026, on main already): the band layout
        out[f] = band if showcase else fill
    capped = {}
    for f, s in out.items():
        if s and s > MAX_FILL:
            fixes.append(f'{f} shown at 2x, not {s:.2f}x, in the band')
            capped[f] = MAX_FILL
        else:
            capped[f] = s
    return capped, showcase, fixes


# ------------------------------------------------------------------------------------------------------- the station
def run(job, story=None, net=True, warn=None):
    """The station on a job before its footage is fetched. Mutates the job; returns (result, what)."""
    notes, fallback = [], []
    if job.get('kind') in ('breaking',) or job.get('voice_master') or job.get('full_trailer'):
        job['max_zoom'] = MAX_FILL                  # B7 holds on every lane; nothing else moves a voiced shot
        return _stamp(job, 'pass', 'not applied: ' + ('full trailer' if job.get('full_trailer') else 'breaking or voiced'))
    if job.get('kind') == 'famitsu':
        distinct_images(job, notes)
        return _stamp(job, 'fixed' if notes else 'pass', '; '.join(notes))
    # B2 + B8: the exact game (and stand-in notes); a quick-only mark from it is the ladder's, decided below
    if EG.enabled():
        standin_notes(job, story, notes)
        try:
            EG.apply(job, info_fn=_info if net else (lambda a: None), warn=None)
        except Exception as e:                      # noqa: BLE001
            notes.append(f'exact game not read: {type(e).__name__}')
        eg = job.pop('exact_game', None)
        if eg:
            notes.append('not the game itself: ' + '; '.join(eg.get('why') or [])[:200])
        job.pop('quick_only', None)
        job.pop('quick_only_reason', None)
    wrong = wrong_game_items(job) if net else {}
    if wrong:
        notes.append('not a game of this story: ' + ', '.join(sorted(set(wrong.values()))))
        drop_items(job, set(wrong), wrong, notes)
    if net:
        bad = bad_kept_art(job)
        if bad:
            job['art_skip'] = sorted(set((job.get('art_skip') or []) + bad))
            notes.append(f'{len(bad)} kept key art of another game skipped')
    # B4, B5 (+B1, B6), B3
    list_beats(job, notes)
    sub = subject_first(job, story, notes, net=net)
    official_first(job, notes)
    if sub == 'quick':
        if EG.new_game_story(job) or not _foot(job) or b5_wait():
            job['quick_only'] = True
            job['quick_only_reason'] = ('no official picture of ' + ', '.join(subjects(job, story)) + ' (trailer, primary page, '
                                        "Steam): the story goes out as a quick post and the Reel waits (B5)")
            fallback.append(job['quick_only_reason'])
        else:
            job['cover_base_art_note'] = 'no official picture of the news itself found: base game footage, credited'
            fallback.append('no official picture of ' + ', '.join(subjects(job, story)) + ': base game footage credited (ladder)')
    distinct_images(job, notes)
    if not job.get('quick_only'):
        try:
            same_art(job, story, notes, fallback, net=net)
        except Exception as e:                      # noqa: BLE001
            notes.append(f'same-artwork check failed: {type(e).__name__}: {e}'[:160])
    job['max_zoom'] = MAX_FILL                      # B7: reel and opener cap the picture at 2x (render_job reads it)
    if not _foot(job) and not job.get('quick_only'):
        fallback.append('no footage or stills: key art, then the logo cover (ladder)')
    if warn and (notes or fallback):
        warn('assets station', '; '.join(notes + fallback)[:400])
    if fallback:
        return _stamp(job, 'fallback', '; '.join(fallback + notes))
    return _stamp(job, 'fixed' if notes else 'pass', '; '.join(notes))


def _stamp(job, result, what):
    ST.stamp(job, 'assets', result, what)
    return result, what


# ------------------------------------------------------------------------------------------------------- replay
def _render_sizes(job, version=None):
    """{file: (width, height, rows)} of the render's own sources (render-times.json, the Reel's entry)."""
    try:
        rows = json.load(open(os.path.join(HERE, 'assets', 'render-times.json'), encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    name = job.get('name') or ''
    want = f'{name}-reel-v{version}.mp4' if version else None
    hits = [r for r in rows if isinstance(r, dict) and (r.get('name') == want if want else
                                                        str(r.get('name', '')).startswith(name + '-reel-v'))]
    if not hits:
        return {}
    out = {}
    for s in hits[0].get('sources') or []:
        f = s.get('file')
        if not f:
            continue
        if s.get('still'):
            out.setdefault(f, ('still', s.get('zoom')))
            continue
        w, h, r = s.get('width'), s.get('height'), s.get('rows')
        if f in out and isinstance(out[f], tuple) and len(out[f]) == 3 and out[f][2] and r and r >= out[f][2]:
            continue
        out[f] = (w, h, r)
    return out


def _plan_from_record(job, rec):
    """B7 replayed on the render's record: footage (w, h, rows); stills by their 9:16 fill zoom."""
    sizes, still_z = {}, {}
    for f, v in rec.items():
        if len(v) == 2:
            still_z[f] = v[1]
        else:
            sizes[f] = v
    capped, showcase, fixes = scale_plan(job, sizes)
    before = {}
    for f, (w, h, r) in sizes.items():
        sc = job.get('layout') == 'showcase' or job.get('showcase_fit') in ('full', 'hero')
        before[f] = (1080 / w) if sc and w else (1920 / (r or h) if (r or h) else None)
    for f, z in still_z.items():                     # a still's band scale is at most its fill zoom; cap it at 2x
        before[f] = z
        if z and z > MAX_FILL:
            fixes.append(f'{f} (still) shown at 2x, not {z:.2f}x')
            capped[f] = MAX_FILL
        else:
            capped[f] = z
    return before, capped, fixes


def _named_expect(case, before, after, notes, rec):
    """Did the station meet the named case's expectation? (True/False, why)."""
    c = case.get('case', '')
    fl = lambda j: [it.get('file') for it in _foot(j)]
    if c.startswith('Ace Attorney'):
        apps = [it.get('steam') for it in _foot(after) if it.get('steam')]
        ok = 5785190 in apps and 787480 not in [it.get('steam') for it in _foot(after)
                                                 if any(isinstance(s, list) and s[0] == it['file'] for s in after.get('shots') or [])]
        return ok, f'Steam apps on screen after: {sorted(set(apps))}'
    if c.startswith('GT7'):
        orion = [f for f in fl(after) if 'orion' in f.lower()]
        skip = after.get('art_skip') or []
        ok = not orion and any('4914960' in u for u in skip)
        return ok, f'Orion footage left: {orion}; kept art skipped: {len(skip)}'
    if c.startswith('Marvel Rivals'):
        dr = [it['file'] for it in _foot(after) if it.get('steam') == 4858110]
        first = (after.get('shots') or [[None]])[0][0]
        firstit = next((it for it in _foot(after) if it['file'] == first), {})
        ok = not dr and shows(firstit, 'Dracula') and firstit.get('steam') == 2767030
        return ok, f'Dracula 2 footage left: {dr}; first shot: {firstit.get("trailer") or first}'
    if c.startswith('Minecraft Shrek'):
        first = (after.get('shots') or [[None]])[0][0]
        firstit = next((it for it in _foot(after) if it['file'] == first), {})
        wrong = [f for f in fl(after) if re.search(r'bedrock|frostbite', f)]
        ok = shows(firstit, 'Shrek') and official(firstit.get('url') or firstit.get('page')) and not wrong
        return ok, f'first shot {firstit.get("url") or first}; wrong-game footage left: {wrong}'
    if c.startswith('Famitsu weekly'):
        shots = [r['shot'][0] for r in after.get('rows') or [] if r.get('shot')]
        return len(shots) == len(set(shots)), f'{len(shots)} rows, {len(set(shots))} distinct pictures'
    if c.startswith('Dogs vs Robots'):
        first = (after.get('shots') or [[None]])[0][0]
        firstit = next((it for it in _foot(after) if it['file'] == first), {})
        cap = max([v for v in after.get('_replay_scales', {}).values() if v] or [0])
        ok = (firstit.get('kind') == 'keyart' or firstit.get('steam') == 5493330 or official(firstit.get('url'))) \
            and cap <= MAX_FILL + 1e-6
        return ok, f'cover and first shot: {firstit.get("url") or firstit.get("trailer") or first}; largest scale {cap:.2f}x'
    if c.startswith('Game Awards roundup'):
        bad = []
        for ln in after.get('lines') or []:
            txt = _line_text(ln)
            for si in range(ln[0], min(ln[1], len(after['shots']) - 1) + 1):
                it = next((x for x in _foot(after) if x['file'] == after['shots'][si][0]), {})
                g = it.get('game')
                if not g:
                    continue
                short = re.split(r'[:\-]', g)[0].strip()
                if not (re.search(re.escape(g), txt, re.I) or (len(short) >= 6 and re.search(re.escape(short), txt, re.I))
                        or re.search(re.escape(g.replace(' Remake', '')), txt, re.I)):
                    bad.append((si, g))
        return not bad, f'beats whose picture is another game: {bad}'
    if c.startswith('Until Dawn 2 music'):          # 12 Dec 2026: six versions of one key art
        stills = [sh[0] for sh in after.get('shots') or [] if isinstance(sh, list) and sh
                  and str(sh[0]).lower().endswith(STILL)]
        d = after.get('distinct_pictures')
        ok = bool(stills) and d == len(stills)
        return ok, f'{len(stills)} still shots, {d} distinct artworks (v1: 6 shots, 1 artwork)'
    if c.startswith('KOTOR'):
        cap = max([v for v in after.get('_replay_scales', {}).values() if v] or [0])
        was = max([v for v in before.values() if v] or [0])
        return cap <= MAX_FILL + 1e-6, f'largest enlargement {was:.2f}x before, {cap:.2f}x after (band layout, 2x cap)'
    return None, ''


def replay_case(case, job, story):
    """ops/replay/run.py: the station on the job as rendered, offline but for Steam's store API and the story's pages
    (cached). drops: True only when the station would stop (quick only) or empty a Reel that shipped."""
    _NET['cache'] = os.path.join(ROOT, 'ops', 'replay', 'cache', 'net')
    _NET['timeout'] = 10
    EG._get = lambda url, timeout=20: _get(url, timeout=min(timeout, 10))
    try:
        import footage as FT
        FT._get = lambda url, *a, **k: _get(url)
    except Exception:                               # noqa: BLE001
        pass
    if not job and case.get('job'):                 # a stopped story's job stayed in jobs/live
        lp = os.path.join(ROOT, 'jobs', 'live', case['job'] + '.json')
        if os.path.exists(lp):
            job = json.load(open(lp, encoding='utf-8'))
    if not job:
        return {'result': 'pass', 'what': 'no job file', 'expect_met': None, 'applies': False, 'drops': False}
    before = copy.deepcopy(job)
    after = copy.deepcopy(job)
    after.pop('stations', None)
    after.pop('stations_log', None)
    real = EG.enabled
    EG.enabled = lambda: True                       # the switch as it will be when the station is on
    try:
        result, what = run(after, story, net=True)
    finally:
        EG.enabled = real
    rec = _render_sizes(job, case.get('version'))
    b_scales, a_scales, fixes = _plan_from_record(after, rec)
    after['_replay_scales'] = a_scales
    if fixes:
        what = '; '.join(([what] if what else []) + fixes)
        if result == 'pass':
            result = 'fixed'
    applies = result != 'pass' or bool(case.get('stations') and 'assets' in case['stations'])
    drops = bool(after.get('quick_only')) or (bool(_foot(before)) and not _foot(after)) or \
        (bool(before.get('shots')) and not after.get('shots'))
    met, why = (None, '')
    if case.get('case'):
        met, why = _named_expect(case, b_scales, after, what, rec)
    elif case.get('state'):                         # stopped on 10 Dec: the station applies to its own causes only
        applies = case.get('station') == 'assets'
        met = None
        if applies and result != 'pass':
            met = not drops and bool(_foot(after))
        elif applies and drops:
            met = False
        why = ('the station fixed its part; the Reel would build' if met else
               'nothing official to build on' if met is False else
               'nothing for the station to change offline (the stop was not a picture fault it can see)' if applies else '')
    out = {'result': result, 'what': (what + (' | ' + why if why else ''))[:900], 'expect_met': met, 'applies': applies,
           'drops': drops if not case.get('case') and not case.get('state') else False}
    return out


if __name__ == '__main__':                          # station_assets.py <job.json> [--offline]: what the station does
    j = json.load(open(sys.argv[1], encoding='utf-8'))
    sid = j.get('story')
    sp = os.path.join(ROOT, 'newsroom', 'stories', f'{sid}.json')
    st = json.load(open(sp, encoding='utf-8')) if sid and os.path.exists(sp) else {}
    print(run(j, st, net='--offline' not in sys.argv))
    print(json.dumps({k: j.get(k) for k in ('footage', 'shots', 'art_skip', 'quick_only_reason') if j.get(k)},
                     ensure_ascii=False, indent=1)[:4000])
