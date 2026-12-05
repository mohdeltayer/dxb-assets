"""The prepared catalogue in the render (Mohammad, 5 Dec 2026: "Connect the prepared catalogue to the cover and crop
choice"; design note notes/phase1-intake.md, "How render_job.py would pick up a prepared asset").

The phase 1 intake service (ops/backoffice/prepare, timer every 10 minutes on dxb-render-1) maps every official trailer it
fetches: scenes (PySceneDetect), faces (YuNet, side-on flag), subjects (NanoDet), burnt-in text (tesseract) and a
suggested 9:16 focus, in <store>/<key>/manifest.json. Until now nothing in the render read it. This module reads it:

  match(item)            the ready manifest whose source is this footage item (same Steam trailer id, same appid and
                         trailer name, or the same file URL), with the offset between the item's file and the source
  scenes(job)            {file: [scene, ...]} for every matched footage file, times in the file's own seconds
  cover_moments(job)     catalogued moments for the cover and the opening shot: scenes with a face (then a person or
                         animal), no burnt-in text, no black frames, longest first, as (file, seconds)
  crop_hint(job, f, st, d, share)
                         for a shot inside one catalogued scene: the subject's focus for a window `share` of the frame's
                         width, and the scene's warnings (text, cut_text, profile); None when no scene covers the shot

Nothing here decides alone. The render's own checks (framepick) still judge every frame; the catalogue puts its moments
first and saves the detector passes where it already knows the subject. No store (GitHub-hosted runners, the cloud
session), no match, or an unreadable manifest: every function returns nothing and the render works as before.
"""
import glob
import json
import os
import re
import sys

STORE = os.environ.get('PREPARE_STORE') or os.path.join(os.environ.get('DXB_CACHE') or '/var/cache/dxb-render', 'prepared')
_MANIFESTS = []
_LOG = []
_SCENES = {}


def log(msg):
    _LOG.append(msg)
    print(f'catalogue: {msg}', flush=True)


def manifests():
    """Every ready manifest in the store (read once per process)."""
    if _MANIFESTS:
        return _MANIFESTS
    for p in sorted(glob.glob(os.path.join(STORE, '*', 'manifest.json'))):
        try:
            m = json.load(open(p, encoding='utf-8'))
        except (OSError, ValueError):
            continue
        if m.get('status') == 'ready' and m.get('scenes'):
            m['_dir'] = os.path.dirname(p)
            _MANIFESTS.append(m)
    return _MANIFESTS


def _norm(s):
    return re.sub(r'[^a-z0-9]', '', str(s or '').lower())


def match(item):
    """(manifest, offset) for a job footage item, or (None, 0). The item's file starts `offset` seconds into the source
    the manifest mapped (a Steam stretch fetched from "start")."""
    if not isinstance(item, dict):
        return None, 0.0
    off = float(item.get('start') or 0.0)
    for m in manifests():
        src = m.get('source') or {}
        st = src.get('steam') or {}
        rj = st.get('render_job_footage') or {}
        if item.get('steam') and st.get('appid') and int(item['steam']) == int(st['appid']):
            if item.get('trailer_id') and str(item['trailer_id']) == str(rj.get('trailer_id') or st.get('movie_id')):
                return m, off
            if item.get('trailer') and _norm(st.get('trailer')).startswith(_norm(item['trailer'])):
                return m, off
        if item.get('url') and src.get('url') and item['url'].split('?')[0] == str(src['url']).split('?')[0]:
            return m, off
    return None, 0.0


def scenes(job):
    """{file: [scene with start/end in the file's own seconds, and 'key']} for every matched footage file."""
    ck = json.dumps(job.get('footage') or [], sort_keys=True, default=str)
    if ck in _SCENES:
        return _SCENES[ck]
    out = {}
    for it in job.get('footage') or []:
        f = it.get('file')
        if not f or not str(f).lower().endswith(('.mp4', '.mov', '.mkv', '.webm', '.m4v')):
            continue
        m, off = match(it)
        if not m:
            continue
        secs = float(it.get('seconds') or 1e9)
        rows = []
        for sc in m['scenes']:
            a, b = float(sc['start']) - off, float(sc['end']) - off
            if b <= 0.2 or a >= secs:
                continue
            rows.append(dict(sc, start=max(0.0, a), end=min(b, secs), key=m.get('key'), frames=None))
        if rows:
            out[f] = rows
            log(f"{f}: prepared asset {m.get('key')} ({len(rows)} scenes, offset {off:.2f} s)")
    _SCENES[ck] = out
    return out


