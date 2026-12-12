"""The same picture in different versions is one picture (Mohammad, 12 Dec 2026).

Case: until-dawn-2-music-blanck-mass-ella-boh-playstation-blog-reel-v1 (12 Dec 07:49Z) showed six stills that were all
the same skull key art: without and with the logo, two near-identical crops, the red Digital Deluxe version and the
Deluxe pack shot. "No image twice" passed them because they were six files.

same(a, b) compares what two pictures show, not the files: the same artwork in another crop, size, colour grade or
edition, or with and without a logo, counts as one picture. Two measures, either one is enough:
  1. a perceptual hash of the whole picture (DCT of a 32x32 grey copy), within HASH_BITS of 64 bits: size, light
     grading, compression and small logo changes;
  2. local features (ORB on an equalised grey copy, so a colour edition reads the same), matched with Lowe's ratio
     test and confirmed by a RANSAC homography: crops, pack shots, the art placed on a box, a logo added.
The model's look (templates/quality.py look, when its key is set) is a second opinion the caller may add; this module
needs no key and no network beyond fetching the pictures.

groups(paths) clusters pictures into distinct artworks. CLI:
  python3 templates/samepic.py <img> <img> ...     prints the groups and why each pair matched
"""
import hashlib
import os
import sys
import urllib.request

HASH_BITS = 10           # of 64: within this, the same picture
ORB_N = 1500
RATIO = 0.75
MIN_INLIERS = 18         # matched points that one geometric transform explains
MIN_INLIER_SHARE = 0.25  # of the good matches
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36'
CACHE = os.environ.get('SAMEPIC_CACHE') or os.path.join(os.environ.get('DXB_CACHE') or '/tmp', 'samepic')


def fetch(src):
    """A local path for a picture: a file as is, a URL fetched once into the cache."""
    if not str(src).startswith('http'):
        return src if os.path.exists(src) else None
    os.makedirs(CACHE, exist_ok=True)
    p = os.path.join(CACHE, hashlib.sha1(src.encode()).hexdigest())
    if not os.path.exists(p):
        try:
            req = urllib.request.Request(src, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=20) as r:
                data = r.read(30_000_000)
            open(p, 'wb').write(data)
        except Exception:                           # noqa: BLE001
            return None
    return p


def _grey(path, side=800, dims=None):
    import cv2
    im = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
    if im is None:
        try:                                        # webp/avif cv2 cannot read: Pillow
            from PIL import Image
            import numpy as np
            im = np.array(Image.open(path).convert('L'))
        except Exception:                           # noqa: BLE001
            return None
    h, w = im.shape[:2]
    if dims is not None:
        dims.extend([w, h])
    s = side / max(h, w)
    if s < 1:
        im = cv2.resize(im, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
    return im


def phash(im):
    import cv2
    import numpy as np
    small = cv2.resize(im, (32, 32), interpolation=cv2.INTER_AREA).astype('float32')
    d = cv2.dct(small)[:8, :8]
    med = np.median(d[1:].flatten()) if d.size else 0
    return (d > med).flatten()


def _feat(im):
    import cv2
    eq = cv2.equalizeHist(im)
    orb = cv2.ORB_create(nfeatures=ORB_N)
    return orb.detectAndCompute(eq, None)


class Pic:
    def __init__(self, src):
        self.src = src
        self.path = fetch(src)
        dims = []
        self.im = _grey(self.path, dims=dims) if self.path else None
        self.size = tuple(dims) if dims else (0, 0)
        self.ok = self.im is not None
        self.hash = phash(self.im) if self.ok else None
        self._f = None

    def feat(self):
        if self._f is None and self.ok:
            self._f = _feat(self.im)
        return self._f


def same(a, b):
    """(True/False, why) for two Pic objects (or sources)."""
    import cv2
    import numpy as np
    a = a if isinstance(a, Pic) else Pic(a)
    b = b if isinstance(b, Pic) else Pic(b)
    if not (a.ok and b.ok):
        return False, 'not read'
    dist = int(np.count_nonzero(a.hash != b.hash))
    if dist <= HASH_BITS:
        return True, f'hash {dist}/64'
    ka, da = a.feat()
    kb, db = b.feat()
    if da is None or db is None or len(ka) < 8 or len(kb) < 8:
        return False, f'hash {dist}/64, too few features'
    m = cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(da, db, k=2)
    good = [p[0] for p in m if len(p) == 2 and p[0].distance < RATIO * p[1].distance]
    if len(good) < MIN_INLIERS:
        return False, f'hash {dist}/64, {len(good)} matches'
    src = np.float32([ka[g.queryIdx].pt for g in good]).reshape(-1, 1, 2)
    dst = np.float32([kb[g.trainIdx].pt for g in good]).reshape(-1, 1, 2)
    H, mask = cv2.findHomography(src, dst, cv2.RANSAC, 6.0)
    inl = int(mask.sum()) if mask is not None else 0
    if inl >= MIN_INLIERS and inl / len(good) >= MIN_INLIER_SHARE:
        return True, f'same artwork: {inl} of {len(good)} matched points fit one transform'
    return False, f'hash {dist}/64, {inl} of {len(good)} points fit'


def groups(srcs):
    """[[index, ...], ...]: pictures grouped by artwork, in first-seen order; unreadable pictures stand alone."""
    pics = [s if isinstance(s, Pic) else Pic(s) for s in srcs]
    parent = list(range(len(pics)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    why = {}
    for i in range(len(pics)):
        for j in range(i):
            if find(i) == find(j):
                continue
            s, w = same(pics[i], pics[j])
            if s:
                parent[find(i)] = find(j)
                why[(j, i)] = w
    out = {}
    for i in range(len(pics)):
        out.setdefault(find(i), []).append(i)
    return sorted(out.values(), key=lambda g: g[0]), why


if __name__ == '__main__':
    args = sys.argv[1:]
    gs, why = groups(args)
    print(f'{len(args)} pictures, {len(gs)} distinct')
    for g in gs:
        print('  - ' + ' = '.join(os.path.basename(args[i].split('?')[0]) for i in g))
    for (j, i), w in why.items():
        print(f'    {j} ~ {i}: {w}')
