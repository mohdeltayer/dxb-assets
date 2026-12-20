"""Story card samples (Mohammad, 20 Dec 2026): up to three supporting sentences. Renders each sample in
storycard-more-text.json to <out>/<name>.jpg; never posts, never commits."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import storycard as SC  # noqa: E402

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
bad = 0
for s in json.load(open(os.path.join(HERE, 'storycard-more-text.json'), encoding='utf-8')):
    p, info, problems = SC.build(s['image'], s['headline'], s['support'], s['label'], s['source'],
                                 os.path.join(out, s['name'] + '.jpg'))
    json.dump(info, open(os.path.join(out, s['name'] + '.json'), 'w'), ensure_ascii=False, indent=1, default=str)
    print(s['name'], 'OK' if p else 'NOT WRITTEN', info.get('support_px'), len(info.get('support') or []), problems)
    bad += bool(problems)
sys.exit(1 if bad else 0)