def _clean(sc):
    return not sc.get('text') and not sc.get('black') and not sc.get('cut_text') and (sc['end'] - sc['start']) >= 1.2


def cover_moments(job, limit=8):
    """Catalogued moments for the cover and the opening shot, best first: a face (front before side-on), then a person or
    an animal, no burnt-in text, no black frames; the moment is 40% into the scene (past a cut's first frames)."""
    picks = []
    for f, rows in scenes(job).items():
        for sc in rows:
            if not _clean(sc):
                continue
            subj = set(sc.get('subjects') or [])
            rank = (2 if sc.get('faces') else 1 if subj & {'person', 'dog', 'cat', 'horse', 'bird', 'bear', 'elephant'} else 0)
            if not rank:
                continue
            rank -= 0.5 if sc.get('profile') else 0
            t = sc['start'] + (sc['end'] - sc['start']) * 0.4
            picks.append((rank, sc['end'] - sc['start'], f, round(t, 2)))
    picks.sort(key=lambda p: (-p[0], -p[1]))
    if picks:
        log(f'{len(picks)} catalogued cover moments; first: {picks[0][2]} at {picks[0][3]} s')
    return [(f, t) for _, _, f, t in picks[:limit]]


def crop_hint(job, f, st, d, share, out_w=1080, out_h=1920):
    """The catalogue's answer for a shot: {'focus': for a window `share` of the frame width, 'flags': [...], 'key'} when
    one catalogued scene covers at least 80% of the shot and found a subject; {'flags': [...]} when it covers the shot
    but found none; None when no scene covers it."""
    rows = scenes(job).get(f) or []
    for sc in rows:
        cover = min(st + d, sc['end']) - max(st, sc['start'])
        if cover < 0.8 * d:
            continue
        flags = [k for k in ('text', 'profile') if sc.get(k)] + (['cut_text'] if sc.get('cut_text') else [])
        foc, pic = sc.get('focus'), sc.get('picture')
        if foc is None or not pic or len(pic) < 4:
            return {'flags': flags, 'key': sc.get('key')}
        px, py, pw, ph = pic
        w916 = ph * out_w / out_h                       # the manifest's focus is for a 9:16 window: back to the
        cx = px + w916 / 2 + float(foc) * max(0.0, pw - w916)   # subject's centre, then the hero window's focus
        wh = share * pw
        hf = 0.5 if pw <= wh else min(1.0, max(0.0, (cx - px - wh / 2) / (pw - wh)))
        return {'focus': round(hf, 3), 'flags': flags, 'key': sc.get('key'), 'from': sc.get('focus_from')}
    return None


def report(job):
    """What the catalogue would give this job: matches, cover moments, a crop hint per footage shot (prerender mode
    catalogue, run on the server where the store is)."""
    out = {'store': STORE, 'manifests': len(manifests()), 'matched': {}, 'cover_moments': [], 'crop': []}
    for f, rows in scenes(job).items():
        out['matched'][f] = {'key': rows[0]['key'], 'scenes': len(rows)}
    out['cover_moments'] = cover_moments(job)
    for i, sh in enumerate(job.get('shots') or []):
        if isinstance(sh, list) and len(sh) > 2 and isinstance(sh[1], (int, float)):
            h = crop_hint(job, sh[0], float(sh[1]), float(sh[2]), 0.80)
            if h:
                out['crop'].append(dict(h, shot=i))
    return out


if __name__ == '__main__':                          # catalogue.py job <job.json> | list
    if len(sys.argv) > 2 and sys.argv[1] == 'job':
        print('CATALOGUE_JSON: ' + json.dumps(report(json.load(open(sys.argv[2], encoding='utf-8'))), ensure_ascii=False))
    elif len(sys.argv) > 1 and sys.argv[1] == 'list':
        for m in manifests():
            st = (m.get('source') or {}).get('steam') or {}
            print(m.get('key'), m.get('name'), st.get('appid'), st.get('trailer'), len(m.get('scenes') or []))
        print(f'{len(manifests())} ready manifests in {STORE}')
    else:
        print(__doc__)
