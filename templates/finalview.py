"""Final viewing: a station after the render, before any submit (Mohammad and the advisor, 14 Dec 2026, station line
v2, stage 2). Switch: ops/cadence.json "final_viewing".

Who views: a fresh helper that made none of it. It receives the finished file READ BACK (readback(): the cover and body
frames as images, the text on each frame read by OCR, the narration's words when the Reel speaks), the captions for each
platform, and the original source (sourcetext.py). It compares with the SOURCE, not with the record.

Its question: "As an ordinary Arabic viewer seeing this for the first time, what would I believe happened? Does the
source support it?" It checks the label, every number and name on screen, that the cover and footage are the right game,
and that the captions say the same thing. It fixes nothing: a fault names the station that owns it (OWNERS); only that
part is redone; then it views again (two send-backs, then HELD, as the copy edit).

Approval is bound to this exact file (sha256) and these captions (hash). submit_gate(): a current approval, the copy
edit not held, no hold row for the story, the file still the job's current version (never a superseded one), and the risk
cleared (risk.py). Every submit is logged with the approval it used (newsroom/submits.jsonl). The cover-only rebuild and
the ready-first pass go through the same gate (a new file has a new sha, so it is viewed again).

  python3 templates/finalview.py readback <story|job> [--file F] [--out DIR]   # frames, OCR, captions, flags
  python3 templates/finalview.py packet <story|job> [--file F] --out DIR        # + the brief and the source
  python3 templates/finalview.py ingest <story|job> <viewer.json> --by <helper> [--file F]
  python3 templates/finalview.py gate <story|job> [--file F]                    # exit 0 may submit, 3 not yet, 4 held
  python3 templates/finalview.py submitted <story|job> <network> [--file F]     # log a submit with its approval
"""
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import copyedit as CE                            # noqa: E402
import sourcetext as ST                          # noqa: E402

UTC = dt.timezone.utc
MAX_SENDBACKS = 2
TESS = os.path.join(os.environ.get('DXB_CACHE') or os.path.expanduser('~/.cache/dxb'), 'tessdata')
ARA_URL = 'https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/ara.traineddata'
OWNERS = {'label': 'copy_edit', 'unsupported': 'copy_edit', 'quantity': 'copy_edit', 'number': 'copy_edit',
          'date': 'copy_edit', 'name': 'copy_edit', 'attribution': 'copy_edit', 'certainty': 'copy_edit',
          'meaning': 'copy_edit', 'caption': 'copy_edit', 'wrong_game': 'assets', 'cover': 'picture',
          'footage': 'assets', 'graphic': 'assets', 'unreadable': 'text_fit', 'broken': 'final', 'sound': 'sound',
          'burnt_text': 'picture', 'repeat': 'copy_edit', 'cover_not_full': 'cover', 'renders': 'route'}
HARD_FLAGS = ('burnt_text', 'cover_not_full', 'renders')   # the viewer cannot clear these (advisor, 15 Dec 2026)


def now():
    return dt.datetime.now(UTC).strftime('%Y-%m-%dT%H:%M:%SZ')


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def captions(story, job, quick=False, lane=''):
    """The caption each platform will carry: Instagram the caption; X and Threads the Reel's own texts when a quick post
    went out (reel_x, reel_threads), else the story's x and threads. A quick post: X and Threads only. A Story card
    (cards/story/, 15 Dec 2026) carries no caption: its own two lines from "story_card" stand in."""
    if lane == '.story':
        sc = (story or {}).get('story_card') or (job or {}).get('story_card') or {}
        return {k: v for k, v in {'story': '\n'.join(x for x in (sc.get('headline'), sc.get('support')) if x)}.items() if v}
    st = (story or {}).get('texts') or (job or {}).get('texts') or {}
    if quick:
        return {k: v for k, v in {'x': st.get('quick_x') or st.get('x') or '',
                                  'threads': st.get('quick_threads') or st.get('threads') or ''}.items() if v}
    out = {'instagram': st.get('instagram') or ''}
    out['x'] = st.get('reel_x') or st.get('x') or ''
    out['threads'] = st.get('reel_threads') or st.get('threads') or ''
    return {k: v for k, v in out.items() if v}


