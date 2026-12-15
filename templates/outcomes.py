"""Daily outcome count (Mohammad, 13 Dec 2026, "Stop the drops", item 2).

Every story that came in on a day (UTC, by its first sighting in newsroom/slipwatch.json, the slip lane's door) gets one
outcome: reel (a Reel scheduled or published, newsroom/serverpost.jsonl), quick (a quick post, newsroom/quickpost.jsonl),
tray (newsroom/tray.json), a hard stop by name (wrong_fact, graphic, unreadable, broken_video, from the slipwatch note or
the tray file), waiting (still on the line, not yet decided), or else (dropped or expired for any other reason). "else"
should be zero: every one is listed with its reason.

    python3 templates/outcomes.py 3            # the last three UTC days, a table and the "else" list
    python3 templates/outcomes.py 3 --json     # the same as JSON (dashboard and morning digest)
"""
import datetime as dt
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HARD = ('wrong_fact', 'graphic', 'unreadable', 'broken_video')


def _jsonl(path):
    out = []
    try:
        for line in open(path, encoding='utf-8'):
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    except OSError:
        pass
    return out


def _load(path, default):
    try:
        return json.load(open(path, encoding='utf-8'))
    except (OSError, ValueError):
        return default


def _reason(note):
    m = re.search(r"'reason':\s*'(\w+)'", str(note)) or re.match(r'\s*(\w+)\s*:', str(note))
    return m.group(1) if m else 'other'


def count(days=3, root=ROOT, today=None):
    today = today or dt.datetime.now(dt.timezone.utc).date()
    want = [(today - dt.timedelta(days=i)).isoformat() for i in range(days - 1, -1, -1)]
    sw = _load(os.path.join(root, 'newsroom', 'slipwatch.json'), {})
    reels = set()
    for r in _jsonl(os.path.join(root, 'newsroom', 'serverpost.jsonl')):
        if r.get('state') in ('scheduled', 'published'):
            reels |= {r.get('story'), r.get('base'), re.sub(r'^\d{4}-\d\d-\d\d-', '', str(r.get('story') or ''))}
    quick = {r.get('story') for r in _jsonl(os.path.join(root, 'newsroom', 'quickpost.jsonl'))
             if r.get('state') in ('scheduled', 'published')}
    tray = _load(os.path.join(root, 'newsroom', 'tray.json'), {}).get('items') or []
    tray_ids = {t.get('id'): t for t in tray}
    done = {os.path.splitext(f)[0] for f in os.listdir(os.path.join(root, 'jobs', 'done'))} \
        if os.path.isdir(os.path.join(root, 'jobs', 'done')) else set()
    norm = lambda x: re.sub(r'[^a-z0-9]', '', str(x or '').lower())
    rgames = set()                         # games carried in a roundup Reel (the tray's output; the 11 Dec Game Awards
    for f in sorted(done):                 # roundups took most of that night's reveals)
        if 'roundup' in f:
            j = _load(os.path.join(root, 'jobs', 'done', f + '.json'), {})
            rgames |= {norm(x.get('game')) for x in j.get('footage') or [] if isinstance(x, dict) and x.get('game')}
    rgames.discard('')
    rows = {d: {'in': 0, 'reel': 0, 'quick': 0, 'tray': 0, 'hard': {}, 'waiting': 0, 'unrecorded': 0, 'else': 0}
            for d in want}
    other = []
    for sid, v in sw.items():
        if not isinstance(v, dict):
            continue
        d = str(v.get('first_seen') or '')[:10]
        if d not in rows:
            continue
        r = rows[d]
        r['in'] += 1
        why = _reason(v.get('note')) if v.get('state') in ('dropped', 'expired') else None
        if sid in reels or re.sub(r'^\d{4}-\d\d-\d\d-', '', sid) in reels or v.get('job_name') in reels:
            r['reel'] += 1
        elif sid in quick or v.get('state') == 'quick_only' and sid in quick:
            r['quick'] += 1
        elif sid in tray_ids or (v.get('state') == 'built' and not why and any(
                g and g in rgames for g in [norm(_load(os.path.join(root, 'newsroom', 'stories', sid + '.json'), {}).get('game'))])):
            r['tray'] += 1
        elif why in HARD:
            r['hard'][why] = r['hard'].get(why, 0) + 1
        elif v.get('state') == 'built' and not why and re.sub(r'^\d{4}-\d\d-\d\d-', '', sid) in done:
            r['unrecorded'] += 1               # rendered; its schedule is not in serverpost.jsonl (a connector submit
        elif v.get('state') in ('built', 'line', 'dispatched', 'quick_only') and not why:   # left unrecorded): Publer decides
            r['waiting' if d == want[-1] else 'else'] += 1
            if d != want[-1]:
                other.append({'day': d, 'story': sid, 'reason': 'built, never scheduled' if v.get('state') == 'built'
                              else f'{v.get("state")}, never finished', 'note': str(v.get('note') or '')[:140]})
        else:
            r['else'] += 1
            other.append({'day': d, 'story': sid, 'reason': why or str(v.get('state')), 'note': str(v.get('note') or '')[:140]})
    return {'days': rows, 'else': other}


def table(res):
    out = ['day (UTC)    in  reel  quick  tray  hard stops  waiting  rendered, no record  else']
    for d, r in res['days'].items():
        hs = ', '.join(f'{k} {n}' for k, n in r['hard'].items()) or '0'
        out.append(f"{d}  {r['in']:4d}  {r['reel']:4d}  {r['quick']:5d}  {r['tray']:4d}  {hs:>10}  {r['waiting']:7d}  {r['unrecorded']:19d}  {r['else']:4d}")
    return '\n'.join(out)


if __name__ == '__main__':
    n = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 3
    res = count(n)
    if '--json' in sys.argv:
        print(json.dumps(res, ensure_ascii=False, indent=1))
    else:
        print(table(res))
        try:                                           # the daily desk audit line (15 Dec 2026): target zero
            import storyrecords as SR
            print(SR.audit_line())
        except Exception as e:                         # noqa: BLE001
            print(f'stale records: not read ({e})')
        try:                                           # lane split test (15 Dec 2026): Buffer quick, Publer Reels and Stories
            import lanes as LN
            print('\n'.join(LN.lines()))
        except Exception as e:                         # noqa: BLE001
            print(f'lanes: not read ({e})')
        for o in res['else']:
            print(f"else {o['day']} {o['story']}: {o['reason']}: {o['note']}")
