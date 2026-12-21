"""Blocker A (Mohammad, 16 Dec 2026, 20:06 Dubai): a plate builder that aims the subject into the kit's own boxes and keeps
printed text out from under our headline. Branch feature/cover-kit-v1-3 only, shadow.

The 16 Dec replay built plates with the live cropper (opener.fill_crop): the picture fills 9:16 at the art's own centre,
so a character stood full height through the frame and the art's own logo sat at the bottom, exactly where the kit puts
the headline (94 of 153 viewer rejects). Here the plate is placed for the kit instead:

1. Sources, logo-free first: Steam's library hero (the store keeps the logo as a separate layer, so the hero carries none),
   then the job's own official images and the kept key art, then the portrait capsule (usually carries the logo) last.
2. Layout from the source's faces (the kit's YuNet, read on the source at full size, score >= 0.80):
   solo  one face: scaled so the face is 170 to 260 px tall, eyes moved onto the kit's eye target (540, 708);
   duo   two faces of similar size at a similar eye level: scaled so the eyes sit about 600 px apart, right face on the
         right box;
   scene no usable face: the kit's own saliency (art.salient) is searched over the placements the art allows and the
         one it accepts inside detailContain is kept.
   Every placement covers the whole 1080 x 1920 canvas (no window, no blur, no band), never past 2.15x (opener's cover cap).
3. Printed text: tesseract words and the PP-OCR text regions (framepick) are read on each candidate plate; a word or text
   region touching the headline box, the logo box or the badge box fails that placement. The builder tries the next
   placement, then the next source.
4. The plate is then checked by the kit itself (preflight.detect and art.salient): a face layout keeps only placements
   where the kit finds the same face count with every face inside its box.

Nothing here decides a release: preflight, the corrections and the independent viewer still judge every cover.

    python3 coverkit/integration/aim.py <image url or file> <out.png>     # one plate, prints the decision
"""
import io
import json
import os
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
KIT = HERE.parent / 'kit'
REPO = HERE.parents[1]
for p in (str(KIT), str(REPO / 'templates')):
    if p not in sys.path:
        sys.path.insert(0, p)

W, H = 1080, 1920
MAX_ZOOM = 2.15
SPEC = json.loads((KIT / 'arabic-reel-cover-layouts.json').read_text())
HEAD = SPEC['headline']['box']
NO_TEXT = {'headline': HEAD, 'logo': SPEC['brand']['logoContain'], 'badge': SPEC['brand']['category'],
           'picture': [0, 0, W, H]}   # house cover rule: no readable text anywhere in the picture (5 Dec 2026)
SOLO = SPEC['layouts']['solo']
DUO = SPEC['layouts']['duo']
SCENE = SPEC['layouts']['scene']
FACE_H = (170, 260)


def _hits(r, z):
    x, y, w, h = r
    u, v, s, t = z
    return x < u + s and u < x + w and y < v + t and v < y + h


def _fits(r, z):
    x, y, w, h = r
    u, v, s, t = z
    return x >= u and y >= v and x + w <= u + s and y + h <= v + t


def load(src):
    from PIL import Image, ImageOps
    if str(src).startswith('http'):
        import urllib.request
        req = urllib.request.Request(src, headers={'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) dxb-coverkit-shadow'})
        data = urllib.request.urlopen(req, timeout=25).read()
    else:
        data = Path(src).read_bytes()
    return unbar(ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert('RGB'))


def unbar(im):
    """Black bars held across the picture (letterboxed trailer frames) cropped off before anything is measured."""
    a = np.asarray(im.convert('L')).astype(float)
    rows = np.where((a.max(axis=1) > 40) | (a.mean(axis=1) > 8))[0]   # a bar is near black all the way across
    cols = np.where((a.max(axis=0) > 40) | (a.mean(axis=0) > 8))[0]
    if len(rows) < 10 or len(cols) < 10:
        return im
    return im.crop((int(cols[0]), int(rows[0]), int(cols[-1]) + 1, int(rows[-1]) + 1))


def source_faces(im):
    """Faces on the source at full size: [{'box': [x, y, w, h], 'eyes': [x, y], 'score'}] in source pixels."""
    import cv2 as cv
    k = min(1.0, 1600 / max(im.width, im.height))
    w, h = max(1, round(im.width * k)), max(1, round(im.height * k))
    det = cv.FaceDetectorYN.create(str(KIT / 'yunet.onnx'), '', (w, h), 0.6)
    frame = cv.resize(cv.cvtColor(np.asarray(im), cv.COLOR_RGB2BGR), (w, h))
    rows = det.detect(frame)[1]
    out = []
    for f in ([] if rows is None else rows):
        if f[-1] < 0.80:
            continue
        x, y, fw, fh = (float(v) / k for v in f[:4])
        ex, ey = (float(f[4]) + float(f[6])) / 2 / k, (float(f[5]) + float(f[7])) / 2 / k
        out.append({'box': [x, y, fw, fh], 'eyes': [ex, ey], 'score': float(f[-1])})
    return sorted(out, key=lambda r: -r['box'][2] * r['box'][3])


def cover_scale(im):
    return max(W / im.width, H / im.height)


def clamp_offset(im, s, x0, y0):
    """The offset nearest (x0, y0) that keeps the scaled source over the whole canvas."""
    return (min(0.0, max(W - im.width * s, x0)), min(0.0, max(H - im.height * s, y0)))


