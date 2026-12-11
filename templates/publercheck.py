#!/usr/bin/env python3
"""Publer is the source of truth (Mohammad, 23 Nov 2026, after inKONBINI posted twice).

Production 1 scheduled the inKONBINI Reel at 08:30Z through the connector; Production 2 scheduled the same story again at
09:30Z under its own commitment name, and presubmit only compared commitment names. Before any story is prepared, and
again just before every submit, Publer's scheduled posts and the last 48 hours of published posts are read for the same
story or the same game and news.

Matching (one function for the server, the slip lane and the sessions):
  - same story: the post carries the label story:<job name> (every submit adds it from 23 Nov), or its Reel is the same
    job name (any -reel-vN).
  - same news: the post names the same game (gamekey: GTA VI, Grand Theft Auto VI and GTA 6 meet) and its caption shares
    at least SAME_NEWS of the smaller set of words, names and numbers with ours. Measured on 23 Nov: inKONBINI v1 against
    v2 0.83; the day's different GTA VI stories (Jordan, Neuralink, memorial, McQueen, the album) 0.15 at most.
A match on a published post stops the story (skip it, note it on the board). A match on a scheduled post: the same story
in a newer version replaces it (rule 3: v2 replaces v1 only while v1 has not posted), anything else stops.

    python3 templates/publercheck.py gate <story id> --stage build|schedule --posts <scheduled.json> <published.json>
            [--game "<name>"] [--text "<caption>"] [--update "<what is new>"]
        The gate (Overwatch Hudson, 6 Dec 2026): before a build and again before scheduling, the connector's scheduled
        posts and the last 2 days of published posts (all pages) are saved as JSON and checked by game and topic, never
        by story name. prepare/update/replace pass (exit 0); a story already live is "offer" (exit 4: never a second
        post, offered on the desk board, out only on Mohammad's word); anything else stops (exit 1). Every run is a row
        in newsroom/publer-gate.jsonl; slip.py refuses a live slip without a passing build row of the last 2 hours.
    python3 templates/publercheck.py require <story id> --stage build|schedule
    python3 templates/publercheck.py posts <posts.json> --story <story id> [--game "<name>"] [--text "<caption>"]
        posts.json: the list_publer_posts results (scheduled, and published for 48 hours) saved as JSON; prints the
        verdict line for the board. Production 2 runs it on the connector's lists before preparing and before submitting.
"""
import datetime as dt
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
SAME_NEWS = 0.45
WINDOW_H = 48
STOP = {'ذكر', 'موقع', 'المصدر', 'اللعبة', 'لعبة', 'اللقطات', 'صفحة', 'steam', 'الرسمي', 'العرض', 'تقرير', 'بحسب',
        'وبحسب', 'حسب', 'بيان', 'رسمي', 'الموقع', 'games', 'press', 'وفق', 'الناشر', 'نقلا', 'رسمية'}


def toks(s):
    s = re.sub(r'#\S+', '', str(s or ''))
    s = re.sub(r'https?://\S+', '', s)
    ar = set(re.findall(r'[ء-ي]{4,}', s))
    la = set(w.lower() for w in re.findall(r'[A-Za-z][A-Za-z0-9]{2,}', s))
    nums = set(re.findall(r'\d[\d.,]*\d|\d', s))
    return (ar | la | nums) - STOP


# Words that never make two stories "the same topic" on their own: platforms, companies, outlets, generic words.
TOPIC_STOP = {'ps5', 'ps4', 'pc', 'xbox', 'series', 'switch', 'nintendo', 'playstation', 'steam', 'epic', 'sony', 'microsoft',
              'the', 'and', 'for', 'new', 'game', 'games', 'awards', 'edition', 'trailer', 'season', 'update', 'blizzard',
              'rockstar', 'capcom', 'ubisoft', 'sega', 'konami', 'bandai', 'namco', 'square', 'enix', 'activision', 'valve',
              'ign', 'polygon', 'kotaku', 'insider', 'gaming', 'gamesradar', 'destructoid', 'eurogamer', 'push', 'gematsu',
              'famitsu', 'automaton', 'gamespot', 'dexerto', 'tweaktown', 'everything', 'metacritic', 'opencritic',
              'middle', 'east', 'press', 'store', 'online', 'direct', 'state', 'play', 'showcase', 'one', 'pro',
              'electronic', 'arts', 'take', 'two', 'interactive', 'studios', 'studio', 'entertainment', 'games',
              'projekt', 'red', 'cdpr', 'netherrealm', 'fromsoftware', 'hazelight', 'saber', 'lucasfilm', 'focus',
              'archetype', 'motion', 'twin', 'reuters', 'variety', 'vgc', 'thegamer', 'informer', 'spark'}


