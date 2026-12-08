#!/usr/bin/env python3
"""REPLAY ONLY (Mohammad, 8 Dec 2026: frame samples v2 answered Adopt; "write the plan and replay the last 10 Reels
first; the frame goes live only on his yes to that plan"). Rebuilds a published job from jobs/done on the v2 frame,
with no hand-written spec, the way the live lane would have to: the pill from the news kind, the hook from the job's
cover hook, fact tiles read from the job's own text (a date, a price word, a figure, an unconfirmed label), the story
as cards read one after another (the slip lane's beats at the card size), the window playing the job's own shots in
order, the chips from the job's platforms. Nothing here is used by render_job, the slip lane or any live template.

    python3 templates/samples/framereplay.py <jobs/done/name.json> <out.mp4>

Writes <out>-info.json with what the adapter chose and what it had to give, and <out>-cover.png / -frame.png.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import frame7dec as F                           # noqa: E402
from PIL import Image, ImageDraw                # noqa: E402

MONTHS = 'يناير|فبراير|مارس|أبريل|مايو|يونيو|يوليو|أغسطس|سبتمبر|أكتوبر|نوفمبر|ديسمبر'
PILL = {'update': 'تحديث', 'release': 'متوفر الآن', 'launch': 'متوفر الآن', 'date': 'موعد الإصدار',
        'trailer': 'عرض جديد', 'reveal': 'عرض جديد', 'numbers': 'أرقام', 'sales': 'أرقام', 'awards': 'جوائز',
        'list': 'قائمة', 'delay': 'تأجيل', 'preorder': 'حجز مسبق', 'event': 'حدث'}
UNSURE = ('تقرير', 'تسريب', 'شائعة')
F.CARD = int(os.environ.get('FRAME_CARD', F.CARD))   # 76 (v2) or 64: the card size under comparison (8 Dec)
CARD_LINES = int(os.environ.get('FRAME_CARD_LINES', 2))  # two lines at 76 px; three at 64 px keep a whole sentence


def pill_for(job):
    lab = job.get('label')
    if lab in UNSURE or lab in ('عاجل', 'التقييمات', 'حوار'):
        return lab
    if job.get('template') == 'list':
        return 'قائمة'
    kn = str(job.get('kind_news') or '').lower()
    if kn in ('release', 'launch') and re.search(r'ستصدر|سيصدر|ستصل|سيصل', str(job.get('headline') or '') + str(job.get('opener_hook') or '')):
        return 'موعد الإصدار'                     # a release still to come is a date, not «متوفر الآن»
    return PILL.get(kn, lab or 'جديد')


def rows_for(job):
    text = ' '.join(str(job.get(k) or '') for k in ('headline', 'spoken'))
    rows = []
    m = re.search(rf'(\d{{1,2}})\s+({MONTHS})', text)
    if m:
        rows.append({'icon': 'date', 'label': 'الموعد', 'value': f'[{m.group(1)} {m.group(2)}]'})
    if re.search(r'مجاني|مجانية|مجانًا', text):
        rows.append({'icon': 'price', 'label': 'السعر', 'value': '[مجاني]'})
    if job.get('template') in ('numbers',) or str(job.get('kind_news')) in ('numbers', 'sales'):
        m = re.search(r'(\d[\d,.]*)\s*(مليون|مليار|ألف)?', str(job.get('headline') or ''))
        if m:
            rows.insert(0, {'icon': 'bullet', 'label': 'الرقم', 'value': f'[{m.group(0).strip()}]'})
    if job.get('label') in UNSURE:
        rows.append({'icon': 'unconfirmed', 'label': 'الحالة', 'value': '[غير مؤكد]'})
    return rows[:2]


def accent(text):
    """Figures and dates take the accent colour, as in the samples ([10 ديسمبر], [2013])."""
    text = re.sub(rf'(\d[\d,.]*)\s+({MONTHS})', r'[\1 \2]', text)
    return re.sub(r'(?<![\[\w])(\d[\d,.]*)(?![\w\]]| (?:' + MONTHS + '))', r'[\1]', text)


def units(text):
    """Words for wrapping, a Latin run glued to the Arabic word before it («للعبة Star Wars: Galactic Racer» is one
    unit) and a lone «و» glued to the word after it, so no line can open on a Latin word: fixed, never refused."""
    runs = F.parse(text)
    ws = []
    for t, a in runs:
        if a or F.is_latin(t):
            ws.append([t.strip(), a])
        else:
            ws += [[w, False] for w in t.split()]
    out = []
    for w in ws:
        lat = (F.is_latin(w[0]) and not w[1]) or re.fullmatch(r'[()\[\]«».,،:؛\-–]+.*', w[0]) and F.is_latin(w[0])
        if out and (lat or out[-1][-1][0] == 'و'):
            out[-1].append(tuple(w))
        else:
            out.append([tuple(w)])
    return out


def reflow(d, text, f, width):
    """Lines of runs no wider than `width`, built from glued units; a unit wider than the line stays whole."""
    sp = d.textlength(' ', font=f)
    wid = lambda rs: sum(F.text_w(d, t, f, not F.is_latin(t)) for t, _ in rs) + sp * max(0, len(rs) - 1)
    lines, cur = [], []
    for u in units(text):
        if cur and wid(cur + u) > width:
            lines.append(cur)
            cur = []
        cur += u
    if cur:
        lines.append(cur)
    return lines, max(wid(l) for l in lines)


SHORT = {}                                       # the job's long game name -> its short form (set per job)


def card_lines(d, text, f, width):
    """Lines at the card size. A unit wider than the card gives way: a Latin bracket after an Arabic name is dropped
    («ذا غيم أووردز (The Game Awards)» -> «ذا غيم أووردز»), then a long game name takes its short form."""
    ls, w = reflow(d, text, f, width)
    if w > width:
        t2 = re.sub(r'\s*\([A-Za-z][^)]*\)', '', text)
        for full, short in SHORT.items():
            t2 = t2.replace(full, short)
        ls, w = reflow(d, t2, f, width)
        if w > width:
            raise ValueError(f'replay: a name is wider than the card at {F.CARD} px: {t2}')
    return ls


def cards_for(job, d):
    import slip as SL
    fc = F.font('Bold', F.CARD)
    width = F.SAFE_R - F.SAFE_L - 70
    out = []
    for b in SL.beats(str(job.get('spoken') or ''), job.get('headline')):
        if re.match(r'[A-Za-z0-9]', b.strip()):
            b = 'لعبة ' + b.strip()                # a card never opens on a Latin word (the live text fix does the same)
        stack = [b]
        while stack:
            t = stack.pop(0)
            ls = card_lines(d, accent(t), fc, width)
            if len(ls) <= CARD_LINES:
                out.append((t, ls))
                continue
            w = t.split()
            k = len(w) // 2
            stack[:0] = [' '.join(w[:k]), ' '.join(w[k:])]
    return out


def spec_for(job):
    hook = ''
    for h in (job.get('opener_hook'), job.get('hook'), job.get('hook_short'), job.get('headline')):
        h = (h.get('text') or '') if isinstance(h, dict) else (h or '')
        if h and all(ln.strip() and not re.match(r'[A-Za-z0-9]', ln.strip()) for ln in h.split('\n')):
            hook = h                              # the first form whose every line opens on an Arabic word
            break
    hook = hook or job.get('headline') or ''
    return {'game': job.get('game') or job.get('game_short') or '', 'pill': pill_for(job),
            'title': job.get('game_short') or job.get('game') or 'ديجيتال لاونج',
            'hook': hook, 'hook_short': job.get('hook_short'), 'rows': rows_for(job),
            'platforms': [p for p in (job.get('platforms') or [])][:4], 'footage_source': job.get('footage_source')}


def run(job_path, out):
    t0 = time.time()
    job = json.load(open(job_path))
    import render_job as RJ
    tmp = tempfile.mkdtemp(prefix='replay-')
    spec = spec_for(job)
    if job.get('game') and job.get('game_short') and job['game_short'] != job['game']:
        SHORT[job['game']] = job['game_short']
    gave = []
    probe = ImageDraw.Draw(Image.new('L', (10, 10)))
    cards = cards_for(job, probe)
    if not cards:
        raise ValueError('replay: the job has no spoken paragraph')
    L = max(len(ls) for _, ls in cards)
    items = {it['file']: it for it in job.get('footage') or [] if isinstance(it, dict) and it.get('file')}
    shots = [s for s in job.get('shots') or [] if isinstance(s, (list, tuple)) and s and s[0] in items]
    if not shots:
        raise ValueError('replay: no shots that name a footage item')
    paths = {}
    for s in shots:
        if s[0] not in paths:
            paths[s[0]] = RJ.fetch(items[s[0]])
    arts = F.FP.keyart({'game': spec['game'], 'footage': list(items.values()),
                        'footage_source': spec.get('footage_source')}, RJ.C.U) if spec['game'] else []
    if not arts:                                  # no key art: a still of the first shot (the plan's fallback)
        a = f'{tmp}/still.png'
        subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-ss', f'{float(shots[0][1]) + 1:.2f}', '-i',
                        paths[shots[0][0]], '-frames:v', '1', a], check=True)
        arts = [a]
        gave.append('no key art found: the cover and the ground use a still of the first shot')
    portrait = [a for a in arts if Image.open(a).height > Image.open(a).width]
    cover_art = (portrait or arts)[0]
    ground_art = (sorted([a for a in arts if a not in portrait], key=lambda a: -Image.open(a).width) or arts)[0]
    fh = F.font('Bold', 84)
    for key in ('hook', 'hook_short'):            # the cover hook is never cut: re-flowed whole at 84 px, else hook_short
        h = spec.get(key)
        if not h:
            continue
        ls, w = reflow(probe, ' '.join(h.split('\n')), fh, F.SAFE_R - F.SAFE_L)
        if len(ls) <= 3 and w <= F.SAFE_R - F.SAFE_L:
            nh = '\n'.join(' '.join(t for t, _ in ln) for ln in ls)
            if nh != h:
                gave.append(f'cover: {key} re-flowed to fit 84 px: {nh!r}')
            spec['hook'] = nh
            break
    try:
        cov, cinfo = F.cover(spec, cover_art, tmp)
    except ValueError as e:
        if spec.get('hook_short'):
            gave.append(f'cover: the full hook did not fit ({e}); hook_short used')
            spec['hook'] = spec['hook_short']
            cov, cinfo = F.cover(spec, cover_art, tmp)
        else:
            raise
    # the bodies: one per card, every one laid out for L card lines so the window never moves
    def card_spec(ls):
        return dict(spec, card=[' '.join(('[' + w + ']') if a else w for w, a in ln) for ln in ls] + [''] * (L - len(ls)))
    while True:                                   # the layout of the tallest card; content gives way, never refuses
        try:
            F.body_layer(card_spec(cards[0][1]), ground_art)
            break
        except ValueError as e:
            if spec['rows']:
                gave.append(f'body: {e}; fact tile «{spec["rows"][-1]["label"]}» dropped')
                spec['rows'] = spec['rows'][:-1]
            elif spec['platforms']:
                gave.append(f'body: {e}; platform chips dropped')
                spec['platforms'] = []
            else:
                raise
    bodies, win = [], None
    for k, (t, ls) in enumerate(cards):
        body, win = F.body_layer(card_spec(ls), ground_art)
        p = f'{tmp}/body-{k}.png'
        body.save(p)
        bodies.append((p, F.reel.read_secs(t)))
    x, y, ww, wh = win
    total = sum(s for _, s in bodies)
    shot_total = sum(float(s[2]) for s in shots)
    # the window: the job's shots in order, each fitted to the window with soft bars of its own picture
    parts, used, k = [], 0.0, 0
    first = True
    while used < total - 0.05:
        s = shots[k % len(shots)]
        k += 1
        st, du = float(s[1]), float(s[2])
        if first:
            st = F.bright_start(paths[s[0]], st)
            first = False
        du = min(du, total - used)
        clip = f'{tmp}/w{k}.mkv'
        src = paths[s[0]]
        still = src.lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))
        inp = (['-loop', '1', '-t', f'{du:.3f}', '-i', src] if still else ['-ss', f'{st:.3f}', '-t', f'{du:.3f}', '-i', src])
        fc = (f"[0:v]split=2[s1][s2];[s1]scale={ww}:{wh}:force_original_aspect_ratio=increase:flags=bilinear,"
              f"crop={ww}:{wh},boxblur=28:2,eq=brightness=-0.10:saturation=0.9[sb];"
              f"[s2]scale={ww}:{wh}:force_original_aspect_ratio=decrease:flags=lanczos[sf];"
              f"[sb][sf]overlay=(W-w)/2:(H-h)/2,fps=30,setsar=1,format=yuv420p[v]")
        subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error'] + inp + ['-filter_complex', fc, '-map', '[v]',
                        '-an', '-c:v', 'libx264', '-preset', 'ultrafast', '-qp', '0', '-t', f'{du:.3f}', clip], check=True)
        parts.append(clip)
        used += du
    if total > shot_total + 0.5:
        gave.append(f'the cards need {total:.1f} s to read; the job\'s shots run {shot_total:.1f} s, so the shots loop')
    lst = f'{tmp}/win.txt'
    open(lst, 'w').write(''.join(f"file '{p}'\n" for p in parts))
    winv = f'{tmp}/win.mkv'
    subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', winv],
                   check=True)
    blst = f'{tmp}/bodies.txt'
    open(blst, 'w').write(''.join(f"file '{p}'\nduration {s:.3f}\n" for p, s in bodies) + f"file '{bodies[-1][0]}'\n")
    mask = F.rounded((ww, wh), F.RADIUS, (255, 255, 255, 255)).split()[3]
    mp = f'{tmp}/mask.png'
    mask.save(mp)
    hold = 1.0
    a_src = paths[shots[0][0]]
    a_st = max(0.0, float(shots[0][1]) - hold)
    has_audio = bool(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a', '-show_entries', 'stream=index',
                                     '-of', 'csv=p=0', a_src], capture_output=True, text=True).stdout.strip())
    raw = f'{tmp}/raw.mkv'
    fc = (f"[2:v]format=rgba[t];[3:v]format=gray,scale={ww}:{wh}[m];[t][m]alphamerge[tw];"
          f"[1:v]fps=30,format=rgba[bg];[bg][tw]overlay={x}:{y}:shortest=1,format=yuv420p,setsar=1[b];"
          f"[0:v]scale={F.W}:{F.H},fps=30,format=yuv420p,setsar=1,trim=duration={hold:.3f}[c];[c][b]concat=n=2:v=1:a=0[v]")
    ins = ['-loop', '1', '-t', f'{hold:.3f}', '-i', cov, '-f', 'concat', '-safe', '0', '-i', blst, '-i', winv,
           '-loop', '1', '-i', mp]
    if has_audio:
        ins += ['-ss', f'{a_st:.3f}', '-i', a_src]
        fc += (f";[4:a]atrim=duration={hold + total:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.3,"
               f"afade=t=out:st={hold + total - 0.6:.3f}:d=0.6[a]")
    else:
        ins += ['-f', 'lavfi', '-t', f'{hold + total:.3f}', '-i', 'anullsrc=r=48000:cl=stereo']
        fc += ';[4:a]anull[a]'
        gave.append('the first shot has no sound: silent under the body (the live lane would lay our bed)')
    subprocess.run(['ffmpeg', '-nostdin', '-y', '-v', 'error'] + ins + ['-filter_complex', fc, '-map', '[v]', '-map', '[a]',
                    '-c:v', 'libx264', '-preset', 'ultrafast', '-qp', '0', '-c:a', 'pcm_s16le', '-t',
                    f'{hold + total:.3f}', raw], check=True)
    import outro
    outro.append(raw, out, style='neon', accent=F.ACCENT)
    Image.open(cov).save(out.replace('.mp4', '-cover.png'))
    Image.open(bodies[0][0]).convert('RGB').save(out.replace('.mp4', '-frame.png'))
    info = {'job': job.get('name') or os.path.basename(job_path), 'template': job.get('template'),
            'secs_render': round(time.time() - t0, 1), 'pill': spec['pill'], 'hook': spec['hook'],
            'rows': spec['rows'], 'platforms': spec['platforms'], 'cards': [t for t, _ in cards],
            'card_lines': L, 'body_secs': round(total, 1), 'shots_secs': round(shot_total, 1), 'window': list(win),
            'cover': cinfo, 'cover_art': os.path.basename(cover_art), 'ground_art': os.path.basename(ground_art),
            'gave': gave}
    json.dump(info, open(out.replace('.mp4', '-info.json'), 'w'), indent=1, ensure_ascii=False, default=str)
    print('REPLAY_JSON: ' + json.dumps(info, ensure_ascii=False, default=str), flush=True)


if __name__ == '__main__':
    run(sys.argv[1], sys.argv[2])
