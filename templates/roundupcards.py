"""The roundup template «حصاد اليوم» (Mohammad, "Yes, make it a template", 12 Dec 2026; on main 13 Dec 2026): small and
medium stories from the roundup tray (newsroom/tray.json) on one Reel, one card per story, on the HTML motion route
(HyperFrames + GSAP). Cards are full width (the official picture 1008x567, whole) and use the lower third; text stays in
the safe zone. Job: jobs/roundup/<name>.json {"name", "date_label", "chip", "stories": [{"game", "lines", "highlight",
"picture", "credit"}]}; render with roundup-cards.yml (Dubai font, end card); output cards/YYYY-MM/<name>-reel-v1.mp4. It reuses the live pieces without changing them: hfinsert's pinned
HyperFrames version, its Latin-run holder (`hfinsert.text`), the house tokens (kit.css, house.css), the play mark,
the digest bed (outro.evolving_bed), the motion kit's tick (hyperframes/kit/blips.py) and the end card
(outro.append, as reel.py calls it).

    python3 samples/roundup-cards/build.py [out_dir]

Writes <out_dir>/<name>-reel-v1.mp4, <out_dir>/<name>-strip.jpg and <out_dir>/render.json.
Needs ffmpeg, the HyperFrames CLI (HF_CLI, else `hyperframes` on PATH) and the Dubai font in DUBAI_FONTS (copied
into a temp folder for the render and deleted with it; without it the fallback font shows, preview only).
"""
import html, json, os, shutil, subprocess, sys, tempfile, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
T = HERE
sys.path.insert(0, T)
sys.path.insert(0, os.path.join(T, 'hyperframes', 'kit'))
import hfinsert   # noqa: E402  (HF_VERSION, GSAP, text)
import outro      # noqa: E402
import blips      # noqa: E402

FPS = 30
OPEN = 2.5          # opening mosaic
SLOT = 4.4          # one story: 0.5 s in, about 3.45 s held, 0.45 s out
IN, OUT = 0.5, 0.45
CLOSE = 2.0         # all six small, then the end card
JOB = json.load(open(sys.argv[1], encoding='utf8')) if len(sys.argv) > 1 and sys.argv[1].endswith('.json') else {}
STORIES = JOB.get('stories') or []
NAME = JOB.get('name') or 'roundup'
N = len(STORIES)
BODY = OPEN + N * SLOT + CLOSE
def chip_colour():
    """The chip says how sure the news is (certainty.py, 25 Dec 2026): the job's "certainty", else a piece we compile."""
    import certainty as CT
    c = CT.colour({'certainty': JOB.get('certainty'), 'kind': 'roundup'})
    return '#%02X%02X%02X' % c if c else ACCENT


ACCENT = '#28B6F6'  # house azure (fast_ar.AZURE, kit.css --accent)
LUFS = -14.0


def esc(s):
    return hfinsert.text(s)


def line_html(line, hl):
    """One visual line; the highlight span (if it sits on this line) in the accent colour."""
    if hl and hl in line:
        a, b = line.split(hl, 1)
        return f'{esc(a)}<span class="hl">{esc(hl)}</span>{esc(b)}'
    return esc(line)


def waves_svg():
    """Faint wave lines, house indigo to azure, drawn once (no motion)."""
    import math
    paths = []
    for j in range(14):
        y0 = 120 + j * 135
        pts = []
        for x in range(0, 1081, 20):
            u = x / 1080
            y = y0 + 26 * math.sin(u * 4.0 + j * 0.35) + 12 * math.sin(u * 9.2 + j * 0.8)
            pts.append(f'{x},{y:.1f}')
        paths.append(f'<polyline points="{" ".join(pts)}" />')
    return ('<svg id="waves" class="clip" data-start="0" data-duration="{d}" width="1080" height="1920" viewBox="0 0 1080 1920">'
            '<defs><linearGradient id="wg" x1="0" x2="1" y1="0" y2="0"><stop offset="0" stop-color="#5552E0"/>'
            f'<stop offset="1" stop-color="{ACCENT}"/></linearGradient></defs>'
            '<g fill="none" stroke="url(#wg)" stroke-width="2" opacity="0.16">' + ''.join(paths) + '</g></svg>')