def cap_hash(c):
    return hashlib.sha256(json.dumps(c, ensure_ascii=False, sort_keys=True).encode('utf-8')).hexdigest()


def lane_of(path):
    """'.quick' for a quick-post image, '.story' for an Instagram Story card, '' for the Reel."""
    p = '/' + os.path.abspath(path).replace(os.sep, '/').lstrip('/') if path else ''
    return '.quick' if '/cards/quick/' in p else '.story' if '/cards/story/' in p else ''


def is_quick(path):
    """A side lane (quick-post image or Story card): its own approval, never superseded by or held with the Reel."""
    return bool(lane_of(path))


def video_of(job, root=ROOT):
    out = (job or {}).get('out')
    if out:
        p = out if os.path.isabs(out) else os.path.join(root, out)
        return p
    return None


def ensure_ocr():
    """Arabic and English OCR data (tessdata_fast ara, the system's eng) in a cache folder; None when unavailable."""
    try:
        os.makedirs(TESS, exist_ok=True)
        ara = os.path.join(TESS, 'ara.traineddata')
        if not os.path.exists(ara):
            urllib.request.urlretrieve(ARA_URL, ara + '.part')
            os.replace(ara + '.part', ara)
        eng = os.path.join(TESS, 'eng.traineddata')
        if not os.path.exists(eng):
            for d in ('/usr/share/tesseract-ocr/5/tessdata', '/usr/share/tesseract-ocr/4.00/tessdata',
                      '/usr/share/tessdata'):
                if os.path.exists(os.path.join(d, 'eng.traineddata')):
                    shutil.copy(os.path.join(d, 'eng.traineddata'), eng)
                    break
        return TESS
    except Exception:                            # noqa: BLE001
        return None


def ocr(img, tess):
    if not tess or not shutil.which('tesseract'):
        return ''
    try:
        r = subprocess.run(['tesseract', img, '-', '-l', 'ara+eng', '--tessdata-dir', tess, '--psm', '11'],
                           capture_output=True, text=True, timeout=60)
        return re.sub(r'\n{2,}', '\n', r.stdout).strip()
    except Exception:                            # noqa: BLE001
        return ''


def duration(p):
    try:
        return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p],
                                    capture_output=True, text=True, timeout=60).stdout.strip())
    except Exception:                            # noqa: BLE001
        return 0.0


def frames(video, outdir, every=2.5, endcard=2.2):
    """The cover (0.4 s) and the body every few seconds, the end card left out; a still image is its own frame."""
    os.makedirs(outdir, exist_ok=True)
    if re.search(r'\.(jpe?g|png|webp)$', video, re.I):
        dst = os.path.join(outdir, 'f00-image.jpg')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', video, '-vf', 'scale=720:-2', dst], timeout=60)
        return [(0.0, dst)]
    d = duration(video)
    ts = [0.4]
    t = 3.0
    while t < max(d - endcard, 3.0):
        ts.append(round(t, 1))
        t += every
    out = []
    for i, ts_ in enumerate(ts[:14]):
        dst = os.path.join(outdir, f'f{i:02d}-{ts_:05.1f}s.jpg')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(ts_), '-i', video, '-frames:v', '1', '-vf',
                        'scale=540:-2', dst], timeout=60)
        if os.path.exists(dst):
            out.append((ts_, dst))
    return out