def game_words(game):
    """Every word of the game's names (the name given, its key and every alias in gamekey: «GTA VI» brings Grand, Theft,
    Auto), so the game's own name never counts as the news fact (Mohammad, 11 Dec 2026: the GOTY Reel was held as a
    duplicate of the Iraq ban story because both spelled out «Grand Theft Auto VI»)."""
    names = [str(game or '')]
    try:
        import gamekey as GK
        k = GK.key(game)
        names += [k or ''] + list(GK.ALIASES.get(k, ()))
    except Exception:                                   # noqa: BLE001
        pass
    return set(w.lower() for n in names for w in re.findall(r'[A-Za-z0-9]+', str(n)))


def topic_terms(text, game=None):
    """The story's own names (Overwatch's Hudson, a DLC's title, a person) in Latin letters: capitalised words of 3+
    letters in the caption that are not the game's own words, a platform, a company or an outlet. Two posts on the same
    game that share one of these are the same topic (Overwatch Hudson, 6 Dec 2026: the same Reel posted at 10:51 and
    13:00 Dubai under two story names)."""
    g = game_words(game)
    s = re.sub(r'#\S+', '', str(text or ''))
    s = re.sub(r'https?://\S+', '', s)
    out = set()
    for w in re.findall(r'\b[A-Z][A-Za-z0-9]{2,}', s):
        k = w.lower()
        if k in g or k in TOPIC_STOP:
            continue
        out.add(k)
    return out


def story_key(label_or_id):
    """A story label or id without its 'story:' and date prefix, so «2026-12-06-overwatch-hudson-...» and
    «overwatch-hudson-...» compare as one story (the naming rule of 6 Dec 2026 puts the date on every new one)."""
    x = str(label_or_id or '').strip()
    x = x[6:] if x.startswith('story:') else x
    return re.sub(r'^\d{4}-\d{2}-\d{2}-', '', x)


def similarity(a, b, game=None):
    """Shared words over the shorter caption's words, the game's own names left out of both (11 Dec 2026): two posts
    about one game share its name by definition, so only the news words decide."""
    g = game_words(game) if game else set()
    A, B = toks(a) - g, toks(b) - g
    return len(A & B) / max(1, min(len(A), len(B)))


def game_in(game, text):
    """True when the caption names the game (its normalised key or one of its words of 4+ letters in order)."""
    if not game:
        return False
    try:
        import gamekey as GK
        g = GK.key(game)
        names = {game, g} | set(getattr(GK, 'ALIASES', {}).get(g, []) if isinstance(getattr(GK, 'ALIASES', None), dict) else [])
    except Exception:                                   # noqa: BLE001
        names = {game}
    low = str(text or '').lower()
    for n in names:
        n = str(n or '').strip().lower()
        if n and (n in low or n.replace(' ', '') in low.replace(' ', '')):
            return True
    return False


QUICK_LABELS = {'kind:quick', 'lane:quick'}


def is_quick(labels):
    """An X and Threads quick post (label lane:quick, or the older kind:quick): never a Reel. The Reel duplicate check
    ignores it (Mohammad, 10 Dec 2026, quick-post image item 9), and the cadence counts it apart from the Reels."""
    return bool(QUICK_LABELS & {str(l.get('name') if isinstance(l, dict) else l).strip() for l in (labels or [])})


def reels_only(posts):
    """The posts a Reel is checked against: every post except the quick posts."""
    return [p for p in posts or [] if not is_quick(p.get('labels'))]


def job_of_media(name):
    return re.sub(r'-reel-v\d+\.mp4$', '', os.path.basename(str(name or '')))