def render(im, s, x0, y0, fast=False):
    from PIL import Image
    box = (-x0 / s, -y0 / s, (W - x0) / s, (H - y0) / s)
    if fast == 'quarter':                       # scoring only: the kit's saliency reads a 270 x 360 copy anyway
        return im.resize((W // 4, H // 4), Image.Resampling.BILINEAR, box=box).resize((W, H), Image.Resampling.NEAREST)
    return im.resize((W, H), Image.Resampling.BILINEAR if fast else Image.Resampling.LANCZOS, box=box)


def placements_face(im, faces):
    """Candidate (layout, s, x0, y0) for solo and duo, best first. Every zoom from filling the canvas to the cap is tried:
    a larger zoom gives the art room to move, so the eyes can reach the kit's target height."""
    sc = cover_scale(im)
    zooms = [z for z in np.linspace(sc, MAX_ZOOM, 7)] if sc < MAX_ZOOM else [sc]
    out = []
    if len(faces) >= 2:
        a, b = sorted(faces[:2], key=lambda f: -f['eyes'][0])
        ra = (a['box'][2] * a['box'][3]) / max(1.0, b['box'][2] * b['box'][3])
        gap = abs(a['eyes'][0] - b['eyes'][0])
        if 1 / 1.5 <= ra <= 1.5 and gap > 1 and abs(a['eyes'][1] - b['eyes'][1]) * 600 / gap < 90:
            for s in sorted({max(sc, 600 / gap)} | {z for z in zooms if abs(z * gap - 600) < 120}):
                if s <= MAX_ZOOM:
                    cx = (a['eyes'][0] + b['eyes'][0]) / 2
                    cy = (a['eyes'][1] + b['eyes'][1]) / 2
                    out.append(('duo', s, 540 - cx * s, 708 - cy * s))
    for f in faces[:3]:
        fh = f['box'][3]
        for s in sorted(zooms, key=lambda z: abs(fh * z - 215)):
            if not FACE_H[0] * 0.7 <= fh * s <= FACE_H[1] + 20:
                continue
            for dy in (0, -40, 40):
                out.append(('solo', s, 540 - f['eyes'][0] * s, 708 + dy - f['eyes'][1] * s))
    return out


def trailer_frames(app, folder, movies=2, every=4.0, n=12, game=None):
    """Frames of the game's own Steam trailers (official), every few seconds from 4 s in, 1920 wide: wide shots give the
    small faces the kit's boxes want. HLS read by ffmpeg (no YouTube, no sign-in)."""
    import subprocess
    import urllib.request
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    try:
        u = f'https://store.steampowered.com/api/appdetails?appids={int(app)}&filters=movies'
        req = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) dxb-coverkit-shadow'})
        mv = (json.load(urllib.request.urlopen(req, timeout=15))[str(int(app))].get('data') or {}).get('movies') or []
    except Exception:   # noqa: BLE001
        return []
    out = []
    for m in pick_movies(mv, movies, game=game):
        src = m.get('hls_h264') or (m.get('mp4') or {}).get('max')
        if src:
            out += video_frames(src, folder, f"t{m.get('id')}", every=every, n=n)
    return out


# Wrong game on the cover (replay 3, 17 Dec: Street Fighter 6 opened on its Tifa guest trailer, Tekken 8 on a collab
# trailer's city): a cover is never cut from a trailer about a guest, an outfit, a collab or a season pass. Steam lists
# movies newest first, so the base game's own launch or announce trailer sits near the end.
MOVIE_BAD = ('outfit', 'costume', 'skin', 'collab', 'crossover', ' x ', '_x_', 'dlc', 'pack', 'season', 'year',
             'character', 'guest', 'bundle', 'pass', 'ost', 'soundtrack', 'accolade', 'review', 'interview', 'dev ')
GENERIC = {'official', 'launch', 'new', 'first', 'extended', 'full', 'story', 'reveal', 'announce', 'release', 'the',
           'world', 'premiere', 'final', 'campaign', 'multiplayer', 'mode', 'online', 'early', 'beta', 'pc', 'ps5', 'switch'}
MOVIE_GOOD = ('launch', 'announce', 'reveal', 'release', 'official trailer', 'story trailer', 'overview')


def game_tokens(game):
    """How a trailer file names its game: the name squashed («streetfighter6») and its initials with digits («sf6»)."""
    import re
    ws = re.findall(r'[a-z0-9]+', str(game or '').lower())
    full = ''.join(ws)
    ini = ''.join(w if w.isdigit() else w[0] for w in ws)
    return {t for t in (full, ini) if len(t) >= 3}


def pick_movies(mv, movies=2, base_game=True, game=None):
    """The base game's own trailers for a cover: never a guest, outfit, collab or season trailer; a trailer that names
    the game first (launch or announce before others), then the oldest the list holds."""
    import re
    toks = game_tokens(game) if game else set()

    def named(m):
        return bool(toks) and any(t in re.sub(r'[^a-z0-9]', '', str(m.get('name', '')).lower()) for t in toks)

    def bad(name):
        n = ' ' + str(name or '').lower().replace('_', ' ') + ' '
        if any(b in n for b in MOVIE_BAD):
            return True
        # a character's own trailer: one name word right before "gameplay trailer" once the game's name is taken out
        # («SF6_TIFA_Gameplaytrailer», «SF6_Ed_GamePlay_Trailer»); generic words before it are not a name
        rawc = ' ' + re.sub(r'[^a-z0-9]+', ' ', str(name or '').lower()) + ' '
        for t in toks:
            rawc = rawc.replace(' ' + t + ' ', ' ')
        m = re.search(r'(?:^|\s)([a-z]{2,})\s+game\s?play\s?trailer', rawc)
        return base_game and bool(m) and m.group(1) not in GENERIC
    keep = [m for m in mv if not bad(m.get('name'))]
    isgood = lambda m: any(g in str(m.get('name', '')).lower().replace('_', ' ') for g in MOVIE_GOOD)
    if toks and sum(map(named, keep)) >= movies:     # enough trailers that name the game: only those
        keep = [m for m in keep if named(m)]
    order = sorted(range(len(keep)), key=lambda i: (not named(keep[i]) if toks else False, not isgood(keep[i]), -i))
    return [keep[i] for i in order][:movies]


def video_frames(src, folder, tag, every=4.0, n=12, start=8):
    """Frames of one official video (a URL or file), every few seconds from `start`, 1920 wide. The stretch is copied
    first: Steam's fMP4 segments do not decode while seeking."""
    import subprocess
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    pat = folder / f"{tag}-%02d.png"
    clip = folder / f"{tag}.mp4"
    try:
        subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', str(src), '-t', str(start + every * n),
                        '-map', '0:v:0', '-c', 'copy', str(clip)], capture_output=True, timeout=150)
        subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-ss', str(start), '-i', str(clip), '-vf',
                        f'fps=1/{every}', '-frames:v', str(n), str(pat)], capture_output=True, timeout=150)
    except subprocess.TimeoutExpired:
        pass
    finally:
        clip.unlink(missing_ok=True)
    return sorted(str(p) for p in folder.glob(f"{tag}-*.png"))


