"""Platform chips (Mohammad, 4 Dec 2026): a row of small text chips with the console names, as on the Famitsu Reel,
each in its console's colour (none of our colours is pink). Shown on the cover under the hook and for the first seconds
of the Reel, clear of the top right corner Instagram covers and inside the safe zone. Drawn only from the job's
"platforms" list: no list, no chips; the renderer never guesses. More than four: two rows.

    names(job)                     -> the job's platforms as chip labels, in the job's order, duplicates dropped
    draw(d, labels, x_right, y_bottom, size=CHIP) -> the top of the drawn rows (rows stack upwards from y_bottom)
    row_height(labels, size=CHIP)  -> the height the rows take
    layer(labels, path, y_top)     -> a full-frame transparent PNG with the rows, their top at y_top
"""
import re

CHIP = 34                     # type size; the chip is 1.5 times as tall
GAP = 12                      # between chips, and between rows
PER_ROW = 4
# The console's own colour; the label in white. No pink anywhere: Nintendo is its red, PlayStation its blue.
COLOURS = {
    'PS5': (0, 112, 209), 'PS4': (0, 112, 209), 'PS VR2': (0, 112, 209),
    'Xbox Series X|S': (16, 124, 16), 'Xbox One': (16, 124, 16), 'Xbox': (16, 124, 16),
    'Switch 2': (230, 0, 18), 'Switch': (230, 0, 18),
    'PC': (58, 68, 92), 'Steam': (27, 40, 56), 'Mac': (90, 90, 96), 'Linux': (70, 70, 70),
    'iOS': (40, 40, 44), 'Android': (36, 120, 70), 'Mobile': (40, 40, 44),
    'Meta Quest': (28, 74, 170), 'Steam Deck': (27, 40, 56),
}
ALIASES = [
    (r'^(ps ?5|playstation ?5|playstation|ps|sony playstation)$', 'PS5'), (r'^(ps ?4|playstation ?4)$', 'PS4'), (r'ps ?vr ?2', 'PS VR2'),
    (r'xbox series', 'Xbox Series X|S'), (r'^xbox one$', 'Xbox One'), (r'^xbox$', 'Xbox Series X|S'),
    (r'switch ?2', 'Switch 2'), (r'^(nintendo )?switch( 1)?$', 'Switch'), (r'^nintendo$', 'Switch 2'),
    (r'^(pc|windows|steam ?pc)$', 'PC'), (r'^steam$', 'PC'), (r'steam deck', 'Steam Deck'), (r'^(mac|macos)$', 'Mac'),
    (r'^ios$|iphone|ipad', 'iOS'), (r'^android$', 'Android'), (r'^mobile$', 'Mobile'), (r'quest', 'Meta Quest'),
]


def label(p):
    t = re.sub(r'\s+', ' ', str(p or '').strip())
    for rx, name in ALIASES:
        if re.search(rx, t, re.I):
            return name
    return t


def names(job):
    out = []
    for p in job.get('platforms') or []:
        n = label(p)
        if n and n not in out:
            out.append(n)
    return out


MAIN = ['PS5', 'Xbox Series X|S', 'Switch 2', 'PC', 'Switch', 'PS4', 'Xbox One', 'Steam Deck', 'PS VR2', 'Meta Quest',
        'Mac', 'iOS', 'Android', 'Mobile', 'Linux']
COVER_MAX = 4


def cover(labels):
    """The cover shows at most four chips in one row (Mohammad, 4 Dec 2026, 20:30 Dubai): with more, the four main current
    platforms in this order; the full list stays inside the Reel."""
    if len(labels) <= COVER_MAX:
        return list(labels)
    rank = lambda n: MAIN.index(n) if n in MAIN else len(MAIN) + labels.index(n)
    return sorted(labels, key=rank)[:COVER_MAX]


def _rows(labels):
    return [labels[k:k + PER_ROW] for k in range(0, min(len(labels), 2 * PER_ROW), PER_ROW)]


def row_height(labels, size=CHIP):
    n = len(_rows(labels))
    return 0 if not n else n * int(size * 1.5) + (n - 1) * GAP


def draw(d, labels, x_right, y_bottom, size=CHIP):
    """Rows of chips right to left from x_right, the last row's bottom at y_bottom. Returns the top of the first row."""
    import fast_ar as A
    f = A.F('Bold', size)
    bh = int(size * 1.5)
    rows = _rows(labels)
    y = y_bottom - row_height(labels, size)
    top = y
    for row in rows:
        x = x_right
        for name in row:
            w = d.textlength(name, font=f)
            bw = int(w + 36)
            d.rounded_rectangle([x - bw, y, x, y + bh], radius=9, fill=COLOURS.get(name, (58, 68, 92)) + (255,))
            d.text((x - bw / 2, y + bh / 2 + 1), name, font=f, fill=(255, 255, 255, 255), anchor='mm')
            x -= bw + GAP
        y += bh + GAP
    return top


def fits(labels, room, size=CHIP):
    """True when every row fits `room` px."""
    from PIL import Image, ImageDraw
    import fast_ar as A
    f = A.F('Bold', size)
    d = ImageDraw.Draw(Image.new('L', (10, 10)))
    return all(sum(d.textlength(n, font=f) + 36 for n in row) + GAP * (len(row) - 1) <= room for row in _rows(labels))


def layer(labels, path, y_top, size=CHIP):
    from PIL import Image, ImageDraw
    import reel
    im = Image.new('RGBA', (reel.W, reel.H), (0, 0, 0, 0))
    draw(ImageDraw.Draw(im), labels, reel.W - reel.R, y_top + row_height(labels, size), size)
    im.save(path)
    return path
