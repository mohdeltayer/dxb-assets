"""The opening card of the new default layout (Mohammad, 1 Dec 2026; sample stage, the job opts in with "opener").

About 2 s, full screen 9:16, joined ahead of the finished Reel: it says what the news IS in large type, the news kind
(«عرض جديد»، «موعد الإصدار»، «تحديث مجاني»، «تأجيل»، «متوفر الآن»، «تقرير») over the game's name, on a frame of the news
itself (the Reel's first footage shot: the new trailer or the item the story is about), cropped 9:16 to its subject.
This first frame is the grid cover. The crop checks (half face, cut text, subject) apply here only: the Reel after it
shows the trailer at 16:9, uncropped.

Sound: the trailer's own sound from the two seconds before the Reel's track starts, so the sound runs on into the Reel;
when the track starts under 2 s in, the opening shot's own sound, faded in. Encoded to the Reel's own settings and
joined with the concat demuxer (no re-encode of the Reel).

Job key: "opener": true, or {"text": "<kind words>", "game": "<name>", "secs": 2.0, "focus": 0.5}.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

SECS = 2.0
KIND_SIZES = (132, 120, 108, 96, 86)
GAME_SIZES = (96, 88, 80, 72, 64, 56)
KIND_Y = 1160                 # baseline of the kind words
GAP = 40
FREE = ('مجاني', 'مجانًا', 'مجانا')


def kind_text(job):
    """The news kind in a few words, from the label and the story kind."""
    label = str(job.get('label') or '')
    kind = str(job.get('kind_news') or '').lower()
    text = ' '.join(str(job.get(k) or '') for k in ('headline', 'spoken'))
    if label in ('متوفر الآن', 'تأجيل', 'تقرير', 'تسريب', 'شائعة'):
        return label
    if kind in ('delay',):
        return 'تأجيل'
    if kind in ('release', 'launch', 'out_now'):
        return 'متوفر الآن'
    if kind in ('date',):
        return 'موعد الإصدار'
    if kind in ('update', 'dlc', 'expansion', 'season'):
        return 'تحديث مجاني' if any(w in text for w in FREE) else 'تحديث جديد'
    if kind in ('reveal', 'trailer', 'teaser', 'announcement'):
        return 'عرض جديد'
    if kind in ('free',):
        return 'مجانًا'
    return label or 'خبر جديد'


def game_text(job):
    return str(job.get('game_short') or job.get('game') or '').strip()


def _focus(job, sh, opt):
    if isinstance(opt.get('focus'), (int, float)):
        return float(opt['focus'])
    f = sh[3] if len(sh) > 3 else None
    if isinstance(f, (int, float)):
        return float(f)
    if isinstance(f, list) and f and isinstance(f[0], (list, tuple)) and len(f[0]) > 1:
        return float(f[0][1])
    try:                                          # the crop aims at the subject (the crop checks apply here)
        import reel
        k = reel.autofocus(sh[0], float(sh[1]), SECS)
        if k:
            return float(k[0][1])
    except Exception:                             # noqa: BLE001
        pass
    return 0.5


def card_png(kind, game, path, theme='cold'):
    """The text layer: the kind words large in ink, the game below in the theme accent, on a soft ground band."""
    from PIL import Image, ImageDraw, ImageFilter
    import reel
    A, G = reel.A, reel.G                 # fast_ar (fonts, palette) and ig_ar (safe zone, accents, shaping)
    W, H, L, R = reel.W, reel.H, reel.L, reel.R
    room = W - L - R
    probe = ImageDraw.Draw(Image.new('L', (W, H)))

    def fit(t, sizes, ar=True):
        for s in sizes:
            f = A.F('Bold', s)
            if probe.textlength(t, font=f, **(G.AR if ar else {})) <= room:
                return f, s
        raise ValueError(f'opener: «{t}» does not fit the safe zone at {sizes[-1]} px; shorten the game name (game_short)')
    fk, sk = fit(kind, KIND_SIZES)
    rows = [(kind, fk, sk, A.INK, True)]
    if game:
        fg, sg = fit(game, GAME_SIZES, ar=bool(re.search(r'[؀-ۿ]', game)))
        rows.append((game, fg, sg, G.ACCENTS.get(theme, A.AZURE), bool(re.search(r'[؀-ۿ]', game))))
    y = KIND_Y
    ys = [y]
    for _, _, s, _, _ in rows[1:]:
        y += s + GAP
        ys.append(y)
    top, bot = KIND_Y - sk - 70, ys[-1] + 60
    if top < G.SAFE_TOP or bot > G.SAFE_BOTTOM:
        raise ValueError('opener: the card text leaves the safe zone')
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    band = Image.new('L', (W, H), 0)                       # the soft dark band behind the type (as the headline's)
    ImageDraw.Draw(band).rectangle((0, top, W, bot), fill=200)
    band = band.filter(ImageFilter.GaussianBlur(60))
    ground = Image.new('RGBA', (W, H), A.GROUND + (255,)); ground.putalpha(band); im.alpha_composite(ground)
    d = ImageDraw.Draw(im)
    for (t, f, s, col, ar), yy in zip(rows, ys):
        sh = Image.new('L', (W, H), 0)
        ImageDraw.Draw(sh).text((W - R, yy), t, font=f, fill=255, anchor='rs', **(G.AR if ar else {}))
        shadow = Image.new('RGBA', (W, H), A.GROUND + (255,)); shadow.putalpha(sh.filter(ImageFilter.MaxFilter(7)))
        im.alpha_composite(shadow)
        d.text((W - R, yy), t, font=f, fill=col + (255,), anchor='rs', **(G.AR if ar else {}))
    if kind:
        reel.rtl_starts([kind], 'opener')                  # the kind line opens on an Arabic word
    im.save(path)
    return path


def _probe(video):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-of', 'json', video], capture_output=True, text=True,
                       check=True)
    st = json.loads(r.stdout)['streams']
    v = next(s for s in st if s['codec_type'] == 'video')
    a = next((s for s in st if s['codec_type'] == 'audio'), None)
    return v, a


def build(job, upath, video):
    """Join the opening card ahead of the finished Reel `video` (in place). Returns a note for the log."""
    import reel
    opt = job['opener'] if isinstance(job.get('opener'), dict) else {}
    secs = float(opt.get('secs') or SECS)
    shots = [s for s in job.get('shots') or [] if isinstance(s, list) and len(s) > 2
             and str(s[0]).lower().endswith(('.mp4', '.mov', '.mkv', '.webm', '.m4v'))
             and isinstance(s[1], (int, float))]
    if not shots:
        raise ValueError('opener: no footage shot to take the card picture from')
    sh = shots[0]
    src = os.path.join(upath, sh[0])
    focus = _focus(job, sh, opt)
    kind, game = opt.get('text') or kind_text(job), opt.get('game') or game_text(job)
    v, a = _probe(video)
    num, den = (v.get('r_frame_rate') or '30/1').split('/')
    fps = float(num) / float(den or 1)
    tmp = tempfile.mkdtemp(prefix='opener-')
    try:
        png = card_png(kind, game, f'{tmp}/card.png', job.get('theme') or 'cold')
        track = job.get('track')
        a_src, a_at = src, float(sh[1])
        if isinstance(track, (list, tuple)) and len(track) > 1 and isinstance(track[1], (int, float)) and track[1] >= secs:
            a_src, a_at = os.path.join(upath, track[0]), float(track[1]) - secs   # runs on into the Reel's track
        W, H = reel.W, reel.H
        vf = (f"[0:v]scale=-2:{H}:flags=lanczos,crop={W}:{H}:'(iw-{W})*{focus:.3f}':0,setsar=1,"
              f"fps={fps:.3f},format=yuv420p[bg];[bg][1:v]overlay=0:0[v]")
        ar = int(a['sample_rate']) if a else 48000
        ch = int(a.get('channels') or 2) if a else 2
        af = f"[2:a]aresample={ar},aformat=channel_layouts={'stereo' if ch == 2 else 'mono'},afade=t=in:d=0.3[a]"
        cmd = ['ffmpeg', '-nostdin', '-y', '-v', 'error', '-ss', f'{float(sh[1]):.3f}', '-t', f'{secs:.3f}', '-i', src,
               '-loop', '1', '-t', f'{secs:.3f}', '-i', png, '-ss', f'{a_at:.3f}', '-t', f'{secs:.3f}', '-i', a_src,
               '-filter_complex', vf + ';' + af, '-map', '[v]', '-map', '[a]', '-t', f'{secs:.3f}',
               '-c:v', 'libx264', *reel.FINAL_ENC, '-pix_fmt', v.get('pix_fmt') or 'yuv420p',
               '-profile:v', (v.get('profile') or 'High').lower().replace(' ', ''), '-r', f'{fps:.3f}',
               '-video_track_timescale', str(int(v.get('time_base', '1/15360').split('/')[1])),
               '-c:a', 'aac', '-b:a', '192k', '-ar', str(ar), '-ac', str(ch), f'{tmp}/opener.mp4']
        subprocess.run(cmd, check=True)
        lst = f'{tmp}/list.txt'
        open(lst, 'w').write(f"file '{tmp}/opener.mp4'\nfile '{os.path.abspath(video)}'\n")
        subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy',
                        '-movflags', '+faststart', f'{tmp}/joined.mp4'], check=True)
        shutil.move(f'{tmp}/joined.mp4', video)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return f'opening card «{kind}» / «{game}», {secs:.1f} s from {sh[0]} at {float(sh[1]):.2f} s, crop focus {focus:.2f}'


if __name__ == '__main__':
    j = json.load(open(sys.argv[1], encoding='utf-8'))
    print(kind_text(j), '|', game_text(j))
