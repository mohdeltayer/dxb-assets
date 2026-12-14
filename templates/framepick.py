"""Image and scene selection, every Reel (Mohammad, 3 Dec 2026).

Case: the Famitsu Reel of 3 Dec showed Expelled from Paradise on a frame with a face cut at the edge, the game's own
dialogue box sliced by the crop and an empty wall behind our text. Every picture we show (opening cards, stills, list and
chart rows, each shot taken from a trailer) is judged here, on the frame as it is cropped:

  1. a clear subject: a face, a character, a creature, a vehicle, the product, or a recognisable scene; frames that are
     mostly wall, sky, ground, fog, a loading screen or black are rejected;
  2. no on-screen text from the source in our window: dialogue boxes, subtitles, menus, HUD, title cards, ratings slates,
     other outlets' logos (tesseract on the cropped window);
  3. the face or main figure whole, never cut by an edge of our window, and clear of where our headline, lines and
     figures sit (`mask`: our own text layer, white where we draw).

Autofix, never a refusal: callers take the best passing frame, else move the window, else another moment or picture, else
the best frame found, with a warning. Nothing here stops a Reel.

  judge(img, win, mask)                -> verdict {ok, why, score, subject}
  best_window(img, ww, mask, prefer)   -> (focus 0..1, verdict) for a 9:16 window of width share `ww` across `img`
  detect(paths)                        -> per image {boxes, face} (YOLOv8n and YuNet, as autofocus uses)
  contained(src, out, mask)            -> a 9:16 still: `src` whole over a blurred, dimmed copy of itself (rule 4's last step)
  sheet(entries, out)                  -> one image of every chosen frame as cropped, with its verdict (rule 5)
  remember(game, pick) / recall(game)  -> the per-game art file, templates/assets/game-art.json (rule 6)
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import time

from PIL import Image, ImageDraw, ImageFilter, ImageStat

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

ART = os.path.join(HERE, 'assets', 'game-art.json')
TEXT_CONF = 70           # tesseract confidence for a source word (reel._words uses the same)
TEXT_CONF_2 = 55         # the second, inverted pass
TEXT_LETTERS = 3         # a word of three letters or more; single glyphs and textures are not text
CELLS = (9, 16)          # the window split in cells across and down, to measure empty area
FLAT_STD = 5.0           # a cell this flat (luma spread) is wall, sky, ground, fog or a flat card
FLAT_MAX = 0.65          # no subject and more than this share flat: mostly empty
FLAT_MAX_SUBJECT = 0.80  # a subject but this much flat around it: still mostly empty
SOFT = 4.0               # edge energy of the window under this: soft or blurred (blurred frames read 2 to 4.7, sharp 6 to 29)
DIM, BLOWN = 30, 228     # mean luma: under DIM too dark to read, over BLOWN washed out (4 Dec 2026, D1: sharp and well lit)
DARK = 16                # mean luma under this is black (a fade, a loading screen)
SUBJECT_MIN = 0.012      # a figure box of at least this share of the window counts as the subject
FACE_MIN = 0.04          # a face this tall (share of the window height) counts as a face
EDGE = 0.006             # how far past an edge of the window a box may run and still be whole
UNDER_FACE = 0.10        # share of the face that may sit under our text
UNDER_FIGURE = 0.35      # share of the figure's upper 60% (head and body) that may sit under our text
TEXT_MODEL = os.environ.get('FP_TEXT_MODEL', os.path.join(os.path.expanduser('~'), '.cache', 'framepick', 'ppocr_det.onnx'))
#: OpenCV Zoo's PP-OCRv3 text detector (Apache-2.0, 2.4 MB): finds text regions tesseract cannot read (stylised titles,
#: UI banners such as KAKUGO on the Stellar Angel screenshot). Fetched once into the cache, never committed.
TEXT_URL = 'https://huggingface.co/opencv/text_detection_ppocr/resolve/main/text_detection_en_ppocrv3_2023may.onnx'
TEXT_MIN_W = 0.04        # a detected text region at least this wide (of the image) and 1.5 times wider than tall
TEXT_BANDS = (0.15, 0.80)  # a region tesseract cannot read counts only above the first or below the second (UI banners,
                           # subtitles, dialogue boxes, slates); in between, skylines and fences read as text (Overwatch)
BUDGET = float(os.environ.get('FRAMEPICK_BUDGET', '150'))   # seconds per job; past it the frames are taken as they are
SPENT = [0.0]
ENTRIES = []             # (label, tile, verdict) of every frame chosen in this job, for the sheet (rule 5)
_DET = {}
_WORDS = {}

_BOXES_PY = r"""
import json, os, sys, urllib.request
w, cls, face_model, face_url, paths = sys.argv[1], json.loads(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5:]
out = [[] for _ in paths]
try:
    from ultralytics import YOLO
    if not os.path.exists(w):
        os.makedirs(os.path.dirname(w) or '.', exist_ok=True)
        from ultralytics.utils.downloads import attempt_download_asset
        attempt_download_asset(w)
    out = []
    for r in YOLO(w).predict(paths, imgsz=640, conf=0.15, classes=cls, device='cpu', verbose=False):
        h, wd = r.orig_shape
        out.append([[x1 / wd, y1 / h, x2 / wd, y2 / h, int(c), round(float(q), 3)] for (x1, y1, x2, y2), c, q in
                    zip(r.boxes.xyxy.tolist(), r.boxes.cls.tolist(), r.boxes.conf.tolist())])
except Exception as e:
    out = [[] for _ in paths]
    print('figures: ' + str(e)[:160], file=sys.stderr)