def norm_post(p):
    """A Publer post from the API or from the connector's list: {id, state, at, text, labels, media}."""
    labels = []
    for l in p.get('labels') or []:
        labels.append(l.get('name') if isinstance(l, dict) else str(l))
    media = [m.get('name') or m.get('path') or '' for m in (p.get('media') or []) if isinstance(m, dict)]
    state = str(p.get('state') or p.get('status') or '').lower()
    return {'id': p.get('id') or (p.get('ref') or {}).get('id'), 'state': 'published' if 'publish' in state else state,
            'at': p.get('scheduled_at') or p.get('published_at') or p.get('at') or p.get('when'), 'text': p.get('text') or p.get('caption') or '',
            'labels': [x.strip() for x in labels if x], 'media': media,
            'network': p.get('network') or p.get('channel') or p.get('provider')}


def matches(story_id, job, game, text, posts):
    """[(kind, post)] for posts that are this story (kind 'story') or the same game and topic (kind 'news'): the same
    game named and either the captions share SAME_NEWS of their words or one of the story's own names (topic_terms).
    A story is never told apart by its name alone (Overwatch Hudson, 6 Dec 2026)."""
    out = []
    keys = {k for k in (story_key(story_id), story_key(job)) if k}
    mine = topic_terms(text, game)
    for p in (norm_post(x) for x in posts or []):
        pk = {story_key(l) for l in p['labels'] if l.startswith('story:')}
        same = any(x == y or x.startswith(y + '-') or y.startswith(x + '-') for x in keys for y in pk if x and y) or \
            bool(job and any(job_of_media(m) == job for m in p['media']))
        if same:
            out.append(('story', p))
            continue
        if game and game_in(game, p['text']):
            if similarity(text, p['text'], game) >= SAME_NEWS or mine & topic_terms(p['text'], game):
                out.append(('news', p))         # the same game AND the same news fact: held
            else:
                out.append(('game', p))         # the same game, another fact: a follow-up, never held (11 Dec 2026)
    return out


def followup_of(story_id, job, game, text, posts):
    """The earlier posts this story follows up (same game, different news fact), for the label «followup» and the board
    line; [] when none."""
    return [p for k, p in matches(story_id, job, game, text, posts) if k == 'game']


def update_new(update):
    """The job's or slip's declared update: {"new": "<what is new>"} (or a plain string) of 4 words or more, else None."""
    if isinstance(update, dict):
        update = update.get('new')
    update = str(update or '').strip()
    return update if len(update.split()) >= 4 else None


def verdict(story_id, job, game, text, posts, version=None, update=None):
    """(action, line):
    'prepare'  nothing in Publer for this story, game and topic;
    'update'   the same game and topic is live or scheduled, and the job declares an update that names what is new;
    'replace'  the same story is only scheduled, not posted: the newer version replaces it (rule 3);
    'offer'    the same story is already live: a rebuild is never scheduled as a second post; it is offered to Mohammad
               on the desk board as a replacement and goes out only on his word (6 Dec 2026);
    'stop'     the same game and topic under another story is live or scheduled, and no update is declared."""
    allm = matches(story_id, job, game, text, posts)
    m = [(k, p) for k, p in allm if k != 'game']
    fol = [p for k, p in allm if k == 'game']
    if not m and fol:
        return 'prepare', (f'publer check: {story_id}: follow-up: the same game is in Publer ({fol[0]["network"]}, '
                           f'{fol[0]["at"]}) with another news fact; it passes, labelled followup (11 Dec 2026)')
    if not m:
        return 'prepare', f'publer check: {story_id}: no scheduled or recent post of this story, game and topic'
    pub_mine = [p for k, p in m if k == 'story' and p['state'] == 'published']
    other = [p for k, p in m if k == 'news']
    new = update_new(update)
    if pub_mine:
        return 'offer', (f'publer check: {story_id}: this story is already live ({pub_mine[0]["network"]}, '
                         f'{pub_mine[0]["at"]}); a rebuild is never a second post: offer it on the desk board as a '
                         "replacement; it goes out only on Mohammad's word")
    if other and new:
        return 'update', (f'publer check: {story_id}: the same game and topic is in Publer ({other[0]["network"]}, '
                          f'{other[0]["at"]}); allowed as an update: {new}')
    if other:
        st = 'published' if any(p['state'] == 'published' for p in other) else 'scheduled'
        return 'stop', (f'publer check: {story_id}: the same game and topic is already {st} ({other[0]["network"]}, '
                        f'{other[0]["at"]}); skip it, or declare "update": {{"new": "<what is new>"}}')
    return 'replace', (f'publer check: {story_id}: scheduled and not posted yet ({len(m)} post(s), {m[0][1]["at"]}); the newer '
                       'version replaces it at the same time (rule 3)')