def steam_shots(app, n=8):
    """The game's own Steam store screenshots (full size), official and usually free of logos."""
    import urllib.request
    try:
        u = f'https://store.steampowered.com/api/appdetails?appids={int(app)}&filters=screenshots'
        req = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) dxb-coverkit-shadow'})
        d = json.load(urllib.request.urlopen(req, timeout=15))[str(int(app))]
        return [x['path_full'] for x in (d.get('data') or {}).get('screenshots', [])[:n]]
    except Exception:   # noqa: BLE001
        return []


def placements_scene(im):
    """Candidate (layout, s, x0, y0) over the slack the art allows: horizontal steps for wide art, vertical for tall."""
    sc = cover_scale(im)
    out = []
    for z in (1.0, 1.25):
        s = sc * z
        if s > MAX_ZOOM:
            break
        sx, sy = im.width * s - W, im.height * s - H
        xs = [-sx * t for t in np.linspace(0, 1, 7)] if sx > 4 else [0.0]
        ys = [-sy * t for t in np.linspace(0, 1, 7)] if sy > 4 else [0.0]
        for x0 in xs:
            for y0 in ys:
                out.append(('scene', s, x0, y0))
    return out


def placements_character(im, subs):
    """Candidate (layout, s, x0, y0) that aim a detected person's head onto the kit's detail centre (Mohammad, 20 Dec:
    a character with the head in frame). Biggest figures first; zooms from filling the canvas to 1.5x of that."""
    sc = cover_scale(im)
    cx, cy = SCENE['detailCenter']
    out = []
    for d in sorted([d for d in subs or [] if d['cls'] == 'person'], key=lambda d: -d['box'][2] * d['box'][3])[:3]:
        x, y, w, h = d['box']
        hx, hy = x + w / 2, y + min(h, w) * 0.18           # the head: top of the box, centred
        for z in (1.0, 1.2, 1.5):
            s = sc * z
            if s > MAX_ZOOM:
                break
            x0, y0 = clamp_offset(im, s, cx - hx * s, cy - 60 - hy * s)
            if character_on([d], s, x0, y0):
                out.append(('scene', s, x0, y0))
    return out


def words(png, conf=70):
    """(word, l, t, r, b) normalised: tesseract on the plate and on its inverted, contrast-stretched copy (stylised
    titles), the same two passes framepick uses for live covers, without the render stack."""
    import subprocess
    import tempfile
    from PIL import Image, ImageOps
    im = Image.open(png).convert('L')
    out = []
    for pic, c in ((im, conf), (ImageOps.invert(ImageOps.autocontrast(im)), 60)):
        with tempfile.NamedTemporaryFile(suffix='.png') as tf:
            pic.save(tf.name)
            r = subprocess.run(['tesseract', tf.name, '-', '--psm', '11', 'tsv'], capture_output=True, text=True)
        for ln in r.stdout.splitlines()[1:]:
            f = ln.split('\t')
            if len(f) == 12 and f[11].strip() and float(f[10]) >= c:
                w = ''.join(ch for ch in f[11] if ch.isalpha())
                lw = w.lower()
                if len(w) >= 3 and len(set(lw)) > 1 and (len(lw) <= 3 or any(v in lw for v in 'aeiouy')):
                    l, t, ww, hh = map(int, f[6:10])
                    out.append((w, l / im.width, t / im.height, (l + ww) / im.width, (t + hh) / im.height))
    return out


_TEXT = {}
TEXT_MODEL = Path(os.environ.get('FP_TEXT_MODEL', Path.home() / '.cache' / 'framepick' / 'ppocr_det.onnx'))
TEXT_URL = 'https://huggingface.co/opencv/text_detection_ppocr/resolve/main/text_detection_en_ppocrv3_2023may.onnx'


