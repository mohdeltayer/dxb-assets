"""Cover candidates (replay 16, Mohammad's order of 22 Dec 2026): every official still a game has, gathered wide, so a
viewer can choose by eye. The server proposes; it never decides. Sources, all official and none needing a key:

  background   Steam points-shop profile backgrounds: 1920x1200 character paintings, no logo (never used before replay 16)
  hero         Steam library hero (logo kept as a separate layer by the store)
  pagebg       the store page's own background, raw
  capsule      the portrait capsule (often carries the logo: crop away from it)
  still        the job's own official stills and the kept key art
  shot         every store screenshot
  desc         pictures inside the store description
  frame        trailer frames, only for a story whose stills gave nothing (stage 2)

gather(game, job, folder) -> [{'id', 'kind', 'src', 't', 'w', 'h', 'file', 'faces', 'persons', 'luma'}]
"""
import hashlib
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
for p in (str(HERE), str(REPO / 'templates')):
    if p not in sys.path:
        sys.path.insert(0, p)
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) dxb-coverkit-shadow'}
ITEM = 'https://cdn.akamai.steamstatic.com/steamcommunity/public/images/items/{app}/{f}'
STORE = 'https://shared.akamai.steamstatic.com/store_item_assets/'


def get(url, timeout=25):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout).read()


def getj(url):
    for _ in range(3):
        try:
            return json.loads(get(url))
        except Exception:   # noqa: BLE001
            import time
            time.sleep(2)
    return {}


def steam_sources(app):
    out = []
    q = json.dumps({'ids': [{'appid': int(app)}], 'context': {'language': 'english', 'country_code': 'US'},
                    'data_request': {'include_assets': True}})
    try:
        a = getj('https://api.steampowered.com/IStoreBrowseService/GetItems/v1/?' +
                 urllib.parse.urlencode({'input_json': q}))['response']['store_items'][0].get('assets') or {}
    except Exception:   # noqa: BLE001
        a = {}
    fmt = a.get('asset_url_format')
    if fmt:
        for keys, kind in ((('library_hero_2x', 'library_hero'), 'hero'), (('raw_page_background',), 'pagebg'),
                           (('library_capsule_2x', 'library_capsule'), 'capsule'), (('hero_capsule_2x',), 'capsule')):
            k = next((k for k in keys if a.get(k)), None)
            if k:
                out.append((STORE + fmt.replace('${FILENAME}', a[k]), kind))
    d = getj(f'https://api.steampowered.com/ILoyaltyRewardsService/QueryRewardItems/v1/?appids%5B0%5D={app}&count=100')
    for x in (d.get('response') or {}).get('definitions') or []:
        c = x.get('community_item_data') or {}
        if x.get('community_item_class') == 3 and str(c.get('item_image_large', '')).endswith('.jpg'):
            out.append((ITEM.format(app=app, f=c['item_image_large']), 'background'))
    d = (getj(f'https://store.steampowered.com/api/appdetails?appids={app}&l=english').get(str(app)) or {}).get('data') or {}
    out += [(x['path_full'], 'shot') for x in d.get('screenshots') or []]
    for u in dict.fromkeys(re.findall(r'src="([^"]+)"', d.get('detailed_description') or '')):
        if re.search(r'\.(jpg|jpeg|png|webp)', u.split('?')[0]):
            out.append((u, 'desc'))
    return out


def measure(im):
    """Hints only, to order the thumbnails: they never refuse a picture."""
    import aim
    import subjects
    from PIL import ImageStat
    fs = [[round(v) for v in f['box']] for f in aim.source_faces(im)]
    ps = [[round(v) for v in d['box']] for d in subjects.detect(im) if d['cls'] == 'person']
    return fs, ps, round(ImageStat.Stat(im.convert('L').resize((64, 64))).mean[0])


def gather(srcs, folder):
    import aim
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    out, seen = [], []
    from PIL import Image
    for src, kind in srcs:
        try:
            f = folder / (hashlib.md5(str(src).encode()).hexdigest()[:12] + '.jpg')
            im = Image.open(f).convert('RGB') if f.exists() else aim.load(src)
            if aim.cover_scale(im) > 2.75 or im.width < 500:
                continue
            h = list(im.convert('L').resize((12, 12)).getdata())
            if any(sum(abs(a - b) for a, b in zip(h, o)) / 144 < 5 for o in seen):
                continue
            seen.append(h)
            if not f.exists():
                im.save(f, quality=93)
            fs, ps, lu = measure(im)
            out.append({'id': len(out), 'kind': kind, 'src': str(src), 'w': im.width, 'h': im.height, 'file': str(f),
                        'faces': fs, 'persons': ps, 'luma': lu})
        except Exception as e:   # noqa: BLE001
            print('  skip', kind, type(e).__name__, str(src)[:90], flush=True)
    return out
