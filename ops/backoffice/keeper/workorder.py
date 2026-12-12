"""The work order and the hop alarms (adv-20261109-coordination-in-code items 1 and 2; build 10 Nov 2026).

Mohammad, 9 Nov 20:05 Dubai: he was the only component reliably reading both accounts; every failure that day was a
session not reading what another wrote. Decision: the server coordinates, sessions execute.

The clock is dxb-render-1's keeper timer (every 5 minutes; GitHub's own */5 schedule ran keeper.yml only every 4 to 8
hours on 8 and 9 Nov). Every 10 minutes, and at :27, server_tick.sh sends keeper.yml a repository_dispatch carrying its
Publer read (times, networks, states and labels; never a post id). keeper.yml reads the board, desk/orders/ and
desk/mirror.json of dxb-queue with its read-only token, the watch-digest branch, newsroom/commitments.json and the
format ledger, and runs `keeper.py workorder`, which writes into keeper-status:

  keeper/work-order.json and keeper/work-order.md   once an hour, from :25 Dubai (the ":30 work order"), in this order:
      1 alarms to clear first; 2 Mohammad's orders (T0 first); 3 open handoffs to Production 2, oldest first, with due;
      4 the digest head seq and the previous run's scout leads and rejections; 5 the next slot due under the cadence;
      6 the caps (evergreen allowed and when it reopens, numbers allowed, the card-led window).
  keeper/hop.json                                    every pass: the hop alarms now.

Hop alarms (each one: a line at the top of the work order that the next Production 2 run clears first, one ntfy push
per alarm key, a row in keeper-status status.json `hop`):
  unacked    a handoff to Production 2 that no Production 2 line names after 20 minutes
  no-line    no Production 2 board line in the hour by :50 Dubai
  no-ids     a Production 2 'scheduled:' line without the Publer post ids (one per platform; the board is private)
  caps       a post (published or scheduled) outside the caps: a third template in a row, two evergreen in a row,
             evergreen within 3 hours of another between 08:00 and 24:00 Dubai, card-led over 2 in 6, a template over
             4 in a Dubai day
  mirror     desk/mirror.json older than 2 hours
  digest     a Production 2 line that read a digest seq below the branch head at its time
  publer     keeper coverage stale: no Publer read by the server in 15 minutes

The work order is public (keeper-status is a branch of dxb-assets): it carries ids of handoffs and orders, titles,
times and rule names, never a Publer id, a link to a post, a token or a card's body. The Production 1 inbox mirror
copies it to dxb-queue desk/work-order.json and desk/work-order.md.

    python3 workorder.py --board b.json [--orders dir] [--mirror m.json] [--digest d.json] [--digests dir]
                         [--server s.json] [--commitments c.json] [--ledger f.json] [--out dir] [--now ISO] [--force]
"""
import argparse, datetime as dt, glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
for p in (os.path.join(ROOT, 'templates'), os.path.join(ROOT, 'ops')):
    if p not in sys.path:
        sys.path.insert(0, p)

UTC = dt.timezone.utc
DUBAI = dt.timezone(dt.timedelta(hours=4))
P2 = re.compile(r'production[\s_-]*2', re.I)
SUPERSEDED = re.compile(r'\b(supersed\w*|withdrawn|closed|replaced by)\b', re.I)
CLOSING = re.compile(r'\b(scheduled|published|declined|dropped|superseded|rejected|done)\b', re.I)
ACK_HOP_MIN = 20             # a handoff to Production 2 not named by a Production 2 line after 20 minutes
LINE_BY_MIN = 50             # a Production 2 board line in the hour by :50 Dubai
MIRROR_MAX_H = 2             # desk/mirror.json older than this
PUBLER_MAX_MIN = 15          # the server's last Publer read older than this
WRITE_FROM_MIN = 25          # the hourly work order is written by the first pass from :25 Dubai
RULE_FROM = '2026-11-09T16:25:00Z'   # build start (build-20261110-started): no-ids and caps alarms look at lines and posts from here on
EVERGREEN_GAP_H = 3          # CLAUDE.md "Evergreen spacing and the news search" (9 Nov 2026)
import os as _o, sys as _s
_s.path.insert(0, _o.path.join(_o.path.dirname(_o.path.abspath(__file__)), '../..'))
try:
    import cadence as CAD                               # ops/cadence.json (Mohammad, 23 Nov 2026)
except ImportError:                                      # a checkout without ops/: the same numbers, said once
    import types as _t
    CAD = _t.SimpleNamespace(SPACING={'day': 30, 'night': 60}, MAX_GAP={'day': 60, 'night': 120}, BUFFER=6, AHEAD_MIN=2,
                             LEAD_MIN=15, band=lambda x: 'night' if (x if x.tzinfo else x.replace(tzinfo=__import__('datetime').timezone.utc)).astimezone(__import__('datetime').timezone(__import__('datetime').timedelta(hours=4))).hour < 8 else 'day')
SPACING = CAD.SPACING
MAX_GAP = CAD.MAX_GAP
ID_TOKEN = re.compile(r'\b[0-9a-f]{24}\b|\b\d{9,}\b|\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b', re.I)
ID6 = re.compile(r'\b(?:ig|x|th|instagram|threads):[0-9A-Za-z]{6}\b')   # presubmit.py line: last six of each id
SCHEDULED_LINE = re.compile(r'(?:^|[\s.;(])scheduled:\s', re.I)


# ----------------------------------------------------------------------------------------------------------------
# small helpers
# ----------------------------------------------------------------------------------------------------------------
def t(s):
    if isinstance(s, dt.datetime):
        return s if s.tzinfo else s.replace(tzinfo=UTC)
    try:
        x = dt.datetime.fromisoformat(str(s).strip().replace('Z', '+00:00'))
    except ValueError:
        return None
    return x if x.tzinfo else x.replace(tzinfo=UTC)


def iso(x):
    return x.astimezone(UTC).strftime('%Y-%m-%dT%H:%M:%SZ') if x else None


def dub(x, day=True):
    if not x:
        return '?'
    d = x.astimezone(DUBAI)
    return d.strftime('%a %d %b %H:%M Dubai') if day else d.strftime('%H:%M')


def cut(s, n):
    s = re.sub(r'\s+', ' ', str(s or '')).strip()
    return s if len(s) <= n else s[:n - 3].rstrip() + '...'


def scrub(s):
    """No post ids or links in the public work order."""
    s = ID_TOKEN.sub('[id]', str(s or ''))
    return re.sub(r'https?://(?:www\.)?(?:publer\.com|instagram\.com|x\.com|twitter\.com|threads\.(?:net|com))\S*',
                  '[post link]', s)


def load(path, default):
    if not path:
        return default
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def band(x):
    return CAD.band(x)


def text_of(h, keys=('id', 'done', 'next', 'evidence', 'ack')):
    v = []
    for k in keys:
        x = h.get(k, '')
        v.append(' '.join(map(str, x)) if isinstance(x, list) else str(x))
    return ' '.join(v)


def handoffs(board):
    return [h for h in (board or {}).get('handoffs', []) if isinstance(h, dict) and h.get('id')]


def p2_lines(board):
    return sorted((h for h in handoffs(board) if P2.search(str(h.get('from', ''))) and t(h.get('at'))),
                  key=lambda h: t(h['at']))


# ----------------------------------------------------------------------------------------------------------------
# posts: the server's Publer read first, the commitments and the format ledger when there is none
# ----------------------------------------------------------------------------------------------------------------
def _labels(x):
    out = []
    for l in x or []:
        out.append(str(l.get('name', '')) if isinstance(l, dict) else str(l))
    return [l.strip() for l in out if l and l.strip()]


def posts_from_server(server):
    """Publer posts grouped by minute: [{'at', 'state', 'labels', 'networks'}] (a Reel goes to three networks)."""
    groups = {}
    for p in (server or {}).get('posts', []) or []:
        at = t(p.get('at'))
        if not at or p.get('state') in ('draft', 'failed'):   # drafts and failed posts are not posts (9 Dec 2026)
            continue
        k = at.strftime('%Y-%m-%dT%H:%M')
        g = groups.setdefault(k, {'at': at, 'state': 'scheduled', 'labels': set(), 'networks': {}})
        g['networks'][p.get('network', '?')] = p.get('state', '?')
        g['labels'] |= set(_labels(p.get('labels')))
        if p.get('state') == 'published':
            g['state'] = 'published'
    # posts a minute or two apart (Instagram lags X) are one Reel
    out = []
    for g in sorted(groups.values(), key=lambda g: g['at']):
        if out and (g['at'] - out[-1]['at']).total_seconds() <= 180 and not (set(g['networks']) & set(out[-1]['networks'])):
            out[-1]['networks'].update(g['networks'])
            out[-1]['labels'] |= g['labels']
            if g['state'] == 'published':
                out[-1]['state'] = 'published'
            continue
        out.append(g)
    return out


SKIP_STATUS = re.compile(r'dropped|pulled|cancel|supersed|draft|deleted|held|not posted|parked', re.I)
SLOT_TXT = re.compile(r'(\d{1,2}):(\d{2})Z')