def text_regions(png):
    """Text regions the PP-OCRv3 detector finds (stylised logos and slates tesseract cannot read): [l, t, r, b]
    normalised; the same model and settings framepick uses for live covers, at least 4% wide and 1.5x wider than tall."""
    import cv2 as cv
    if 'm' not in _TEXT:
        if not TEXT_MODEL.exists():
            import urllib.request
            TEXT_MODEL.parent.mkdir(parents=True, exist_ok=True)
            TEXT_MODEL.write_bytes(urllib.request.urlopen(TEXT_URL, timeout=60).read())
        m = cv.dnn_TextDetectionModel_DB(str(TEXT_MODEL))
        m.setBinaryThreshold(0.3).setPolygonThreshold(0.5)
        m.setInputParams(1.0 / 255.0, (736, 416), (122.67891434, 116.66876762, 104.00698793), True)
        _TEXT['m'] = m
    im = cv.imread(str(png))
    out = []
    for size in ((736, 416), (416, 736)):
        _TEXT['m'].setInputParams(1.0 / 255.0, size, (122.67891434, 116.66876762, 104.00698793), True)
        bs, _ = _TEXT['m'].detect(cv.resize(im, size))
        for b in bs:
            b = np.array(b, dtype=float)
            l, t, r, bt = b[:, 0].min() / size[0], b[:, 1].min() / size[1], b[:, 0].max() / size[0], b[:, 1].max() / size[1]
            if r - l >= 0.04 and (r - l) * im.shape[1] >= 1.5 * (bt - t) * im.shape[0]:
                out.append([l, t, r, bt])
    return out


def text_hits(png):
    """Printed text on the plate that touches our headline, logo or badge: [(zone, word or '[text]', [x, y, w, h])]."""
    hits = []
    found = words(png)
    found += [('[text]',) + tuple(b) for b in text_regions(png)]
    for w, l, t, r, b in found:
        box = [l * W, t * H, (r - l) * W, (b - t) * H]
        for zone, z in NO_TEXT.items():
            if _hits(box, z):
                hits.append((zone, w, [round(v) for v in box]))
    return hits


def kit_faces_ok(plate, layout):
    import preflight
    rows, _ = preflight.select_faces(preflight.detect(plate))
    boxes = SOLO['faceContain'] if layout == 'solo' else DUO['faceContain']
    return len(rows) == len(boxes) and all(_fits(f['box'], z) for f, z in zip(rows, boxes)), rows


def kit_scene_score(plate, check_faces=True):
    """(accepted, confidence, inside): the kit's saliency on the plate; inside when its strongest detail's centre lies in
    detailContain and the kit finds no usable face (a face would make it a face layout)."""
    import preflight
    import art
    if check_faces:
        rows, _ = preflight.select_faces(preflight.detect(plate))
        if rows:
            return False, 0.0, False
    r = art.salient(plate, [SCENE['detailContain']])
    if not r['candidates']:
        return False, 0.0, False
    c = r['candidates'][0]
    x, y, w, h = c['box']
    u, v, sw, sh = SCENE['detailContain']
    inside = u <= x + w / 2 <= u + sw and v <= y + h / 2 <= v + sh
    return bool(r['accepted']), float(c['confidence']), inside


# Blocker A (17 Dec 2026): no dark or empty plate, no face or subject cut by the canvas edge.
DARK_LUMA = 40          # plate mean luma under this is too dark to read at grid size
EMPTY_SHARE = 0.62      # share of flat cells (wall, sky, fog, black) over this is an empty plate
FLAT_STD = 5.0
EDGE_PAD = 6            # px: a face or subject box within this of the canvas edge counts as cut
SUBJECT_MODE = 'off'      # 'off' (replay 3 settings, the best: 55 of 132), 'rank' (replay 5: 46 of 124), 'require' (replay 4: 26 of 54)
SUBJECT_REQUIRED = False  # replay 4 (17 Dec): requiring a detected subject kept 26 good covers of 54, replay 3 had 55 of
                          # 132; the detector ranks scenes instead (a whole subject first) and still refuses a cut figure
# Mohammad, 20 Dec 2026 (16:56 Dubai, verdict on replay 12): the target cover is a full picture with a recognisable
# character, face and head fully in frame (the KOTOR tile). A picture with no visible character fails; the logo cover is
# the fallback only. CHARACTER_RULE on: a scene plate is kept only with a whole person on the canvas (head not cut),
# trailer frames may give one, and the subject detector runs on every source. COVER_CHARACTER=0 restores replay 12.
CHARACTER_RULE = os.environ.get('COVER_CHARACTER', '1') != '0'
PERSON_MIN = 0.08       # share of the canvas a character must fill to count as recognisable (4% let a hazy silhouette through)
# Replay 15 (Mohammad, 21 Dec 2026, 21:02 Dubai: dark, small, cut and false characters). Calibrated on the replay 14
# covers rebuilt from their chosen art against the three viewings (64 character scenes: 33 failed, 31 passed); together
# these catch 23 of the 33 fails and drop 8 of the 31 passes. COVER_STRICT=0 restores replay 14.
STRICT = os.environ.get('COVER_STRICT', '1') != '0'
if STRICT:
    PERSON_MIN = 0.15   # 7 of 8 'too small / tiny' fails were under 15% of the canvas; 2 passes were