faces = [[] for _ in paths]
try:
    import cv2
    if not os.path.exists(face_model):
        os.makedirs(os.path.dirname(face_model) or '.', exist_ok=True)
        urllib.request.urlretrieve(face_url, face_model)
    det = None
    for i, p in enumerate(paths):
        im = cv2.imread(p)
        if im is None:
            continue
        hh, ww = im.shape[:2]
        k = 960.0 / max(hh, ww)
        if k < 1:
            im = cv2.resize(im, (int(ww * k), int(hh * k)))
        hh2, ww2 = im.shape[:2]
        det = cv2.FaceDetectorYN.create(face_model, '', (ww2, hh2), 0.6, 0.3, 50)
        _, fs = det.detect(im)
        for f in (fs if fs is not None else []):
            x, y, fw, fh, sc = float(f[0]), float(f[1]), float(f[2]), float(f[3]), float(f[-1])
            faces[i].append([x / ww2, y / hh2, (x + fw) / ww2, (y + fh) / hh2, round(sc, 3)])
except Exception as e:
    print('faces: ' + str(e)[:160], file=sys.stderr)
texts = [[] for _ in paths]
try:
    import cv2, numpy as np
    tm, tu = os.environ.get('FP_TEXT_MODEL'), os.environ.get('FP_TEXT_URL')
    if not os.path.exists(tm):
        os.makedirs(os.path.dirname(tm) or '.', exist_ok=True)
        urllib.request.urlretrieve(tu, tm)
    m = cv2.dnn_TextDetectionModel_DB(tm)
    m.setBinaryThreshold(0.3).setPolygonThreshold(0.5).setMaxCandidates(200).setUnclipRatio(2.0)
    m.setInputParams(1.0 / 255.0, (736, 416), (122.67891434, 116.66876762, 104.00698793), True)
    for i, p in enumerate(paths):
        im = cv2.imread(p)
        if im is None:
            continue
        bs, _ = m.detect(cv2.resize(im, (736, 416)))
        for b in bs:
            b = np.array(b, float)
            texts[i].append([float(b[:, 0].min() / 736), float(b[:, 1].min() / 416), float(b[:, 0].max() / 736),
                             float(b[:, 1].max() / 416)])
except Exception as e:
    print('text detector: ' + str(e)[:160], file=sys.stderr)
