import json, os, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, '..', '..', 'templates'))
import bundlecard as B
bad = 0
for c in json.load(open(os.path.join(H, 'cards.json'), encoding='utf-8')):
    i, p = B.build(c, os.path.join(sys.argv[1], c['name'] + '.jpg')); bad += bool(p)
    print('CARD', c['name'], i.get('headline_px'), i.get('fact_px'), i.get('maker_px'), i.get('maker'), p)
sys.exit(1 if bad else 0)