CHAR_DARK = 50          # mean luma of the character's box on the plate under this is too dark (8 'too dark' fails, 0 passes)
HEAD_FLAT = 20          # luma spread across the head under this is an unreadable head (every viewer pass was 22 or more)
HEAD_TOP = 60           # px: the top of a character's box must sit this far below the top edge (Tarkov: cut at 14 px)
HEAD_SIDE = 0.15        # the middle 70% of the character's box stays inside both sides by HEAD_PAD
HEAD_PAD = 24
FACE_HEAD = (0.3, 0.6)  # a face's head runs 0.3 of the face width beyond each side and 0.6 of its height above it
PERSON_SCORE = 0.5      # a 'person' the detector is less sure of than this is not a character (dark vehicles, crowds)
SCENE_FROM_FRAMES = False   # viewer pass by source (17 Dec): Steam screenshots 22/32, hero 30/71, trailer frames 26/80, job frames 5/38
MURK_EDGE = 12.0        # detail (mean edge energy) of the plate below the headline, at 216x384, under this is murky (15 in replay 2 lost good covers):
                        # calibrated on the 17 Dec replay's independent viewing (catches 23 of 37 dark, 11 of 28
                        # no-subject rejects, loses 1 of 54 accepted covers); mean brightness alone caught none


def plate_problems(plate, faces_src=None, s=1.0, x0=0.0, y0=0.0, layout='scene', subs=None):
    """Reasons the plate fails A, [] when clean. faces_src: source faces (source pixels), mapped onto the plate; any
    face partly on the canvas is cut. A scene plate's strongest salient region must not run off the canvas edge."""
    from PIL import ImageStat
    why = []
    g = plate.convert('L').resize((9 * 8, 16 * 8))
    luma = ImageStat.Stat(g).mean[0]
    flat = sum(ImageStat.Stat(g.crop((i * 8, j * 8, i * 8 + 8, j * 8 + 8))).stddev[0] < FLAT_STD
               for i in range(9) for j in range(16)) / 144
    from PIL import ImageFilter
    small = plate.convert('L').resize((216, 384))
    low = small.crop((0, int(384 * 0.42), 216, 384))
    murk = ImageStat.Stat(low.filter(ImageFilter.FIND_EDGES)).mean[0]
    if luma < DARK_LUMA:
        why.append(f'dark plate (luma {luma:.0f})')
    elif murk < MURK_EDGE:
        why.append(f'murky plate (detail {murk:.1f})')
    if flat > EMPTY_SHARE:
        why.append(f'empty plate ({flat:.0%} flat)')
    for f in faces_src or []:
        x, y, w, h = f['box']
        bx0, by0, bx1, by1 = x * s + x0, y * s + y0, (x + w) * s + x0, (y + h) * s + y0
        on = max(0, min(bx1, W) - max(bx0, 0)) * max(0, min(by1, H) - max(by0, 0))
        area = max(1.0, (bx1 - bx0) * (by1 - by0))
        if on > 0 and (bx0 < EDGE_PAD or by0 < EDGE_PAD or bx1 > W - EDGE_PAD or by1 > H - EDGE_PAD):
            why.append(f'face cut by the edge ({on / area:.0%} on canvas)')
            break
        if STRICT and on > 0 and layout != 'scene':
            fw, fh = bx1 - bx0, by1 - by0         # the whole head, hair included, stays inside the frame
            if bx0 - FACE_HEAD[0] * fw < HEAD_PAD or bx1 + FACE_HEAD[0] * fw > W - HEAD_PAD \
                    or by0 - FACE_HEAD[1] * fh < HEAD_PAD:
                why.append('head cut by the edge (hair or crown off the frame)')
                break
    if subs is not None and layout == 'scene':  # fourth pass: people, animals, vehicles found by the detector (a face cover crops its body by design)
        on = []
        for d in subs:
            x, y, w, h = d['box']
            bx0, by0, bx1, by1 = x * s + x0, y * s + y0, (x + w) * s + x0, (y + h) * s + y0
            area = max(1.0, (bx1 - bx0) * (by1 - by0))
            vis = max(0, min(bx1, W) - max(bx0, 0)) * max(0, min(by1, H) - max(by0, 0)) / area
            if CHARACTER_RULE and d['cls'] == 'person' and character_on([d], s, x0, y0):
                on.append(d)             # Mohammad, 20 Dec: the head in frame is what counts; a body may be cropped
                continue
            if area >= 0.03 * W * H and 0.2 < vis < 0.85:
                why.append(f"{d['cls']} cut by the edge ({vis:.0%} on canvas)")
                break
            if vis >= 0.85 and vis * area >= 0.03 * W * H:
                on.append(d)
        if SUBJECT_REQUIRED and not on and not any('cut' in w for w in why):
            why.append('no subject (no person, animal or vehicle whole on the canvas)')
    person_in = CHARACTER_RULE and subs is not None and any(d['cls'] == 'person' and character_on([d], s, x0, y0) for d in subs)
    if STRICT and person_in and layout == 'scene':
        dk = character_dark(plate, [d for d in subs if d['cls'] == 'person' and character_on([d], s, x0, y0)], s, x0, y0)
        if dk:
            why.append(dk)
    if layout == 'scene' and not person_in:      # with a character in frame, the character is the subject
        import art
        r = art.salient(plate, [[0, 0, W, H]])
        if r['candidates']:
            bx, by, bw, bh = r['candidates'][0]['box']
            if bx <= EDGE_PAD or bx + bw >= W - EDGE_PAD:
                why.append('subject cut by the side edge')
    return why


def character_on(subs, s, x0, y0):
    """True when a detected person's head is on the canvas (top edge inside, the middle of the box inside both sides;
    legs may run off the bottom) and the visible figure is large enough to recognise (PERSON_MIN of the canvas).
    STRICT (replay 15): the top sits HEAD_TOP below the edge and the middle 70% of the box stays HEAD_PAD inside."""
    top, side, pad = (HEAD_TOP, HEAD_SIDE, HEAD_PAD) if STRICT else (EDGE_PAD, 0.2, EDGE_PAD)
    for d in subs or []:
        if d['cls'] != 'person':
            continue
        x, y, w, h = d['box']
        bx0, by0, bx1, by1 = x * s + x0, y * s + y0, (x + w) * s + x0, (y + h) * s + y0
        bw = bx1 - bx0
        vis = (min(bx1, W) - max(bx0, 0)) * (min(by1, H) - max(by0, 0))
        if by0 >= top and by0 < H * 0.6 and bx0 + side * bw >= pad and bx1 - side * bw <= W - pad \
                and vis >= PERSON_MIN * W * H:
            return True
    return False