print('@@' + json.dumps({'boxes': out, 'faces': faces, 'texts': texts}))
"""


def budget_left():
    return SPENT[0] < BUDGET


def _key(path):
    st = os.stat(path)
    return f'{os.path.abspath(path)}:{st.st_size}:{int(st.st_mtime)}'


def detect(paths):
    """{'boxes': [[x0, y0, x1, y1, class] normalised], 'face': (x0, y0, x1, y1) or None} per image path. The detectors
    are the ones autofocus already runs (reel.YOLO_WEIGHTS, reel.detect_faces); when they cannot run, boxes and face are
    empty and the judge falls back to the empty-area and text rules."""
    import reel
    todo = [p for p in paths if _key(p) not in _DET]
    if todo:
        t0 = time.time()
        env = dict(os.environ)
        if os.path.isdir(reel.YOLO_LIBS):
            env['PYTHONPATH'] = reel.YOLO_LIBS + os.pathsep + env.get('PYTHONPATH', '')
        boxes, yunet, texts = [[] for _ in todo], [[] for _ in todo], [[] for _ in todo]
        env['FP_TEXT_MODEL'], env['FP_TEXT_URL'] = TEXT_MODEL, TEXT_URL
        face_model = os.environ.get('FACE_DETECTOR', reel.FACE_DETECTOR)
        if not os.access(os.path.dirname(face_model) or '.', os.W_OK) and not os.path.exists(face_model):
            face_model = os.path.join(os.path.expanduser('~'), '.cache', 'framepick', os.path.basename(face_model))
        try:
            r = subprocess.run([sys.executable, '-c', _BOXES_PY, reel.YOLO_WEIGHTS, json.dumps(reel.SUBJECT_CLASSES),
                                face_model, reel.FACE_URLS[1]] + todo, capture_output=True, text=True, env=env,
                               check=True, timeout=300)
            got = json.loads([ln for ln in r.stdout.splitlines() if ln.startswith('@@')][-1][2:])
            boxes, yunet, texts = got['boxes'], got['faces'], got.get('texts') or [[] for _ in todo]
        except Exception as e:                  # noqa: BLE001  never a hold
            why = (getattr(e, 'stderr', '') or str(e)).strip().splitlines()[-1:] or ['?']
            print(f'framepick: figure detector unavailable ({why[0][:140]})', file=sys.stderr)
        mp = reel.detect_faces(todo, what='framepick') if os.environ.get('FRAMEPICK_MEDIAPIPE') else [None] * len(todo)
        for p, b, yf, f, tx in zip(todo, boxes, yunet, mp, texts):
            face, face_sc = None, None
            if f:
                w, h = Image.open(p).size
                cx, hs, cy = f[0], f[1], (f[3] if len(f) > 3 else 0.4)
                fw = hs * 0.8 * h / w            # a face is about 0.8 as wide as tall
                face = (cx - fw / 2, cy - hs / 2, cx + fw / 2, cy + hs / 2)
            elif yf:                             # YuNet (OpenCV), the largest face it is sure of
                face = tuple(max(yf, key=_area)[:4])
                face_sc = max(yf, key=_area)[4] if len(max(yf, key=_area)) > 4 else None
            else:                                # a head stands for the face: the top of the largest person (stylised art)
                ps = [x for x in b if x[4] == 0 and x[5] >= 0.5 and x[3] - x[1] >= 0.25]
                if ps:
                    x0, y0, x1, y1 = max(ps, key=_area)[:4]
                    bw, bh = x1 - x0, y1 - y0
                    cx = (x0 + x1) / 2
                    hw = min(bw * 0.3, bh * 0.12)
                    face = (cx - hw, y0, cx + hw, y0 + min(bh * 0.22, hw * 2.6), 'proxy')
            tx = [t for t in tx if t[2] - t[0] >= TEXT_MIN_W and (t[2] - t[0]) >= 1.5 * (t[3] - t[1])]
            _DET[_key(p)] = {'boxes': [x for x in b if x[5] >= (0.15 if x[4] == 0 else 0.30)], 'face': face, 'text': tx,
                             'faces': [tuple(x[:4]) for x in yf or []],
                             'face_sc': face_sc}   # the chosen face's YuNet score (coverframe's check, 14 Dec 2026)   # every face found (5 Dec 2026, the cut king)
        SPENT[0] += time.time() - t0
    return [_DET[_key(p)] for p in paths]


def words(path):
    """[(word, x0, y0, x1, y1) normalised] tesseract reads in the image; [] without tesseract (warned once)."""
    k = _key(path)
    if k not in _WORDS:
        import reel
        t0 = time.time()
        im = Image.open(path).convert('RGB')
        if im.width < 1280:
            im = im.resize((1280, round(im.height * 1280 / im.width)), Image.LANCZOS)
        b = reel._word_boxes(im, TEXT_CONF, TEXT_LETTERS)
        if b is None:
            if not _WORDS.get('_warned'):
                print('framepick: tesseract missing, source text read by the text detector only', file=sys.stderr)
                _WORDS['_warned'] = True
            b = []
        else:                                    # stylised titles and banners (the GTA logo): a second pass on the
            from PIL import ImageOps             # contrast-stretched, inverted picture at a lower confidence
            b2 = reel._word_boxes(ImageOps.invert(ImageOps.autocontrast(im.convert('L'))), TEXT_CONF_2, 4)
            b += b2 or []
        b = [w for w in b if _wordlike(w[0])]
        _WORDS[k] = [(w, l / im.width, t / im.height, r / im.width, bt / im.height) for w, l, t, r, bt in b]
        SPENT[0] += time.time() - t0
    return _WORDS[k]


def _wordlike(w):
    """A real word, not texture read as letters: 'SSS', 'WwW', 'lll' (one letter repeated) and strings with no vowel
    longer than three letters are dropped."""
    lw = w.lower()
    if len(set(lw)) == 1:
        return False
    if len(lw) > 3 and not any(c in 'aeiouy' for c in lw):
        return False
    return True


def _inter(a, b):
    x0, y0, x1, y1 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    return max(0.0, x1 - x0) * max(0.0, y1 - y0)


def _area(a):
    return max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])


def _cut(box, win, sides='lrtb'):
    """True when `box` runs past an edge of `win` that it also crosses (part in, part out)."""
    l, t, r, b = box
    x0, y0, x1, y1 = win
    return (('l' in sides and l < x0 - EDGE < r) or ('r' in sides and l < x1 + EDGE < r) or
            ('t' in sides and t < y0 - EDGE < b) or ('b' in sides and t < y1 + EDGE < b))


TOUCH = 0.012            # the cover: a figure box this close to an edge of the window runs past it (boxes stop at the image)


def _touch(box, win, sides='lrtb'):
    """True when `box` reaches an edge of `win` on any of `sides`. Detector boxes stop at the picture's own edge, so a body
    running off the bottom never "crosses" it; on the cover reaching the edge is being cut (the PUBG hand, 5 Dec 2026)."""
    l, t, r, b = box
    x0, y0, x1, y1 = win
    if r <= x0 or l >= x1 or b <= y0 or t >= y1:
        return False
    return (('l' in sides and l <= x0 + TOUCH) or ('r' in sides and r >= x1 - TOUCH) or
            ('t' in sides and t <= y0 + TOUCH) or ('b' in sides and b >= y1 - TOUCH))


def _under(box, win, mask):
    """Share of `box` (image coordinates) that lands under our text in `mask` (L image of the output frame)."""
    if mask is None:
        return 0.0
    x0, y0, x1, y1 = win
    W, H = mask.size
    l = max(0, int((box[0] - x0) / (x1 - x0) * W)); r = min(W, int((box[2] - x0) / (x1 - x0) * W))
    t = max(0, int((box[1] - y0) / (y1 - y0) * H)); b = min(H, int((box[3] - y0) / (y1 - y0) * H))
    if r <= l or b <= t:
        return 0.0
    return ImageStat.Stat(mask.crop((l, t, r, b))).mean[0] / 255.0


def _flat(im):
    """Share of the window's cells that are flat (wall, sky, ground, fog), and the mean luma."""
    g = im.convert('L').resize((CELLS[0] * 8, CELLS[1] * 8))
    flat = 0
    for i in range(CELLS[0]):
        for j in range(CELLS[1]):
            if ImageStat.Stat(g.crop((i * 8, j * 8, i * 8 + 8, j * 8 + 8))).stddev[0] < FLAT_STD:
                flat += 1
    return flat / (CELLS[0] * CELLS[1]), ImageStat.Stat(g).mean[0]


def _lit_face(path, win):
    """True when the detector found a face in the window whose own brightness reads (a dark scene lit on the face)."""
    try:
        f = detect([path])[0].get('face')
        if not f or _inter(f[:4], win) < 0.5 * _area(f[:4]):
            return False
        im = Image.open(path).convert('L')
        W, H = im.size
        box = (round(f[0] * W), round(f[1] * H), round(f[2] * W), round(f[3] * H))
        return ImageStat.Stat(im.crop(box)).mean[0] >= DIM + 15
    except Exception:                            # noqa: BLE001
        return False


