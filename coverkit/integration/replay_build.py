"""Build the shadow replay input (cover kit v1.3, step 9): one sidecar and one clean full-size plate per historical story.

Plates are rebuilt from each story's official art, never from a finished Reel: the game's kept key art
(templates/assets/game-art.json), else its Steam library art (portrait capsule, then hero), cropped to 1080 x 1920 with
the existing cropper (templates/opener.fill_crop) at the kept focus. The cover lines are the story's own approved cover
text through the cover_hook step (coverhook.py, first try). The layout comes from the kit's own detector on the plate:
YuNet faces scored >= .80 and >= 64 px: none -> scene, one -> solo, two or more -> duo. Corrections, in the kit's order,
are only pre-approved variants: 1 the same art re-aimed, 2 the game's other official art, 3 the story's approved
shorter hook (hook_short) or, without one, the scene layout. The real play mark (templates/digi-mark.jpg) is the logo.
No post is made and nothing is scheduled.

Blocker A (16 Dec 2026, 20:06 Dubai order): with PLATES=aim (the default from this commit) the plate is built by
aim.py instead: the subject aimed into the kit's own boxes, printed text kept out of the picture, logo-free sources first
(Steam hero, the job's official stills and kept art, frames of the game's own Steam trailers, Steam screenshots, the
portrait capsule last). Its layout comes from the builder (the kit's faces confirmed on the plate), and correction 1 is
the builder's next-best plate from another source. PLATES=fill keeps the 16 Dec plates for comparison.
"""
import io
import json
import shutil
import sys
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / 'templates'))
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import os  # noqa: E402
import aim  # noqa: E402
import choose  # noqa: E402
import coverhook  # noqa: E402
from fit import Type  # noqa: E402

BADGES = json.loads((REPO / 'coverkit/kit/channel-badges.json').read_text())
CHIP = {'موعد الإصدار': 'جديد', 'فعالية': 'جديد', 'رأي': 'تقرير', None: 'جديد'}


def fetch(url, timeout=20):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    return urllib.request.urlopen(req, timeout=timeout).read()


IMG = ('.jpg', '.jpeg', '.png', '.webp')


def job_images(j):
    """Official stills already in the job (footage items and story_image), in the job's own order."""
    out = []
    for it in (j.get('footage') or []):
        u = it.get('url') if isinstance(it, dict) else None
        if isinstance(u, str) and u.lower().split('?')[0].endswith(IMG) and 'steamstatic' not in u:
            out.append((u, 0.5))
    if isinstance(j.get('story_image'), str):
        out.insert(0, (j['story_image'], 0.5))
    return out


def art_urls(game, keep, j=None):
    out = []
    for e in keep.get(game.strip().lower(), []):
        if e.get('kind') in ('keyart', 'cover', 'story') and e.get('url', '').lower().split('?')[0].endswith(('.jpg', '.jpeg', '.png', '.webp')):
            out.append((e['url'], e.get('focus') if isinstance(e.get('focus'), (int, float)) else 0.5))
    for u in job_images(j or {}):
        if len(out) >= 2:
            break
        if u[0] not in [x for x, _ in out]:
            out.append(u)
    if len(out) < 2:
        import opener
        app = opener.steam_app(game)
        if app:
            a = opener.steam_art(app)
            for k in ('portrait', 'hero'):
                if a.get(k) and a[k] not in [u for u, _ in out]:
                    out.append((a[k], 0.5))
    return out


def steam_name_ok(app, game, j=None):
    """The wrong-game check on a picture's source: the Steam app's store name must be the job's game or one of its
    aliases (templates/exactgame.name_match), or its base game for a DLC or edition story. Unreadable: kept."""
    import exactgame as EG
    try:
        u = f'https://store.steampowered.com/api/appdetails?appids={int(app)}&filters=basic'
        name = ((json.loads(fetch(u, 15))[str(int(app))].get('data') or {}).get('name')) or ''
    except Exception:   # noqa: BLE001
        return True
    al = list((j or {}).get('game_aliases') or []) + [x for x in [(j or {}).get('game_short')] if x]
    return EG.name_match(name, game, al) or EG.base_of(name, game, al)


