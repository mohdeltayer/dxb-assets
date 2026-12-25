"""Full-trailer mode (Mohammad, 10 Dec 2026, after the KOTOR leak Reel v1 cut his uploaded trailer into 9 shuffled
shots, cropped it 3.6x and put our bed under it).

A job with "full_trailer" is rendered here and nowhere else: the whole video, start to end, in its own order, with its
own sound. No shot list, no cuts, no reordering, no audio split, no bed, no effects, no crop beyond the video's own black
bars, enlargement at most 1.5x. The only automatic steps: a black lead-in or end slate trimmed (the job's start and
end), the black-bar crop (only when the bars hold for the whole video), the loudness pass (one plain gain, capped
at -1 dBTP: never a compressor) and the end card. The four hard stops still apply (wrong fact, graphic content, unreadable text, a
video that does not decode). Nothing in softgate, the sound ladder or the picture ladder runs on such a job.

Layout: the band layout. The template ground with the theme's wave lines fills 9:16; the trailer sits at full width in
its own shape in the middle; the chip and the headline in the top band for the whole Reel; the source and footage credit
and two or three story lines in the lower band, never over the picture. The cover is one clear frame of the trailer
(the job's "cover_at") in the same layout, held "cover_secs" (0.7 s by default), silent.

Job keys:
  "full_trailer": {"file": "<uploads file>", "start": 0.45, "end": 134.0, "cover_at": 131.0, "cover_secs": 0.7,
                   "crop": "auto" | "none"}
  "headline" (two lines at most), "label" (the chip), "lines" (2 or 3 story lines), "source", "credit",
  "theme" (fast_ar THEMES key), "jingle" (sonic flavour for the end card), "out".
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time

from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

W, H = 1080, 1920
SAFE_L, SAFE_R, SAFE_T, SAFE_B = 96, 910, 285, 1480
MAX_UP = 1.5                 # never enlarge the trailer past 1.5x (Mohammad, 10 Dec 2026)
HEAD_PX, LINE_PX, CREDIT_PX, CHIP_PX = 76, 56, 40, 44
LUFS = -14.0
BOX_Y = 580                  # chip 295 to 361, headline from 379 (two lines), picture 580 to 1188 for a 16:9 trailer,
                             # credit 1204 and 1256, story lines 1318 and 1390 (ends about 1450, inside 1480)
PREVIEW = bool(os.environ.get('FULLTRAILER_PREVIEW'))   # a session's look with a stand-in font: widths only warn


def _run(cmd):
    return subprocess.run(cmd, check=True, capture_output=True, text=True)


def probe(path):
    r = _run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration,bit_rate:stream=codec_type,width,height,'
              'bit_rate,r_frame_rate', '-of', 'json', path])
    d = json.loads(r.stdout)
    v = next(s for s in d['streams'] if s['codec_type'] == 'video')
    n, dd = v['r_frame_rate'].split('/')
    return {'w': int(v['width']), 'h': int(v['height']), 'dur': float(d['format']['duration']),
            'fps': round(float(n) / float(dd or 1), 2), 'kbps': round(float(v.get('bit_rate') or d['format'].get('bit_rate') or 0) / 1000),
            'audio': any(s['codec_type'] == 'audio' for s in d['streams'])}


def bars(path, start, end):
    """The crop that removes black bars held for the WHOLE stretch, or None. Only a full-width letterbox counts, read
    on frames with picture in them (dark and black frames give no reading); bars that come and go (a scope trailer
    with full-frame shots) are kept, since cropping them would cut the full-frame shots."""
    r = subprocess.run(['ffmpeg', '-hide_banner', '-ss', f'{start}', '-to', f'{end}', '-i', path, '-vf',
                        'fps=1,cropdetect=limit=24:round=2:reset=1', '-f', 'null', '-'], capture_output=True, text=True)
    crops = [tuple(map(int, m)) for m in re.findall(r'crop=(-?\d+):(-?\d+):(-?\d+):(-?\d+)', r.stderr)]
    W0 = max((c[0] for c in crops), default=0)
    if W0 < 0.95 * probe(path)['w']:            # only dark frames: no reading, nothing cropped
        return None
    wide = [c for c in crops if W0 and c[0] >= 0.95 * W0 and c[1] > 0]
    if not crops or len(wide) < 0.6 * len(crops):
        return None
    h = max(c[1] for c in wide)
    y = min(c[3] for c in wide)
    return (W0, h, 0, y)


def font(weight, size):
    import fast_ar as A
    return A.F(weight, size)


def _wrap_right(d, text, f, x_right, y, fill, gap):
    """Lines drawn right-aligned at x_right from y; returns the bottom."""
    import fast_ar as A
    for ln in text.split('\n'):
        d.text((x_right, y), ln, font=f, fill=fill, anchor='ra', **A.AR)
        y += gap
    return y


def overlay(job, box_y, box_h, path):
    """The bands: ground and wave lines over the whole frame, a transparent window for the trailer, chip, headline,
    credit and story lines. Every text block is measured against the safe zone."""
    import fast_ar as A
    theme = job.get('theme') or 'stylized'
    im = A._waves(W, H, theme, seed=sum(map(ord, job['name'])) % 997).convert('RGBA')
    d = ImageDraw.Draw(im)
    problems = []
    # chip
    fc = font('Bold', CHIP_PX)
    label = job.get('label') or ''
    y = SAFE_T + 10
    if label:
        tw = d.textlength(label, font=fc, **A.AR)
        bw, bh = tw + 56, 66
        d.rounded_rectangle([SAFE_R - bw, y, SAFE_R, y + bh], radius=10, fill=A.AZURE)
        d.text((SAFE_R - 28, y + bh / 2 + 2), label, font=fc, fill=A.GROUND, anchor='rm', **A.AR)
        y += bh + 18
    # headline
    fh = font('Bold', HEAD_PX)
    head = job['headline']
    for ln in head.split('\n'):
        if d.textlength(ln, font=fh, **A.AR) > SAFE_R - SAFE_L:
            problems.append(f'headline line too wide: {ln}')
    bottom = _wrap_right(d, head, fh, SAFE_R, y, A.INK, round(HEAD_PX * 1.2)) - round(HEAD_PX * 0.1)
    if bottom > box_y - 12:
        problems.append(f'headline runs into the picture ({bottom} > {box_y - 12})')
    # window
    hole = Image.new('L', (W, H), 255)
    ImageDraw.Draw(hole).rectangle([0, box_y, W, box_y + box_h - 1], fill=0)
    im.putalpha(Image.composite(im.getchannel('A'), Image.new('L', (W, H), 0), hole))
    d = ImageDraw.Draw(im)
    # credit (40 px at least; the footage credit on its own line)
    fcr = font('Medium', CREDIT_PX)
    y = box_y + box_h + 16
    for ln in [x for x in (job.get('source'), job.get('credit')) if x]:
        if d.textlength(ln, font=fcr, **A.AR) > SAFE_R - SAFE_L:
            problems.append(f'credit line too wide: {ln}')
        d.text((SAFE_R, y), ln, font=fcr, fill=A.BODY, anchor='ra', **A.AR)
        y += round(CREDIT_PX * 1.3)
    # story lines
    fl = font('Bold', LINE_PX)
    y += 10
    for ln in job.get('lines') or []:
        if d.textlength(ln, font=fl, **A.AR) > SAFE_R - SAFE_L:
            problems.append(f'story line too wide: {ln}')
        d.text((SAFE_R, y), ln, font=fl, fill=A.INK, anchor='ra', **A.AR)
        y += round(LINE_PX * 1.3)
    if len(job.get('lines') or []) > 3:
        problems.append('more than three story lines')
    if y - round(LINE_PX * 0.3) > SAFE_B:
        problems.append(f'lower band runs past the safe zone ({y} > {SAFE_B})')
    im.save(path)
    return problems


def latin_first(job):
    """Hard stop 3 (unreadable text): a visual line that opens on a Latin letter, a digit or a bracket."""
    bad = []
    for ln in [*job['headline'].split('\n'), *(job.get('lines') or []), job.get('source') or '', job.get('credit') or '']:
        s = ln.strip()
        if s and (re.match(r'[A-Za-z0-9(\[]', s)):
            bad.append(s)
    return bad


def loudness(path, start, end):
    """The loudness pass: one plain gain toward -14 LUFS, never past a -1 dBTP true peak, so the trailer's own mix and
    dynamics stay untouched (loudnorm alone falls back to compression when the gain would clip: KOTOR v2, 10 Dec 2026,
    LRA 11.8 -> 9.2). Returns the volume filter and the measurement."""
    r = subprocess.run(['ffmpeg', '-hide_banner', '-ss', f'{start}', '-to', f'{end}', '-i', path, '-vn', '-af',
                        f'loudnorm=I={LUFS}:TP=-1.0:LRA=20:print_format=json', '-f', 'null', '-'],
                       capture_output=True, text=True)
    m = json.loads(r.stderr[r.stderr.rindex('{'):r.stderr.rindex('}') + 1])
    gain = min(LUFS - float(m['input_i']), -1.0 - float(m['input_tp']))
    m['gain_db'] = round(gain, 2)
    return f'volume={gain:.2f}dB', m


def build(job, src, out):
    """Render the full-trailer Reel at `out`. Returns a dict of what was done (also printed for qc and the card)."""
    import outro
    import reel
    t0 = time.time()
    ft = job['full_trailer']
    info = probe(src)
    start = float(ft.get('start', 0.0))
    end = float(ft.get('end') or info['dur'])
    cover_at = float(ft.get('cover_at', start))
    import hookfirst
    opens = hookfirst.on()                    # the hook-first opening is joined ahead by render_job (25 Dec 2026): no cover here
    cover_s = 0.0 if opens else float(ft.get('cover_secs', 0.7))
    print(f"fulltrailer: source {info['w']}x{info['h']}, {info['fps']} fps, {info['kbps']} kbps video, "
          f"{info['dur']:.2f} s; kept {start:.2f} to {end:.2f} s in order", flush=True)
    crop = bars(src, start, end) if ft.get('crop', 'auto') == 'auto' else None
    cw, ch, cx, cy = crop if crop and (crop[1] < info['h'] - 8 or crop[0] < info['w'] - 8) else (info['w'], info['h'], 0, 0)
    print(f"fulltrailer: black bars: {'cropped to %dx%d' % (cw, ch) if (cw, ch) != (info['w'], info['h']) else 'none held for the whole video, frame kept whole'}",
          flush=True)
    scale = min(W / cw, MAX_UP)
    bw, bh = round(cw * scale / 2) * 2, round(ch * scale / 2) * 2
    print(f'fulltrailer: picture {bw}x{bh} at {scale:.2f}x (cap {MAX_UP}x)', flush=True)
    box_y = BOX_Y if bh <= 620 else max(SAFE_T + 230, SAFE_B - 300 - bh)
    bad = latin_first(job)
    if bad:
        raise SystemExit('fulltrailer: unreadable text (a line opens on a Latin letter, digit or bracket): ' + ' | '.join(bad))
    tmp = tempfile.mkdtemp(prefix='fulltrailer-')
    ov = os.path.join(tmp, 'bands.png')
    problems = overlay(job, box_y, bh, ov)
    if problems and PREVIEW:
        print('fulltrailer: preview (stand-in font): ' + ' | '.join(problems), flush=True)
    elif problems:
        raise SystemExit('fulltrailer: unreadable text: ' + ' | '.join(problems))
    af, m = loudness(src, start, end)
    print(f"fulltrailer: loudness {m['input_i']} LUFS, true peak {m['input_tp']} dBTP: one plain gain of {m['gain_db']} dB "
          f"(toward {LUFS} LUFS, never past -1 dBTP; dynamics untouched)", flush=True)
    xpos = (W - bw) // 2
    vf_pic = f"crop={cw}:{ch}:{cx}:{cy},scale={bw}:{bh}:flags=lanczos,setsar=1"
    # cover: one frame in the same layout, silent
    cover = os.path.join(tmp, 'cover.mov')
    if not opens:
        _run(['ffmpeg', '-y', '-v', 'error', '-ss', f'{cover_at}', '-i', src, '-loop', '1', '-i', ov,
              '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo', '-filter_complex',
              f"[0:v]trim=end_frame=1,{vf_pic},loop=loop=-1:size=1,fps=30[p];color=c=0x141332:s={W}x{H}:r=30[g];"
              f"[g][p]overlay={xpos}:{box_y}[b];[b][1:v]overlay=0:0,format=yuv420p[v]",
              '-map', '[v]', '-map', '2:a', '-t', f'{cover_s}', '-c:v', 'libx264', '-crf', '12', '-preset', 'veryfast',
              '-c:a', 'pcm_s16le', cover])
    body = os.path.join(tmp, 'body.mov')
    _run(['ffmpeg', '-y', '-v', 'error', '-ss', f'{start}', '-to', f'{end}', '-i', src, '-loop', '1', '-i', ov,
          '-filter_complex',
          f"[0:v]{vf_pic},fps=30[p];color=c=0x141332:s={W}x{H}:r=30[g];[g][p]overlay={xpos}:{box_y}:shortest=1[b];"
          f"[b][1:v]overlay=0:0:shortest=1,format=yuv420p[v];[0:a]aformat=sample_rates=48000:channel_layouts=stereo,{af}[a]",
          '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-crf', '12', '-preset', 'veryfast', '-c:a', 'pcm_s16le', '-shortest', body])
    joined = os.path.join(tmp, 'joined.mov')
    if opens:
        joined = body
    else:
        _run(['ffmpeg', '-y', '-v', 'error', '-i', cover, '-i', body, '-filter_complex',
              '[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[v][a]', '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-crf', '12',
              '-preset', 'veryfast', '-c:a', 'pcm_s16le', joined])
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    import fast_ar as A
    flavour = job.get('jingle') or 'neon_c'
    outro.append(joined, out, flavour, accent=A.AZURE)
    total = probe(out)['dur']
    done = {'source': {'w': info['w'], 'h': info['h'], 'fps': info['fps'], 'video_kbps': info['kbps'], 'secs': round(info['dur'], 2)},
            'kept': [start, end], 'crop': [cw, ch, cx, cy], 'picture': [bw, bh], 'scale': round(scale, 3),
            'cover_at': cover_at, 'loudness_in': m['input_i'], 'gain_db': m['gain_db'], 'sound': 'trailer (own sound, untouched; loudness only)',
            'reel_secs': round(total, 2), 'render_secs': round(time.time() - t0, 1)}
    print('fulltrailer: done ' + json.dumps(done), flush=True)
    subprocess.run(['rm', '-rf', tmp]) if not os.environ.get('FULLTRAILER_KEEP') else print('fulltrailer: kept ' + tmp)
    return done