def _heads(det, win):
    """Every face or head in the picture big enough to be a subject: the face models' finds and the tops of tall person
    boxes (painted or stylised faces the face model misses), in image coordinates."""
    wh = win[3] - win[1]
    out = [tuple(f[:4]) for f in (det.get('faces') or []) + ([det['face']] if det.get('face') else [])]
    for x in det.get('boxes') or []:
        if x[4] == 0 and x[5] >= 0.5 and x[3] - x[1] >= 0.25:
            x0, y0, x1, y1 = x[:4]
            bw, bh = x1 - x0, y1 - y0
            cx, hw = (x0 + x1) / 2, min(bw * 0.3, bh * 0.12)
            out.append((cx - hw, y0, cx + hw, y0 + min(bh * 0.22, hw * 2.6)))
    return [h for h in out if (h[3] - h[1]) / wh >= FACE_MIN]


COVER_UNDER_FACE = 0.02   # the cover (Mohammad, 5 Dec 2026, 2): the hook never covers the face
COVER_UNDER_FIGURE = 0.15  # nor more than a sliver of the figure
COVER_FIGURE_H = 0.35      # with no face found, a figure this tall (share of the window) or it is a hand, a back or a crowd
BAR_LUMA = 14              # a row or column this dark across the whole width is a letterbox bar (rule 4)