def logo_urls(app):
    """Every logo address the store lists for the app (hashed paths first), then the old fixed ones."""
    import framepick as FP
    out = []
    try:
        out = list(FP.steam_assets(app).get('logo') or [])
    except Exception:   # noqa: BLE001
        pass
    for u in (f'https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/{app}/logo_2x.png',
              f'https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/{app}/logo.png'):
        if u not in out:
            out.append(u)
    try:                                         # a new app with no logo file: its official header art, shown whole
        out += [u for u in (FP.steam_assets(app).get('header') or []) if u not in out]
    except Exception:   # noqa: BLE001
        pass
    return out


def aim_sources(game, keep, j, frames_dir):
    """Logo-free first: Steam hero, the job's official stills and kept art, trailer frames, screenshots, portrait last."""
    import opener
    app = None
    try:
        app = opener.steam_app(game)
    except Exception:   # noqa: BLE001
        pass
    if app and not steam_name_ok(app, game, j):
        app = None                               # wrong game: the store's own name is not this game
    a = opener.steam_art(app) if app else {}
    srcs = [(a['hero'], 'steam hero')] if a.get('hero') else []
    srcs += [(u, 'official still') for u, _ in art_urls(game, keep, j) if 'steamstatic' not in u]
    vids = []
    for it in (j.get('footage') or []):        # the job's own official trailer files (the footage the Reel was cut from)
        if not isinstance(it, dict) or it.get('kind') in ('voice',):
            continue
        u = it.get('url') if isinstance(it.get('url'), str) else None
        if not u and isinstance(it.get('repo'), str) and it['repo'].endswith('.mp4'):
            u = 'https://raw.githubusercontent.com/mohdeltayer/dxb-assets/main/' + it['repo']
        if u and u.lower().split('?')[0].endswith(('.mp4', '.m3u8', '.mov', '.webm')) and 'youtube' not in u:
            vids.append(u)
    for k, u in enumerate(dict.fromkeys(vids).keys()):
        if k >= 2:
            break
        srcs += [(f, 'job trailer frame') for f in aim.video_frames(u, Path(frames_dir) / 'job', f'{Path(str(u)).stem[:40]}-{k}', n=8)]
    if app:
        srcs += [(u, 'steam screenshot') for u in aim.steam_shots(app, 10)]   # screenshots pass the viewer most (22 of 32)
        srcs += [(f, 'steam trailer frame') for f in aim.trailer_frames(app, Path(frames_dir) / str(app), movies=2, n=16, game=game)]
    if a.get('portrait'):
        srcs.append((a['portrait'], 'steam portrait'))
    return srcs, app


def chosen_plate(c, out):
    """Replay 16 (Mohammad, 20 and 22 Dec 2026): the picture and the crop a viewer chose by eye (choose.py), never a
    detector's box. A trailer frame is taken again from the same official video at the same second."""
    src = c['src']
    if c.get('t') is not None:
        src = str(choose.frame(c['src'], c['t'], Path(str(out) + '.frame.png')))
    im = aim.load(src)
    p, s = choose.plate(im, c)
    p.save(out)
    return {'src': c['src'], 'source': 'chosen by eye: ' + str(c.get('kind')), 'layout': 'scene', 'scale': round(s, 3),
            'confidence': None, 'head_box': choose.head_box(im, c), **({'t': c['t']} if c.get('t') is not None else {})}


def make_logo(app, game, j, out, why):
    """The logo cover from the first store address that works, else None; reasons are added to `why`."""
    other_title = False
    for lu in (logo_urls(app) if app else []):
        if other_title and 'header' in lu:       # the app's logo names another title: its header art carries the same name
            why.append('header skipped (logo names another title)')
            continue
        try:                                     # a 404 at one address is the next address, never the end
            return aim.logo_cover(lu, out, game,
                                  list(j.get('game_aliases') or []) + [x for x in [j.get('game_short')] if x])
        except Exception as le:   # noqa: BLE001
            why.append(type(le).__name__)
            other_title = other_title or 'another title' in str(le)
    return None