def _counted_states():
    try:
        on = json.load(open(os.path.join(REPO, 'ops', 'cadence.json'), encoding='utf-8')).get('corrected_versions', True)
    except (OSError, ValueError):
        on = True
    return ('scheduled', 'published') if on else ('intent', 'scheduled', 'published')


# ---------------------------------------------------------------------------------------------- local logs (no Publer)
def from_logs(now=None, hours=WINDOW_H):
    """Posts as the repository knows them (submissions, published, story files), for the slip lane, which has no Publer
    access: [{'state', 'at', 'text', 'labels', 'media', 'story', 'game'}]."""
    now = now or dt.datetime.now(dt.timezone.utc)
    seen, out = set(), []

    def t(s):
        try:
            x = dt.datetime.fromisoformat(str(s).replace('Z', '+00:00'))
            return x if x.tzinfo else x.replace(tzinfo=dt.timezone.utc)
        except ValueError:
            return None
    for path in (os.path.join(REPO, 'newsroom', 'submissions.jsonl'), os.path.join(REPO, 'newsroom', 'published.jsonl')):
        if not os.path.exists(path):
            continue
        for line in open(path, encoding='utf-8'):
            try:
                r = json.loads(line)
            except ValueError:
                continue
            sid = r.get('story')
            # order of 10 Dec 2026, item 11 (switch "corrected_versions"): only what is live or scheduled in Publer
            # counts; an intent (written before a submit that may never have reached Publer) does not
            if not sid or sid in seen or r.get('state', 'published') not in _counted_states():
                continue
            at = t(r.get('slot') or r.get('at'))
            if not at or now - at > dt.timedelta(hours=hours):
                continue
            s = {}
            try:
                s = json.load(open(os.path.join(REPO, 'newsroom', 'stories', sid + '.json'), encoding='utf-8'))
            except (OSError, ValueError):
                pass
            seen.add(sid)
            job = re.sub(r'^\d{4}-\d{2}-\d{2}-', '', sid)
            out.append({'state': 'published' if r.get('state') == 'published' or at <= now else 'scheduled',
                        'at': r.get('slot') or r.get('at'), 'text': ((s.get('texts') or {}).get('instagram') or
                                                                    (s.get('texts') or {}).get('x') or ''),
                        'labels': [f'story:{job}'], 'media': [], 'network': 'logs', 'story': sid, 'game': s.get('game')})
    return out


# ------------------------------------------------------------------------------- the gate (Overwatch Hudson, 6 Dec 2026)
GATE = os.path.join(REPO, 'newsroom', 'publer-gate.jsonl')
SNAPSHOT = os.path.join(REPO, 'newsroom', 'publer-48h.json')
STORY_ID = re.compile(r'^20\d\d-\d\d-\d\d-[a-z0-9][a-z0-9-]{2,100}$')
OK = ('prepare', 'update', 'replace')
GATE_MAX_MIN = {'build': 120, 'schedule': 30}
MIN_SPAN_H = 40                     # the published list reaches back at least this far, or it is not a 48-hour read


def _t(s):
    try:
        x = dt.datetime.fromisoformat(str(s).replace('Z', '+00:00'))
        return x if x.tzinfo else x.replace(tzinfo=dt.timezone.utc)
    except ValueError:
        pass
    m = re.match(r'\w{3}, (\w{3}) (\d+) at (\d+)(?::(\d+))? ?(AM|PM) UTC\+4', str(s or ''))
    if not m:                                           # the connector's "Sun, Dec 6 at 10:51 AM UTC+4"
        return None
    mon = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'].index(m.group(1)) + 1
    h = int(m.group(3)) % 12 + (12 if m.group(5) == 'PM' else 0)
    now = dt.datetime.now(dt.timezone.utc)
    y = now.year - (1 if mon > now.month + 1 else 0)
    return dt.datetime(y, mon, int(m.group(2)), h, int(m.group(4) or 0), tzinfo=dt.timezone(dt.timedelta(hours=4))
                       ).astimezone(dt.timezone.utc)


def load_posts(paths):
    out = []
    for f in paths:
        raw = json.load(open(f, encoding='utf-8'))
        out += raw.get('posts', []) if isinstance(raw, dict) else raw
    return out