CSS = """
      @font-face { font-family: "Dubai"; font-weight: 400; src: url("fonts/Dubai-Regular.ttf"); }
      @font-face { font-family: "Dubai"; font-weight: 500; src: url("fonts/Dubai-Medium.ttf"); }
      @font-face { font-family: "Dubai"; font-weight: 700; src: url("fonts/Dubai-Bold.ttf"); }
      * { margin: 0; padding: 0; box-sizing: border-box; }
      html, body { width: 1080px; height: 1920px; overflow: hidden; background: #141332; }
      #root { position: relative; width: 1080px; height: 1920px; overflow: hidden; background: #141332;
              font-family: "Dubai", "DejaVu Sans", sans-serif; direction: rtl; color: #F4F3FF; }
      .clip { position: absolute; }
      .nb { white-space: nowrap; unicode-bidi: isolate; }
      #waves { left: 0; top: 0; }
      #glow { left: 0; top: 0; width: 1080px; height: 1920px;
              background: radial-gradient(70% 40% at 50% 46%, rgba(85,82,224,.22) 0%, rgba(20,19,50,0) 70%); }
      /* header: the play mark, series name and date on the right, the chip on the left, inside the safe zone */
      #mark { top: 304px; right: 170px; width: 84px; height: 84px; border-radius: 50%; }
      #series { top: 290px; right: 272px; font-weight: 700; font-size: 66px; line-height: 1.15; white-space: nowrap; }
      #date { top: 370px; right: 272px; font-weight: 500; font-size: 36px; line-height: 1.3; color: #C9C8E6; white-space: nowrap; }
      #chip { top: 318px; left: 96px; height: 60px; padding: 0 26px; border-radius: 10px; background: CHIPCOL;
              color: #141332; font-weight: 700; font-size: 36px; line-height: 60px; }
      #rule { top: 446px; left: 96px; width: 814px; height: 2px; background: linear-gradient(270deg, ACCENT, rgba(40,182,246,0)); opacity: .55; }
      /* one story: the card (picture whole, never cropped), its credit and the line bar move as one */
      .story { left: 24px; top: 500px; width: 1032px; height: 960px; }
      .card { position: absolute; left: 0; top: 0; width: 1032px; padding: 12px; border-radius: 30px;
              background: #1E1D4A; border: 2px solid rgba(85,82,224,.55);
              box-shadow: 0 18px 40px rgba(5,4,20,.55), 0 2px 0 rgba(255,255,255,.05) inset; }
      .card .pic { display: block; width: 1008px; height: 567px; border-radius: 20px; background: #0E0D26;
                   object-fit: contain; }
      .cred { position: absolute; right: 146px; top: 608px; font-weight: 500; font-size: 28px; color: #C9C8E6; white-space: nowrap; }
      .bar { position: absolute; left: 72px; top: 668px; width: 814px; padding: 24px 34px 26px; border-radius: 22px;
             background: rgba(20,19,50,.92); border: 2px solid rgba(63,61,168,.9); border-right: 10px solid ACCENT;
             box-shadow: 0 12px 30px rgba(5,4,20,.45); }
      .ln { display: block; font-weight: 700; font-size: 58px; line-height: 1.32; white-space: nowrap; text-align: right; }
      .hl { color: ACCENT; }
      /* progress: a line with a dot that steps right to left, the count under it */
      #prog { left: 96px; top: 1388px; width: 814px; height: 90px; }
      #track { position: absolute; left: 0; right: 0; top: 14px; height: 4px; border-radius: 2px; background: rgba(201,200,230,.22); }
      #fill { position: absolute; right: 0; top: 14px; height: 4px; width: 0; border-radius: 2px; background: ACCENT; }
      .tk { position: absolute; top: 10px; width: 12px; height: 12px; margin-right: -6px; border-radius: 50%; background: rgba(201,200,230,.35); }
      #dot { position: absolute; top: 4px; right: 0; width: 24px; height: 24px; margin-right: -12px; border-radius: 50%;
             background: ACCENT; box-shadow: 0 0 0 6px rgba(40,182,246,.22); }
      .cnt { position: absolute; right: 0; top: 40px; font-weight: 700; font-size: 38px; line-height: 1.2; color: #C9C8E6; white-space: nowrap; }
      /* opening and closing: the six cards small, two across, three down */
      .grid { left: 96px; top: 520px; width: 814px; height: 820px; }
      .tile { position: absolute; width: 397px; padding: 8px; border-radius: 18px; background: #1E1D4A;
              border: 2px solid rgba(85,82,224,.55); box-shadow: 0 10px 24px rgba(5,4,20,.5); }
      .tile img { display: block; width: 377px; height: 212px; border-radius: 12px; object-fit: contain; background: #0E0D26; }
      .gtitle { position: absolute; right: 0; top: 760px; width: 814px; text-align: center; font-weight: 700; font-size: 46px;
                line-height: 1.3; white-space: nowrap; }
""".replace('ACCENT', ACCENT).replace('CHIPCOL', chip_colour())