def posts_from_commitments(rows, ledger):
    """Fallback when the server's read is missing: rows scheduled or published, with tpl and kind from the ledger."""
    led = {}
    for e in ledger or []:
        led[str(e.get('name', ''))] = e
    out = []
    for r in rows or []:
        st = str(r.get('status', ''))
        dl = r.get('delivery') or {}
        if SKIP_STATUS.search(st) and not any(v in ('scheduled', 'published') for v in dl.values()):
            continue
        if not (re.search(r'schedul|publish|fulfil', st, re.I) or dl):
            continue
        at = t(r.get('slot')) or _slot_text(r.get('slot'))
        if not at:
            continue
        job = re.sub(r'^\d{4}-\d{2}-\d{2}-', '', str(r.get('job', '')))
        e = led.get(job) or {}
        labels = set()
        if e.get('format'):
            labels.add('tpl:' + e['format'])
        kind = 'evergreen' if (e.get('bank') or str(r.get('kind', '')).lower() == 'evergreen') else 'news'
        labels.add('kind:' + kind)
        out.append({'at': at, 'state': 'published' if re.search(r'publish|fulfil', st, re.I) else 'scheduled',
                    'labels': labels, 'networks': {p: '?' for p in r.get('platforms', [])}})
    return sorted(out, key=lambda p: p['at'])


X_EPOCH_MS = 1288834974657


def x_time(link):
    """The post time carried by an X status link (the id is a snowflake: milliseconds since X's epoch << 22)."""
    m = re.search(r'/status/(\d{15,})', str(link or ''))
    if not m:
        return None
    return dt.datetime.fromtimestamp(((int(m.group(1)) >> 22) + X_EPOCH_MS) / 1000, UTC)


def _jsonl(path):
    out = []
    try:
        with open(path, encoding='utf-8') as f:
            for ln in f:
                ln = ln.strip()
                if ln:
                    try:
                        out.append(json.loads(ln))
                    except ValueError:
                        pass
    except OSError:
        pass
    return out


def posts_from_logs(submissions=None, published=None):
    """Posts from production's own logs when the server has no Publer read (adv-20261117-gates-fix-not-refuse F):
    newsroom/published.jsonl (time from the X link's id) and newsroom/submissions.jsonl (an intent's slot with a
    scheduled or published result). One entry per Reel, as posts_from_commitments gives."""
    out, seen = [], set()
    for r in _jsonl(published) if published else []:
        at = next((x_time(l) for l in r.get('links') or [] if x_time(l)), None)
        if at:
            seen.add(r.get('commitment'))
            out.append({'at': at, 'state': 'published', 'labels': {'kind:news'} | ({'tpl:' + r['template']} if r.get('template') else set()),
                        'networks': {'instagram': 'published', 'x': 'published', 'threads': 'published'}, 'commitment': r.get('commitment')})
    by = {}
    for r in _jsonl(submissions) if submissions else []:
        by.setdefault(r.get('commitment'), []).append(r)
    for c, rs in by.items():
        if c in seen:
            continue
        slot = next((t(r.get('slot')) for r in rs if r.get('slot') and t(r.get('slot'))), None)
        states = {r.get('platform'): r.get('state') for r in rs}
        if not slot or not any(v in ('scheduled', 'published') for v in states.values()):
            continue
        labels = set(l.strip() for r in rs for l in str(r.get('labels') or '').split(',') if l.strip())
        out.append({'at': slot, 'state': 'published' if 'published' in states.values() else 'scheduled',
                    'labels': labels or {'kind:news'}, 'networks': states, 'commitment': c})
    return sorted(out, key=lambda p: p['at'])


def merge_posts(*lists):
    """One entry per Reel across sources: posts within 3 minutes of each other are the same Reel."""
    out = []
    for p in sorted((p for ls in lists for p in ls or []), key=lambda p: p['at']):
        if out and abs((p['at'] - out[-1]['at']).total_seconds()) <= 180:
            if p.get('state') == 'published':
                out[-1]['state'] = 'published'
            out[-1]['labels'] = set(out[-1].get('labels') or set()) | set(p.get('labels') or set())
            continue
        out.append(dict(p))
    return out


def _slot_text(s):
    """'Mon 09 Nov 20:30 Dubai (16:30Z)' with no year: the UTC part, this year."""
    s = str(s or '')
    m = re.search(r'(\d{2}) (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\w* .*?\((\d{1,2}):(\d{2})Z\)', s)
    if not m:
        return None
    months = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()
    year = dt.datetime.now(UTC).year
    try:
        d = dt.datetime(year, months.index(m.group(2)) + 1, int(m.group(1)), int(m.group(3)), int(m.group(4)), tzinfo=UTC)
    except ValueError:
        return None
    # the Dubai date can be a day after the UTC date (late evening UTC): trust the Z time, fix the day by the Dubai text
    m2 = re.search(r'(\d{2}) \w+ (\d{1,2}):(\d{2}) Dubai', s)
    if m2 and d.astimezone(DUBAI).day != int(m2.group(1)):
        d -= dt.timedelta(days=1)
    return d


def tpl_of(p):
    for l in p.get('labels', ()):
        if l.lower().startswith('tpl:'):
            return l.split(':', 1)[1].strip().lower()
    return None


GUIDE_DAYS = 7               # «دليل اللاعب العربي» is a weekly spotlight, never a gap filler (Mohammad, 12 Dec 2026)


def is_guide(p):
    """An Arabic player's guide piece (evergreen guide on a game's Arabic support), by its story label or text."""
    for l in p.get('labels', ()):
        l = l.lower()
        if l.startswith('story:') and 'arabic' in l and 'kind:evergreen' in {x.lower() for x in p.get('labels', ())}:
            return True
        if l in ('guide:arabic', 'kind:guide'):
            return True
    return 'دليل اللاعب العربي' in str(p.get('text') or '')


def kind_of(p):
    for l in p.get('labels', ()):
        if l.lower().startswith('kind:'):
            return l.split(':', 1)[1].strip().lower()
    return None


# ----------------------------------------------------------------------------------------------------------------
# the cadence and the caps
# ----------------------------------------------------------------------------------------------------------------
def next_slot(posts, now):
    times = sorted({p['at'] for p in posts})
    past = [x for x in times if x <= now]
    future = [x for x in times if x > now]
    if not past:
        return {'last_post': None, 'covered_until': None, 'due_by': None, 'earliest': iso(now), 'overdue': None,
                'line': 'next slot: no post on record; post as soon as a story is ready'}
    cur = past[-1]
    for x in future:
        if x <= cur + dt.timedelta(minutes=MAX_GAP[band(cur)]):
            cur = x
        else:
            break
    due = cur + dt.timedelta(minutes=MAX_GAP[band(cur)])
    earliest = max(now, cur + dt.timedelta(minutes=SPACING[band(max(now, cur))]))
    overdue = due < now
    line = ('next slot: OVERDUE, nothing since %s (gap limit %d min passed at %s)' % (dub(cur), MAX_GAP[band(cur)], dub(due, False))
            if overdue else 'next slot: due by %s (covered until %s); earliest %s under the spacing'
            % (dub(due), dub(cur, False), dub(earliest, False)))
    return {'last_post': iso(past[-1]), 'covered_until': iso(cur), 'due_by': iso(due), 'earliest': iso(earliest),
            'overdue': overdue, 'line': line}


def _formats():
    try:
        import formats as F
        return F
    except Exception:                                   # noqa: BLE001  (keeper.yml without templates/)
        return None


