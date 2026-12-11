#!/usr/bin/env python3
"""Step 1, freshness, before building (Mohammad, 8 Dec 2026). Time limit 2 minutes; it never stops, skips or delays a
story beyond that: anything not done in time is left as it was and the Reel builds.

- Every asset in the job is dated (newfootage.file_date: Steam upload stamp, a dated URL, the item's "published", the
  file's Last-Modified) and the dates are recorded in job["freshness"]["assets"].
- The game's latest release date is read (the job's "release_date", else Steam's store data for the game's app). When a
  video in the job is older than that release and a newer official trailer of the same Steam app exists, the newer one
  goes first (and the older ones leave the job when the server picks the shots itself).
- A DLC, update, edition or event story uses that item's own art first (the Fire Emblem case): when the job has no art of
  the item, the official image of the story's own pages (og:image, 1000 px wide or more) is added as the cover art.
- Picture ladder when the first choice is missing: the story's own art; the publisher's official post image; the game's
  newest general key art, with the caption saying so (job "art_general", caption line in CAPTION_NOTE); the game's logo
  over its own blurred art (the opener's designed cover). A Reel always goes out.

    python3 templates/freshness.py <job.json>        dry run: prints what it would record and change
"""
import concurrent.futures as cf
import datetime as dt
import io
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)

BUDGET = 120.0                   # seconds (Mohammad, 8 Dec 2026: 2 minutes)
MIN_ART_W = 1000
CAPTION_NOTE = 'الصورة: صورة رسمية عامة للعبة، لا من المحتوى الجديد.'
VIDEO = ('.mp4', '.mov', '.mkv', '.webm', '.m4v')
IMAGE = ('.jpg', '.jpeg', '.png', '.webp')


def _left(t0, budget):
    return budget - (time.time() - t0)


def _story(job):
    sid = job.get('story')
    p = os.path.join(ROOT, 'newsroom', 'stories', f'{sid}.json') if sid else None
    try:
        return json.load(open(p)) if p and os.path.exists(p) else {}
    except ValueError:
        return {}


def _steam_app(job):
    for it in job.get('footage') or []:
        if isinstance(it, dict) and it.get('steam'):
            return int(it['steam'])
    m = re.search(r'steam:(\d+)', json.dumps(job.get('footage_source') or ''))
    return int(m.group(1)) if m else None


def release_date(job, appid, timeout=8):
    if job.get('release_date'):
        try:
            return dt.date.fromisoformat(str(job['release_date'])[:10])
        except ValueError:
            pass
    if not appid:
        return None
    import newfootage as NF
    try:
        _h, body = NF._get(f'https://store.steampowered.com/api/appdetails?appids={appid}&cc=us&l=en&filters=release_date',
                           timeout=timeout)
        d = (next(iter(json.loads(body).values())).get('data') or {}).get('release_date') or {}
        return dt.datetime.strptime(d.get('date', ''), '%d %b, %Y').date() if d.get('date') else None
    except Exception:                                   # noqa: BLE001
        try:
            return dt.datetime.strptime(d.get('date', ''), '%b %d, %Y').date()
        except Exception:                               # noqa: BLE001
            return None


