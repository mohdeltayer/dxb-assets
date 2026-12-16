"""One durable story record (cover kit v1.3, step 3): rebuild a story's whole timeline into kit newsroom.Ledger from the
records the newsroom already keeps (reference backfill; shadow only, nothing live writes here yet).

Sources per story: copy edit rounds (newsroom/copyedit/<story>.json, each reader named), every render
(templates/assets/render-times.json, with the job's rerender reason for each render after the first), the final file
station, the final viewing rounds with each MP4's SHA-256 (newsroom/finalview/<story>.json), every submit with its
approval, every publish check. One timeline per story across revisions; the ledger's own rule refuses a non-first
attempt without a reason.
  python ledger_import.py <dxb-assets checkout> <story id> <job name> <ledger.sqlite>
"""
import json
import sys
from datetime import datetime
from pathlib import Path

KIT = Path(__file__).resolve().parents[1] / 'kit'
sys.path.insert(0, str(KIT))
from newsroom import Ledger  # noqa: E402


def ts(s):
    return datetime.fromisoformat(s.replace('Z', '+00:00')).timestamp()


def rows(path, story):
    p = Path(path)
    if not p.exists():
        return []
    out = []
    for line in p.read_text().splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get('story') == story:
            out.append(r)
    return out


def build(repo, story, job, db, generator='p1-session'):
    repo = Path(repo)
    ev = []
    ce = json.loads((repo / f'newsroom/copyedit/{story}.json').read_text())
    appr = (ce.get('approval') or {}).get('at')
    for i, r in enumerate(ce.get('rounds', [])):
        ok = r['at'] == appr
        ev.append((r['at'], 'r1', 'copy_fact', 'PASS' if ok else 'BLOCK', r.get('by') or 'unknown', i,
                   'approved ' + ce['approval']['id'] if ok else 'sent back', {}))
    j = json.loads((repo / f'jobs/done/{job}.json').read_text())
    fv = json.loads((repo / f'newsroom/finalview/{story}.json').read_text())
    renders = [e for e in json.loads((repo / 'templates/assets/render-times.json').read_text())
               if str(e.get('name', '')).startswith(job + '-reel-v')]
    fv_rounds = [r for r in fv.get('rounds', []) if '-reel-' in str(r.get('file'))]
    for n, e in enumerate(sorted(renders, key=lambda e: e['name'])):
        v = e['name'].rsplit('-v', 1)[1].split('.')[0]
        prev = [r for r in fv_rounds if r['file'].endswith(f'-reel-v{int(v) - 1}.mp4')]
        reason = 'first render' if n == 0 else (
            ('previous final viewing: ' + '; '.join(f['kind'] for f in prev[-1].get('faults', []))) if prev and prev[-1].get('faults')
            else (j.get('rerender') or {}).get('reason', 'render ' + v))
        ev.append((e.get('queued_at', e['at']) + ':00Z'.replace('::', ':') if len(e.get('queued_at', '')) == 17 else e['at'],
                   'r1', 'render', 'PASS', generator, n, reason, {'file': e['name'], 'lane': e.get('lane'), 'secs': e.get('total')}))
    for r in rows(repo / 'newsroom/stations/final.jsonl', story):
        ev.append((r['at'], 'r1', 'final_file', 'PASS' if r['result'] == 'pass' else 'BLOCK', 'server', 0,
                   '' if r['result'] == 'pass' else r.get('what', ''), {'what': r.get('what')}))
    for i, r in enumerate(fv_rounds):
        ok = not r.get('faults')
        ev.append((r['at'], 'r1', 'final_view', 'PASS' if ok else 'BLOCK', r.get('by') or 'unknown', i,
                   '' if ok and i == 0 else ('approved' if ok else '; '.join(f['kind'] for f in r['faults'])),
                   {'mp4': r.get('sha'), 'file': r.get('file')}))
    for r in rows(repo / 'newsroom/submits.jsonl', story):
        if ',' in r['network']:
            continue
        ev.append((r['at'], 'r1', 'submit', 'PASS', generator, 0, '', {'network': r['network'], 'approval': r['approval']}))
    for r in rows(repo / 'newsroom/stations/publish_check.jsonl', story):
        ev.append((r['at'], 'r1', 'publish_check', 'PASS' if r['result'] == 'pass' else 'BLOCK', generator, 0,
                   '' if r['result'] == 'pass' else r.get('what', ''), {'what': r.get('what')}))
    ev.sort(key=lambda e: e[0])
    led = Ledger(db)
    for at, rev, st, verdict, actor, n, reason, det in ev:
        led.event(story, rev, st, verdict, actor, n, reason, at=at, **det)
    return led.story(story)


if __name__ == '__main__':
    tl = build(*sys.argv[1:5])
    for e in tl['events']:
        print(f"{e['details'].get('at', '')[:16]:16} {e['station']:13} {e['verdict']:5} #{e['attempt']} {e['actor'][:28]:28} {e['reason'][:70]}"
              + (f"  mp4 {e['details']['mp4'][:12]}" if e['details'].get('mp4') else ''))
