#!/usr/bin/env python3
"""Lane split test (Mohammad via the advisor, 15 Dec 2026, one week): quick posts on X and Threads go out through
Buffer, posted by Production 2; Reels and Instagram Stories stay on Publer, posted by Production 1.

One ledger, newsroom/lanes.jsonl, one row per post sent or failed:
  {"at", "lane": "buffer"|"publer", "kind": "quick"|"reel"|"story", "story", "network", "result": "sent"|"failed",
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
    if lane not in ('buffer', 'publer') or kind not in ('quick', 'reel', 'story') or result not in ('sent', 'failed'):
        raise SystemExit('lanes: lane buffer|publer, kind quick|reel|story, result sent|failed')
    row = {'at': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'lane': lane, 'kind': kind,
           'story': story, 'network': network, 'result': result, 'reason': reason, 'by': by}
    with open(_path(root, 'lanes.jsonl'), 'a') as f:
        f.write(json.dumps(row, ensure_ascii=False) + '\n')
    return row


def count(day=None, root=ROOT):
    day = day or dt.datetime.now(DUBAI).date().isoformat()
    rows = [r for r in _rows(_path(root, 'lanes.jsonl')) if _day(r.get('at')) == day]
    buf = [r for r in rows if r.get('lane') == 'buffer']
    pub = [r for r in rows if r.get('lane') == 'publer' and r.get('kind') in ('reel', 'story')]
    handed = [r for r in rows if r.get('lane') == 'publer' and r.get('kind') == 'quick']
    return {
        'day': day,
        'buffer_sent': sum(r.get('result') == 'sent' for r in buf),
        'buffer_failed': sum(r.get('result') == 'failed' for r in buf),
        'publer_reels': sum(r.get('kind') == 'reel' and r.get('result') == 'sent' for r in pub),
        'publer_stories': sum(r.get('kind') == 'story' and r.get('result') == 'sent' for r in pub),
        'publer_failed': sum(r.get('result') == 'failed' for r in pub),
        'handed_back': len(handed),
    }


def lines(day=None, root=ROOT):
    c = count(day, root)
    return [f"quick posts through Buffer ({c['day']} Dubai): {c['buffer_sent']} sent, {c['buffer_failed']} failed"
            + (f"; {c['handed_back']} handed back and sent through Publer" if c['handed_back'] else ''),
            f"Reels and Stories through Publer ({c['day']} Dubai): {c['publer_reels']} Reel posts and "
            f"{c['publer_stories']} Stories sent, {c['publer_failed']} failed"]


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