def character_dark(plate, persons, s, x0, y0):
    """Reason the biggest in-frame character is too dark or its head unreadable, '' when it reads. The head is the top
    of the box, centred, 0.36 of the box's shorter side tall (the same measure the replay 14 calibration used)."""
    from PIL import ImageStat
    if not persons:
        return ''
    g = plate.convert('L')
    def box(d):
        x, y, w, h = d['box']
        return x * s + x0, y * s + y0, (x + w) * s + x0, (y + h) * s + y0
    bx0, by0, bx1, by1 = max((box(d) for d in persons), key=lambda b: (b[2] - b[0]) * (b[3] - b[1]))
    hh = min(bx1 - bx0, by1 - by0) * 0.36
    hx = (bx0 + bx1) / 2
    clip = lambda a, b, c, e: (int(max(0, a)), int(max(0, b)), int(min(W, c)), int(min(H, e)))
    body = clip(bx0, by0, bx1, by1)
    head = clip(hx - hh / 2, by0, hx + hh / 2, by0 + hh)
    if body[2] - body[0] < 4 or body[3] - body[1] < 4 or head[2] - head[0] < 4 or head[3] - head[1] < 4:
        return ''
    bl = ImageStat.Stat(g.crop(body)).mean[0]
    hs = ImageStat.Stat(g.crop(head)).stddev[0]
    if bl < CHAR_DARK:
        return f'character too dark (luma {bl:.0f})'
    if hs < HEAD_FLAT:
        return f'character head unreadable (spread {hs:.0f})'
    return ''


def real_person(d, size):
    """False for a detector 'person' that is not a character (replay 14: a fist, a first-person gun or hands, a crowd at
    the foot of a landscape, dark vehicles): a weak score, or a box that rises from the bottom of the source and starts in
    its lower half. Calibrated on replay 14: 12 of 33 fails, 3 of 31 passes."""
    if not STRICT or d['cls'] != 'person':
        return True
    x, y, w, h = d['box']
    sw, sh = size
    if d.get('score', 1.0) < PERSON_SCORE:
        return False
    if (y + h) >= 0.95 * sh and y >= 0.48 * sh:
        return False
    return True