def plate(url, focus, out):
    from PIL import Image, ImageOps
    import opener
    im = ImageOps.exif_transpose(Image.open(io.BytesIO(fetch(url)))).convert('RGB')
    if im.width < 300 or im.height < 300:
        raise ValueError('art too small')
    crop, k = opener.fill_crop(im, min(max(float(focus), 0.0), 1.0), 1080, 1920)
    crop.save(out)
    return {'src_w': im.width, 'src_h': im.height, 'scale': round(k, 3)}


def faces(png, net):
    import cv2 as cv
    img = cv.resize(cv.imread(str(png)), (900, 1600))
    net.setInputSize((900, 1600))
    _, f = net.detect(img)
    n = 0
    for r in (f if f is not None else []):
        if r[-1] >= 0.80 and r[2] * 1080 / 900 >= 64 and r[3] * 1920 / 1600 >= 64:
            n += 1
    return n


def build(outdir, limit=300):
    import cv2 as cv
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    shutil.copy(REPO / 'templates/digi-mark.jpg', outdir / 'mark.jpg')
    keep = json.loads((REPO / 'templates/assets/game-art.json').read_text())
    net = cv.FaceDetectorYN.create(str(REPO / 'coverkit/kit/yunet.onnx'), '', (900, 1600), 0.6)
    import os
    cover_font = os.environ.get('COVER_FONT')   # the licensed face on the runner (read-only temp file), else bundled Noto
    font = Type(cover_font) if cover_font else Type()
    jobs = []
    for p in (REPO / 'jobs/done').glob('*.json'):
        try:
            j = json.loads(p.read_text())
        except ValueError:
            continue
        if isinstance(j, dict) and (j.get('game') or '').strip():
            jobs.append((p.stat().st_mtime, p, j))
    jobs.sort(key=lambda t: t[0], reverse=True)
    seen, made, skipped = set(), [], []
    used = set()                                # the live 24-hour rule: one picture never covers two stories
    written = {}                                # blocker C: hooks a writer wrote short before the art (item -> 2 lines)
    wf = HERE / 'written-hooks.json'
    if wf.exists():
        written = json.loads(wf.read_text())
    picks = None                                # replay 16: the viewer's choices (item -> picture and head, or logo)
    if os.environ.get('CHOICES'):
        picks = json.loads(Path(os.environ['CHOICES']).read_text())
    want = None
    if os.environ.get('REPLAY_ITEMS'):         # the same stories as an earlier replay, for a like-for-like comparison
        want = [x.strip() for x in Path(os.environ['REPLAY_ITEMS']).read_text().split() if x.strip()]
        if os.environ.get('SHARDS'):            # a matrix shard of the same list, so 300 stories finish inside the step limit
            k, n = int(os.environ.get('SHARD', 0)), int(os.environ['SHARDS'])
            want = want[k::n]
        limit = len(want)
    for _, p, j in jobs:
        if len(made) >= limit:
            break
        story = (j.get('story') or p.stem).split('/')[-1]
        base = p.stem.rsplit('-v', 1)[0] if p.stem.rsplit('-v', 1)[-1].isdigit() else p.stem
        if base in seen or (want is not None and base not in want):
            continue
        seen.add(base)
        if picks is not None and base not in picks:   # nobody looked at this story's pictures: never guessed at
            skipped.append({'item': base, 'game': j['game'].strip(), 'stage': 'choice', 'why': 'no viewer choice'})
            continue
        game = j['game'].strip()
        if written.get(base):
            j = dict(j, cover_hook=written[base])
        hook = coverhook.write(j, font)          # blocker C: the hook is fitted before any art is fetched
        if hook['status'] != 'PASS':
            skipped.append({'item': base, 'game': game, 'stage': 'hook', 'why': 'hook does not fit before art',
                            'feedback': hook.get('feedback')})
            continue
        mode = os.environ.get('PLATES', 'aim')
        corr = []
        try:
            if picks is not None:
                # chosen by eye: no search and no second plate; a story the viewer gave no picture gets the logo cover
                c = picks[base]
                why = []
                if c.get('logo'):
                    app = c.get('app')
                    dec = make_logo(app, game, j, outdir / f'{base}.png', why)
                    if dec is None:
                        raise ValueError(f'no picture chosen and no logo ({",".join(why) or "no app"})')
                    dec['sources_tried'] = ['viewer saw every official still and trailer frame']
                else:
                    if (key := f"{c['src']}@{c.get('t')}") in used:
                        raise ValueError('the chosen picture already covers another story')
                    try:
                        dec = chosen_plate(c, outdir / f'{base}.png')
                        used.add(key)
                    except choose.HeadCut as e:  # replay 17: a head is never cut; the logo cover instead, and it is said
                        dec = make_logo(c.get('app'), game, j, outdir / f'{base}.png', why)
                        if dec is None:
                            raise ValueError(f'{e}; no logo ({",".join(why) or "no app"})') from e
                        dec['sources_tried'] = [f'the chosen picture was refused: {e}']
                layout = dec['layout']
                meta = {'plate_source': dec['source'], 'plate_scale': dec['scale'], 'plate_conf': dec['confidence'],
                        'character': dec.get('fallback') != 'logo cover',
                        **{k: dec[k] for k in ('sources_tried', 'fallback', 'head_box', 't') if dec.get(k) is not None}}
                urls = [(dec['src'], 0.5)]
                n = faces(outdir / f'{base}.png', net)
            elif mode == 'aim':
                srcs, app = aim_sources(game, keep, j, outdir / '.frames')
                if not srcs:
                    raise ValueError('no official art found')
                srcs = [x for x in srcs if str(x[0]) not in used] or srcs[:0]
                if not srcs:
                    raise ValueError('every source already covered another story')
                # Mohammad, 19 Dec 2026 (replay 7 question, yes): a story with no face cover goes to the logo cover
                # before any Steam screenshot. Face covers and key art stay first; screenshots only when no logo works.
                # Mohammad, 20 Dec 2026 (verdict on replay 12): a character cover from any source first, screenshots
                # included; the logo cover only when none has a character; a picture with no character is never kept.
                shots_last = os.environ.get('LOGO_BEFORE_SHOTS', '1') != '0' and not aim.CHARACTER_RULE
                main = [x for x in srcs if not (shots_last and x[1] == 'steam screenshot')] or ([] if shots_last else srcs)
                shots = [x for x in srcs if shots_last and x[1] == 'steam screenshot']
                tried_sources = []
                try:
                    if not main:
                        raise ValueError('only screenshots: the logo cover first')
                    dec = aim.aim(main, outdir / f'{base}.png', outdir / '.aim')
                except ValueError as e:          # no face and no clean key art: the logo cover, then screenshots
                    dec, why = None, []
                    tried_sources = sorted({x[1] for x in main})   # the brief names the sources tried
                    dec = make_logo(app, game, j, outdir / f'{base}.png', why)
                    if dec is None and shots:
                        try:
                            dec = aim.aim(shots, outdir / f'{base}.png', outdir / '.aim')
                        except ValueError as se:
                            why.append(f'screenshots: {se}'[:120])
                    if dec is None:
                        raise ValueError(f'no clean placement and no logo ({",".join(why) or "no app"}): {e}'[:300])
                used.add(str(dec['src']))
                layout = dec['layout']
                rest = [x for x in srcs if x[0] != dec['src'] and not str(x[0]).startswith(str(dec['src'])[:200])]
                try:
                    aim.aim(rest, outdir / f'{base}--alt.png', outdir / '.aim')
                    corr.append({'plate': f'{base}--alt.png'})
                except Exception:   # noqa: BLE001
                    pass
                if dec.get('fallback') == 'logo cover':
                    dec['sources_tried'] = tried_sources
                meta = {'plate_source': dec['source'], 'plate_scale': dec['scale'], 'plate_conf': dec['confidence'],
                        'character': dec.get('fallback') != 'logo cover',
                        **({'sources_tried': dec['sources_tried']} if 'sources_tried' in dec else {}),
                        **({'fallback': dec['fallback']} if dec.get('fallback') else {})}
                urls = [(dec['src'], 0.5)]
                n = faces(outdir / f'{base}.png', net)
            else:
                urls = art_urls(game, keep, j)
                if not urls:
                    raise ValueError('no official art found')
                meta = plate(urls[0][0], urls[0][1], outdir / f'{base}.png')
                n = faces(outdir / f'{base}.png', net)
                layout = 'scene' if n == 0 else 'solo' if n == 1 else 'duo'
        except Exception as e:   # noqa: BLE001
            skipped.append({'item': base, 'game': game, 'why': f'{type(e).__name__}: {e}'[:300]})
            continue
        lines = hook['lines']
        chip = j.get('chip') or j.get('label')
        badge = chip if chip in BADGES else CHIP.get(chip, 'جديد')
        if mode != 'aim' and picks is None:
            alt_focus = 0.25 if (urls[0][1] or 0.5) >= 0.5 else 0.75
            try:
                plate(urls[0][0], alt_focus, outdir / f'{base}--reaim.png')
                corr.append({'plate': f'{base}--reaim.png'})
            except Exception:   # noqa: BLE001
                pass
            if len(urls) > 1:
                try:
                    plate(urls[1][0], urls[1][1], outdir / f'{base}--alt.png')
                    corr.append({'plate': f'{base}--alt.png'})
                except Exception:   # noqa: BLE001
                    pass
        short = coverhook.run({'hook': j.get('hook_short')}, font) if j.get('hook_short') else None
        if short and short.get('lines') and short['lines'] != lines:
            corr.append({'lines': short['lines']})
        elif layout != 'scene':
            corr.append({'layout': 'scene'})
        corr = corr[:3]
        side = {'storyId': story, 'layout': layout, 'lines': lines, 'badge': badge, 'logo': 'mark.jpg',
                'risk': 'routine', 'generatorSession': 'shadow-replay', 'corrections': corr}
        # Replay 9 (19 Dec 2026): 22 of 43 viewer rejects were a white headline on pale or busy art. The kit's local
        # shade darkens only a soft halo round the glyphs, so pale art beyond it still glares at grid size; the kit's
        # «minimum» mode lays one even band under both lines. Replay 10 (19 Dec) with the band: picture covers 13 of 50 passed
        # (replay 9 with the local halo: 20 of 50), text over the picture 31 rejects (22). The band is off. Replay 11 (20 Dec, Mohammad: «a subtle highlight over the text»): the glow, a soft dark shadow that hugs the letters; COVER_SHADE=local or band for the older modes.
        side['shading'] = {'band': 'minimum', 'local': 'local'}.get(os.environ.get('COVER_SHADE', 'glow'), 'glow')
        if cover_font:
            side['fontPath'] = cover_font
        (outdir / f'{base}.json').write_text(json.dumps(side, ensure_ascii=False))
        made.append({'item': base, 'story': story, 'game': game, 'genre': j.get('genre'), 'faces': n, 'layout': layout,
                     'hook_first_try': hook.get('status'), 'hook_from': hook.get('from'), 'hook_fit': hook.get('fitSize'), 'art': urls[0][0],
                     'published_reel': j.get('out'), 'chip': chip, **meta})
    meta_dir = outdir.parent
    (meta_dir / 'replay-index.json').write_text(json.dumps({'made': made, 'skipped': skipped}, ensure_ascii=False, indent=1))
    return made, skipped


if __name__ == '__main__':
    m, s = build(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 300)
    print(len(m), 'built;', len(s), 'skipped')