def coverage(posts, now=None):
    """(ok, note): the list holds Publer's published posts reaching back MIN_SPAN_H hours. A read of scheduled posts
    only, or of the last few posts, is not a check (6 Dec 2026: the 08:09Z read said "last published 07:36" and missed
    the 10:51 Hudson posts)."""
    now = now or dt.datetime.now(dt.timezone.utc)
    pub = [_t(norm_post(p)['at']) for p in posts if norm_post(p)['state'] == 'published']
    pub = [x for x in pub if x]
    if not pub:
        return False, 'no published posts in the list: read Publer\'s published posts for the last 2 days as well'
    span = (now - min(pub)).total_seconds() / 3600
    if span < MIN_SPAN_H:
        return False, (f'the published list reaches back {span:.0f} h only: read the last 2 days of published posts '
                       '(list_publer_posts days 2, limit 100, all pages)')
    return True, f'{len(pub)} published posts over {span:.0f} h'


def gate(story_id, stage, posts, game=None, text=None, update=None, now=None, write=True):
    """The check before a build and again before scheduling. Returns (action, line). Writes one row to
    newsroom/publer-gate.jsonl and the 48-hour snapshot (no Publer ids) the slip lane reads."""
    now = now or dt.datetime.now(dt.timezone.utc)
    if not STORY_ID.match(str(story_id or '')):
        return 'stop', f'publer gate: story id {story_id!r}: YYYY-MM-DD-<slug> (the naming rule of 6 Dec 2026)'
    s = {}
    try:
        s = json.load(open(os.path.join(REPO, 'newsroom', 'stories', story_id + '.json'), encoding='utf-8'))
    except (OSError, ValueError):
        pass
    game = game or s.get('game')
    text = text or (s.get('texts') or {}).get('instagram') or (s.get('texts') or {}).get('x') or s.get('instagram') or ''
    update = update or s.get('update')
    ok, note = coverage(posts, now)
    if not ok:
        act, line = 'stop', f'publer gate: {story_id}: {note}'
    elif not game:
        act, line = 'stop', f'publer gate: {story_id}: name the game (--game), the check matches by game and topic'
    else:
        act, line = verdict(story_id, story_key(story_id), game, text, reels_only(posts), update=update)
        line = line.replace('publer check', f'publer gate ({stage}, {note})')
    if write:
        row = {'at': now.strftime('%Y-%m-%dT%H:%M:%SZ'), 'story': story_id, 'stage': stage, 'action': act, 'line': line}
        with open(GATE, 'a', encoding='utf-8') as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + '\n')
        if ok:
            snap = [{k: v for k, v in norm_post(p).items() if k != 'id'} for p in posts]
            json.dump({'at': row['at'], 'posts': snap}, open(SNAPSHOT, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
        station_record(story_id, act, line)
    return act, line


def station_record(story_id, act, line):
    """Weekend rollout Block 1, D: the duplicate station's line in the story's record (templates/stations.py), behind
    ops/cadence.json "stations": {"duplicate"}. It never changes the verdict; the earlier post is named (D2)."""
    try:
        import stations as S
        if not S.enabled('duplicate') or not os.path.exists(os.path.join(REPO, 'newsroom', 'stories', story_id + '.json')):
            return
        what = re.sub(r'^publer (gate|check)[^:]*:\s*' + re.escape(story_id) + r':\s*', '', line)
        if act == 'prepare' and 'follow-up' in line:
            S.record(story_id, 'duplicate', 'fixed', what)
        elif act == 'prepare':
            S.record(story_id, 'duplicate', 'pass')
        elif act in ('update', 'replace'):
            S.record(story_id, 'duplicate', 'fixed', act + ': ' + what)
        else:
            S.record(story_id, 'duplicate', 'fallback', act + ': ' + what)
    except Exception:                           # a record never breaks the gate
        pass


def server_gate(story_id, game, text, update=None, now=None):
    """The build gate run by the server with no Publer read of its own (Mohammad, 9 Dec 2026: Production 2's unattended
    runs never wrote the row, so every slip was refused). The posts are what the repository knows: the schedule and
    publish logs of the last 48 hours (every lane records there) plus the last 48-hour Publer snapshot any session took.
    Same verdict as gate(); the row says it came from the server's logs. The schedule stage stays a fresh connector read."""
    now = now or dt.datetime.now(dt.timezone.utc)
    if not STORY_ID.match(str(story_id or '')):
        return 'stop', f'publer gate: story id {story_id!r}: YYYY-MM-DD-<slug> (the naming rule of 6 Dec 2026)'
    posts = from_logs(now, 48) + snapshot_posts(now, max_h=48)
    if not game:
        act, line = 'stop', f'publer gate: {story_id}: name the game, the check matches by game and topic'
    else:
        act, line = verdict(story_id, story_key(story_id), game, text or '', reels_only(posts), update=update)
        line = line.replace('publer check', f'publer gate (build, server: repository logs and snapshot, {len(posts)} posts)')
    row = {'at': now.strftime('%Y-%m-%dT%H:%M:%SZ'), 'story': story_id, 'stage': 'build', 'action': act, 'line': line,
           'by': 'server'}
    with open(GATE, 'a', encoding='utf-8') as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + '\n')
    return act, line


def require(story_id, stage, now=None, max_min=None):
    """None when a gate row for this story and stage, no older than GATE_MAX_MIN, allows it; else the refusal."""
    now = now or dt.datetime.now(dt.timezone.utc)
    max_min = max_min or GATE_MAX_MIN.get(stage, 120)
    rows = []
    if os.path.exists(GATE):
        for line in open(GATE, encoding='utf-8'):
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if story_key(r.get('story')) == story_key(story_id) and r.get('stage') == stage:
                rows.append(r)
    if not rows:
        return (f'publer gate missing: run `python3 templates/publercheck.py gate {story_id} --stage {stage} --posts '
                '<scheduled.json> <published-2-days.json>` on a fresh connector read and commit newsroom/publer-gate.jsonl')
    r = rows[-1]
    at = _t(r.get('at'))
    if not at or now - at > dt.timedelta(minutes=max_min):
        return f'publer gate for {story_id} ({stage}) is older than {max_min} minutes: run it again on a fresh read'
    if r.get('action') not in OK:
        return r.get('line') or f'publer gate: {r.get("action")}'
    return None


def snapshot_posts(now=None, max_h=3):
    """The last gate's 48-hour Publer snapshot, when it is no older than max_h hours (the slip lane has no Publer)."""
    now = now or dt.datetime.now(dt.timezone.utc)
    try:
        d = json.load(open(SNAPSHOT, encoding='utf-8'))
    except (OSError, ValueError):
        return []
    at = _t(d.get('at'))
    if not at or now - at > dt.timedelta(hours=max_h):
        return []
    return d.get('posts') or []



def main(argv):
    def opt(k, d=None):
        return argv[argv.index(k) + 1] if k in argv and argv.index(k) + 1 < len(argv) else d
    if argv[:1] == ['gate'] and len(argv) > 1:
        paths = []
        if '--posts' in argv:
            for a in argv[argv.index('--posts') + 1:]:
                if a.startswith('--'):
                    break
                paths.append(a)
        stage = opt('--stage', 'build')
        act, line = gate(argv[1], stage, load_posts(paths), opt('--game'), opt('--text'),
                         {'new': opt('--update')} if opt('--update') else None)
        print(line)
        return 0 if act in OK else (4 if act == 'offer' else 1)
    if argv[:1] == ['require'] and len(argv) > 1:
        why = require(argv[1], opt('--stage', 'build'))
        print(why or f'publer gate ok: {argv[1]} ({opt("--stage", "build")})')
        return 1 if why else 0
    if argv and argv[0] == 'posts' and len(argv) > 1 and '--story' in argv:
        raw = json.load(open(argv[1], encoding='utf-8'))
        posts = raw.get('posts', raw) if isinstance(raw, dict) else raw
        sid = argv[argv.index('--story') + 1]
        s = {}
        try:
            s = json.load(open(os.path.join(REPO, 'newsroom', 'stories', sid + '.json'), encoding='utf-8'))
        except (OSError, ValueError):
            pass
        game = argv[argv.index('--game') + 1] if '--game' in argv else s.get('game')
        text = argv[argv.index('--text') + 1] if '--text' in argv else ((s.get('texts') or {}).get('instagram') or
                                                                       (s.get('texts') or {}).get('x') or '')
        job = re.sub(r'^\d{4}-\d{2}-\d{2}-', '', sid)
        act, line = verdict(sid, job, game, text, reels_only(posts))
        print(line)
        return 0 if act == 'prepare' else (3 if act == 'replace' else 1)
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
