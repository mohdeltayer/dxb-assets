"""Two days in shadow beside the live Reels (cover kit v1.3, 17 Dec 2026 order, step 6). Run from a session, never on
main: for each Reel rendered on main since the last pass, the kit's checks run on its live cover (live.render_check:
A dark, empty or cut; C the hook fitted before art) and the row goes to coverkit/shadow/<day>.jsonl on the branch. The
story also joins coverkit/shadow/items-<day>.txt so the shadow workflow makes the kit's own cover for it (Dubai Bold)
and the independent viewer judges the live cover and the kit's side by side. Nothing is posted, rendered or changed.

  python3 shadow_live.py collect <main checkout> --since <ISO>     the finished jobs on main since then (name, out)
  python3 shadow_live.py check <job.json> <reel.mp4> [--day YYYY-MM-DD]
"""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SHADOW = HERE.parent / 'shadow'
sys.path.insert(0, str(HERE))


def collect(main_root, since):
    t0 = time.mktime(time.strptime(since[:19], '%Y-%m-%dT%H:%M:%S')) - time.timezone
    out = []
    for p in sorted(Path(main_root, 'jobs', 'done').glob('*.json')):
        if p.stat().st_mtime < t0:
            continue
        try:
            j = json.loads(p.read_text())
        except ValueError:
            continue
        if isinstance(j, dict) and j.get('out') and not j.get('cover_only'):
            out.append({'job': p.stem, 'out': j['out'], 'game': j.get('game')})
    return out


def check(job_path, reel, day=None):
    import live
    job = json.loads(Path(job_path).read_text())
    day = day or time.strftime('%Y-%m-%d', time.gmtime())
    SHADOW.mkdir(exist_ok=True)
    live.mode = lambda root=None: 'shadow'      # the kit runs in shadow whatever main says: a record only
    rec = live.render_check(job, reel, HERE.parents[1])
    row = {'day': day, 'job': Path(job_path).stem, 'game': job.get('game'), **(rec or {})}
    with open(SHADOW / f'{day}.jsonl', 'a') as f:
        f.write(json.dumps(row, ensure_ascii=False) + '\n')
    items = SHADOW / f'items-{day}.txt'
    base = Path(job_path).stem
    base = base.rsplit('-v', 1)[0] if base.rsplit('-v', 1)[-1].isdigit() else base
    have = set(items.read_text().split()) if items.exists() else set()
    if base not in have:
        with open(items, 'a') as f:
            f.write(base + '\n')
    return row


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['collect']:
        print(json.dumps(collect(a[1], a[a.index('--since') + 1]), ensure_ascii=False, indent=1))
    elif a[:1] == ['check']:
        day = a[a.index('--day') + 1] if '--day' in a else None
        print(json.dumps(check(a[1], a[2], day), ensure_ascii=False))
    else:
        print(__doc__)