def sheet(fr, out):
    try:
        from PIL import Image
        ims = [Image.open(p) for _, p in fr]
        w, h = ims[0].size
        cols = min(len(ims), 5)
        rows = (len(ims) + cols - 1) // cols
        s = Image.new('RGB', (w * cols, h * rows), (20, 19, 50))
        for i, im in enumerate(ims):
            s.paste(im, ((i % cols) * w, (i // cols) * h))
        s.save(out, quality=85)
        return out
    except Exception:                            # noqa: BLE001
        return None


def spoken_words(job):
    n = (job or {}).get('narration') or {}
    if isinstance(n, dict) and n.get('phrases'):
        return ' '.join(str(p) for p in n['phrases'])
    return ''


def chips_in(text):
    import certainty as CT
    more = tuple(c for c in CT.KIND_WORDS if c not in CE.CHIPS) if CT.on() else ()
    return [c for c in CE.CHIPS + more if c in (text or '')]


BURNT = re.compile(r'\b[a-z]{2,}(?:[ ,.\'!?]+[a-z]{2,}){4,}')   # five or more English words in a row


def readback(ref, file=None, outdir=None, root=ROOT):
    """The finished file read back: frames, their OCR, the narration's words, the captions and the code's flags."""
    sid, job_p, st_p, job, story, t = CE.gather(ref, root)
    video = file or video_of(job, root)
    if not video or not os.path.exists(video):
        raise SystemExit(f'finalview: no finished file for {sid} ({video})')
    outdir = outdir or os.path.join('/tmp', f'finalview-{sid}')
    tess = ensure_ocr()
    fr = frames(video, outdir)
    reads = [{'t': ts, 'frame': os.path.basename(p), 'ocr': ocr(p, tess)} for ts, p in fr]
    caps = captions(story, job, quick=is_quick(video), lane=lane_of(video))
    src = ST.text_of(ST.get(sid, root=root))
    flags = []
    cover = reads[0]['ocr'] if reads else ''
    import certainty as CT
    on_cover = chips_in(cover)
    ev = CE.event_type(src, {'cover': cover, **caps}, story)
    for ch in on_cover or chips_in(' '.join(r['ocr'] for r in reads[:3])):
        allowed = CE.LABELS.get(ev)
        if (ch == 'حوار' and ev != 'interview') or (allowed and ch not in allowed and ch in CE.CHIPS[:8]):
            flags.append({'kind': 'label', 'where': 'cover', 'text': ch,
                          'why': f'the chip read on the Reel is «{ch}» on a {ev} story'})
    for k, v in caps.items():
        m = CT.OPENING.match(v) if CT.on() else re.match(r'\s*([^\s:]+)\s*:', v)
        if m and (CT.on() or m.group(1) in CE.CHIPS) and on_cover and m.group(1) not in on_cover and \
                not (CT.on() and CT.opens_right(m.group(1), None, CT.derive(job or {}, story or {}))):
            flags.append({'kind': 'caption', 'where': k, 'text': m.group(1),
                          'why': f'the {k} caption opens on «{m.group(1)}» but the Reel shows «{on_cover[0]}»'})
    # numbers on screen are read by the viewer on the frames: OCR misreads digits too often to flag them (14 Dec 2026)
    for r in reads[1:]:                            # burnt-in subtitles or dialogue text in the picture (advisor review,
        m = BURNT.search(r['ocr'] or '')           # 15 Dec 2026, KOTOR): an English sentence our own layer never writes
        if m:
            flags.append({'kind': 'burnt_text', 'where': f"{r['t']}s", 'text': m.group(0)[:80],
                          'why': 'English subtitles or dialogue text burnt into the picture: the picture station moves '
                                 'the shot to a clean stretch (or the job blocks it); the viewer cannot clear this'})
    if not is_quick(video):                        # the cover (advisor order, 15 Dec 2026, d): more than 40% of the
        try:                                       # frame empty ground, or a headline across the picture's edge, in the
            import emptyground as EG               # cover's frames fails; the body's designed bands are the layout
            import hookfirst as HF                # hook-first on: the opening is in the video, always
            if not HF.on() and job.get('cover_in_video') is False and not EG.thumb_of(video):   # 23 Dec 2026: the cover beside the Reel
                raise ValueError('the job keeps its cover out of the video but no cover picture is beside the Reel')
            nc = HF.cover_fault(video)             # 28 Dec 2026: Finish the Kabsa was approved opening on its body
            if nc:
                flags.append({'kind': 'cover_not_full', 'where': 'cover', 'text': nc,
                              'why': 'every Reel opens on the full-screen cover with its hook block; the viewer cannot '
                                     'clear this and the Reel is not booked'})
            for w in EG.check(video, until=1.0):
                flags.append({'kind': 'cover_not_full', 'where': 'cover', 'text': w,
                              'why': 'the cover must be one picture full screen (cover_one_pattern): the cover station '
                                     'rebuilds it; the viewer cannot clear this'})
        except Exception as e:                     # noqa: BLE001
            flags.append({'kind': 'cover_not_full', 'where': 'cover', 'text': f'cover check could not run: {e}'[:120],
                          'why': 'a cover that was not measured is not passed'})
        try:
            import emptyground as EG2
            bg = EG2.body_ground(video) if EG2.backdrop_on(root) else None
            if bg:
                flags.append({'kind': 'cover_not_full', 'where': 'body', 'text': bg,
                              'why': 'the body must show the blurred clip behind the trailer, never the plain ground '
                                     '(body_backdrop blur, Mohammad 15 Dec 2026); the viewer cannot clear this'})
        except Exception:                          # noqa: BLE001
            pass
        if cover_boxed(job, root):                 # (15 Dec 2026) the render recorded a boxed or band cover
            flags.append({'kind': 'cover_not_full', 'where': 'cover', 'text': 'cover picture shown whole in a box or band',
                          'why': 'the cover must be one picture full screen, no window, box or band (cover_one_pattern); '
                                 'the cover station rebuilds it; the viewer cannot clear this'})
        n = renders_of(job, root)
        if n > 2 and not job.get('renders_card'):  # (e): more than two renders of one version need an inbox card
            flags.append({'kind': 'renders', 'where': 'job', 'text': f'{n} renders of {os.path.basename(video)}',
                          'why': 'more than two renders of the same version: an inbox card saying what keeps failing '
                                 '(finalview.py renders-carded <job> <card id>) before any station passes it'})
    rb = {'story': sid, 'file': os.path.relpath(video, root) if video.startswith(root) else video, 'sha': sha(video),
          'captions': caps, 'cap_hash': cap_hash(caps), 'frames': reads, 'speech': spoken_words(job),
          'sheet': sheet(fr, os.path.join(outdir, 'sheet.jpg')) if fr else None, 'dir': outdir, 'flags': flags,
          'event': ev, 'ocr': bool(tess)}
    json.dump(rb, open(os.path.join(outdir, 'readback.json'), 'w'), ensure_ascii=False, indent=1)
    return rb


VIEWER_BRIEF = """You are the final viewer of Digital Lounge, an Arabic games news outlet. You made none of this Reel.
Look at the frames (open the sheet image and each frame image), read the text found on them, and read the captions.
Ask: "As an ordinary Arabic viewer seeing this for the first time, what would I believe happened? Does the SOURCE
support it?" Check: the label (chip) fits («حوار» only for an interview; a closure, layoffs or shutdown take «تقرير» or
«رسمي»; «رسمي» only when the company itself confirms), every number and name on screen matches the source, the cover and
the footage show the right game (not another game, not an unrelated person), nothing graphic, the text is readable, and
each caption says the same thing as the Reel. The chip's word is the kind of news (متوفر الآن، تأجيل، أرقام ...) and its
colour how sure it is: blue confirmed, amber reported by an outlet, periwinkle rumour or leak, green our own compiled
piece, crimson breaking; a colour surer than the source is a fault. "blocking" is what would make a first-time viewer believe something the
source does not support, another game's or the wrong subject's pictures, a broken or empty frame, unreadable text;
anything else is "minor" (it never stops the Reel). Common background the source does not contradict (a club's country)
is minor. You fix nothing. Confirm or clear each CODE FLAG (OCR can misread).
Return ONE JSON object only:
{"believes": ["what a first-time viewer would believe happened", ...],
 "faults": [{"kind": "label|unsupported|quantity|name|attribution|certainty|meaning|caption|wrong_game|cover|footage|
 graphic|unreadable|broken", "severity": "blocking|minor", "where": "cover|frame Ns|instagram|x|threads",
 "text": "what is shown", "why": "..."}],
 "flags": [{"text": "...", "cleared": true, "why": "..."}],
 "verdict": "approve" or "send_back"}"""


def renders_of(job, root=ROOT):
    """How many renders of the job's current output file render-times.json records (advisor order, 15 Dec 2026, e)."""
    try:
        out = os.path.basename(str(job.get('out') or ''))
        d = json.load(open(os.path.join(root, 'templates', 'assets', 'render-times.json'), encoding='utf-8'))
        return sum(1 for r in d if isinstance(r, dict) and r.get('name') == out)
    except Exception:                              # noqa: BLE001
        return 0


def cover_boxed(job, root=ROOT):
    """True when the latest render of the job's output file recorded a cover shown whole (render-times "cover_whole")."""
    try:
        out = os.path.basename(str(job.get('out') or ''))
        d = json.load(open(os.path.join(root, 'templates', 'assets', 'render-times.json'), encoding='utf-8'))
        rows = [r for r in d if isinstance(r, dict) and r.get('name') == out]
        return bool(rows and rows[-1].get('cover_whole'))
    except Exception:                              # noqa: BLE001
        return False


def renders_carded(ref, card, root=ROOT):
    """Record the inbox card that says what keeps failing (e), on the job file."""
    sid, job_p, st_p, job, story, t = CE.gather(ref, root)
    j = json.load(open(job_p, encoding='utf-8'))
    j['renders_card'] = {'card': card, 'renders': renders_of(j, root), 'at': now()}
    json.dump(j, open(job_p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return j['renders_card']


def packet(ref, file=None, outdir=None, root=ROOT):
    rb = readback(ref, file, outdir, root)
    src = ST.text_of(ST.get(rb['story'], root=root))
    body = (VIEWER_BRIEF + f"\n\nSHEET IMAGE: {rb['sheet']}\nFRAME IMAGES: " +
            ', '.join(os.path.join(rb['dir'], r['frame']) for r in rb['frames']) +
            '\n\nTEXT READ ON EACH FRAME (OCR):\n' + json.dumps([{'t': r['t'], 'text': r['ocr']} for r in rb['frames']],
                                                             ensure_ascii=False, indent=1) +
            ('\n\nWHAT THE NARRATOR SAYS:\n' + rb['speech'] if rb['speech'] else '') +
            '\n\nCAPTIONS:\n' + json.dumps(rb['captions'], ensure_ascii=False, indent=1) +
            '\n\nCODE FLAGS:\n' + json.dumps(rb['flags'], ensure_ascii=False, indent=1) +
            '\n\nSOURCE TEXT:\n' + (src or '(none could be read)'))
    p = os.path.join(rb['dir'], 'packet.txt')
    open(p, 'w').write(body)
    return p, rb


def rec_path(sid, root=ROOT):
    return os.path.join(root, 'newsroom', 'finalview', f'{sid}.json')


def record(sid, root=ROOT):
    return CE.load(rec_path(sid, root), None) or {'story': sid, 'state': 'pending', 'rounds': []}


def save(rec, root=ROOT):
    p = rec_path(rec['story'], root)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(rec, open(p, 'w'), ensure_ascii=False, indent=1)


def ingest(ref, viewer, by, file=None, secs=None, root=ROOT):
    t0 = time.time()
    sid, job_p, st_p, job, story, t = CE.gather(ref, root)
    video = file or video_of(job, root)
    rb = None
    for d in (os.path.join('/tmp', f'finalview-{sid}'), os.environ.get('FINALVIEW_DIR') or ''):
        rb = rb or (CE.load(os.path.join(d, 'readback.json'), None) if d else None)
    if not rb or rb.get('sha') != sha(video) or \
            rb.get('cap_hash') != cap_hash(captions(story, job, quick=is_quick(video), lane=lane_of(video))):
        rb = readback(ref, video, None, root)   # a stale read-back (another file of the story, old captions) is redone
    rec = record(sid + lane_of(video), root)
    rec['story'] = sid + lane_of(video)
    cleared = {str(x.get('text')) for x in viewer.get('flags') or [] if x.get('cleared')}
    faults, notes = [], []
    for f in viewer.get('faults') or []:              # a minor point never blocks: kept as a note with the round
        said = re.sub(r'\b(?:our|the) (?:own )?arabic subtitles?', ' ', str(f.get('text', '')) + ' ' + str(f.get('why', '')), flags=re.I) \
            if (job or {}).get('subtitles') not in (None, 'off', False) else str(f.get('text', '')) + ' ' + str(f.get('why', ''))
        said = re.sub(r'\bnot (?:a |an )?(?:subtitles?|dialogue)(?: text)?', ' ', said, flags=re.I)
        # burnt-in subtitles or dialogue always block; text that is part of the game's own art (a logo, a skin's print,
        # a sign in the scene) the viewer marked minor stays a note (Palworld v2, 15 Dec 2026: «FLY» on a Pal's skin)
        burnt = re.search(r'subtitle|dialogue text|burnt|burned', said, re.I) and not (
            re.search(r'\b(?:design|logo|logotype|skin|sign|signage|printed on|emblem)\b', said, re.I)
            and not re.search(r'subtitle|dialogue text', said, re.I))
        minor = (str(f.get('severity', '')).lower() in ('minor', 'note') or str(f.get('kind', '')).lower() == 'note'
                 ) and not burnt \
            or re.match(r'\s*minor\b', str(f.get('why', '')), re.I)
        (notes if minor else faults).append(f)
    for fl in rb['flags']:
        if fl.get('text') not in cleared or fl.get('kind') in HARD_FLAGS:
            faults.append(dict(fl, why=fl['why'] + ' (not cleared by the viewer)'))
    for f in faults:
        f['owner'] = OWNERS.get(str(f.get('kind')), 'copy_edit')
    n_sent = sum(1 for r in rec['rounds'] if r.get('result') == 'sent_back')
    row = {'at': now(), 'by': by, 'file': rb['file'], 'sha': rb['sha'], 'cap_hash': rb['cap_hash'],
           'believes': viewer.get('believes') or [], 'faults': faults, 'notes': notes}
    if not faults:
        row['result'] = 'approved'
        rec['state'] = 'approved'
        rec['approval'] = {'id': f"fv-{rb['sha'][:10]}-{rb['cap_hash'][:6]}", 'sha': rb['sha'],
                           'cap_hash': rb['cap_hash'], 'file': rb['file'], 'at': now(), 'by': by}
    elif n_sent >= MAX_SENDBACKS:
        row['result'] = 'held'
        rec['state'] = 'held'
        rec['held'] = {'at': now(), 'reason': '; '.join(f"{f.get('kind')} ({f.get('owner')}): {f.get('text', '')}"
                                                         for f in faults)[:900]}
        rec.pop('approval', None)
    else:
        row['result'] = 'sent_back'
        rec['state'] = 'sent_back'
        rec.pop('approval', None)
    rec['rounds'].append(row)
    save(rec, root)
    p = os.path.join(root, 'newsroom', 'stations', 'final_viewing.jsonl')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'a') as f:
        f.write(json.dumps({'at': now(), 'story': sid, 'station': 'final_viewing', 'result': row['result'],
                            'secs': round((secs or 0) + time.time() - t0, 1)}, ensure_ascii=False) + '\n')
    return rec


def held_rows(sid, base, root=ROOT):
    rows = []
    p = os.path.join(root, 'newsroom', 'serverpost.jsonl')
    try:
        for line in open(p):
            try:
                r = json.loads(line)
            except Exception:                    # noqa: BLE001
                continue
            if r.get('story') == sid or r.get('base') == base:
                rows.append(r)
    except Exception:                            # noqa: BLE001
        pass
    return rows


def submit_gate(ref, file=None, root=ROOT):
    """(code, why, approval id): 0 may submit now, 3 not yet, 4 held or superseded."""
    if not CE.switch('final_viewing', root):
        return 0, 'final_viewing off', None
    sid, job_p, st_p, job, story, t = CE.gather(ref, root)
    code, why = CE.gate(ref, root)
    if code == 4:
        return 4, why, None
    rows = held_rows(sid, os.path.basename(job_p or '').replace('.json', ''), root)
    if rows and rows[-1].get('state') == 'held' and not is_quick(file):   # the Reel ledger's hold never stops its quick post
        return 4, f"held: {str(rows[-1].get('note', ''))[:200]}", None
    cur = None if is_quick(file) else video_of(job, root)
    video = file or cur
    if file and cur and os.path.abspath(file) != os.path.abspath(cur):
        return 4, f'superseded: the job\'s current version is {os.path.relpath(cur, root)}', None
    if not video or not os.path.exists(video):
        return 3, 'no finished file to check', None
    rec = record(sid, root)
    if rec.get('state') == 'held':
        return 4, f"held by the final viewing: {(rec.get('held') or {}).get('reason', '')}", None
    ap = rec.get('approval') or {}
    rec = record(sid + lane_of(video), root) if is_quick(video) else rec
    ap = rec.get('approval') or {}
    if rec.get('state') != 'approved' or ap.get('sha') != sha(video) or \
            ap.get('cap_hash') != cap_hash(captions(story, job, quick=is_quick(video), lane=lane_of(video))):
        return 3, ('the approval is void: the file or a caption changed after it was given' if ap else
                   f"no final viewing approval yet (state {rec.get('state')})"), None
    import risk as RK
    rc, rwhy = RK.clear(sid, root)
    if rc:
        return rc, rwhy, None
    return 0, f"approved {ap['id']} by {ap.get('by')} at {ap.get('at')}; risk: {rwhy}", ap['id']


def submitted_log(sid, network, aid, why, root=ROOT):
    p = os.path.join(root, 'newsroom', 'submits.jsonl')
    with open(p, 'a') as f:
        f.write(json.dumps({'at': now(), 'story': sid, 'network': network, 'approval': aid, 'gate': why},
                           ensure_ascii=False) + '\n')
    if 'story' in str(network):                        # an Instagram Story submitted: its record (storyrecords)
        try:
            import storyrecords as SR
            SR.scheduled(sid, 'story', None, root=root)
        except Exception:                              # noqa: BLE001
            pass


def submitted(ref, network, file=None, root=ROOT):
    code, why, aid = submit_gate(ref, file, root)
    sid = CE.resolve(ref, root)[0]
    submitted_log(sid, network, aid, why, root)
    if ',' not in str(network):                        # one ledger row per post, via buffer (15 Dec 2026, 22:29 Dubai)
        try:
            import lanes as LN
            lane = lane_of(file) if file else ''
            kind = 'story' if (lane == '.story' or 'story' in str(network)) else ('quick' if lane == '.quick' else 'reel')
            LN.log('buffer', kind, sid, network, 'sent', '' if code == 0 else why[:120], 'p1', root)
        except Exception:                              # noqa: BLE001
            pass
    return code, why, aid


def main(argv):
    file = argv[argv.index('--file') + 1] if '--file' in argv else None
    out = argv[argv.index('--out') + 1] if '--out' in argv else None
    if len(argv) >= 3 and argv[0] == 'renders-carded':
        print(json.dumps(renders_carded(argv[1], argv[2]), ensure_ascii=False))
        return 0
    if len(argv) >= 2 and argv[0] == 'readback':
        rb = readback(argv[1], file, out)
        print(json.dumps({k: rb[k] for k in ('story', 'file', 'sha', 'sheet', 'flags', 'event', 'ocr')},
                         ensure_ascii=False, indent=1))
        return 0
    if len(argv) >= 2 and argv[0] == 'packet':
        p, rb = packet(argv[1], file, out)
        print(f"packet {p} ({len(rb['frames'])} frames, {len(rb['flags'])} flags, sheet {rb['sheet']})")
        return 0
    if len(argv) >= 3 and argv[0] == 'ingest':
        by = argv[argv.index('--by') + 1] if '--by' in argv else 'helper'
        secs = float(argv[argv.index('--secs') + 1]) if '--secs' in argv else None
        raw = open(argv[2]).read()
        m = re.search(r'\{.*\}', raw, re.S)
        rec = ingest(argv[1], json.loads(m.group(0)) if m else {}, by, file, secs)
        last = rec['rounds'][-1]
        print(f"finalview: {rec['story']}: {rec['state']} ({len(last['faults'])} fault(s))")
        for f in last['faults']:
            print(f"  - {f.get('kind')} -> {f.get('owner')} [{f.get('where', '')}] {f.get('text', '')}: {f.get('why', '')}")
        return {'approved': 0, 'sent_back': 3, 'held': 4}.get(rec['state'], 1)
    if len(argv) >= 2 and argv[0] == 'gate':
        code, why, aid = submit_gate(argv[1], file)
        print(f'finalview gate: {why}')
        return code
    if len(argv) >= 3 and argv[0] == 'submitted':
        code, why, aid = submitted(argv[1], argv[2], file)
        print(f'submit logged with approval {aid} ({why})')
        return 0
    print(__doc__)
    return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