FIT = """
      // every story line stays on one row: a line wider than its bar is set smaller (58 px down to 46 px)
      function fitLines() {
        document.querySelectorAll('.ln').forEach((el) => {
          let s = 58; el.style.fontSize = s + 'px';
          while (el.scrollWidth > el.clientWidth + 1 && s > 46) { s -= 1; el.style.fontSize = s + 'px'; }
        });
      }
      fitLines();
      if (document.fonts && document.fonts.ready) document.fonts.ready.then(fitLines);
"""


def page():
    D = f'data-start="0" data-duration="{BODY:.2f}"'
    body = [waves_svg().replace('{d}', f'{BODY:.2f}'),
            f'<div id="glow" class="clip" {D}></div>',
            f'<img id="mark" class="clip" {D} src="assets/mark.jpg" />',
            f'<div id="series" class="clip" {D}>{esc("حصاد اليوم")}</div>',
            f'<div id="date" class="clip" {D}>{esc(JOB.get("date_label") or "")}</div>',
            f'<div id="chip" class="clip" {D}>{esc(JOB.get("chip") or "رسمي")}</div>',
            f'<div id="rule" class="clip" {D}></div>']
    js = []
    # the mosaic: opening (0 to OPEN) and closing (last CLOSE seconds), the same six tiles
    def grid(gid, title):
        tiles = []
        for k in range(N):
            col, row = k % 2, k // 2
            right = col * (397 + 20)
            top = row * (232 + 20)
            tiles.append(f'<div class="tile" id="{gid}t{k}" style="right:{right}px; top:{top}px">'
                         f'<img src="assets/s{k + 1}.jpg" /></div>')
        return (f'<div id="{gid}" class="grid clip" {D}>' + ''.join(tiles)
                + f'<div class="gtitle" id="{gid}h">{esc(title)}</div></div>')
    body.append(grid('go', 'ست قصص من عالم الألعاب'))
    body.append(grid('gc', 'هذا حصاد اليوم'))
    js.append('gsap.set("#gc", { opacity: 0 });')
    for k in range(N):
        js.append(f'tl.fromTo("#got{k}", {{ opacity: 0, scale: 0.92 }}, {{ opacity: 1, scale: 1, duration: 0.3, ease: "power2.out" }}, {0.1 + k * 0.12:.2f});')
    js.append('tl.fromTo("#goh", { opacity: 0, y: 16 }, { opacity: 1, y: 0, duration: 0.3, ease: "power2.out" }, 0.85);')
    js.append(f'tl.to("#go", {{ opacity: 0, scale: 0.96, duration: 0.35, ease: "power2.in" }}, {OPEN - 0.4:.2f});')
    c0 = OPEN + N * SLOT
    js.append(f'tl.fromTo("#gc", {{ opacity: 0, scale: 0.96 }}, {{ opacity: 1, scale: 1, duration: 0.4, ease: "power2.out" }}, {c0:.2f});')
    # the stories
    for k, s in enumerate(STORIES):
        t0 = OPEN + k * SLOT
        lines = ''.join(f'<span class="ln">{line_html(l, s["highlight"])}</span>' for l in s['lines'])
        body.append(f'<div id="st{k}" class="story clip" {D}>'
                    f'<div class="card"><img class="pic" src="assets/s{k + 1}.jpg" /></div>'
                    f'<div class="cred">{esc(s.get("credit") or "الصورة: Steam")}</div>'
                    f'<div class="bar">{lines}</div></div>')
        js.append(f'gsap.set("#st{k}", {{ x: -1150, opacity: 0 }});')
        js.append(f'tl.fromTo("#st{k}", {{ x: -1150, opacity: 0 }}, {{ x: 0, opacity: 1, duration: {IN}, ease: "power3.out" }}, {t0:.2f});')
        js.append(f'tl.to("#st{k}", {{ x: 1150, opacity: 0, duration: {OUT}, ease: "power3.in" }}, {t0 + SLOT - OUT:.2f});')
    # progress: ticks, the fill and the dot step one place per story; the count swaps with the card
    step = 814 / (N - 1)
    prog = ['<div id="track"></div>', '<div id="fill"></div>']
    prog += [f'<div class="tk" style="right:{k * step:.1f}px"></div>' for k in range(N)]
    prog.append('<div id="dot"></div>')
    prog += [f'<div class="cnt" id="cn{k}">{esc(f"القصة {k + 1} من {N}")}</div>' for k in range(N)]
    body.append(f'<div id="prog" class="clip" {D}>' + ''.join(prog) + '</div>')
    js.append('gsap.set("#prog", { opacity: 0 }); gsap.set(".cnt", { opacity: 0 });')
    js.append(f'tl.to("#prog", {{ opacity: 1, duration: 0.3, ease: "power1.out" }}, {OPEN:.2f});')
    for k in range(N):
        t0 = OPEN + k * SLOT
        js.append(f'tl.to("#dot", {{ right: {k * step:.1f}, duration: {IN}, ease: "power3.out" }}, {t0:.2f});')
        js.append(f'tl.to("#fill", {{ width: {k * step:.1f}, duration: {IN}, ease: "power3.out" }}, {t0:.2f});')
        js.append(f'tl.set("#cn{k}", {{ opacity: 1 }}, {t0 + 0.05:.2f});')
        if k:
            js.append(f'tl.set("#cn{k - 1}", {{ opacity: 0 }}, {t0 + 0.05:.2f});')
    js.append(f'tl.to("#prog", {{ opacity: 0, duration: 0.3, ease: "power1.in" }}, {c0:.2f});')
    return f"""<!doctype html>
<!-- generated by samples/roundup-cards/build.py; sample only, not edited by hand -->
<html lang="ar" data-resolution="portrait">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <script src="{hfinsert.GSAP}"></script>
    <style>{CSS}    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{BODY:.2f}" data-width="1080" data-height="1920">
      {chr(10).join('      ' + b for b in body)}
    </div>
    <script>{FIT}
      window.__timelines = window.__timelines || {{}};
      const tl = gsap.timeline({{ paused: true }});
      {chr(10).join('      ' + j for j in js)}
      window.__timelines["main"] = tl;
      tl.seek(0);
    </script>
  </body>
</html>
"""


