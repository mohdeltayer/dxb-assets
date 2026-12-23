"""Age picks the line, never the end (Mohammad, 13 Dec 2026: "nothing gets dropped").

A story captured inside its 24 hours (first seen by us no later than 24 hours after its first report anywhere) is never
discarded for age. Its hours left of the 24 choose the line it takes:

    more than 6 h left            the Reel as briefed
    6 h or less, no render begun  a stills Reel (the story's official stills, our bed)        "moved to stills"
    3 h or less                   the roundup tray (newsroom/tray.json)                        "moved to roundup"
    1 h or less, or already past  a quick post on X and Threads: the official image with our    "moved to quick"
                                  watermark and strip (quick-image.yml), the story's x and threads texts

A story first seen after its 24 hours is still not picked up (unchanged): it is "not picked up", never "dropped". The
word "dropped" belongs only next to one of the four hard stops (wrong fact, graphic content, unreadable text, broken
video). A Reel already rendered is scheduled as before (station E4); a render already running keeps its lane until 1 h
is left. Switch: ops/cadence.json "no_drop_on_age" (on); off, the 24-hour drop works exactly as before.

Used by slip.build (the lane at build time), slipwatch.autoexpire (the server's sweep of open slips and of the tray)
and line.h_date (the date station's record). Replay: python3 templates/agelane.py replay.
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys

UTC = dt.timezone.utc
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRAY = os.path.join(ROOT, 'newsroom', 'tray.json')
QUICK = os.path.join(ROOT, 'newsroom', 'quickpost.jsonl')
STORIES = os.path.join(ROOT, 'newsroom', 'stories')
STILLS_H, TRAY_H, QUICK_H, WINDOW_H = 6.0, 3.0, 1.0, 24.0
MOVE = {'stills': 'moved to stills', 'tray': 'moved to roundup', 'quick': 'moved to quick'}
HARD = ('wrong fact', 'graphic content', 'unreadable text', 'broken video')


def on(cadence=None):
    if cadence is None:
        try:
            cadence = json.load(open(os.path.join(ROOT, 'ops', 'cadence.json'), encoding='utf-8'))
        except (OSError, ValueError):
            cadence = {}
    return bool(cadence.get('no_drop_on_age', False))


def _t(s):
    if isinstance(s, dt.datetime):
        return s if s.tzinfo else s.replace(tzinfo=UTC)
    if not s:
        return None
    try:
        return dt.datetime.fromisoformat(str(s).replace('Z', '+00:00')).astimezone(UTC)
    except ValueError:
        return None


def iso(t):
    return t.astimezone(UTC).strftime('%Y-%m-%dT%H:%M:%SZ')


def hours_left(first, now):
    return WINDOW_H - (now - first).total_seconds() / 3600.0


def captured(first, seen):
    """Captured inside its 24 hours: first seen no later than 24 h after the first report. No seen time: the story is
    being seen now, so the caller passes now."""
    return seen is None or (seen - first) <= dt.timedelta(hours=WINDOW_H)


def lane(first_report_at, now, seen=None, render_started=False, built=False):
    """{"lane": reel|stills|tray|quick|not_picked_up, "left": hours, "reason": one line}. Never "dropped"."""
    first, seen = _t(first_report_at), _t(seen)
    if not first:
        return {'lane': 'reel', 'left': None, 'reason': ''}
    left = hours_left(first, now)
    when = f'{left:.1f} h left of the 24 from the first report {iso(first)}' if left >= 0 else \
        f'{-left:.1f} h past the 24 from the first report {iso(first)}'
    if not captured(first, seen or now):
        return {'lane': 'not_picked_up', 'left': left,
                'reason': f'not picked up: first seen {iso(seen or now)}, {((seen or now) - first).total_seconds() / 3600:.1f} h '
                          'after the first report (a story first seen after its 24 hours is not taken, unchanged)'}
    if built:
        return {'lane': 'reel', 'left': left, 'reason': 'built: scheduled as before (station E4)'}
    if left <= QUICK_H:
        return {'lane': 'quick', 'left': left, 'reason': f'{MOVE["quick"]}: {when}'}
    if render_started:
        return {'lane': 'reel', 'left': left, 'reason': f'render running: kept until 1 h is left ({when})'}
    if left <= TRAY_H:
        return {'lane': 'tray', 'left': left, 'reason': f'{MOVE["tray"]}: {when}'}
    if left <= STILLS_H:
        return {'lane': 'stills', 'left': left, 'reason': f'{MOVE["stills"]}: {when}, no render started'}
    return {'lane': 'reel', 'left': left, 'reason': ''}


def order_key(obj, now=None):
    """Inside each rank (Big before Small), the shortest time left first; no first report or deadline goes last."""
    big = 0 if obj.get('big') else 1
    d = _t(obj.get('deadline'))
    if not d:
        f = _t(obj.get('first_report_at'))
        d = f + dt.timedelta(hours=WINDOW_H) if f else None
    if not d:
        return (big, dt.datetime.max.replace(tzinfo=UTC), '')
    return (big, d, iso(d))


# ------------------------------------------------------------------------------------------------ the moves
def _load(p, d):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


GENERIC = ('steam_share', '/shared/images/responsive/', 'favicon', 'logo')


def official_source(src, url=''):
    """A still is official when the page it was read from is an official one (the publisher, the platform, the store, a
    press wire: station_assets.OFFICIAL_HOSTS, which also covers their CDNs through the page), or a Steam app, or its own
    host is; never an outlet's page (Gematsu, IGN, Nintendo Everything) and never Steam's generic search-page image."""
    import station_assets as SA
    if any(g in str(url) for g in GENERIC):
        return False
    s = str(src or '')
    if re.fullmatch(r'steam:\d+', s) or re.search(r'store\.steampowered\.com/app/\d+', s):
        return True
    return SA.official(s) or SA.official(url)


def official_stills(slip, n=5):
    """The story's official stills: its footage source, then its primary page (slip.stills_fallback), official only."""
    try:
        import slip as SL
        name = SL._name(slip)
        for src in dict.fromkeys(x for x in (str(slip.get('footage') or ''), SL.official_page(slip) or '',
                                             *[str(x.get('url') or '') for x in slip.get('sources') or []
                                               if isinstance(x, dict) and x.get('role') == 'primary']) if x):
            st = [x for x in SL.stills_fallback(dict(slip, footage=src), name, n=n) if official_source(src, x.get('url'))]
            if st:
                return st, src
        if slip.get('game'):                            # the game's own Steam app (exact name; exactgame, unchanged)
            import exactgame as EG
            app = EG.steam_search(slip['game'], slip.get('game_aliases') or ())
            if app:
                src = f'steam:{app}'
                st = SL.stills_fallback(dict(slip, footage=src), name, n=n)
                if st:
                    return st, src
    except Exception:                                   # noqa: BLE001
        pass
    return [], None