def unbar(path):
    """The frame with its black bars cropped off (Mohammad, 5 Dec 2026, 4: a letterboxed frame is never used as it comes):
    a copy beside it when the rows at the top and bottom (or the columns at the sides) are black across the frame, else
    the path itself."""
    try:
        im = Image.open(path).convert('L')
        W, H = im.size
        g = im.resize((max(1, W // 4), max(1, H // 4)))
        w, h = g.size
        px = g.load()
        row = lambda y: max(px[x, y] for x in range(0, w, 2)) < BAR_LUMA + 10 and sum(px[x, y] for x in range(w)) / w < BAR_LUMA
        col = lambda x: max(px[x, y] for y in range(0, h, 2)) < BAR_LUMA + 10 and sum(px[x, y] for y in range(h)) / h < BAR_LUMA
        t = 0
        while t < h // 3 and row(t):
            t += 1
        b = h - 1
        while b > h - h // 3 and row(b):
            b -= 1
        l = 0
        while l < w // 3 and col(l):
            l += 1
        r = w - 1
        while r > w - w // 3 and col(r):
            r -= 1
        if t + (h - 1 - b) + l + (w - 1 - r) < max(2, round(0.02 * h)):
            return path
        box = (l * 4 + 4 if l else 0, t * 4 + 4 if t else 0, (r + 1) * 4 - 4 if r < w - 1 else W, (b + 1) * 4 - 4 if b < h - 1 else H)
        if box[2] - box[0] < W * 0.5 or box[3] - box[1] < H * 0.5:
            return path                          # mostly black: a fade, not bars
        out = os.path.splitext(path)[0] + '-ub.png'
        Image.open(path).crop(box).save(out)
        return out
    except Exception:                            # noqa: BLE001  never a hold
        return path


SOFT_COVER = 5.5        # the cover's sharpness floor, above SOFT (Mohammad, 5 Dec 2026: Iron Man's cover was motion-blurred)


def judge(path, win=(0.0, 0.0, 1.0, 1.0), mask=None, sides='lrtb', text=True, strict=False, cover=False):
    """The verdict on image `path` shown through window `win` (normalised x0, y0, x1, y1 of the image), with our text
    where `mask` is white. `sides`: the window edges that are ours to choose (a full-height 9:16 crop: 'lr'), where a
    figure cut is our crop's doing; a face cut by any edge fails. Returns {ok, why, score, subject}."""
    im = Image.open(path).convert('RGB')
    W, H = im.size
    crop = im.crop((round(win[0] * W), round(win[1] * H), round(win[2] * W), round(win[3] * H)))
    why = []
    flat, luma = _flat(crop)
    dark = luma < DARK                           # black counts only with nothing to see in it (noir trailers)
    g = crop.convert('L').resize((360, 640) if crop.height > crop.width else (640, 360))
    edge = ImageStat.Stat(g.filter(ImageFilter.FIND_EDGES)).mean[0]
    if edge < (SOFT_COVER if strict else SOFT):  # the cover is never a blurred or motion-smeared frame (5 Dec 2026)
        why.append(f'soft or blurred ({edge:.1f})')
    if DARK <= luma < DIM and not _lit_face(path, win):   # a dark scene with a lit face is fine (Tony Stark, 5 Dec 2026)
        why.append('too dark')
    elif luma > BLOWN:
        why.append('washed out')
    det = detect([path])[0]
    warea = _area(win)
    share = 0.1 if strict else 0.5               # strict (the cover, 4 Dec 2026): text cut by the frame's edge counts too
    text = [w for w, *b in words(path) if _inter(b, win) > share * _area(b)] if text else []
    if not strict and len(set(w.lower() for w in text)) < 2 and not any(len(w) >= 6 for w in text):
        text = []                                # one short word is texture read as letters ('File', 'thy', 'Wiese')
    if any(re.search(r'present|productions|rated|esrb|pegi|cero|copyright|©|pre-?order|wishlist|available now|coming soon|exceptional|superb|\d/(?:5|10)\b',
                     w, re.I) for w in text):   # a slate, a rating card or a closing card, on every frame (4 Dec 2026)
        why.append('a publisher slate or title card')
    read = [b for _, *b in words(path)] if text is not False else []
    text += [] if text is False else ['[text]' for b in det.get('text', []) if _inter(b, win) > share * _area(b)
             and (strict or b[3] <= TEXT_BANDS[0] or b[1] >= TEXT_BANDS[1] or any(_inter(b, r) > 0 for r in read))]
    if text:
        why.append('source text: ' + ' '.join(text[:4]))
    if strict:                                   # a sign or text cut by the frame's edge ("POLAR S", 4 Dec 2026, 20:30)
        allb = [b for _, *b in words(path)] + list(det.get('text', []))
        ex = 0.01 * (win[2] - win[0])
        if any(_inter(b, win) > 0 and (b[0] < win[0] + ex < b[2] or b[0] < win[2] - ex < b[2]) for b in allb):
            why.append('text cut by the edge')
    face = det['face']
    proxy = bool(face) and len(face) > 4         # a head from a person box, not a face the face model found
    face = tuple(face[:4]) if face else None
    if cover and proxy:                          # the cover (Mohammad, 5 Dec 2026, 1): a head guessed from a body box is a
        face = None                              # back, a side or a helmet; only a face the face model found counts
    if face and (_inter(face, win) < 0.3 * _area(face) or (face[3] - face[1]) / (win[3] - win[1]) < FACE_MIN):
        face = None                              # outside our window, or too small to be the subject
    figs = [b for b in det['boxes'] if _inter(b[:4], win) > 0.3 * _area(b[:4]) and _area(b[:4]) / warea >= SUBJECT_MIN]
    figb = max(figs, key=lambda b: _area(b[:4])) if figs else None
    fig = figb[:4] if figb else None
    vehicle = bool(figb and len(figb) > 4 and 1 <= int(figb[4]) <= 8)   # a car, a bike, a plane: the subject of a racing
                                                                          # or vehicle game (GT7, 7 Dec 2026), judged whole
    subject = 'face' if face else 'figure' if fig else None
    if dark and not subject:
        why.append('black')
    if not subject and flat > FLAT_MAX:
        why.append(f'no clear subject ({flat:.0%} empty)')
    elif subject and flat > FLAT_MAX_SUBJECT:
        why.append(f'mostly empty ({flat:.0%})')
    if cover and any(_inter(h, win) > 0 and _inter(h, win) < 0.97 * _area(h) or _touch(h, win)
                     for h in _heads(det, win) if _inter(h, win) > 0):
        why.append('face cut by the edge')       # the cover (Mohammad, 5 Dec 2026, 4): any face or head the window cuts,
                                                 # however little of it is left inside (Crusader Kings 3: the king's face)
    if face and 'face cut by the edge' not in why:
        if _cut(face, win, sides if proxy else 'lrtb') or (cover and _touch(face, win)):
            why.append('face cut by the edge')
        elif _under(face, win, mask) > (COVER_UNDER_FACE if cover else UNDER_FACE):
            why.append('face under our text')
    if fig:
        if (_touch(fig, win, ('t' if cover == 'half' else 'lrt') if face else 'lrtb') if cover
                else _cut(fig, win, sides)):        # the cover: whole (5 Dec, 2); a split half is 540 px wide, so a
                                                    # figure with its face whole may run off the half's sides
            why.append('figure cut by the edge')
        elif _under(fig if strict else (fig[0], fig[1], fig[2], fig[1] + (fig[3] - fig[1]) * 0.6), win, mask) > \
                (COVER_UNDER_FIGURE if cover else UNDER_FIGURE):
            why.append('figure under our text')  # the cover: the whole figure, legs too (Guilty Gear bear, 4 Dec 2026)
    if cover and not face:                       # the cover (5 Dec 2026, 1): a known character's face or full figure;
        if not fig:                              # a hand, an object or scenery is used only when nothing else exists
            why.append('no character (an object, a hand or scenery)')
        elif vehicle:                            # a vehicle has no face and is wide, not tall: whole and big enough
            pass                                 # is enough (Mohammad, 7 Dec 2026: rules rejecting a normal trailer)
        elif (fig[3] - fig[1]) / (win[3] - win[1]) < COVER_FIGURE_H:
            why.append('figure too small or partial (a hand, a back, a crowd)')
        elif strict:                             # a frame of the footage (6 Dec 2026: Phantom Blade Zero and Iron Man
            why.append('no face toward the camera (a figure from behind, a helmet or a side)')   # covers showed backs)
    main = face or fig
    score = {'face': 2.0, 'figure': 1.2, None: 0.4}[subject] - 0.6 * flat
    if main:
        score += min(_area(main) / warea, 0.3)
        cx = ((main[0] + main[2]) / 2 - win[0]) / (win[2] - win[0])
        score -= 0.4 * abs(cx - 0.5)
    score -= 3.0 * len(why)
    if cover:
        subject = 'face' if face else 'figure' if fig else None
    return {'ok': not why, 'why': why, 'score': round(score, 3), 'subject': subject, 'sharp': round(edge, 2),
            'box': [round(v, 4) for v in main] if main else None}


def best_window(path, ww, mask=None, prefer=None, steps=21, text=True, strict=False, cover=False):
    """The 9:16 window (full height, `ww` of the image's width) that passes and frames the subject best: (focus,
    verdict). `prefer` (a focus) breaks ties. When none passes, the best scoring one, its verdict carrying why."""
    best = None
    for k in range(steps):
        f = k / (steps - 1)
        x0 = (1 - ww) * f
        v = judge(path, (x0, 0.0, x0 + ww, 1.0), mask, sides='lr', text=text, strict=strict, cover=cover)
        key = (v['ok'], v['score'] - (0.2 * abs(f - prefer) if prefer is not None else 0))
        if best is None or key > best[0]:
            best = (key, f, v)
    return best[1], best[2]


def mask_from(layer_png, grow=24):
    """Our text layer (RGBA) as a mask: white where we draw letters, numbers, chips and art, grown by `grow` px so a
    face never touches them. Dark shading bands and shadows (the readability band under a chart row) are not text and
    are left out: only pixels that are opaque and light, or saturated (chips, accent numbers), count."""
    im = Image.open(layer_png).convert('RGBA')
    a = im.split()[3]
    hsv = im.convert('RGB').convert('HSV')
    _, sat, val = hsv.split()
    from PIL import ImageChops
    light = ImageChops.lighter(val.point(lambda v: 255 if v > 110 else 0), sat.point(lambda v: 255 if v > 120 else 0))
    m = ImageChops.multiply(a.point(lambda v: 255 if v > 120 else 0), light)
    return m.filter(ImageFilter.MaxFilter(grow * 2 + 1)) if grow else m


def mask_boxes(boxes, size=(1080, 1920)):
    """A mask from rectangles (output pixels), for layouts whose text layer is drawn later."""
    m = Image.new('L', size, 0)
    d = ImageDraw.Draw(m)
    for b in boxes:
        d.rectangle(b, fill=255)
    return m


def contained(src, out, size=(1080, 1920), mask=None):
    """Rule 4's last step: the picture whole (box art, or a screenshot no window can frame) over a blurred, dimmed copy
    of itself. It is placed, and if needed shrunk (to 60% of the width at most), where it overlaps our text least."""
    im = Image.open(src).convert('RGB')
    W, H = size
    k = max(W / im.width, H / im.height)
    bg = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    bg = bg.crop(((bg.width - W) // 2, (bg.height - H) // 2, (bg.width - W) // 2 + W, (bg.height - H) // 2 + H))
    bg = bg.filter(ImageFilter.GaussianBlur(40)).point(lambda v: int(v * 0.5))
    m = mask.resize(size) if mask is not None else None
    best = None
    for share in (1.0, 0.85, 0.7, 0.6):
        s = min((W - 80) * share / im.width, H * 0.42 / im.height)
        fw, fh = round(im.width * s), round(im.height * s)
        for y in range(240, H - 440 - fh + 1, 40):
            for x in sorted({(W - fw) // 2, 40, W - 40 - fw}):
                over = ImageStat.Stat(m.crop((x, y, x + fw, y + fh))).mean[0] / 255 if m is not None else 0.0
                key = (round(over, 2), -share, abs(y - 420))
                if best is None or key < best[0]:
                    best = (key, x, y, fw, fh)
        if best[0][0] <= 0.05:
            break
    _, x, y, fw, fh = best
    fg = im.resize((fw, fh), Image.LANCZOS)
    sh = Image.new('L', size, 0)
    ImageDraw.Draw(sh).rectangle([x - 6, y - 6, x + fw + 6, y + fh + 6], fill=170)
    bg.paste((0, 0, 0), (0, 0), sh.filter(ImageFilter.GaussianBlur(18)))
    bg.paste(fg, (x, y))
    bg.save(out, quality=94)
    return out


def tile(path, win, mask=None, w=270):
    """The frame as cropped, at sheet size, our text area tinted so a face under it shows."""
    im = Image.open(path).convert('RGB')
    W, H = im.size
    c = im.crop((round(win[0] * W), round(win[1] * H), round(win[2] * W), round(win[3] * H)))
    c = c.resize((w, max(1, round(c.height * w / c.width))), Image.LANCZOS)
    if mask is not None:
        m = mask.resize(c.size).point(lambda v: 70 if v else 0)
        c.paste((40, 182, 246), (0, 0), m)
    return c


def sheet(entries, out, w=270):
    """Rule 5: every chosen frame as cropped, in one image: entries [(label, PIL tile, verdict)]. A failed verdict is
    framed in red with its reason; a pass in azure."""
    if not entries:
        return None
    cols = min(6, len(entries))
    th = max(t.height for _, t, _ in entries)
    rows = (len(entries) + cols - 1) // cols
    sh = Image.new('RGB', (cols * (w + 12) + 12, rows * (th + 64) + 12), (20, 19, 50))
    d = ImageDraw.Draw(sh)
    for i, (label, t, v) in enumerate(entries):
        x, y = 12 + (i % cols) * (w + 12), 12 + (i // cols) * (th + 64)
        sh.paste(t, (x, y))
        col = (40, 182, 246) if v.get('ok') else (230, 70, 60)
        d.rectangle([x - 3, y - 3, x + t.width + 2, y + t.height + 2], outline=col, width=3)
        d.text((x, y + th + 6), label[:40], fill=(244, 243, 255))
        d.text((x, y + th + 24), ('PASS ' + (v.get('subject') or 'scene')) if v.get('ok') else
               ('FIX ' + '; '.join(v.get('why', []))[:44]), fill=col)
        if v.get('note'):
            d.text((x, y + th + 42), str(v['note'])[:44], fill=(201, 200, 230))
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    sh.save(out, quality=88)
    return out


# ---- rule 6: the per-game art file --------------------------------------------------------------------------------

def game_key(name):
    return re.sub(r'[^a-z0-9]+', ' ', str(name or '').lower()).strip()


def load():
    try:
        return json.load(open(ART, encoding='utf-8'))
    except (OSError, ValueError):
        return {}


SKIP = set()             # kept art the assets station found to be another game's (B2, 11 Dec 2026); empty as before


def recall(game, kinds=None):
    """Good picks remembered for `game`, best first: [{kind, url|repo, focus, at, ...}]."""
    picks = load().get(game_key(game), [])
    return [p for p in picks if (not kinds or p.get('kind') in kinds) and not (SKIP and p.get('url') in SKIP)]


COVER_KEEP = 8           # covers remembered per game (9 Dec 2026: no repeated cover art on the grid)


def _store(art, game, pick, limit=12):
    k = game_key(game)
    sig = lambda p: (p.get('kind') == 'cover', p.get('url') or p.get('repo'), p.get('t'))
    old = [p for p in art.get(k, []) if sig(p) != sig(pick)]
    order = {'keyart': 0, 'trailer': 1, 'screenshot': 2, 'boxart': 3}
    picks = sorted([p for p in [pick] + old if p.get('kind') != 'cover'], key=lambda p: order.get(p.get('kind'), 4))
    covers = [p for p in [pick] + old if p.get('kind') == 'cover'][:COVER_KEEP]   # newest first
    art[k] = picks[:limit] + covers


def dhash(path, size=8):
    """A 64-bit difference hash of a picture (the same art fetched from two URLs reads within a few bits), or None."""
    try:
        im = Image.open(path).convert('L').resize((size + 1, size))
        px = list(im.getdata())
        bits = [px[r * (size + 1) + c] > px[r * (size + 1) + c + 1] for r in range(size) for c in range(size)]
        return sum(1 << i for i, b in enumerate(bits) if b)
    except Exception:                            # noqa: BLE001
        return None


def recent_covers(game, days=14):
    """The cover art used for `game` in the last `days` days: [{url, hash, name, at}] (9 Dec 2026)."""
    now = time.time()
    out = []
    for p in recall(game, ['cover']):
        try:
            t = time.mktime(time.strptime(p.get('at', ''), '%Y-%m-%d'))
        except (TypeError, ValueError):
            continue
        if now - t <= days * 86400 + 86400:
            out.append(p)
    return out


def recent_covers_all(days=1, skip_game=None):
    """Cover art any Reel used in the last `days` days, whatever its game (order 9 Dec 2026 Part 3, guard 3): the same
    art is not on two covers within 24 hours. Entries carry their game key as "game"."""
    now = time.time()
    skip = game_key(skip_game) if skip_game else None
    out = []
    for k, picks in load().items():
        if k == skip:
            continue
        for p in picks:
            if p.get('kind') != 'cover':
                continue
            try:
                t = time.mktime(time.strptime(p.get('at', ''), '%Y-%m-%d'))
            except (TypeError, ValueError):
                continue
            if now - t <= days * 86400 + 86400:      # dates are days: yesterday's and today's covers count
                out.append(dict(p, game=k))
    return out


def merge(path):
    """Fold a render's picks ($RUNNER_TEMP/art-picks.json, one per line) into the art file, after the workflow's reset
    to the latest main, so parallel renders never overwrite each other's picks."""
    art = load()
    n = 0
    for ln in open(path, encoding='utf-8'):
        if ln.strip():
            d = json.loads(ln)
            _store(art, d['game'], d['pick'])
            n += 1
    os.makedirs(os.path.dirname(ART), exist_ok=True)
    json.dump(art, open(ART, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, sort_keys=True)
    print(f'framepick: {n} picks merged into {os.path.relpath(ART)}')


def remember(game, pick, limit=12):
    """Add a passing pick for `game` (kind keyart | trailer | screenshot | boxart; url, or file and t for a trailer
    moment; focus) to the art file, newest first, no duplicates. A pick without a url or repo path is not kept (nothing
    to fetch next time). Never raises."""
    try:
        if not game or not (pick.get('url') or pick.get('repo')):
            return False
        pick = dict(pick, at=time.strftime('%Y-%m-%d'))
        art = load()
        _store(art, game, pick, limit)
        os.makedirs(os.path.dirname(ART), exist_ok=True)
        json.dump(art, open(ART, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, sort_keys=True)
        if os.environ.get('RUNNER_TEMP'):        # the workflow merges these after its reset to main
            with open(os.path.join(os.environ['RUNNER_TEMP'], 'art-picks.json'), 'a', encoding='utf-8') as fh:
                fh.write(json.dumps({'game': game, 'pick': pick}, ensure_ascii=False) + '\n')
        return True
    except Exception as e:                       # noqa: BLE001
        print(f'framepick: art file not written: {e}', file=sys.stderr)
        return False


def fetch(url, folder):
    """A remembered picture on disk (cached by its url), or None."""
    os.makedirs(folder, exist_ok=True)
    dst = os.path.join(folder, 'art-' + hashlib.sha1(url.encode()).hexdigest()[:12] + '.jpg')
    if not os.path.exists(dst):
        subprocess.run(['curl', '-sL', '-m', '40', '-o', dst, url], capture_output=True)
    try:
        Image.open(dst).verify()
        return dst
    except Exception:                            # noqa: BLE001
        return None


def video_frame(f, t, out, width=1280):
    """One frame of video `f` at `t` seconds, `width` wide, as a png; None when nothing decodes there."""
    subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-ss', f'{max(0.0, t):.2f}', '-i', f, '-frames:v', '1',
                    '-vf', f'scale={width}:-2', out], capture_output=True)
    return out if os.path.exists(out) else None


OFFICIAL_PAGES = ('nintendo.com', 'playstation.com', 'xbox.com', 'store.steampowered.com', 'rockstargames.com',
                  'ea.com', 'ubisoft.com', 'square-enix-games.com', 'capcom.com', 'bandainamcoent.com', 'sega.com',
                  'hoyoverse.com', 'bethesda.net', 'blizzard.com', 'epicgames.com')


def _og_image(url):
    """The page's og:image (an official game page's key art), or None."""
    import urllib.request
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (DigitalLounge render)'})
        html = urllib.request.urlopen(req, timeout=8).read(600000).decode('utf-8', 'ignore')
    except Exception:                            # noqa: BLE001
        return None
    m = (re.search(r'<meta[^>]+property=["\']og:image(?::secure_url)?["\'][^>]+content=["\']([^"\']+)', html, re.I) or
         re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image', html, re.I))
    return m.group(1).replace('&amp;', '&') if m and m.group(1).startswith('https://') else None


STEAM_ASSETS = 'https://api.steampowered.com/IStoreBrowseService/GetItems/v1/'
STEAM_CDN = 'https://shared.akamai.steamstatic.com/store_item_assets/'
_STEAM = {}


def steam_assets(app):
    """{'portrait', 'hero', 'logo', 'header'} urls for a Steam app from the store's own asset list. Newer apps keep their
    art under hashed paths, so the old fixed addresses (library_600x900_2x.jpg, logo.png) answer 404: Taskbar & Dragons
    (5099520) on 7 Dec 2026 went out with a plain-text cover for that reason. The old addresses follow as a fallback."""
    app = int(app)
    if app in _STEAM:
        return _STEAM[app]
    import urllib.parse
    import urllib.request
    old = f'https://cdn.akamai.steamstatic.com/steam/apps/{app}/'
    out = {'portrait': [], 'hero': [], 'logo': [], 'header': []}
    try:
        q = json.dumps({'ids': [{'appid': app}], 'context': {'language': 'english', 'country_code': 'US'},
                        'data_request': {'include_assets': True}})
        req = urllib.request.Request(STEAM_ASSETS + '?' + urllib.parse.urlencode({'input_json': q}),
                                     headers={'User-Agent': 'Mozilla/5.0'})
        a = (json.load(urllib.request.urlopen(req, timeout=15))['response']['store_items'][0].get('assets') or {})
        fmt = a.get('asset_url_format')
        if fmt:
            u = lambda k: STEAM_CDN + fmt.replace('${FILENAME}', a[k]) if a.get(k) else None
            for k, keys in (('portrait', ('library_capsule_2x', 'library_capsule', 'hero_capsule_2x')), ('hero', ('library_hero_2x', 'library_hero')),
                            ('logo', ('library_logo_2x', 'library_logo')), ('header', ('header_2x', 'header'))):
                out[k] += [x for x in (u(n) for n in keys) if x]
    except Exception as e:                      # noqa: BLE001  the old addresses still serve older apps
        print(f'framepick: steam assets for {app}: {type(e).__name__}', flush=True)
    out['portrait'].append(old + 'library_600x900_2x.jpg')
    out['hero'].append(old + 'library_hero.jpg')
    out['logo'].append(old + 'logo.png')
    out['header'].append(old + 'header.jpg')
    _STEAM[app] = out
    return out


def keyart(job, folder, game=None):
    """Official key art for the cover (Mohammad, 5 Dec 2026, 6: key art beats a weak frame every time), local paths, best
    first: the job's own key art footage, the game-art file's key art, Steam's library art (the tall 600x900 capsule at
    2x, then the hero) for every Steam app in the job, then the og:image of the job's official game page. `game` limits
    it to one game's footage (the split cover). Never raises; [] when none can be fetched."""
    out, seen = [], set()

    def add(p):
        if p and p not in seen and os.path.exists(p):
            seen.add(p)
            out.append(p)
    items = [it for it in job.get('footage') or [] if isinstance(it, dict) and
             (game is None or not it.get('game') or game_key(it['game']) == game_key(game))]
    for it in items:
        if it.get('kind') == 'keyart' and it.get('file'):
            add(os.path.join(folder, it['file']))
    for it in items:                             # the story's own official stills (press art, store images)
        f = str(it.get('file') or '')
        if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp')) and '-gfx-' not in f and it.get('kind') != 'photo':
            add(os.path.join(folder, f))
    for p in recall(game or job.get('game'), ['keyart'])[:2]:
        if p.get('url'):
            add(fetch(p['url'], os.path.join(folder, 'art')))
    apps = []
    for it in items:
        if it.get('steam') and int(it['steam']) not in apps:
            apps.append(int(it['steam']))
    m = re.match(r'steam:(\d+)', str(job.get('footage_source') or ''))
    if m and int(m.group(1)) not in apps and game is None:
        apps.append(int(m.group(1)))
    for app in apps[:2]:
        sa = steam_assets(app)
        for kind in ('portrait', 'hero', 'header'):
            for url in sa[kind]:                # the first address that answers, for each kind
                got = fetch(url, os.path.join(folder, 'art'))
                if got and os.path.exists(got):
                    add(got)
                    break
    pages = [job.get('footage_source')] if game is None or game_key(game) == game_key(job.get('game') or '') or \
        game_key(job.get('game_short') or '') in game_key(game) else []
    pages += [it.get('page') for it in items if it.get('page')]
    for pg in pages:
        if pg and any(h in pg for h in OFFICIAL_PAGES) and not pg.startswith('steam:'):
            img = _og_image(pg)
            if img:
                add(fetch(img, os.path.join(folder, 'art')))
    print(f'framepick: key art found: {len(out)} ({", ".join(os.path.basename(x) for x in out[:4]) or "none"})', flush=True)
    return out



if __name__ == '__main__':                        # framepick.py judge <image> [x0 y0 x1 y1]
    if len(sys.argv) > 2 and sys.argv[1] == 'judge':
        win = tuple(map(float, sys.argv[3:7])) if len(sys.argv) >= 7 else (0, 0, 1, 1)
        print(json.dumps(judge(sys.argv[2], win), ensure_ascii=False))
    elif len(sys.argv) > 2 and sys.argv[1] == 'merge':
        merge(sys.argv[2])
    elif len(sys.argv) > 2 and sys.argv[1] == 'best':
        print(json.dumps(best_window(sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 0.316)))
    else:
        print(__doc__)