def fetch(url, path):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (sample builder)'})
    with urllib.request.urlopen(req, timeout=60) as r, open(path, 'wb') as f:
        f.write(r.read())


def build(work):
    os.makedirs(os.path.join(work, 'assets'), exist_ok=True)
    os.makedirs(os.path.join(work, 'fonts'), exist_ok=True)
    shutil.copy(hfinsert.MARK, os.path.join(work, 'assets', 'mark.jpg'))
    fonts = os.environ.get('DUBAI_FONTS', '/root/fonts-private/dubai').rstrip('/')
    for w in ('Regular', 'Medium', 'Bold'):
        src = os.path.join(fonts, f'Dubai-{w}.ttf')
        if os.path.exists(src):
            shutil.copy(src, os.path.join(work, 'fonts'))
        else:
            print(f'build: Dubai-{w}.ttf missing, the fallback font shows (preview only)', flush=True)
    for k, s in enumerate(STORIES):
        fetch(s['picture'], os.path.join(work, 'assets', f's{k + 1}.jpg'))
    open(os.path.join(work, 'index.html'), 'w', encoding='utf8').write(page())
    json.dump({'id': 'roundup-cards', 'name': 'roundup-cards'}, open(os.path.join(work, 'meta.json'), 'w'))
    return work


def lufs(path):
    r = subprocess.run(['ffmpeg', '-nostats', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'],
                       capture_output=True, text=True).stderr
    tail = r[r.rfind('Summary:'):]
    import re
    return float(re.search(r'I:\s+(-?[\d.]+) LUFS', tail).group(1))


def sound(silent, tmp):
    """Our digest bed under the body, a soft tick as each card lands, the body evened to -14 LUFS (end card untouched)."""
    bed = outro.evolving_bed('digest', BODY)
    a = os.path.join(tmp, 'bed.mp4')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', silent, '-stream_loop', '-1', '-i', bed, '-map', '0:v', '-map', '1:a',
                    '-af', f'aformat=sample_rates=48000:channel_layouts=stereo,volume=-2dB,afade=t=in:d=0.4,atrim=0:{BODY:.3f}',
                    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-t', f'{BODY:.3f}', a], check=True)
    moments = [[round(OPEN + k * SLOT + IN - 0.05, 3), 'tick'] for k in range(N)]
    b = blips.mix(a, moments, os.path.join(tmp, 'ticks.mp4'))
    gain = LUFS - lufs(b)
    c = os.path.join(tmp, 'loud.mp4')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', b, '-map', '0:v', '-map', '0:a', '-c:v', 'copy',
                    '-af', f'volume={gain:.2f}dB,alimiter=limit=0.89:level=false', '-c:a', 'aac', '-b:a', '192k', c], check=True)
    return c, moments, round(gain, 2)