def aim(sources, out, work=None, budget_ocr=10):
    """sources: [(url or path, note)], logo-free first. Faces first across every source (a solo or duo the kit itself
    confirms), then the scene layout (the kit's saliency aimed into detailContain; the kit leaves a scene to its review).
    Writes `out` and returns the decision, or raises ValueError."""
    work = Path(work or Path(out).parent / '.aim')
    work.mkdir(parents=True, exist_ok=True)
    tried, loaded = [], []
    for src, note in sources:
        try:
            im = load(src)
        except Exception as e:   # noqa: BLE001
            tried.append({'source': note, 'why': f'load {type(e).__name__}'})
            continue
        if cover_scale(im) > MAX_ZOOM:
            tried.append({'source': note, 'why': f'too small ({im.width}x{im.height})'})
            continue
        loaded.append((src, note, im, source_faces(im)))
    subs_of = {}
    if SUBJECT_MODE != 'off' or CHARACTER_RULE:
        import subjects as SJ
        for src, note, im, faces in loaded[:40 if CHARACTER_RULE else 16]:
            found = SJ.detect(im) if SJ.available() else None
            subs_of[id(im)] = None if found is None else [d for d in found if real_person(d, im.size)]
    ocr = [0]

    def finish(cands, kind):
        for n, (conf, layout, s, x0, y0, src, note, im, fs) in enumerate(cands):
            if ocr[0] >= budget_ocr:
                return None
            plate = render(im, s, x0, y0)
            bad = plate_problems(plate, fs, s, x0, y0, layout, subs_of.get(id(im)))
            if bad:
                tried.append({'source': note, 'why': '; '.join(bad), 'layout': layout})
                continue
            p = work / f'{Path(out).stem}-{kind}{n}.png'
            plate.save(p)
            ocr[0] += 1
            hits = text_hits(p)
            if not hits:
                plate.save(out)
                return {'layout': layout, 'source': note, 'src': str(src)[:300], 'scale': round(s, 3),
                        'offset': [round(x0), round(y0)], 'confidence': round(conf, 3), 'tried': tried}
            tried.append({'source': note, 'why': 'printed text under ' + ', '.join(sorted({h[0] for h in hits})),
                          'layout': layout, 'words': [h[1] for h in hits][:6]})
        return None

    faced = []
    for src, note, im, faces in loaded:
        if not faces:
            continue
        for layout, s, x0, y0 in placements_face(im, faces):
            x0, y0 = clamp_offset(im, s, x0, y0)
            quick = render(im, s, x0, y0, fast=True)
            ok, rows = kit_faces_ok(quick, layout)
            if ok and not plate_problems(quick, faces, s, x0, y0, layout, subs_of.get(id(im))):
                faced.append((1.0 if layout == 'duo' else 0.9, layout, s, x0, y0, src, note, im, faces))
                break
    r = finish(faced, 'f')
    if r:
        return r
    if CHARACTER_RULE:                          # a whole-headed character aimed at the detail centre, before saliency
        chars = []
        for src, note, im, faces in loaded[:40]:
            for layout, s, x0, y0 in placements_character(im, subs_of.get(id(im))):
                if not plate_problems(render(im, s, x0, y0, fast=True), faces, s, x0, y0, layout, subs_of.get(id(im))):
                    chars.append((0.8, layout, s, x0, y0, src, note, im, faces))
                    break
        chars.sort(key=lambda t: -{'steam hero': 1.0, 'official still': 0.95, 'steam screenshot': 0.9}.get(t[6], 0.7))
        r = finish(chars[:6], 'c')
        if r:
            r['character'] = 'person'
            return r
    scened = []
    for src, note, im, faces in loaded[:40 if CHARACTER_RULE else 16]:
        if CHARACTER_RULE and not any(d['cls'] == 'person' for d in subs_of.get(id(im)) or []):
            tried.append({'source': note, 'why': 'no character in the picture'})
            continue
        if not SCENE_FROM_FRAMES and not CHARACTER_RULE and 'trailer frame' in note:
            continue                            # a scene cover comes from key art or a screenshot, never a trailer frame
        best, ranked = None, []
        for layout, s, x0, y0 in placements_scene(im):
            ok, conf, inside = kit_scene_score(render(im, s, x0, y0, fast='quarter'), check_faces=False)
            score = conf if inside else 0.0
            if score > 0.25:
                ranked.append((score, layout, s, x0, y0, src, note, im, faces))
        def has_subject(c):
            sb = subs_of.get(id(im)) or []
            _, _, sc, cx, cy = c[:5]
            for d in sb:
                x, y, w, h = d['box']
                bx0, by0, bx1, by1 = x * sc + cx, y * sc + cy, (x + w) * sc + cx, (y + h) * sc + cy
                a = max(1.0, (bx1 - bx0) * (by1 - by0))
                vis = max(0, min(bx1, W) - max(bx0, 0)) * max(0, min(by1, H) - max(by0, 0)) / a
                if vis >= 0.85 and vis * a >= 0.03 * W * H:
                    return True
            return False
        if CHARACTER_RULE:
            ranked = [t for t in ranked if character_on(subs_of.get(id(im)), *t[2:5])]
        ranked = [(t[0] * (1.5 if has_subject(t) else 1.0),) + t[1:] for t in ranked]
        for cand in sorted(ranked, key=lambda t: -t[0])[:8]:   # the best placement that is neither dark, empty nor cut
            if not plate_problems(render(im, *cand[2:5], fast=True), faces, *cand[2:5], 'scene', subs_of.get(id(im))):
                best = cand
                break
        if ranked and not best:
            tried.append({'source': note, 'why': 'every salient placement dark, empty or cut'})
        if best and faces:                      # a source with faces: the kept placement must show the kit none
            ok, conf, inside = kit_scene_score(render(im, *best[2:5], fast=True))
            best = best if inside else None
        if best:
            scened.append(best)
        else:
            tried.append({'source': note, 'why': 'no salient detail inside the detail box', 'faces': len(faces)})
    # A scene's saliency did not predict the viewer (17 Dec: 45 of 181 scenes passed, at any confidence); the source
    # did: Steam screenshots 22 of 32, Steam hero 30 of 71, Steam trailer frames 26 of 80, job trailer frames 5 of 38.
    weight = {'steam screenshot': 1.0, 'official still': 0.8, 'steam hero': 0.7, 'steam trailer frame': 0.55,
              'job trailer frame': 0.3, 'steam portrait': 0.3}
    if CHARACTER_RULE:
        weight['steam trailer frame'] = weight['job trailer frame'] = 0.7
    scened.sort(key=lambda t: -(t[0] * weight.get(t[6], 0.5)))
    r = finish(scened[:6], 's')
    if r:
        return r
    raise ValueError(json.dumps({'why': 'no clean placement', 'tried': tried}, ensure_ascii=False)[:900])


SLATE = ('wishlist', 'pre-order', 'preorder', 'available now', 'coming soon', 'out now', 'play now', 'buy now',
         'early access', 'free to play', 'rated', 'demo')
GROUND = (20, 19, 50)          # the house indigo (#141332), the quick-post strip's ground


def _tokens(s):
    import re
    return {w for w in re.findall(r'[a-z0-9]+', (s or '').lower()) if len(w) >= 3}


def logo_text(lg):
    """The words a logo file says: the logo alone on black and on white, twice its size, tesseract (sparse text), words
    of four letters or more at confidence 40, kept only when one of them reads at 65. Read on the plate the glow and ground defeat it (Wild Wild Eden)."""
    import subprocess
    import tempfile
    from PIL import Image
    out, best = set(), 0.0
    sizes = [lg]                                    # tesseract on stylised type is fragile: the file as it is and
    for wd in (400, 600):                           # two fixed widths, both grounds, words pooled (WWE read at one
        sizes.append(lg.resize((wd, max(1, int(lg.height * wd / max(1, lg.width)))), Image.LANCZOS))   # size only)
    for pic, bg in [(p, c) for p in sizes for c in ((0, 0, 0), (255, 255, 255))]:
        b = Image.new('RGB', pic.size, bg)
        b.paste(pic, (0, 0), pic)
        g = b.convert('L').resize((pic.width * 2, pic.height * 2))
        with tempfile.NamedTemporaryFile(suffix='.png') as tf:
            g.save(tf.name)
            r = subprocess.run(['tesseract', tf.name, '-', '--psm', '11', 'tsv'], capture_output=True, text=True)
        for ln in r.stdout.splitlines()[1:]:
            f = ln.split('\t')
            if len(f) == 12 and f[11].strip() and float(f[10]) >= 40:
                w = ''.join(ch for ch in f[11] if ch.isalpha()).lower()
                if len(w) >= 4 and any(v in w for v in 'aeiouy'):
                    out.add(w)
                    best = max(best, float(f[10]))
    return out if best >= 65 else set()            # one clear word at least, else the logo is not read