def official_image(slip):
    """The story's official image: the slip's own (quick_image, image, story_image), then its first official still.
    '' when none (the quick post then goes as text only, said in its note)."""
    for k in ('quick_image', 'image', 'story_image'):
        v = slip.get(k)
        if isinstance(v, str) and v.startswith('https://'):
            return v
    st, _src = official_stills(slip, n=1)
    return st[0]['url'] if st else ''


def write_story(slip, status, why, root=ROOT, extra=None):
    """The story file from the slip (texts, sources, first report), so the quick post and the tray read it."""
    import slip as SL
    sdir = os.path.join(root, 'newsroom', 'stories')
    os.makedirs(sdir, exist_ok=True)
    p = os.path.join(sdir, slip['id'] + '.json')
    try:
        story = SL.story_file(slip, why)
    except (KeyError, TypeError, AttributeError):       # a slip stuck for a missing field: what it has is enough here
        story = {'id': slip['id'], 'title': slip.get('title') or str(slip.get('headline') or '').replace('\n', ' '),
                 'game': slip.get('game'), 'label': slip.get('label'), 'chip': slip.get('label'),
                 'sources': slip.get('sources') or [], 'first_report': slip.get('first_report'),
                 'first_report_at': slip.get('first_report_at'),
                 'texts': {k: slip[k] for k in ('instagram', 'x', 'threads', 'quick_x', 'quick_threads') if slip.get(k)},
                 'made_by': SL.made_by(slip) if hasattr(SL, 'made_by') else None}
    story.update(status=status, age_lane=status, age_reason=why)
    story.update(extra or {})
    old = _load(p, None)
    if isinstance(old, dict):
        old.update({k: v for k, v in story.items() if v not in (None, '', [])})
        story = old
    try:                                               # the move on the station status: "moved to ...", with the reason
        import stations as ST
        ST.stamp(story, 'date', 'fallback', why)
    except Exception:                                  # noqa: BLE001
        pass
    json.dump(story, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return p


def to_tray(slip, why, now, root=ROOT, image=None):
    """Into the roundup tray with its fact, source, first report and official image; the story file is written."""
    image = image if image is not None else official_image(slip)
    write_story(slip, 'tray', why, root, {'quick_image': image} if image else None)
    p = os.path.join(root, 'newsroom', 'tray.json')
    tray = _load(p, {}) or {}
    items = tray.setdefault('items', [])
    if not any(i.get('id') == slip['id'] for i in items):
        items.append({'id': slip['id'], 'title': slip.get('title') or str(slip.get('headline') or '').replace('\n', ' '),
                      'game': slip.get('game'), 'fact': slip.get('x') or slip.get('threads') or '',
                      'source': slip.get('source') or slip.get('source_name') or '',
                      'first_report_at': slip.get('first_report_at'), 'added_at': iso(now), 'added_by': 'server',
                      'image': image or '', 'state': 'waiting', 'note': why})
    json.dump(tray, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return image


def quick_row(sid, story, image, why, now, root=ROOT):
    """A quick post written ready for the Publer connector (the work order's quickpost-ready alarm): the image made by
    quick-image.yml (official picture, watermark, strip) at cards/quick/YYYY-MM/<id>.jpg."""
    slot = now + dt.timedelta(minutes=15)
    slot = slot.replace(minute=(slot.minute // 5) * 5, second=0, microsecond=0)
    labels = ['kind:quick', 'tpl:quick', 'lane:quick', f'story:{sid}'] + (['p2'] if story.get('made_by') == 'p2' else [])
    row = {'at': iso(now), 'story': sid, 'base': sid, 'state': 'ready', 'slot': iso(slot),
           'card': f'cards/quick/{now:%Y-%m}/{sid}.jpg', 'image_from': image, 'labels': labels,
           'networks': ['x', 'threads'], 'note': why}
    with open(os.path.join(root, 'newsroom', 'quickpost.jsonl'), 'a', encoding='utf-8') as f:
        f.write(json.dumps(row, ensure_ascii=False) + '\n')
    return row


def dispatch_image(sid, image, source, now, run=True):
    """quick-image.yml on main: the official image whole, the watermark on it and the strip below it."""
    if not (run and image):
        return False
    try:
        r = subprocess.run(['gh', 'workflow', 'run', 'quick-image.yml', '--repo', 'mohdeltayer/dxb-assets', '--ref', 'main',
                            '-f', f'url={image}', '-f', f'source={source or "المصدر الرسمي"}', '-f', f'date={now:%Y-%m-%d}',
                            '-f', f'name={sid}'], capture_output=True, text=True, timeout=60)
        return r.returncode == 0
    except Exception:                                   # noqa: BLE001
        return False


def has_quick(sid, root=ROOT):
    try:
        return any(json.loads(l).get('story') == sid for l in open(os.path.join(root, 'newsroom', 'quickpost.jsonl'),
                                                                   encoding='utf-8') if l.strip())
    except (OSError, ValueError):
        return False


def to_quick(slip, why, now, root=ROOT, image=None, run=True):
    if has_quick(slip['id'], root):                    # one quick post per story
        return {'image': image or '', 'dispatched': False, 'row': {'note': why + ' (a quick post exists already)'}}
    image = image if image is not None else official_image(slip)
    p = write_story(slip, 'quick', why, root, {'quick_only': True, 'quick_only_reason': why,
                                                **({'quick_image': image} if image else {})})
    story = _load(p, {}) or {}
    ok = dispatch_image(slip['id'], image, slip.get('source') or '', now, run=run)
    row = quick_row(slip['id'], story, image, why + ('' if image else '; no official image found: text only'), now, root)
    return {'image': image, 'dispatched': ok, 'row': row}


def tray_sweep(now, root=ROOT, run=True):
    """Tray items still waiting with 1 h or less left (or past) go out as quick posts; never "expired"."""
    p = os.path.join(root, 'newsroom', 'tray.json')
    tray = _load(p, {}) or {}
    moved = []
    for it in tray.get('items') or []:
        if it.get('state') != 'waiting':
            continue
        f = _t(it.get('first_report_at'))
        if not f or hours_left(f, now) > QUICK_H:
            continue
        sid = it['id']
        story = _load(os.path.join(root, 'newsroom', 'stories', sid + '.json'), {}) or {}
        why = f'{MOVE["quick"]}: in the tray with {hours_left(f, now):.1f} h left and no roundup yet'
        ok = dispatch_image(sid, it.get('image'), it.get('source'), now, run=run)
        quick_row(sid, story, it.get('image') or '', why, now, root)
        it.update(state='moved_quick', moved_at=iso(now), note=why)
        moved.append((sid, ok))
    if moved:
        json.dump(tray, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return moved


# ------------------------------------------------------------------------------------------------ the replay
REPLAY = os.path.join(ROOT, 'ops', 'replay', 'agelane-fixture.json')


def replay(path=REPLAY, out=None):
    """The stories that ended "old" from 10 to 12 Dec (ops/replay/agelane-fixture.json): each walked from first seen in
    10-minute steps through the lanes, under the same rules the code applies: the duplicate station first (unchanged),
    "not picked up" when first seen after 24 h, a stills Reel at 6 h left when the door lets the slip be built and it
    has two or more official stills (one picture is not a Reel: the assets station, unchanged), the roundup tray at 3 h
    left, a quick post at 1 h left. The tray is carried by a roundup only when four or more items wait in it at once."""
    data = _load(path, {})
    cases = data.get('stories', [])
    plan = {}
    for c in cases:
        first, seen = _t(c['first_report_at']), _t(c['first_seen'])
        door = c.get('door', '')
        if door.startswith('duplicate'):
            plan[c['id']] = ('held by the duplicate station (overlap, unchanged)', seen, door)
            continue
        r = lane(first, seen, seen)
        if r['lane'] == 'not_picked_up':
            plan[c['id']] = ('not picked up', seen, r['reason'])
            continue
        buildable = not door.startswith('person')      # a stalled dispatch is sent again; a person story stops at the door
        t, got = seen, None
        while t <= first + dt.timedelta(hours=WINDOW_H + 1):
            r = lane(first, t, seen)
            if r['lane'] == 'stills' and buildable and c.get('official_stills', 0) >= 2:
                got = ('moved to stills', t, r['reason'] + f'; {c["official_stills"]} official stills from {c["stills_from"]}')
                break
            if r['lane'] == 'tray':
                got = ('moved to roundup', t, r['reason'] + ('' if c.get('image') else '; no official image found'))
                break
            if r['lane'] == 'quick':
                got = ('moved to quick', t, r['reason'] + ('' if c.get('image') else '; no official image: text only'))
                break
            t += dt.timedelta(minutes=10)
        plan[c['id']] = got
    # the tray: carried by a roundup when four or more items wait at once, else each goes out as a quick post at 1 h left
    trays = {k: v for k, v in plan.items() if v and v[0] == 'moved to roundup'}
    rows = []
    for c in cases:
        p = plan.get(c['id'])
        first = _t(c['first_report_at'])
        if p and p[0] == 'moved to roundup':
            t0, t1 = p[1], first + dt.timedelta(hours=WINDOW_H - QUICK_H)
            win = {k: (v[1], _t(next(x for x in cases if x['id'] == k)['first_report_at']) +
                       dt.timedelta(hours=WINDOW_H - QUICK_H)) for k, v in trays.items()}
            most, t = 0, t0
            while t < t1:                               # the most items waiting in the tray at one moment
                most = max(most, sum(1 for a, b in win.values() if a <= t < b))
                t += dt.timedelta(minutes=10)
            if most >= 4:
                p = ('moved to roundup (carried by a roundup)', t0, p[2] + f'; {most} items in the tray at once')
            else:
                p = ('moved to roundup, then moved to quick', t1, p[2] + f'; at most {most} item(s) in the tray at once, '
                     'under four: quick post at 1 h left' + ('' if c.get('image') else ', text only'))
        rows.append({'id': c['id'], 'title': c.get('title', ''), 'ended': 'old', 'now': p[0] if p else '?',
                     'at': iso(p[1]) if p else '', 'why': p[2] if p else '', 'door': c.get('door', ''),
                     'official_stills': c.get('official_stills', 0)})
    if out:
        os.makedirs(os.path.dirname(out), exist_ok=True)
        json.dump({'at': iso(dt.datetime.now(UTC)), 'rows': rows}, open(out, 'w', encoding='utf-8'), ensure_ascii=False,
                  indent=1)
    return rows


def merge_ledgers(tmp, sid, root=ROOT):
    """slip.yml's commit: this story's quick row and tray item merged into main's copies (never copied over them)."""
    q = os.path.join(tmp, 'ours-quickpost.jsonl')
    if os.path.exists(q):
        mine = [l for l in open(q, encoding='utf-8') if l.strip() and json.loads(l).get('story') == sid]
        if mine and not has_quick(sid, root):
            with open(os.path.join(root, 'newsroom', 'quickpost.jsonl'), 'a', encoding='utf-8') as f:
                f.write(mine[-1] if mine[-1].endswith('\n') else mine[-1] + '\n')
    t = os.path.join(tmp, 'ours-tray.json')
    if os.path.exists(t):
        item = next((i for i in (_load(t, {}) or {}).get('items') or [] if i.get('id') == sid), None)
        p = os.path.join(root, 'newsroom', 'tray.json')
        tray = _load(p, {}) or {}
        if item and not any(i.get('id') == sid for i in tray.setdefault('items', [])):
            tray['items'].append(item)
            json.dump(tray, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return 0


def main(argv):
    if argv[:1] == ['replay']:
        out = os.path.join(ROOT, 'ops', 'replay', 'results', 'agelane.json')
        rows = replay(out=out)
        for r in rows:
            print(f"{r['id'][:70]:70}  old -> {r['now']}  ({r['at']}) {r['why']}")
        left = [r for r in rows if r['now'] in ('old', '?')]
        print(f'{len(rows)} stories: {len(left)} unresolved, {sum(r["now"] == "not picked up" for r in rows)} not picked up '
              '(first seen after 24 h)')
        return 0
    if argv[:1] == ['merge'] and len(argv) >= 3:
        return merge_ledgers(argv[1], argv[2])
    if argv[:1] == ['lane'] and len(argv) >= 2:
        now = _t(argv[2]) if len(argv) > 2 else dt.datetime.now(UTC)
        print(json.dumps(lane(argv[1], now), ensure_ascii=False))
        return 0
    print(__doc__)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