def run(job, upath=None, budget=BUDGET):
    """Records and fixes what it can inside `budget` seconds. Never raises; returns the report (also job["freshness"])."""
    t0 = time.time()
    rep = {'assets': [], 'latest_release': None, 'actions': [], 'secs': 0.0}
    try:
        import newfootage as NF
        items = [it for it in job.get('footage') or [] if isinstance(it, dict) and it.get('file')]
        ex = cf.ThreadPoolExecutor(6)
        futs = {ex.submit(NF.file_date, it): it for it in items}
        done, _ = cf.wait(futs, timeout=max(1.0, min(40.0, _left(t0, budget) - 5)))
        for f, it in futs.items():
            d, how = f.result() if f in done and not f.exception() else (None, 'not read in time')
            kind = ('keyart' if it.get('kind') == 'keyart' else 'video' if str(it['file']).lower().endswith(VIDEO)
                    else 'image')
            rep['assets'].append({'file': it['file'], 'kind': kind, 'date': d.isoformat() if d else None, 'how': how})
        ex.shutdown(wait=False, cancel_futures=True)
        appid = _steam_app(job)
        rel = release_date(job, appid, timeout=max(1, min(8, int(_left(t0, budget) - 2)))) if _left(t0, budget) > 5 else None
        rep['latest_release'] = rel.isoformat() if rel else None
        # a newer official trailer than the job's videos, when they are older than the game's latest release
        vids = [a for a in rep['assets'] if a['kind'] == 'video']
        old = [a for a in vids if a['date'] and rel and a['date'] < rel.isoformat()]
        if appid and old and _left(t0, budget) > 10:
            import footage as FT
            best = None
            for t in FT.steam_trailers(appid):
                d = NF._ts_in_path(t.get('hls') or '')
                if d and rel and d >= rel and (best is None or d > best[0]):
                    best = (d, t)
            used = {str(it.get('trailer') or '').strip() for it in items}
            if best and best[1]['name'] not in used:
                d, t = best
                slug = re.sub(r'[^a-z0-9]+', '-', t['name'].lower()).strip('-')[:40]
                new = {'file': f"{job.get('name', 'job')}-fresh-{slug}.mp4", 'steam': appid, 'trailer': t['name'],
                       'start': 0, 'seconds': 120, 'published': d.isoformat()}
                job['footage'] = [new] + list(job.get('footage') or [])
                rep['actions'].append(f'newer official trailer first: «{t["name"]}» ({d}); older than the release '
                                      f'({rel}): ' + ', '.join(a['file'] for a in old))
                if job.get('shots') in (None, 'auto') or job.get('shots_auto'):
                    keep = {a['file'] for a in old}
                    job['footage'] = [it for it in job['footage'] if it.get('file') not in keep]
                    # shots and the track follow onto the newer trailer: a shot left on a dropped file is never fetched
                    # (8 Dec 2026, PlayStation Wrap-Up: the render crashed on the missing launch trailer)
                    if isinstance(job.get('shots'), list):   # numeric starts: the automatic picks already ran,
                        moved = 0                              # spread over the new trailer's opening 30 s (the
                        out = []                               # frame check moves a shot off a bad moment)
                        for sh in job['shots']:
                            if isinstance(sh, list) and sh and sh[0] in keep:
                                out.append([new['file'], round(2.0 + (moved * 4.0) % 26.0, 2)] + list(sh[2:]))
                                moved += 1
                            else:
                                out.append(sh)
                        job['shots'] = out
                    if isinstance(job.get('track'), list) and job['track'] and job['track'][0] in keep:
                        job['track'] = [new['file'], 0.0]
                    rep['actions'].append('older videos left out (the server picks the shots)')
        # the item's own art first for a DLC, update, edition or event story
        import opener as OP
        kind_ = OP.art_subject(job)
        has_subject = any(isinstance(it, dict) and it.get('kind') == 'keyart' and it.get('subject')
                          for it in job.get('footage') or [])
        if kind_ and not has_subject and upath and _left(t0, budget) > 10:
            got = None
            for url, role, _name in NF._sources(job, _story(job)):
                if role not in ('primary', 'official'):   # never an outlet's own image (their banners carry their name)
                    continue
                if _left(t0, budget) < 8:
                    break
                for img in NF._og_images(url)[:2]:
                    try:
                        _h, data = NF._get(img, timeout=max(2, min(10, int(_left(t0, budget) - 3))))
                        from PIL import Image
                        im = Image.open(io.BytesIO(data))
                        if im.width < MIN_ART_W:
                            continue
                        f = f"{job.get('name', 'job')}-ownart.jpg"
                        im.convert('RGB').save(os.path.join(upath, f), quality=93)
                        got = {'file': f, 'url': img, 'kind': 'keyart', 'subject': True, 'from': url,
                               'credit': 'صورة رسمية من صفحة الخبر'}   # the url lets any later re-render fetch it
                        break
                    except Exception:                   # noqa: BLE001
                        continue
                if got:
                    break
            if got:
                job.setdefault('footage', []).insert(0, got)
                rep['actions'].append(f'{kind_} story: the item\'s own art from {got["from"]} ({got["file"]})')
            else:
                job['art_general'] = True
                rep['actions'].append(f'{kind_} story: no art of the item found in time; the game\'s newest general key '
                                      'art, the caption says so')
        if job.get('art_general'):
            rep['caption_note'] = CAPTION_NOTE
    except Exception as e:                              # noqa: BLE001  never a stop
        rep['error'] = f'{type(e).__name__}: {e}'[:300]
    rep['secs'] = round(time.time() - t0, 1)
    if rep['secs'] > budget:
        rep['over_budget'] = True
    job['freshness'] = rep
    print('FRESHNESS_JSON: ' + json.dumps(rep, ensure_ascii=False), flush=True)
    return rep


def caption(text, job_or_rep):
    """The Instagram caption with the general-art note before the source line, once (Mohammad, 8 Dec 2026)."""
    note = (job_or_rep.get('freshness') or job_or_rep).get('caption_note') if isinstance(job_or_rep, dict) else None
    sn = job_or_rep.get('assets_caption_note') if isinstance(job_or_rep, dict) else None
    if sn and text and sn not in text:          # the assets station's stand-in line (B8, 11 Dec 2026): before the
        m = re.search(r'\n\nالمصدر', text) or re.search(r'\n\n#', text)   # source line, else the hashtags
        text = text[:m.start()] + '\n\n' + sn + text[m.start():] if m else text + '\n\n' + sn
    if not note or not text or note in text:
        return text
    m = re.search(r'\n\nالمصدر', text)
    return text[:m.start()] + '\n\n' + note + text[m.start():] if m else text + '\n\n' + note


if __name__ == '__main__':
    j = json.load(open(sys.argv[1]))
    run(j, None)