def logo_names_other(read, game, aliases=()):
    """The words read on a logo name another title (replay 7: Wild Wild Eden's Steam logo reads «Project Survival»).
    Only clear reads count: two or more words, none of them in the game's name or aliases. A stylised logo tesseract
    cannot read passes."""
    if not game:
        return ''
    read = {w.lower() for w in read if len(w) >= 4}
    if len(read) < 2:
        return ''
    mine = _tokens(game)
    for a in aliases or ():
        mine |= _tokens(a)
    if any(r in mine or any(r in m or m in r for m in mine if len(m) >= 4) for r in read):
        return ''
    return ' '.join(sorted(read))[:80]


def flat_placeholder(lg):
    """A store placeholder, not a logo (replay 7, one EA logo address): an opaque rectangle (no transparent ground,
    which every real logo file has) in one flat mid grey. A flat white or black logo on a transparent ground passes."""
    from PIL import ImageStat
    a = lg.getchannel('A')
    if not a.getbbox():
        return True
    opaque = sum(1 for v in a.getdata() if v > 245) / float(lg.width * lg.height)
    if opaque < 0.97:
        return False
    st = ImageStat.Stat(lg.convert('RGB'))
    mean = st.mean
    return max(st.stddev) < 8 and max(mean) - min(mean) < 12 and 50 < sum(mean) / 3 < 210


DARK_LOGO = 110                 # (90 until replay 11: Quake, Titan Quest II, BG3 still read dim) alpha-weighted mean luma of the logo's ink under this reads as dark on the ground
LIGHT_GLOW = (178, 186, 228)    # a pale indigo glow behind a dark logo, so it stands off the ground


def logo_luma(lg):
    """Mean luma of the logo's visible ink, weighted by its alpha."""
    a = np.asarray(lg.getchannel('A'), float) / 255.0
    y = np.asarray(lg.convert('L'), float)
    return float((a * y).sum() / max(a.sum(), 1.0))


def logo_cover(logo, out, game=None, aliases=()):
    """The last rung for a story with no face cover and no clean key art or screenshot: the game's official logo on the
    house ground, inside the scene layout's detail box, a soft glow behind it. Recorded as a fallback, never a pass.
    Refused: a flat grey placeholder, or a logo whose clear words name another title."""
    from PIL import Image, ImageDraw, ImageFilter
    if isinstance(logo, Image.Image):
        lg = logo.convert('RGBA')
    elif str(logo).startswith('http'):
        import urllib.request
        req = urllib.request.Request(logo, headers={'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) dxb-coverkit-shadow'})
        lg = Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=25).read())).convert('RGBA')
    else:
        lg = Image.open(logo).convert('RGBA')
    bb = lg.getbbox()
    if bb:
        lg = lg.crop(bb)
    if lg.width < 120:
        raise ValueError(f'logo too small ({lg.width}x{lg.height})')
    if flat_placeholder(lg):
        raise ValueError('logo is a flat placeholder')
    other = logo_names_other(logo_text(lg), game, aliases) if game else ''   # read at full size, before the fit
    if other:
        raise ValueError('logo reads another title: ' + other)
    bx, by, bw, bh = SCENE['detailContain']
    if 'header' in str(logo):
        # Opaque store header art (replay 11: 9 of 12 dim-logo rejects were a 920x430 header held to 600x280 on the
        # ground). It takes the full width between the badge and the headline instead: 952 wide, rows 560 to 1060.
        bx, by, bw, bh = 64, 560, 952, 500
    k = min(bw / lg.width, bh / lg.height, 2.15)
    lg = lg.resize((max(1, int(lg.width * k)), max(1, int(lg.height * k))), Image.LANCZOS)
    base = Image.new('RGB', (W, H), GROUND)
    glow = Image.new('L', (W, H), 0)
    cx, cy = bx + bw // 2, by + bh // 2
    dark = logo_luma(lg) < DARK_LOGO      # replay 9: 10 viewer rejects were dark logos lost on the indigo ground
    ImageDraw.Draw(glow).ellipse([cx - 420, cy - 300, cx + 420, cy + 300], fill=200 if dark else 90)
    glow = glow.filter(ImageFilter.GaussianBlur(120))
    base = Image.composite(Image.new('RGB', (W, H), LIGHT_GLOW if dark else (54, 66, 160)), base, glow)
    base.paste(lg, (cx - lg.width // 2, cy - lg.height // 2), lg)
    base.save(out)
    if 'header' in str(logo):                   # header art carries store slates («WISHLIST NOW»): never on a cover
        said = ' '.join(w[0] for w in words(out, conf=60)).lower()
        bad = [w for w in SLATE if w in said]
        if bad:
            raise ValueError('header art carries ' + ', '.join(bad))
    return {'layout': 'scene', 'source': 'logo cover', 'src': str(logo)[:300], 'scale': round(k, 3),
            'confidence': 0.0, 'fallback': 'logo cover', 'dark_logo': dark}


if __name__ == '__main__':
    print(json.dumps(aim([(sys.argv[1], 'cli')], sys.argv[2]), ensure_ascii=False, indent=1))
