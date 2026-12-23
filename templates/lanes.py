#!/usr/bin/env python3
"""Lane split test (Mohammad via the advisor, 15 Dec 2026, one week): quick posts on X and Threads go out through
Buffer, posted by Production 2; Reels and Instagram Stories stay on Publer, posted by Production 1.

One ledger, newsroom/lanes.jsonl, one row per post sent or failed:
  {"at", "lane": "buffer" ("publer" rows before 15 Dec 2026 22:29 Dubai are history), "kind": "quick"|"reel"|"story", "story", "network", "result": "sent"|"failed",
   "reason", "by"}
Production 2 logs its Buffer rows. Every Publer submit Production 1 logs with `finalview.py submitted <story> <network>
--file F` writes its "publer" row here by itself (kind from the file's lane: cards/quick quick, cards/story story, else
reel); a failure is logged by hand with `lanes.py log publer <kind> <story> <network> failed "<Publer's reason>"`.

  python3 templates/lanes.py log <buffer|publer> <quick|reel|story> <story> <network> <sent|failed> ["reason"] [--by p1|p2]
  python3 templates/lanes.py count [YYYY-MM-DD]     # Dubai day; default today: the two audit lines
"""
import datetime as dt
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DUBAI = dt.timezone(dt.timedelta(hours=4))


def _path(root, name):
    return os.path.join(root, 'newsroom', name)


def _rows(path):
    out = []
    try:
        with open(path) as f:
            for line in f:
                try:
                    out.append(json.loads(line))
                except Exception:                      # noqa: BLE001
                    pass
    except FileNotFoundError:
        pass
    return out


def _day(at):
    try:
        t = dt.datetime.fromisoformat(str(at).replace('Z', '+00:00'))
    except Exception:                                  # noqa: BLE001
        return None
    if t.tzinfo is None:
        t = t.replace(tzinfo=dt.timezone.utc)
    return t.astimezone(DUBAI).date().isoformat()


def log(lane, kind, story, network, result, reason='', by='p1', root=ROOT):
    if lane not in ('buffer', 'publer') or kind not in ('quick', 'reel', 'story') or result not in ('sent', 'failed', 'withdrawn'):
        raise SystemExit('lanes: lane buffer|publer, kind quick|reel|story, result sent|failed|withdrawn')
    row = {'at': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'lane': lane, 'kind': kind,
           'story': story, 'network': network, 'result': result, 'reason': reason, 'by': by}
    with open(_path(root, 'lanes.jsonl'), 'a') as f:
        f.write(json.dumps(row, ensure_ascii=False) + '\n')
    return row


def count(day=None, root=ROOT):
    """Counts by form, whatever the tool: quick posts (Production 2) and Reels and Stories (Production 1). Since
    15 Dec 2026, 22:29 Dubai, Buffer is the only scheduler; rows with lane "publer" are history."""
    day = day or dt.datetime.now(DUBAI).date().isoformat()
    rows = [r for r in _rows(_path(root, 'lanes.jsonl')) if _day(r.get('at')) == day]
    last = {}                                       # "withdrawn" (15 Dec 2026, TGA viewers v1): a post scheduled and
    for r in rows:                                  # pulled to drafts before it went out is not counted as sent
        last[(r.get('lane'), r.get('kind'), r.get('story'), r.get('network'))] = r.get('result')
    rows = [r for r in rows if r.get('result') != 'withdrawn' and
            last.get((r.get('lane'), r.get('kind'), r.get('story'), r.get('network'))) != 'withdrawn']
    quick = [r for r in rows if r.get('kind') == 'quick' and r.get('by', 'p2') == 'p2' and r.get('lane') == 'buffer']
    handed = [r for r in rows if r.get('kind') == 'quick' and r.get('by') == 'p1']
    rs = [r for r in rows if r.get('kind') in ('reel', 'story') and r.get('lane') == 'buffer']
    old = [r for r in rows if r.get('kind') in ('reel', 'story') and r.get('lane') == 'publer']
    return {
        'day': day,
        'quick_sent': sum(r.get('result') == 'sent' for r in quick),
        'quick_failed': sum(r.get('result') == 'failed' for r in quick),
        'reels': sum(r.get('kind') == 'reel' and r.get('result') == 'sent' for r in rs),
        'stories': sum(r.get('kind') == 'story' and r.get('result') == 'sent' for r in rs),
        'rs_failed': sum(r.get('result') == 'failed' for r in rs),
        'handed_back': len(handed),
        'publer_history': sum(r.get('result') == 'sent' for r in old),
    }


def lines(day=None, root=ROOT):
    c = count(day, root)
    old = f"; before the switch, {c['publer_history']} through Publer (history)" if c['publer_history'] else ''
    return [f"quick posts through Buffer, Production 2 ({c['day']} Dubai): {c['quick_sent']} sent, {c['quick_failed']} failed"
            + (f"; {c['handed_back']} handed back and sent by Production 1" if c['handed_back'] else ''),
            f"Reels and Stories through Buffer, Production 1 ({c['day']} Dubai): {c['reels']} Reel posts and "
            f"{c['stories']} Stories sent, {c['rs_failed']} failed{old}"]


if __name__ == '__main__':
    a = sys.argv[1:]
    by = a[a.index('--by') + 1] if '--by' in a else 'p1'
    a = [x for i, x in enumerate(a) if x != '--by' and (i == 0 or a[i - 1] != '--by')]
    if a and a[0] == 'log' and len(a) >= 6:
        print(json.dumps(log(a[1], a[2], a[3], a[4], a[5], a[6] if len(a) > 6 else '', by), ensure_ascii=False))
    elif a and a[0] == 'count':
        print('\n'.join(lines(a[1] if len(a) > 1 else None)))
    else:
        print(__doc__)