def strip(video, out):
    """A contact sheet: one frame every 1.5 s, eight across."""
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', video, '-vf',
                    'fps=1/1.5,scale=270:480,tile=8x3:padding=6:color=0x0b0a1e', '-frames:v', '1', '-q:v', '3', out], check=True)
    return out


def main(out_dir):
    t_all = time.time()
    os.makedirs(out_dir, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix='roundup-')
    try:
        work = build(os.path.join(tmp, 'comp'))
        cli = os.environ.get('HF_CLI', 'hyperframes')
        silent = os.path.join(tmp, 'body.mp4')
        t = time.time()
        subprocess.run([cli, 'render', work, '-o', silent, '-q', 'delivery', '-f', str(FPS), '--quiet'], check=True, timeout=1200)
        hf_secs = round(time.time() - t, 1)
        loud, moments, gain = sound(silent, tmp)
        mp4 = os.path.join(out_dir, NAME + '-reel-v1.mp4')
        t = time.time()
        if os.environ.get('PREVIEW_NO_OUTRO'):     # local preview without the Dubai font: no end card
            shutil.copy(loud, mp4)
        else:
            outro.append(loud, mp4, 'digest', accent=(0x28, 0xB6, 0xF6))
        outro_secs = round(time.time() - t, 1)
        strip(mp4, os.path.join(out_dir, NAME + '-strip.jpg'))
        shutil.copy(os.path.join(work, 'index.html'), os.path.join(out_dir, 'composition.html'))
        dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', mp4],
                                   capture_output=True, text=True).stdout)
        rec = {'video': NAME + '-reel-v1.mp4', 'seconds': round(dur, 2), 'body_seconds': round(BODY, 2),
               'hf_version': hfinsert.HF_VERSION, 'fps': FPS, 'hf_render_secs': hf_secs, 'outro_secs': outro_secs,
               'wall_secs': round(time.time() - t_all, 1), 'body_gain_db': gain, 'body_lufs_target': LUFS,
               'ticks_at': [m[0] for m in moments], 'fonts': 'dubai' if os.path.exists(os.path.join(work, 'fonts', 'Dubai-Bold.ttf')) else 'fallback'}
        json.dump(rec, open(os.path.join(out_dir, 'render.json'), 'w'), indent=1)
        print(json.dumps(rec))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)     # the font copy goes with it


if __name__ == '__main__':          # roundupcards.py <job.json> <out_dir>
    if not STORIES:
        raise SystemExit('roundupcards: no stories in the job')
    main(sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, 'cards'))