def problems_for(p, before, F):
    """Why post p breaks the caps, given the posts before it (time order)."""
    out = []
    tpl, kind = tpl_of(p), kind_of(p)
    series = set(getattr(F, 'SERIES', ())) if F else set()
    seq = [q for q in before if tpl_of(q) and tpl_of(q) not in series]
    if tpl and tpl not in series:
        last2 = [tpl_of(q) for q in seq[-2:]]
        if len(last2) == 2 and all(x == tpl for x in last2):
            out.append('third %s in a row' % tpl)
        if F:
            fam = F.FAMILY.get(tpl)
            if fam == 'card':
                recent = [tpl_of(q) for q in seq[-(F.WINDOW - 1):]]
                n = sum(1 for x in recent if F.FAMILY.get(x) == 'card')
                if n >= F.CARD_MAX:
                    out.append('card-led %d of the last %d (at most %d in %d)' % (n + 1, len(recent) + 1, F.CARD_MAX, F.WINDOW))
            day = p['at'].astimezone(DUBAI).date()
            n = sum(1 for q in seq if tpl_of(q) == tpl and q['at'].astimezone(DUBAI).date() == day)
            if n >= F.DAY_MAX:
                out.append('%s %d times on Dubai day %s (at most %d)' % (tpl, n + 1, day, F.DAY_MAX))
    if is_guide(p):
        last_g = [q for q in before if is_guide(q)]
        if last_g and (p['at'] - last_g[-1]['at']) < dt.timedelta(days=GUIDE_DAYS):
            out.append('Arabic player\'s guide %.1f days after the last one (once a week at most, never a gap filler)'
                       % ((p['at'] - last_g[-1]['at']).total_seconds() / 86400))
    if kind == 'evergreen':
        if before and kind_of(before[-1]) == 'evergreen':
            out.append('two evergreen posts in a row')
        if band(p['at']) == 'day':
            last_eg = [q for q in before if kind_of(q) == 'evergreen']
            if last_eg and (p['at'] - last_eg[-1]['at']) < dt.timedelta(hours=EVERGREEN_GAP_H):
                out.append('evergreen %d min after the last evergreen (3 hours by day)'
                           % ((p['at'] - last_eg[-1]['at']).total_seconds() // 60))
    return out


def caps(posts, now, at=None):
    """The caps for the next post (at: its time; default now)."""
    F = _formats()
    at = at or now
    before = [p for p in posts if p['at'] < at]
    prev = before[-1] if before else None
    eg = [p for p in before if kind_of(p) == 'evergreen']
    reopen, why = at, []
    if prev and kind_of(prev) == 'evergreen':
        why.append('the last post (%s) was evergreen: never two in a row; reopens after the next news post' % dub(prev['at'], False))
        reopen = None
    if eg and reopen is not None:
        r = eg[-1]['at'] + dt.timedelta(hours=EVERGREEN_GAP_H)
        if r > at and band(at) == 'day':
            reopen = r
            why.append('last evergreen %s: 3 hours by day' % dub(eg[-1]['at'], False))
    if reopen is not None and band(reopen) == 'day':
        why.append('by day evergreen only fills a gap no news can fill, after a logged news search beyond the digest')
    ev_ok = reopen is not None and reopen <= at
    numbers = problems_for({'at': at, 'labels': {'tpl:numbers', 'kind:news'}}, before, F) if F else ['formats not read']
    seq = [tpl_of(q) for q in before if tpl_of(q)]
    window = seq[-((F.WINDOW if F else 6) - 1):]
    cards = [x for x in window if F and F.FAMILY.get(x) == 'card']
    return {
        'at': iso(at),
        'evergreen_allowed': ev_ok,
        'evergreen_reopens': iso(reopen) if reopen else 'after the next news post',
        'evergreen_why': why,
        'numbers_allowed': not numbers, 'numbers_why': numbers,
        'card_led_window': '%d of the last %d card-led (at most %d in %d)' % (len(cards), len(window), F.CARD_MAX if F else 2, F.WINDOW if F else 6),
        'card_led_allowed': len(cards) < (F.CARD_MAX if F else 2),
        'last_templates': seq[-3:],
    }


def cap_breaches(posts, now):
    F = _formats()
    out = []
    since = max(t(RULE_FROM), now - dt.timedelta(hours=3))
    for i, p in enumerate(posts):
        if p['at'] < since:
            continue
        for why in problems_for(p, posts[:i], F):
            out.append({'at': iso(p['at']), 'state': p['state'], 'template': tpl_of(p), 'kind': kind_of(p), 'why': why})
    return out


# ----------------------------------------------------------------------------------------------------------------
# handoffs, orders, scout
# ----------------------------------------------------------------------------------------------------------------
DUE_TXT = re.compile(r'\bdue (?:by |at )?(\d{1,2}):(\d{2}) Dubai', re.I)
T0 = re.compile(r'\bT0\b|breaking lane', re.I)


def _due(h, at):
    m = DUE_TXT.search(' '.join(str(h.get(k, '')) for k in ('done', 'next', 'title', 'note')))
    if m:
        d = at.astimezone(DUBAI).replace(hour=int(m.group(1)), minute=int(m.group(2)), second=0, microsecond=0)
        if d < at.astimezone(DUBAI) - dt.timedelta(hours=1):
            d += dt.timedelta(days=1)
        return d.astimezone(UTC)
    if h.get('t0') is True or T0.search(text_of(h, ('id', 'done', 'next', 'title'))):
        return at
    return at + dt.timedelta(minutes=60)


def open_handoffs(board, now, days=3):
    """Handoffs addressed to Production 2 that no Production 2 line has closed, oldest first."""
    hs, lines = handoffs(board), p2_lines(board)
    out = []
    for h in hs:
        at = t(h.get('at'))
        if not at or P2.search(str(h.get('from', ''))) or not P2.search(str(h.get('to', ''))):
            continue
        if now - at > dt.timedelta(days=days):
            continue
        hid = str(h['id'])
        named = [x for x in lines if t(x['at']) >= at and hid in text_of(x)]
        closed = [x for x in named if CLOSING.search(_around(text_of(x), hid))]
        # the author (or the studio) may close its own handoff: a later line naming it as superseded or withdrawn
        closed += [x for x in hs if x is not h and t(x.get('at')) and t(x['at']) >= at and hid in text_of(x)
                   and SUPERSEDED.search(_around(text_of(x), hid))]
        if closed:
            continue
        due = _due(h, at)
        out.append({'id': hid, 'from': cut(h.get('from'), 60), 'at': iso(at), 'due': iso(due), 'overdue': due < now,
                    't0': due == at, 'acked': bool(named), 'ack_at': iso(t(named[0]['at'])) if named else None,
                    'ask': cut(scrub(h.get('next') or h.get('done')), 280)})
    return sorted(out, key=lambda x: x['at'])


def _around(text, hid, n=160):
    i = text.find(hid)
    return text[max(0, i - 20): i + len(hid) + n] if i >= 0 else ''


def orders_open(orders, board, now):
    lines = p2_lines(board)
    out = []
    for o in orders or []:
        oid = str(o.get('id') or '')
        at = t(o.get('created_at') or o.get('at'))
        if not oid or not at or str(o.get('status', 'open')).lower() in ('done', 'closed', 'dropped'):
            continue
        exp = t(o.get('expires_at') or o.get('expires'))
        if exp and exp <= now:                  # the board's Orders section carries an expiry (Mohammad, 7 Dec 2026)
            continue
        named = [x for x in lines if t(x['at']) >= at and oid in text_of(x)]
        if any(CLOSING.search(_around(text_of(x), oid)) for x in named):
            continue
        t0 = bool(o.get('t0') or o.get('T0'))
        due = at if t0 else at + dt.timedelta(minutes=60)
        out.append({'id': oid, 'title': cut(scrub(o.get('title')), 160), 'source': cut(o.get('url') or o.get('source_url') or '', 200),
                    'note': cut(scrub(o.get('note')), 240), 't0': t0, 'at': iso(at), 'due': iso(due),
                    'overdue': due < now, 'acked': bool(named)})
    return sorted(out, key=lambda o: (not o['t0'], o['at']))


LEADS = (re.compile(r'Leads carried:\s*(.+)', re.I | re.S), re.compile(r'Ranked leads:\s*(.+)', re.I | re.S),
         re.compile(r'(Scout \(Haiku\).+)', re.I | re.S))
NOT_REASONS = re.compile(r'single[- ]outlet|no primary read|no written primary|only in (?:the |a )?(?:youtube )?video|'
                         r'arabic[- ]only|held for (?:a |the )?(?:statement|trace)|not on (?:the )?newsroom', re.I)
REJECT = re.compile(r'\b(?:reject\w*|no_source|denied|harmful_or_out_of_scope|duplicate)\b', re.I)


def scout_carry(board, now, hours=3):
    """The newest scout list of the last 3 hours and the rejections Production 2 wrote with it."""
    lines = [h for h in p2_lines(board) if now - t(h['at']) <= dt.timedelta(hours=hours)]
    leads, rej, src = None, [], None
    for h in reversed(lines):
        txt = ' '.join(str(h.get(k, '')) for k in ('done', 'next'))
        if leads is None:
            for rx in LEADS:
                m = rx.search(txt)
                if m:
                    leads, src = cut(scrub(m.group(1)), 700), h['id']
                    break
        for r in re.split(r'(?<=[.;])\s+', str(h.get('done', ''))):
            if len(rej) < 6 and REJECT.search(r):
                rej.append(cut(scrub(r.strip()), 220))
        if leads is not None:
            break
    return {'from_line': src, 'leads': leads, 'rejections': rej}


# ----------------------------------------------------------------------------------------------------------------
# hop alarms
# ----------------------------------------------------------------------------------------------------------------
def _needed_ids(line):
    m = re.search(r'\b([1-3])/\1\b', line)
    return int(m.group(1)) if m else 3


def hop_alarms(board, now, posts, mirror=None, server=None, history=None, server_at=None):
    out = []
    lines = p2_lines(board)
    # unacked
    for h in open_handoffs(board, now, days=1):
        age = (now - t(h['at'])).total_seconds() / 60
        if not h['acked'] and age > ACK_HOP_MIN:
            out.append({'key': 'hop|unacked|' + h['id'], 'kind': 'unacked',
                        'line': 'handoff %s to Production 2 unacknowledged %d min (from %s at %s)' % (h['id'], age, h['from'], dub(t(h['at']), False)),
                        'clears': "this run's board line: ack: %s (scheduled HH:MM Dubai | building, target HH:MM | declined: reason)" % h['id']})
    # no Production 2 line by :50 (only while the lane is live: a line in the last 24 hours)
    d = now.astimezone(DUBAI)
    if d.minute >= LINE_BY_MIN and lines and now - t(lines[-1]['at']) <= dt.timedelta(hours=24):
        hour0 = d.replace(minute=0, second=0, microsecond=0).astimezone(UTC)
        if not any(t(h['at']) >= hour0 for h in lines):
            out.append({'key': 'hop|no-line|' + d.strftime('%Y%m%d%H'), 'kind': 'no-line',
                        'line': 'no Production 2 board line since %s (last %s)' % (dub(hour0, False), dub(t(lines[-1]['at']))),
                        'clears': 'a Production 2 board line for this hour'})
    # scheduled without ids
    for h in lines:
        at = t(h['at'])
        if at < t(RULE_FROM) or now - at > dt.timedelta(hours=24):
            continue
        done = str(h.get('done', ''))
        if False and SCHEDULED_LINE.search(done):   # retired 24 Nov 2026: Publer is the record; presubmit line is out of the flow
            need, have = _needed_ids(done), len(ID6.findall(text_of(h, ('done', 'evidence'))))
            if have < need:
                out.append({'key': 'hop|no-ids|' + str(h['id']), 'kind': 'no-ids',
                            'line': 'scheduled line %s carries %d of %d Publer post id suffixes' % (h['id'], have, need),
                            'clears': 'the line printed by templates/presubmit.py line <commitment> --ids ig:<last6> x:<last6> th:<last6> (job status read back)'})
    # caps
    for b in cap_breaches(posts, now):
        out.append({'key': 'hop|caps|%s|%s' % (b['at'], b['why']), 'kind': 'caps',
                    'line': 'post %s (%s, %s, %s) is outside the caps: %s' % (dub(t(b['at'])), b['state'], b['template'] or '?', b['kind'] or '?', b['why']),
                    'clears': 'move or replace the post if it is still scheduled; if it went out, say why on the board'})
    # mirror
    if mirror is not None:
        g = t((mirror or {}).get('generated_at'))
        if not g or now - g > dt.timedelta(hours=MIRROR_MAX_H):
            out.append({'key': 'hop|mirror|' + (iso(g) or 'none'), 'kind': 'mirror',
                        'line': 'inbox mirror export is %s old (desk/mirror.json %s)' % ('%d min' % ((now - g).total_seconds() // 60) if g else 'of unknown age', dub(g) if g else 'unread'),
                        'clears': 'Production 1: run the inbox mirror task'})
    # digest
    if history:
        try:
            import desk_audit as DA
            stale = DA.stale_digest({'handoffs': [h for h in lines if now - t(h['at']) <= dt.timedelta(hours=3)]}, history, now)
        except Exception:                                   # noqa: BLE001
            stale = []
        for s in stale:
            m = re.search(r': (\S+) read digest seq', s)
            out.append({'key': 'hop|digest|' + (m.group(1) if m else s[:40]), 'kind': 'digest', 'line': cut(s, 240),
                        'clears': 'the next run reads the digest with the forced refspec and prints "digest seq read: N (branch head N)"'})
    # publer coverage on the server
    pr = t((server or {}).get('publer_read_at'))
    if not pr or now - pr > dt.timedelta(minutes=PUBLER_MAX_MIN):
        why = ('the server sent no Publer read' if not server else
               'last Publer read %s' % dub(pr) if pr else 'server read failed: %s' % cut(scrub((server or {}).get('publer', '')), 120))
        out.append({'key': 'hop|publer|' + now.astimezone(DUBAI).strftime('%Y%m%d%H'), 'kind': 'publer',
                    'line': 'keeper coverage stale: no Publer read in %d min (%s; server pass %s)' % (PUBLER_MAX_MIN, why, dub(server_at) if server_at else 'none received'),
                    'clears': 'Production 1: check dxb-keeper.timer and /etc/dxb-keeper/publer.key on dxb-render-1 (backoffice-install keeper)'})
    return out


# ----------------------------------------------------------------------------------------------------------------
# the work order
# ----------------------------------------------------------------------------------------------------------------
DISPATCH_ALARM = 3        # renders of one story in 24 hours (adv-20261110-one-render-per-reel: target 1, alarm at 3)


def dispatch_alarms(times, now):
    """One alarm per story whose latest server render recorded `dispatches` >= DISPATCH_ALARM in the last 24 hours."""
    worst = {}
    for e in times or []:
        if not isinstance(e, dict) or not isinstance(e.get('dispatches'), int):
            continue
        at = t(e.get('finished_at') or e.get('at'))
        if not at or now - at > dt.timedelta(hours=24):
            continue
        st = str(e.get('story') or e.get('name') or '?')
        worst[st] = max(worst.get(st, 0), e['dispatches'])
    return [{'key': 'hop|dispatches|' + st, 'kind': 'dispatches',
             'line': 'Reel %s took %d renders in 24 hours (target 1): run textrules.py and prerender mode text before '
                     'dispatching, and take shots from prerender mode shots' % (st, n),
             'clears': 'the next render of a story passes in one dispatch'}
            for st, n in sorted(worst.items()) if n >= DISPATCH_ALARM]


BED_RUN = 3               # footage Reels in a row on our bed (adv-20261112-sound-by-code item 4)


def bed_alarms(times, now):
    """An alarm when the last BED_RUN footage Reels rendered in 24 hours all played our bed, not their trailer."""
    rows = []
    for e in times or []:
        if not isinstance(e, dict) or not e.get('footage') or not isinstance(e.get('sound'), str):
            continue
        if 'station F1' in e['sound']:          # a numbers Reel on our bed by order (sound station F1, 11 Dec 2026)
            continue
        at = t(e.get('finished_at') or e.get('at'))
        if at and now - at <= dt.timedelta(hours=24):
            rows.append(e)
    last = rows[-BED_RUN:]
    if len(last) < BED_RUN or not all(e['sound'].startswith(('bed:', 'bed-auto:')) for e in last):
        return []
    names = ', '.join(str(e.get('story') or e.get('name') or '?') for e in last)
    return [{'key': 'hop|bed|' + str(last[-1].get('story') or last[-1].get('name') or '?'), 'kind': 'bed',
             'line': '%d footage Reels in a row on our bed (%s): trailer sound is the default (23 Oct); set "track" from '
                     'the trailer, or "bed_reason" naming the trailers checked' % (BED_RUN, names),
             'clears': 'the next footage Reel renders on its trailer track'}]


def scout_verdicts(server):
    """The scout's verdict lines, checked on the server against their primaries (adv-20261111-scout-verdicts-on-work-
    order): {'leads': [...], 'measure': {...}} or {'unavailable': why}."""
    sc = (server or {}).get('scout')
    if not isinstance(sc, dict):
        return {'unavailable': 'no server read'}
    return sc


INCOMPLETE_STALE_MIN = 120   # an unfinished row older than this (adv-20261117-server-speed-for-p2 E)
RUN_ID = re.compile(r'^\d{5,20}$')


def unfinished(incomplete, now):
    """Open rows of dxb-queue desk/incomplete.json (ops/backoffice/dispatch/incomplete.py), oldest first."""
    rows = (incomplete or {}).get('rows') if isinstance(incomplete, dict) else None
    out = []
    for r in rows or []:
        if not isinstance(r, dict) or r.get('state') != 'open':
            continue
        a = t(r.get('first_at') or r.get('at'))
        out.append({'story': scrub(r.get('story')), 'next': scrub(r.get('next')), 'job': scrub(r.get('job')) or None,
                    'run': str(r['run']) if RUN_ID.match(str(r.get('run') or '')) else None,
                    'slot': iso(t(r.get('slot'))) if t(r.get('slot')) else None, 'by': scrub(r.get('by')) or None,
                    'at': iso(a) if a else None, 'age_min': int((now - a).total_seconds() // 60) if a else None})
    return sorted(out, key=lambda r: r['at'] or '')


def incomplete_alarms(rows):
    return [{'key': 'hop|incomplete|' + r['story'], 'kind': 'incomplete',
             'line': 'unfinished %s has waited %d min (next: %s)' % (r['story'], r['age_min'], r['next']),
             'clears': 'a run takes the next step and closes the row with incomplete.py close'}
            for r in rows if isinstance(r.get('age_min'), int) and r['age_min'] >= INCOMPLETE_STALE_MIN]


def recent_renders(times, n=5):
    """The last n renders with their minutes per stage (adv-20261117-server-speed-for-p2 D, templates/stagetimes.py)."""
    try:
        import stagetimes as ST
    except ImportError:
        return []
    out = []
    for e in ST.last(n, times or []):
        m = ST.minutes(e)
        out.append({'story': scrub(e.get('story')), 'at': e.get('finished_at') or e.get('at'),
                    'lane': e.get('runner') or e.get('lane'), 'minutes': m, 'slowest': ST.slowest(m)})
    return out


def cover_fallbacks(times, now, hours=24):
    """Renders of the last `hours` whose cover fell back (Mohammad, 6 Dec 2026 evening): key art or the designed logo
    cover, from render-times.json's `cover_fallback`; shown on the work order so the desk sees how often."""
    out = []
    for e in times or []:
        fb = e.get('cover_fallback')
        at = t(e.get('finished_at') or e.get('at'))
        if fb and at and (now - at).total_seconds() <= hours * 3600:
            out.append({'story': scrub(e.get('story') or e.get('name')), 'at': e.get('finished_at') or e.get('at'), 'kind': fb,
                        'reason': cut(scrub(e.get('cover_reason') or ''), 300)})
    return out


def cover_alarms(times, now):
    """Every fallback cover of the last 24 hours is an alarm line with its reason (Mohammad, 7 Dec 2026, 4: a run of
    them is seen the same day), so it reaches the desk board and the phone like every alarm."""
    return [{'key': 'cover|' + str(c['story']) + '|' + str(c['at']), 'kind': 'cover-fallback',
             'line': f"{c['story']} ({c['at']}): cover from {c['kind']}" + (f"; why: {c['reason']}" if c.get('reason') else ''),
             'clears': 'look at the cover; the alarm drops after 24 hours'} for c in cover_fallbacks(times, now)]


GAP_ALARM_MIN = 90          # adv-20261118-templates-never-refuse D: the one alarm, no post in 90 minutes by day
DAY_HOURS = (8, 24)         # Dubai


def quick_only(labels):
    """Posts grouped by minute carry the union of their labels: only quick posts there (kind:quick and no other kind)."""
    ls = set(labels or ())
    if 'lane:quick' in ls and not any(l.startswith('kind:') and l != 'kind:quick' for l in ls):
        return True                                    # quick-post image lane (10 Dec 2026)
    return 'kind:quick' in ls and not any(l.startswith('kind:') and l != 'kind:quick' for l in ls)


def gap_alarm(posts, now):
    """The one alarm that matters: by day in Dubai, no post published or due in the last GAP_ALARM_MIN minutes."""
    d = now.astimezone(DUBAI)
    if not DAY_HOURS[0] <= d.hour < DAY_HOURS[1]:
        return []
    past = [p['at'] for p in posts if p.get('at') and p['at'] <= now
            and not quick_only(p.get('labels'))]          # a quick post (X and Threads card) is not a Reel, 24 Nov 2026
    last = max(past) if past else None
    if last and now - last <= dt.timedelta(minutes=GAP_ALARM_MIN):
        return []
    return [{'key': 'gap|' + d.strftime('%Y%m%d%H'), 'kind': 'gap',
             'line': 'no post in the last %d minutes by day (last %s)' % (GAP_ALARM_MIN, dub(last) if last else 'none on record'),
             'clears': 'a post: the next verified story, built on the template with its fallbacks'}]


def names_to_review(folder='newsroom/slips', now=None, days=3):
    """Names the server wrote in Latin because names-ar had no Arabic form (names rule correction, 21 Nov 2026), from the
    slip results of the last `days` days: [{'name', 'story'}], each name once, for a proper Arabic form later."""
    import glob
    now = now or dt.datetime.now(dt.timezone.utc)
    out, seen = [], set()
    for f in sorted(glob.glob(os.path.join(folder, '*.json'))):
        r = load(f, {}) or {}
        at = t(r.get('at'))
        if at and now - at > dt.timedelta(days=days):
            continue
        for n in r.get('names_to_review') or []:
            if n.lower() not in seen:
                seen.add(n.lower())
                out.append({'name': n, 'story': r.get('id') or os.path.basename(f)[:-5]})
    return out


def _in_publer(base, story, posts):
    """The Publer post group carrying this story's label, with or without its date prefix (Overwatch Hudson, 6 Dec 2026:
    a 'ready' row whose Reel was already in Publer under the slip's story id was taken for a missing post)."""
    import re as _re
    keys = {_re.sub(r'^\d{4}-\d{2}-\d{2}-', '', str(x or '')) for x in (base, story) if x}
    for p in posts or []:
        for l in p.get('labels') or ():
            if str(l).startswith('story:'):
                k = _re.sub(r'^\d{4}-\d{2}-\d{2}-', '', str(l)[6:])
                if any(k == x or k.startswith(x + '-') or x.startswith(k + '-') for x in keys if x):
                    return p
    return None


def serverpost_items(now, path=None, posts=None):
    """The server's publish step (templates/serverpost.py, Mohammad 23 Nov 2026): a Reel written 'ready' (no posting key
    on the server yet) or 'held' is an alarm; 'no director verdict' and a fix render are notes. (alarms, notes)"""
    try:
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'templates'))
        import serverpost as SP
        rows = SP.recent_notes(now, path)
    except Exception:                                   # noqa: BLE001
        return [], []
    alarms, notes = [], []
    try:                                               # quick posts written ready (split by platform, 24 Nov 2026)
        last = {}
        for q in SP.jsonl(SP.QUICK):
            last[q.get('story')] = q
        for q in last.values():
            at = t(q.get('at'))
            if q.get('state') == 'ready' and at and now - at <= dt.timedelta(hours=6):
                alarms.append({'key': 'quick|ready|' + str(q.get('base')), 'kind': 'quickpost-ready',
                               'line': 'quick post %s at %s: a photo post on X and Threads through the Publer connector, the '
                                       'card %s, texts quick_x/x and quick_threads/threads from the story file, labels %s'
                                       % (q.get('base'), dub(t(q['slot'])) if q.get('slot') else '?', q.get('card'),
                                          ', '.join(q.get('labels') or [])),
                               'clears': 'quickpost.py scheduled <story> --slot <ISO> after the submit reads complete'})
    except Exception:                                   # noqa: BLE001
        pass
    for r in rows:
        st, base = r.get('state'), r.get('base') or r.get('story')
        slot = ' at %s' % dub(t(r['slot'])) if r.get('slot') else ''
        if st == 'ready' and _in_publer(base, r.get('story'), posts):
            hit = _in_publer(base, r.get('story'), posts)
            notes.append({'key': 'serverpost|inpubler|' + base, 'kind': 'serverpost in Publer',
                          'line': '%s is already in Publer (%s %s): do not schedule it again; record it with '
                                  'serverpost.py scheduled <story> --slot <ISO>' % (base, hit.get('state'), dub(t(hit['at']))
                                                                                    if hit.get('at') else '?'),
                          'clears': 'serverpost.py scheduled <story> --slot <ISO>'})
        elif st == 'ready':
            nets = r.get('networks') or {}
            where = ('; '.join('%s %s' % (p, dub(t(x))) for p, x in nets.items()) if nets else 'Instagram, X and Threads')
            alarms.append({'key': 'serverpost|ready|' + base, 'kind': 'serverpost-ready',
                           'line': 'schedule %s%s through the Publer connector: %s (texts and labels in the story file; %s%s); '
                                   'first run publercheck.py gate <story> --stage schedule on a fresh read of the scheduled '
                                   'posts and 2 days of published ones: a stop or offer means it is already there'
                                   % (base, slot, where, r.get('note') or '', ('; ' + r['split']) if r.get('split') else ''),
                           'clears': 'serverpost.py scheduled <story> --slot <ISO> after the submit reads complete'})
        elif st == 'held':
            alarms.append({'key': 'serverpost|held|' + base, 'kind': 'serverpost-held',
                           'line': '%s held by the server: %s' % (base, r.get('note') or ''),
                           'clears': 'a director file with job_patch or pass, or Mohammad decides'})
        elif st == 'scheduled' and r.get('director') == 'none':
            notes.append({'key': 'serverpost|nodir|' + base, 'kind': 'no director verdict',
                          'line': '%s scheduled%s with no director verdict (%s)' % (base, slot, r.get('note') or ''),
                          'clears': 'nothing; the server checks passed (Mohammad, 23 Nov 2026)'})
        elif st == 'fix_render':
            notes.append({'key': 'serverpost|fix|' + base, 'kind': 'director fix render',
                          'line': '%s rendering once more (%s), then scheduled' % (base, r.get('note') or ''),
                          'clears': 'the new Reel lands and the server schedules it'})
    return alarms, notes


EMPTY_RUN = re.compile(r'built (nothing|none|0\b)', re.I)
RUN_END = re.compile(r'^- (\d\d):(\d\d)Z p2-run ended: (.*)$')


def empty_runs(board_md, now):
    """The last two Production 2 runs as the board writes them ('- HH:MMZ p2-run ended: ...'), newest last:
    [(time UTC, built nothing?, text)]. The board keeps the last 24 hours, so a time later than now is yesterday's."""
    out = []
    for line in str(board_md or '').splitlines():
        m = RUN_END.match(line.strip())
        if not m:
            continue
        at = now.replace(hour=int(m.group(1)), minute=int(m.group(2)), second=0, microsecond=0)
        if at > now:
            at -= dt.timedelta(days=1)
        out.append((at, bool(EMPTY_RUN.search(m.group(3))) and not re.search(r'built [1-9]', m.group(3)), m.group(3)))
    out.sort(key=lambda x: x[0])
    return out[-2:]


def big_leads(digest):
    """Titles the server's list marks big (watch/digest.json: official and outlets items with "big": true)."""
    if not isinstance(digest, dict):
        return []
    return [str(x.get('title') or '')[:90] for k in ('official', 'outlets') for x in (digest.get(k) or [])
            if isinstance(x, dict) and x.get('big')]


def empty_run_alarm(board_md, digest, now):
    """Two empty runs in a row between 08:00 and 24:00 Dubai while the server's list holds a story marked big
    (Mohammad, 6 Dec 2026: nothing built 13:00 to 16:40 Dubai while the server offered real stories)."""
    runs = empty_runs(board_md, now)
    big = big_leads(digest)
    if len(runs) < 2 or not all(e for _, e, _ in runs) or not big:
        return []
    if not all(8 <= (a + dt.timedelta(hours=4)).hour for a, _, _ in runs):
        return []
    return [{'key': 'empty|' + iso(runs[-1][0]), 'kind': 'empty-runs',
             'line': 'two Production 2 runs in a row built nothing (%s, %s) while the server\'s list holds big stories: %s'
                     % (dub(runs[0][0]), dub(runs[1][0]), '; '.join(big[:4])),
             'clears': 'the next run builds the biggest lead; only the four hard stops refuse a story (READ-FIRST 0)'}]



def slip_alarms(now, path='newsroom/slipwatch.json'):
    """One alarm per slip on the desk older than 15 minutes that is not built (Mohammad, 7 Dec 2026), from the server's
    slip watcher (templates/slipwatch.py, run on every keeper tick by server-post.yml), with what is missing."""
    try:
        import importlib.util
        here = os.path.dirname(os.path.abspath(__file__))
        spec = importlib.util.spec_from_file_location(
            'slipwatch', os.path.join(here, '..', '..', '..', 'templates', 'slipwatch.py'))
        W = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(W)
        state = load(path, {})
        rows = W.stuck(state, now)
    except Exception as e:                                      # noqa: BLE001  the work order still builds
        return [{'key': 'slip|watch', 'kind': 'slip-watch', 'line': f'slip watcher unreadable: {type(e).__name__}',
                 'clears': 'server-post.yml runs templates/slipwatch.py again'}]
    return [{'key': 'slip|' + sid, 'kind': 'slip', 'line': f'{sid} on the desk {age} min, not built: {cut(scrub(what), 300)}',
             'clears': 'the writer fixes the slip and pushes it (the server picks it up), or adds "dropped": "<reason>"'}
            for sid, age, what in rows]


# ---------------------------------------------------------------------------------------------
# Publish check, draft flag, Instagram silence (Mohammad via advisor, order 9 Dec 2026 Part 2). Read from the server's
# Publer read only (no ids or links in it); alerts only: nothing here posts, schedules or publishes anything.
# ---------------------------------------------------------------------------------------------
NETS = ('instagram', 'x', 'threads')
PUBLISH_GRACE_MIN = 20       # a post still not published 20 minutes after its time
DRAFT_WARN_MIN = 30          # a dated draft is flagged from 30 minutes before its date
SILENCE_MIN = 90             # nothing published on Instagram for 90 minutes
SILENCE_HOURS = (12, 24)     # Dubai
HOLD_LABEL = re.compile(r'^(hold|held|held[ -]for[ -]mohammad|on[ -]hold)$', re.I)
HOLD_LINE = re.compile(r'^\s*-?\s*HOLD\b(?!.*\b(lifted|over|ended)\b)', re.I | re.M)


def _story(labels):
    for l in labels or ():
        if str(l).startswith('story:'):
            return str(l)[6:]
    return None


def raw_posts(server):
    out = []
    for p in (server or {}).get('posts', []) or []:
        at = t(p.get('at'))
        if at and p.get('network') in NETS:
            out.append({'at': at, 'network': p['network'], 'state': p.get('state') or '', 'labels': _labels(p.get('labels')),
                        'reason': scrub(str(p.get('reason') or ''))[:160]})
    return out


def publish_check(server, now):
    """A Reel is done only when Publer shows it published on Instagram, X and Threads. Rows: failed posts (with
    Publer's reason) and Reels still not published on every network PUBLISH_GRACE_MIN after their time."""
    rows = {}
    for p in raw_posts(server):
        if p['state'] == 'draft' or quick_only(p['labels']):
            continue
        key = _story(p['labels']) or p['at'].strftime('%Y-%m-%dT%H:%M')
        r = rows.setdefault(key, {'at': p['at'], 'nets': {}, 'reasons': []})
        r['at'] = min(r['at'], p['at'])
        r['nets'][p['network']] = p['state']
        if p['state'] == 'failed' and p['reason']:
            r['reasons'].append('%s: %s' % (p['network'], p['reason']))
    out = []
    for key, r in rows.items():
        if now - r['at'] < dt.timedelta(minutes=PUBLISH_GRACE_MIN) or now - r['at'] > dt.timedelta(hours=24):
            continue
        failed = [n for n, s in r['nets'].items() if s == 'failed']
        missing = [n for n in NETS if r['nets'].get(n) != 'published' and n not in failed]
        if failed:
            out.append({'key': 'failed|%s|%s' % (key, ','.join(sorted(failed))), 'kind': 'post-failed',
                        'line': 'failed in Publer: %s at %s on %s%s' % (key, dub(r['at']), ', '.join(failed),
                                ('; Publer says ' + '; '.join(r['reasons'])) if r['reasons'] else ''),
                        'clears': 'reschedule once at the next free slot (the existing rule), then report with Publer\'s reason'})
        elif missing and any(s == 'published' for s in r['nets'].values()):
            out.append({'key': 'unpub|%s|%s' % (key, ','.join(missing)), 'kind': 'not-published',
                        'line': 'not published everywhere: %s at %s, missing on %s' % (key, dub(r['at']), ', '.join(missing)),
                        'clears': 'the missing platform posted, or rescheduled once and reported'})
    return out


def draft_alarms(server, now):
    """A dated draft not marked as a hold, from DRAFT_WARN_MIN before its date: flag only, never publish it."""
    out = []
    for p in raw_posts(server):
        if p['state'] != 'draft' or any(HOLD_LABEL.match(l) for l in p['labels']):
            continue
        if not (now - dt.timedelta(minutes=5) <= p['at'] <= now + dt.timedelta(minutes=DRAFT_WARN_MIN)):
            continue
        key = _story(p['labels']) or 'unlabelled'
        out.append({'key': 'draft|%s|%s|%s' % (key, p['network'], p['at'].strftime('%Y%m%d%H%M')), 'kind': 'draft-dated',
                    'line': 'this is a draft and will not publish: %s on %s, dated %s' % (key, p['network'], dub(p['at'])),
                    'clears': 'scheduled by production, or labelled hold, or deleted; never published automatically'})
    return out


def board_hold(board, board_md):
    """A hold from Mohammad on the desk board: board.json "holds" with no end in the past, or a «HOLD» line."""
    now = dt.datetime.now(UTC)
    for h in (board or {}).get('holds') or []:
        until = t(h.get('until')) if isinstance(h, dict) else None
        if until is None or until > now:
            return True
    return bool(board_md and HOLD_LINE.search(board_md))


def _live_event(now):
    """Station E, E5 (date station on): the live event at `now` (templates/station_date.live_event), else None."""
    try:
        import stations as ST_
        if not ST_.enabled('date'):
            return None
        import station_date as SD_
        return SD_.live_event(now)
    except Exception:                                   # noqa: BLE001
        return None


def date_station_alarms(board, board_md, now):
    """Station E (date station on): E4 built and not scheduled for more than 30 minutes; E5 a board line keeping
    Instagram clear with no hold from Mohammad."""
    try:
        import station_date as SD_
        return SD_.unscheduled_alarms(now) + SD_.clear_alarms(board, board_md, now)
    except Exception:                                   # noqa: BLE001  never breaks the work order
        return []


def silence_alarm(server, now, board=None, board_md=None):
    """Nothing published on Instagram for SILENCE_MIN minutes between 12:00 and 24:00 Dubai: one alert per silence
    (keyed on the last post), with how long and what is next; silent while Mohammad's hold is on the board."""
    if (server or {}).get('posts') is None:
        return []
    d = now.astimezone(DUBAI)
    event = _live_event(now)                         # E5: during a live event the alarm runs at every hour
    if (not SILENCE_HOURS[0] <= d.hour < SILENCE_HOURS[1] and not event) or board_hold(board, board_md):
        return []
    ps = raw_posts(server)
    pub = [p['at'] for p in ps if p['network'] == 'instagram' and p['state'] == 'published' and p['at'] <= now]
    last = max(pub) if pub else None
    if last and now - last < dt.timedelta(minutes=SILENCE_MIN):
        return []
    nxt = sorted((p for p in ps if p['network'] == 'instagram' and p['state'] == 'scheduled' and p['at'] > now),
                 key=lambda p: p['at'])
    gap = int((now - last).total_seconds() // 60) if last else None
    if event:
        return [{'key': 'silence|event|%s' % (last.strftime('%Y%m%d%H%M') if last else d.strftime('%Y%m%d')),
                 'kind': 'ig-silence',
                 'line': 'nothing published on Instagram for %s during %s; Instagram is never kept clear during a live '
                         'event unless Mohammad says so (E5); next in the queue: %s' % (
                             ('%d min (last %s)' % (gap, dub(last))) if last else 'the whole window', event['name'],
                             ('%s at %s' % (_story(nxt[0]['labels']) or 'a post', dub(nxt[0]['at']))) if nxt else
                             'nothing scheduled'),
                 'clears': 'a Reel published on Instagram (alert only: nothing is posted by the keeper)'}]
    return [{'key': 'silence|%s' % (last.strftime('%Y%m%d%H%M') if last else d.strftime('%Y%m%d')), 'kind': 'ig-silence',
             'line': 'nothing published on Instagram for %s; next in the queue: %s' % (
                 ('%d min (last %s)' % (gap, dub(last))) if last else 'the whole window',
                 ('%s at %s' % (_story(nxt[0]['labels']) or 'a post', dub(nxt[0]['at']))) if nxt else 'nothing scheduled'),
             'clears': 'a Reel published on Instagram (alert only: nothing is posted by the keeper)'}]


def inbox_cards(alarms, now):
    """Card-shaped rows for the inbox mirror (keeper/inbox.json): the order's three alerts. No ids or links."""
    kinds = {'ig-silence': 'Instagram silent', 'draft-dated': 'Draft with a date', 'post-failed': 'Post failed',
             'not-published': 'Not published everywhere', 'ig-kept-clear': 'Instagram kept clear'}
    return [{'id': 'keeper-' + re.sub(r'[^A-Za-z0-9_-]+', '-', a['key'])[:120], 'kind': 'fyi', 'to': 'mohammad',
             'from': 'keeper', 'title': '%s: %s' % (kinds[a['kind']], a['line'][:90]), 'summary': a['line'],
             'body': a['line'] + '\nClears with: ' + a['clears'], 'created_at': iso(now)}
            for a in alarms if a['kind'] in kinds]


def build(board, now, posts, orders=None, mirror=None, digest=None, server=None, history=None, server_at=None, times=None,
          incomplete=None, board_md=None):
    unfin = unfinished(incomplete, now)
    # adv-20261118-templates-never-refuse D: one alarm (gap); the hop checks, unfinished rows and render counts are notes,
    # the bed streak and the render-count alarm are dropped (the templates never refuse, sound falls back on its own)
    alarms = gap_alarm(posts, now) + empty_run_alarm(board_md, digest, now) + slip_alarms(now) + cover_alarms(times, now)
    alarms += publish_check(server, now) + draft_alarms(server, now) + silence_alarm(server, now, board, board_md)
    alarms += date_station_alarms(board, board_md, now)
    notes = hop_alarms(board, now, posts, mirror, server, history, server_at) + incomplete_alarms(unfin)
    sp_alarms, sp_notes = serverpost_items(now, posts=posts)
    alarms = alarms + sp_alarms
    notes = notes + sp_notes
    hand = open_handoffs(board, now)
    nxt = next_slot(posts, now)
    cp = caps(posts, now, max(now, t(nxt['earliest']) or now))
    head = None
    if isinstance(digest, dict) and digest.get('seq') is not None:
        g = t(digest.get('generated_at'))
        head = {'seq': digest.get('seq'), 'generated_at': iso(g), 'age_min': int((now - g).total_seconds() // 60) if g else None}
    return {
        'generated_at': iso(now), 'generated_dubai': dub(now),
        'source': 'keeper.yml workorder (adv-20261109-coordination-in-code)',
        'posts_from': 'publer via the server' if (server or {}).get('posts') is not None and posts and server else
                      'commitments, format ledger, submissions and published logs (no server Publer read)',
        'alarms': alarms,
        'notes': notes,
        'unfinished': unfin,
        'orders': orders_open(list(orders or []) + list((board or {}).get('orders') or []), board, now),
        'handoffs': hand,
        'digest_head': head,
        'scout': scout_carry(board, now),
        'verdicts': scout_verdicts(server),
        'next_slot': nxt,
        'caps': cp,
        'renders': recent_renders(times),
        'cover_fallbacks': cover_fallbacks(times, now),
        'names_to_review': names_to_review(now=now),
        'instructions': 'Production 2: execute this work order top to bottom. Clear the alarms first, then pick up what '
                        'the last run left unfinished, then the orders '
                        '(T0 first), then the handoffs oldest first, then the scout (fresh digest with the forced '
                        'refspec; carried leads first), then fill the next slot under the caps. Report each item on '
                        'the board with evidence: "wo <generated_at> item <n>: <outcome> (evidence)".',
    }


def markdown(wo):
    n = [0]

    def num():
        n[0] += 1
        return n[0]
    L = ['# Work order, %s' % wo['generated_dubai'],
         '',
         wo['instructions'],
         '',
         'Posts read from: %s.' % wo['posts_from'],
         '',
         '## 1. Alarms to clear first']
    if wo['alarms']:
        for a in wo['alarms']:
            L.append('%d. ALARM %s: %s. Clears with: %s.' % (num(), a['kind'], a['line'], a['clears']))
    else:
        L.append('none')
    if wo.get('notes'):
        L += ['', '## 1a. Notes (not alarms; act when the story allows)']
        for a in wo['notes']:
            L.append('- %s: %s. Clears with: %s.' % (a['kind'], a['line'], a['clears']))
    L += ['', '## 1b. Unfinished from the last run (pick up first)']
    if wo.get('unfinished'):
        for r in wo['unfinished']:
            L.append('%d. %s: next %s%s%s%s. Waiting %s min%s; close it with incomplete.py close when done.' % (
                num(), r['story'], r['next'], '; job ' + r['job'] if r.get('job') else '',
                '; render run ' + r['run'] if r.get('run') else '', '; slot ' + dub(t(r['slot'])) if r.get('slot') else '',
                r['age_min'], ' (by %s)' % r['by'] if r.get('by') else ''))
    else:
        L.append('none')
    L += ['', "## 2. Mohammad's orders (T0 first)"]
    if wo['orders']:
        for o in wo['orders']:
            L.append('%d. %s%s: %s%s%s. Due %s%s.' % (num(), 'T0 ' if o['t0'] else '', o['id'], o['title'],
                                                     ' (%s)' % o['source'] if o['source'] else '',
                                                     '; note: ' + o['note'] if o['note'] else '',
                                                     dub(t(o['due'])), ', OVERDUE' if o['overdue'] else ''))
    else:
        L.append('none')
    L += ['', '## 3. Open handoffs to Production 2 (oldest first)']
    if wo['handoffs']:
        for h in wo['handoffs']:
            L.append('%d. %s (from %s, %s): %s Due %s%s; %s.' % (
                num(), h['id'], h['from'], dub(t(h['at'])), h['ask'], dub(t(h['due'])), ', OVERDUE' if h['overdue'] else '',
                'acknowledged %s, not closed' % dub(t(h['ack_at']), False) if h['acked'] else 'NOT acknowledged'))
    else:
        L.append('none')
    L += ['', '## 4. Digest and the scout']
    dh = wo['digest_head']
    L.append('%d. Digest head: %s. Read it with git fetch -q origin +watch-digest:refs/remotes/origin/watch-digest and print '
             '"digest seq read: N (branch head N)".' % (num(), 'seq %s at %s, %s min old' % (dh['seq'], dub(t(dh['generated_at'])), dh['age_min']) if dh else 'not read'))
    sc = wo['scout']
    L.append('%d. Scout first (Haiku, at most five leads, rejection reasons: no_source, denied, harmful_or_out_of_scope, '
             'duplicate). The orders and handoffs above are not scout leads to judge: build them from the source they name. '
             'Coverage over caution (r4): search for each story itself (a web search, the outlet it came from, the press '
             'wires); a credible outlet is a source (تقرير), an official video or press release a primary; no_source only '
             'after that search, confirmed by the editor. Carried from %s: %s' % (
                 num(), sc['from_line'] or 'no recent run', sc['leads'] or 'no leads carried'))
    for r in sc['rejections']:
        bad = NOT_REASONS.search(r)
        L.append('   - last run rejected: %s%s' % (r, ' <- "%s" is not a reason: re-check and build as تقرير' % bad.group(0)
                                                   if bad else ''))
    v = wo.get('verdicts') or {}
    if v.get('unavailable'):
        L.append('   - scout verdict lines: not read on the server (%s)' % v['unavailable'])
    for ld in v.get('leads') or []:
        if ld.get('denied'):
            L.append('   - DENIED (do not build): %s (%s)' % (ld['headline'], ld.get('link') or 'no link'))
            continue
        how = {'source_confirmed': 'source_confirmed: build it, no search needed',
               'source_unreadable': 'source_unreadable: open it yourself or build as تقرير naming the outlet',
               'mismatch': 'mismatch: not found on the page: ' + '; '.join(ld.get('missing') or [])}[ld['result']]
        L.append('%d. LEAD %s. Label %s (scout %s, verdict %s). %s. Link %s. Facts: %s. Footage: %s. Not confirmed: %s.' % (
            num(), ld['headline'], ld.get('label'), ld.get('scout_label') or '?', ld.get('verdict') or '?', how,
            ld.get('link') or 'none', ' / '.join(ld.get('facts') or []) or 'none', ld.get('footage') or 'none',
            ld.get('not_confirmed') or 'nothing listed'))
    if v.get('measure'):
        L.append('   - measure, %s: %s of %s leads source_confirmed' % (v['measure'].get('day_dubai'),
                 v['measure'].get('source_confirmed'), v['measure'].get('leads')))
    L += ['', '## 5. Next slot']
    L.append('%d. %s' % (num(), wo['next_slot']['line']))
    c = wo['caps']
    L += ['', '## 6. Caps']
    L.append('%d. Evergreen: %s%s.' % (num(), 'allowed' if c['evergreen_allowed'] else 'NOT allowed, reopens %s' % (
        dub(t(c['evergreen_reopens'])) if t(c['evergreen_reopens']) else c['evergreen_reopens']),
        ('; ' + '; '.join(c['evergreen_why'])) if c['evergreen_why'] else ''))
    L.append('%d. Numbers: %s.' % (num(), 'allowed' if c['numbers_allowed'] else 'NOT allowed (%s)' % '; '.join(c['numbers_why'])))
    L.append('%d. Card-led window: %s; last templates %s.' % (num(), c['card_led_window'], ', '.join(c['last_templates']) or 'none read'))
    L += ['', '## 7. Last five renders, minutes per stage (for information)']
    if wo.get('renders'):
        order = ('queue', 'setup', 'fetch', 'shots', 'checks', 'render', 'after', 'upload', 'job')
        for r in wo['renders']:
            m = r['minutes']
            L.append('- %s %s (%s): %s%s' % (dub(t(r['at'])) if t(r['at']) else r['at'] or '?', r['story'], r['lane'] or '?',
                     ', '.join('%s %.1f' % (k, m[k]) for k in order if k in m) or 'not measured',
                     '; slowest %s' % r['slowest'] if r['slowest'] else ''))
    else:
        L.append('none read')
    fb = wo.get('cover_fallbacks') or []
    L += ['', '## 7b. Fallback covers, last 24 hours: %d (key art %d, designed %d)' % (
        len(fb), sum(1 for x in fb if x['kind'] == 'key art'), sum(1 for x in fb if x['kind'] == 'designed'))]
    for x in fb:
        L.append('- %s %s: %s' % (dub(t(x['at'])) if t(x['at']) else x['at'] or '?', x['story'], x['kind']))
    L += ['', '## 8. Names to review (written in Latin on screen; add an Arabic form to newsroom/names-ar.md)']
    if wo.get('names_to_review'):
        for x in wo['names_to_review']:
            L.append('- %s (%s)' % (x['name'], x['story']))
    else:
        L.append('none')
    L.append('')
    return '\n'.join(L)


def raise_hops(alarms, state_path, out, now):
    """One ntfy push per hop alarm key (keeper.raise_desk and its state), the rows into status.json as `hop` and
    one line each into status.txt, so keeper-status carries them."""
    import keeper as K
    state = load(state_path, {}) or {}
    raised, log = K.raise_desk([{'key': a['key'], 'title': 'Hop alarm: %s' % a['kind'],
                                 'lines': [a['line'], 'Clears with: ' + a['clears']]} for a in alarms], state, now)
    with open(state_path, 'w', encoding='utf-8') as f:
        json.dump(state, f, ensure_ascii=False, indent=1)
        f.write('\n')
    sp = os.path.join(out, 'status.json')
    st = load(sp, None)
    if isinstance(st, dict):
        st['hop'] = [{'kind': a['kind'], 'line': a['line'], 'clears': a['clears']} for a in alarms]
        st.setdefault('six', [])
        st['six'] = [l for l in st['six'] if not l.startswith('hop alarm')] + \
            ['hop alarm %s: %s' % (a['kind'], a['line']) for a in alarms] or st['six']
        with open(sp, 'w', encoding='utf-8') as f:
            json.dump(st, f, ensure_ascii=False, indent=1)
            f.write('\n')
        with open(os.path.join(out, 'status.txt'), 'w', encoding='utf-8') as f:
            f.write('\n'.join([st.get('line', '')] + st['six']) + '\n')
    if log:
        with open(os.path.join(out, 'keeper.log'), 'a', encoding='utf-8') as f:
            f.write('\n'.join(log) + '\n')
    return len(raised)


def due_to_write(prev, now, force=False):
    if force or not prev:
        return True
    g = t(prev.get('generated_at'))
    d = now.astimezone(DUBAI)
    if d.minute < WRITE_FROM_MIN:
        return not g or now - g > dt.timedelta(minutes=70)
    hour = d.replace(minute=0, second=0, microsecond=0)
    return not g or g.astimezone(DUBAI) < hour.replace(minute=WRITE_FROM_MIN)


def run(args):
    now = t(args.now) if args.now else dt.datetime.now(UTC)
    board = load(args.board, {}) or {}
    orders = []
    if args.orders and os.path.isdir(args.orders):
        for f in sorted(glob.glob(os.path.join(args.orders, '*.json'))):
            o = load(f, None)
            if isinstance(o, dict):
                o.setdefault('id', os.path.basename(f)[:-5])
                orders.append(o)
    mirror = load(args.mirror, None) if args.mirror else None
    digest = load(args.digest, None)
    server = load(args.server, None)
    server_at = t((server or {}).get('generated_at'))
    rows = load(args.commitments, {})
    rows = rows.get('rows', []) if isinstance(rows, dict) else rows
    ledger = load(args.ledger, [])
    sp = posts_from_server(server) if server and server.get('posts') is not None and t(server.get('publer_read_at')) \
        and now - t(server['publer_read_at']) <= dt.timedelta(hours=2) else []
    logs = posts_from_logs(getattr(args, 'submissions', None), getattr(args, 'published', None))
    posts = sp or merge_posts(posts_from_commitments(rows, ledger), logs)
    history = None
    if args.digests and os.path.isdir(args.digests):
        import desk_audit as DA
        history = DA.digest_history(folder=args.digests)
    times = load(getattr(args, 'times', None), []) if getattr(args, 'times', None) else []
    incomplete = load(getattr(args, 'incomplete', None), None) if getattr(args, 'incomplete', None) else None
    board_md = open(args.board_md, encoding='utf-8').read() if getattr(args, 'board_md', None) and os.path.exists(args.board_md) else None
    if board_md and board_md.lstrip().startswith('{'):          # the contents API's JSON wrapper, when raw was not honoured
        try:
            import base64
            w = json.loads(board_md)
            board_md = base64.b64decode(w.get('content', '')).decode('utf-8') if w.get('encoding') == 'base64' else board_md
        except (ValueError, TypeError):
            pass
    wo = build(board, now, posts, orders, mirror, digest, server if sp else None, history, server_at, times, incomplete,
               board_md=board_md)
    out = args.out
    os.makedirs(out, exist_ok=True)
    hop = {'generated_at': iso(now), 'alarms': wo['alarms']}
    with open(os.path.join(out, 'inbox.json'), 'w', encoding='utf-8') as f:   # for the inbox mirror (9 Dec 2026)
        json.dump({'generated_at': iso(now), 'cards': inbox_cards(wo['alarms'], now)}, f, ensure_ascii=False, indent=1)
        f.write('\n')
    with open(os.path.join(out, 'hop.json'), 'w', encoding='utf-8') as f:
        json.dump(hop, f, ensure_ascii=False, indent=1)
        f.write('\n')
    if args.state:
        hop['raised'] = raise_hops(wo['alarms'], args.state, out, now)
        with open(os.path.join(out, 'hop.json'), 'w', encoding='utf-8') as f:
            json.dump(hop, f, ensure_ascii=False, indent=1)
            f.write('\n')
    prev = load(os.path.join(out, 'work-order.json'), None)
    wrote = due_to_write(prev, now, args.force)
    if wrote:
        with open(os.path.join(out, 'work-order.json'), 'w', encoding='utf-8') as f:
            json.dump(wo, f, ensure_ascii=False, indent=1)
            f.write('\n')
        with open(os.path.join(out, 'work-order.md'), 'w', encoding='utf-8') as f:
            f.write(markdown(wo))
    print('workorder: %s; %d alarms, %d orders, %d open handoffs; %s' % (
        'written' if wrote else 'kept (next from :%02d Dubai)' % WRITE_FROM_MIN, len(wo['alarms']), len(wo['orders']),
        len(wo['handoffs']), wo['next_slot']['line']))
    return wo, wrote


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    for a in ('board', 'orders', 'mirror', 'digest', 'digests', 'server', 'commitments', 'ledger', 'now', 'state', 'times',
              'submissions', 'published', 'incomplete', 'board_md'):
        ap.add_argument('--' + a.replace('_', '-'), dest=a)
    ap.add_argument('--out', default='.')
    ap.add_argument('--force', action='store_true')
    run(ap.parse_args(argv))
    return 0


if __name__ == '__main__':
    sys.exit(main())
