"""Font comparison for the shadow run (cover kit v1.3, step 6). Prints numbers only, never font bytes or names of files
outside the repo.
  python fontreport.py badges <noto.json> <dubai.json>   # kit fit.py --badges outputs side by side
  python fontreport.py hooks <font>                       # cover_hook first-try fit over jobs/done, font vs Noto
"""
import collections
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def badges(noto, dubai):
    n, d = (json.loads(Path(p).read_text()) for p in (noto, dubai))
    print(json.dumps({'noto': n.get('status'), 'dubai': d.get('status'), 'dubai_error': d.get('error')}, ensure_ascii=False))
    for k in (n.get('badges') or {}):
        print(json.dumps({'chip': k, 'noto': n['badges'][k], 'dubai': (d.get('badges') or {}).get(k)}, ensure_ascii=False))


def hooks(font_path):
    import coverhook
    from fit import Type
    fonts = {'noto': Type(), 'dubai': Type(font_path)}
    repo = HERE.parents[1]
    res = {k: collections.Counter() for k in fonts}
    sizes = {k: collections.Counter() for k in fonts}
    both = collections.Counter()
    n = 0
    for p in sorted((repo / 'jobs/done').glob('*.json')):
        try:
            j = json.loads(p.read_text())
        except ValueError:
            continue
        if not isinstance(j, dict):
            continue
        n += 1
        st = {}
        for k, f in fonts.items():
            r = coverhook.run(j, f)
            st[k] = r['status']
            res[k][r['status'] if r['status'] == 'PASS' else 'BLOCK ' + str(r.get('reason'))[:40]] += 1
            if r['status'] == 'PASS':
                sizes[k][r['fitSize']] += 1
        both[(st['noto'], st['dubai'])] += 1
    out = {'jobs': n}
    for k in fonts:
        out[k] = {'first_try_pass': res[k]['PASS'], 'rate': round(res[k]['PASS'] / max(n, 1), 3),
                  'outcomes': dict(res[k].most_common()), 'sizes': dict(sorted(sizes[k].items(), reverse=True))}
    out['noto_vs_dubai'] = {f'{a}/{b}': c for (a, b), c in both.items()}
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    {'badges': lambda: badges(*sys.argv[2:4]), 'hooks': lambda: hooks(sys.argv[2])}[sys.argv[1]]()
