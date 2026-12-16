"""Summarise a shadow replay (kit shadow.py CSV + replay-index.json) and make contact sheets of the composed covers.
  python replay_report.py <run.csv> <replay-index.json> <work-dir> <out-dir>
"""
import collections
import csv
import json
import statistics
import sys
from pathlib import Path


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(q * (len(xs) - 1))))] if xs else None


def main(run_csv, index, work, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    rows = list(csv.DictReader(open(run_csv, encoding='utf-8-sig')))
    idx = {m['item']: m for m in json.loads(Path(index).read_text())['made']}
    by = lambda key: dict(collections.Counter((r.get(key) or '', r['verdict']) for r in rows).most_common())
    secs = [float(r['seconds']) for r in rows if r.get('seconds')]
    mem = [float(r['peak_mib']) for r in rows if r.get('peak_mib')]
    stage = collections.Counter((r['verdict'], r['stage'], (r['reason'] or '')[:40]) for r in rows)
    rep = {'stories': len(rows), 'verdicts': dict(collections.Counter(r['verdict'] for r in rows)),
           'by_layout': {f'{a}|{b}': c for (a, b), c in by('layout').items()},
           'attempts': dict(collections.Counter(r['attempts'] for r in rows)),
           'fit_sizes': dict(collections.Counter(r['fit_size'] for r in rows if r['fit_size'])),
           'top_reasons': [[*k, c] for k, c in stage.most_common(15)],
           'seconds_p50': pct(secs, .5), 'seconds_p95': pct(secs, .95), 'peak_mib_max': max(mem) if mem else None,
           'peak_mib_p95': pct(mem, .95)}
    (out / 'summary.json').write_text(json.dumps(rep, ensure_ascii=False, indent=1))
    print(json.dumps(rep, ensure_ascii=False, indent=1))
    # contact sheets of every composed cover that reached preflight, labelled by row number
    from PIL import Image, ImageDraw
    tiles = []
    for i, r in enumerate(rows):
        if r['stage'] not in ('preflight', 'release', 'delivery', 'delivery-probe'):
            continue
        p = Path(work) / r['item'] / f"preview-{r['attempts']}.png"
        if p.exists():
            tiles.append((i, r, p))
    W, H, cols = 216, 384, 8
    for s in range(0, len(tiles), 32):
        chunk = tiles[s:s + 32]
        sheet = Image.new('RGB', (cols * W, ((len(chunk) + cols - 1) // cols) * (H + 22)), 'white')
        d = ImageDraw.Draw(sheet)
        for k, (i, r, p) in enumerate(chunk):
            x, y = (k % cols) * W, (k // cols) * (H + 22)
            sheet.paste(Image.open(p).convert('RGB').resize((W, H)), (x, y + 22))
            d.text((x + 4, y + 4), f"#{i} {r['verdict'][:12]} {r['layout']}", fill='black')
        sheet.save(out / f'sheet-{s // 32:02d}.jpg', quality=82)
    (out / 'sheet-index.json').write_text(json.dumps([{'n': i, 'item': r['item'], 'verdict': r['verdict'],
        'layout': r['layout'], 'reason': r['reason'], 'game': idx.get(r['item'], {}).get('game'),
        'genre': idx.get(r['item'], {}).get('genre')} for i, r, p in tiles], ensure_ascii=False, indent=0))


if __name__ == '__main__':
    main(*sys.argv[1:5])
