"""Narrated news Reels (Mohammad, 6 Dec 2026): a job carries the narration take and its script, the server times the
captions and the shots from the take itself, and the voice is master (STYLE.md "Voiced Reels: the voice is master";
ops/READ-FIRST.md 4e).

Job keys (the session writes these; the server fills the rest):
  "narration": {
      "file": "<voice footage item's file name>",        # the take, listed in "footage" with "kind": "voice" and "repo"
      "phrases": ["...", "..."],                         # the caption phrases, the script's exact words, in order;
                                                         # a phrase may carry one "\\n" break, two lines at most
      "beats": [{"phrases": [0, 1], "shots": [[file, start, focus], ...]}, ...],   # optional: which shots sit under
                                                         # which phrases; every phrase in exactly one beat, in order
      "fact_at": [k, m],                                 # optional: the fact row shows from phrase k to the end of m
      "words": [[start, end, word], ...],                # optional: the take's own word times as the ElevenLabs
                                                         # connector returns them (generations[].words); used in
                                                         # place of the transcriber
      "duck_db": 18, "lead": 0.5, "tail": 1.0            # optional
  }
What expand() writes: "voice_master" {file, lead, tail, take_secs, last_word_end, fact_at}, "voice_open" {file, duck_db,
mode span, offset lead}, "captions" [[t0, t1, phrase]] in take seconds, and, with beats, "shots" with each beat's
seconds split over its shots so every cut falls between two phrases. Word times come from the take (faster-whisper word
timestamps, Arabic), matched to the script's words in order; a phrase whose first word is not matched is placed by its
share of the script's characters between its matched neighbours. With no transcriber the whole timing is by character
share over the take's speech span (silencedetect), and a warning says so.

Tashkeel for narration (Mohammad, 9 Dec 2026, Part 1): a narrated job carries two texts with the same wording and order,
"voice_script" (top level, or narration.voice_script; sent to ElevenLabs) with targeted diacritics (numbers as vocalised
words, passive verbs, words with two readings; Latin names as they are; the house pronunciation list in
arabic/house-glossary.md "Pronunciation (voice script)" applied by vocalise()) and the plain captions (narration.phrases).
A caption may show a number as digits while the voice says the word: caption timing aligns the captions to the voice
script (diacritics stripped, a digit run standing for the words that say it) and the voice script to the take.

  narrate.py check "<script>"                 the narration script: characters (under 350) and the spoken-form rules
  narrate.py pair <job.json>                  voice_script against the captions: same words and order, no digits in
                                              the voice, the pronunciation list applied
  narrate.py vocalise "<script>"              the script with the house pronunciation list applied
  narrate.py verify <job.json> <take.mp3>     after each generation: the take transcribed and compared to the voice
                                              script; words not heard as written are listed (exit 1). Correct their
                                              vocalisation and generate once more, never the same text twice; still
                                              wrong: a Publer draft with a note for Mohammad
  narrate.py expand <job.json> <take.mp3>     fill the job in place from a local take (a session can run it too)
"""
import json
import re
import subprocess
import sys
import unicodedata

MAX_CHARS = 350
LEAD, TAIL, DUCK = 0.5, 1.0, 18   # 18 dB under the voice at least (Mohammad, 7 Dec 2026)
_whisper = None


def _dur(p):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p],
                                capture_output=True, text=True).stdout.strip() or 0)


def norm(w):
    """A word for matching: no diacritics or tatweel, one alef, ى as ي, ة as ه, no punctuation, Latin lower case."""
    w = ''.join(ch for ch in unicodedata.normalize('NFKD', w) if not unicodedata.combining(ch))
    w = w.replace('ـ', '')
    w = re.sub('[إأآٱ]', 'ا', w).replace('ى', 'ي').replace('ة', 'ه').replace('ؤ', 'و').replace('ئ', 'ي')
    return re.sub(r'[^\w]', '', w).lower()


def check(script):
    """Problems with a narration script, as short strings (empty: fine)."""
    out = []
    n = len(script)
    if n >= MAX_CHARS:
        out.append(f'{n} characters: keep the narration under {MAX_CHARS}')
    if re.search(r'\d+%', script) or '%' in script:
        out.append('a percent sign: write it as spoken (بالمئة)')
    if re.search(r'[–—]', script):
        out.append('a dash: use a comma or a full stop')
    if 'ElevenLabs' in script:
        out.append('the ElevenLabs line belongs nowhere in the narration')
    return out


DIGITS = re.compile(r'^[0-9٠-٩]+([.,][0-9]+)?$')
GLOSSARY = 'arabic/house-glossary.md'


def voice_script(job):
    """The text sent to the voice: job["voice_script"], else narration.voice_script, else None."""
    n = job.get('narration') or {}
    return job.get('voice_script') or n.get('voice_script')


def pronunciations(path=None):
    """[(word, vocalised)] from the glossary's "Pronunciation (voice script)" table (| word | vocalised | date |)."""
    import os
    path = path or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), GLOSSARY)
    try:
        txt = open(path, encoding='utf-8').read()
    except OSError:
        return []
    m = re.search(r'^#+\s*Pronunciation \(voice script\).*?$(.*?)(?=^#+\s|\Z)', txt, re.M | re.S)
    out = []
    for row in (m.group(1).splitlines() if m else []):
        cells = [c.strip() for c in row.strip().strip('|').split('|')]
        if len(cells) >= 2 and cells[0] and not set(cells[0]) <= set('-: ') and cells[0].lower() != 'word':
            out.append((cells[0], cells[1]))
    return out


def vocalise(script, table=None):
    """The script with each listed word (bare, or after و/ف/ب/ل) replaced by its vocalised form, when written bare."""
    table = pronunciations() if table is None else table
    for word, voc in table:
        pat = re.compile(r'(?<![\w\u064B-\u0652])([وفبل]?)' + re.escape(word) + r'(?![\w\u064B-\u0652])')
        script = pat.sub(lambda m: m.group(1) + voc, script)
    return script


def _toks(text):
    return [norm(w) for w in str(text).replace('\n', ' ').split() if norm(w)]


def align(phrases, vscript):
    """Voice-script tokens with the caption phrase each belongs to: [(token, phrase index)]. The captions are matched to
    the voice script with diacritics stripped; a digit run in a caption stands for the words that say it, and voice
    words in a gap take the phrase of the first caption token in that gap (a phrase that opens on a number)."""
    import difflib
    ctoks, cown = [], []
    for i, p in enumerate(phrases):
        for w in _toks(p):
            ctoks.append(w)
            cown.append(i)
    vt = _toks(vscript)
    sm = difflib.SequenceMatcher(None, ctoks, vt, autojunk=False)
    vown = [None] * len(vt)
    pairs = []
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            pairs.append((blk.a + k, blk.b + k))
            vown[blk.b + k] = cown[blk.a + k]
    pairs = [(-1, -1)] + pairs + [(len(ctoks), len(vt))]
    for (ca, va), (cb, vb) in zip(pairs, pairs[1:]):
        if vb - va <= 1:
            continue
        own = cown[ca + 1] if cb - ca > 1 else (cown[ca] if ca >= 0 else 0)
        for k in range(va + 1, vb):
            vown[k] = own
    for k in range(len(vown)):                   # never decreasing, so a phrase's tokens stay together
        if k and vown[k] < vown[k - 1]:
            vown[k] = vown[k - 1]
    return list(zip(vt, vown))


def pair_problems(job):
    """The voice script against the captions (Part 1): same words in the same order (a caption's digits may be the
    voice's number words), no digits in the voice, the pronunciation list applied. [] when fine."""
    vs = voice_script(job)
    n = job.get('narration') or {}
    phrases = [str(p) for p in n.get('phrases') or []]
    if not vs:
        return ['no voice_script: a narrated job carries the voice text and the captions (Mohammad, 9 Dec 2026)']
    out = [f'voice_script: {p}' for p in check(vs)]
    bare = re.sub(r'\b[0-9]+(?=\s+[A-Za-z])|(?<=[A-Za-z])\s+[0-9]+\b|\b[0-9]+[A-Za-z]+\b', ' ', vs)   # a Latin title («007 First Light»)
    if re.search(r'[0-9٠-٩]', bare):
        out.append('voice_script has digits: write every number as vocalised words («سِتُّ ألعاب»)')
    if vocalise(vs) != vs:
        out.append('voice_script misses the house pronunciation list: ' + vocalise(vs))
    import difflib
    ct = [w for w in _toks(' '.join(phrases)) if not DIGITS.match(w)]
    vt = _toks(vs)
    sm = difflib.SequenceMatcher(None, ct, vt, autojunk=False)
    for op, a1, a2, b1, b2 in sm.get_opcodes():
        if op in ('replace', 'delete'):
            out.append(f'captions «{" ".join(ct[a1:a2])}» not in the voice script at that place'
                       + (f' (voice has «{" ".join(vt[b1:b2])}»)' if b2 > b1 else ''))
    return out


def verify(job, take, heard_words=None):
    """Voice-script words not heard as written in the take: [(script word, heard instead or '')]. Latin words are left
    out (the transcriber writes names in Arabic letters); this catches wrong words, not every vowel."""
    import difflib
    vs = voice_script(job) or ' '.join(str(p) for p in (job.get('narration') or {}).get('phrases') or [])
    words = heard_words if heard_words is not None else heard(take)
    if not words:
        return None
    vt = [w for w in _toks(vs) if not re.search('[a-z]', w)]
    got = [w for w in (norm(x[2]) for x in split_glued([tuple(w) for w in words])) if w and not re.search('[a-z]', w)]
    sm = difflib.SequenceMatcher(None, vt, got, autojunk=False)
    bad = []
    for op, a1, a2, b1, b2 in sm.get_opcodes():
        if op in ('replace', 'delete'):
            bad.append((' '.join(vt[a1:a2]), ' '.join(got[b1:b2])))
    return bad


def _model():
    global _whisper
    if _whisper is None:
        from faster_whisper import WhisperModel
        _whisper = WhisperModel('small', device='cpu', compute_type='int8')
    return _whisper


def heard(take):
    """[(start, end, word)] in the take (faster-whisper, Arabic, word timestamps), or None without a transcriber."""
    try:
        m = _model()
    except Exception as e:                      # noqa: BLE001
        print(f'narrate: no transcriber ({type(e).__name__}): timing by character share', flush=True)
        return None
    import numpy as np                          # decoded by ffmpeg, so the transcriber never opens the file itself
    pcm = np.frombuffer(subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-i', take, '-ac', '1', '-ar', '16000',
                                        '-f', 'f32le', '-'], capture_output=True, check=True).stdout, dtype=np.float32)
    segs, _ = m.transcribe(pcm, language='ar', word_timestamps=True, vad_filter=False, condition_on_previous_text=False)
    return [(float(w.start), float(w.end), w.word.strip()) for s in segs for w in (s.words or []) if norm(w.word)]


def span(take):
    import voiceopen as VO
    return VO.speech_span(take) or (0.0, _dur(take))


def snap(starts, take):
    """Each phrase start moved to the voice's own onset after a pause: the transcriber's word starts run about 0.25 s
    early (measured on the Game Awards take, 6 Dec 2026). Within -0.2 to +0.6 s of the start, the first 10 ms frame
    above -35 dB after the last frame below -45 dB; a start with no pause there (a phrase that runs straight on) stays."""
    import numpy as np
    x = np.frombuffer(subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-i', take, '-ac', '1', '-ar', '16000', '-f',
                                      'f32le', '-'], capture_output=True, check=True).stdout, dtype=np.float32)
    h = 160
    db = 20 * np.log10(np.sqrt(np.convolve(x ** 2, np.ones(h) / h, 'same'))[::h] + 1e-6)
    out = []
    for t in starts:
        if t is None:
            out.append(t)
            continue
        a, b = max(0, int((t - 0.2) * 100)), min(len(db), int((t + 0.35) * 100))
        quiet = [i for i in range(a, b) if db[i] < -45]   # the pause just before this word (7 Dec 2026: the window
        new = t                                           # ran to +0.6 s and caught the gap after the word, so
        if quiet:                                         # «للعبة» was set 0.55 s late on Fire Emblem)
            q = quiet[-1]
            while q + 1 < len(db) and db[q + 1] < -45 and q + 1 < int((t + 0.8) * 100):
                q += 1                                    # the pause runs on past the window: follow it to its end
            loud = [i for i in range(q + 1, min(len(db), q + 40)) if db[i] > -35]
            if loud:
                new = loud[0] / 100
        out.append(round(new, 2))
    return out


GLUED = re.compile(r'^([\u0648\u0641\u0628\u0644])([A-Za-z0-9].*)$')   # و ف ب ل glued to a Latin name or a digit


def split_glued(words):
    """The transcriber writes «و Ocarina» as one word «وOcarina»; the script has «و» and «Ocarina». Split such a word
    into the prefix and the name, so the phrase's first word is found where it is said (8 Dec 2026, GOTY nominees: the
    unsplit word made the matcher step back to the previous word and start each «و <name>» phrase a second early)."""
    out = []
    for w in words or []:
        a, b, t = float(w[0]), float(w[1]), str(w[2])
        m = GLUED.match(t.strip())
        if m and b - a > 0.2:
            cut = a + min(0.12, (b - a) / 3)
            out += [(a, cut, m.group(1)), (cut, b, m.group(2))]
        else:
            out.append((a, b, t))
    return out


def phrase_times(phrases, take, given=None, heard_words=None, vscript=None):
    """[(start, end)] per phrase in take seconds, and the last word's end. Each phrase starts at its first word and runs
    to the next phrase's start; the last runs to the last word's end. The words come from the take's own audio (the
    transcriber, each phrase start then moved to the voice's onset); the connector's word times only when there is no
    transcriber (Mohammad, 7 Dec 2026: from the audio's own word times, never an estimate or even spacing)."""
    if heard_words is None and given is not None:
        heard_words = heard(take)
        if heard_words:
            given = None
    toks, owner = [], []
    if vscript:                                 # the voice says the script; the captions are aligned to it (Part 1)
        for w, i in align(phrases, vscript):
            toks.append(w)
            owner.append(i)
    else:
        for i, p in enumerate(phrases):
            for w in p.split():
                if norm(w):
                    toks.append(norm(w))
                    owner.append(i)
    words = ([(float(a), float(b), str(w)) for a, b, w in given] if given else
             [tuple(w) for w in heard_words] if heard_words else heard(take))
    words = split_glued(words)
    a0, b0 = span(take)
    starts = [None] * len(phrases)
    last_end = b0
    if words:
        import difflib
        got = [norm(w) for _, _, w in words]
        sm = difflib.SequenceMatcher(None, toks, got, autojunk=False)
        hit = {}
        for blk in sm.get_matching_blocks():
            for k in range(blk.size):
                hit[blk.a + k] = blk.b + k
        for ti, wi in sorted(hit.items()):
            i = owner[ti]
            first_tok = owner.index(i)
            if starts[i] is None and ti - first_tok <= 2:   # the phrase's first word heard, or the next one or
                back = None                                  # two: the phrase's own first word just before it in the
                if ti != first_tok:                          # take (a number read as several words, «007» = «صفر صفر
                    for k in range(wi - 1, max(-1, wi - 5), -1):   # سبعة», puts it further back than the script count)
                        if got[k] == toks[first_tok] or (len(toks[first_tok]) == 1 and   # «و» heard glued to
                                                         got[k].startswith(toks[first_tok])):  # the next word («وصفر»)
                            back = k
                            break
                starts[i] = (words[wi][0] if ti == first_tok else words[back][0] if back is not None else
                             words[wi - (ti - first_tok)][0] if wi - (ti - first_tok) >= 0 else words[wi][0])
        last_end = max(w[1] for w in words)
        print(f'narrate: {len(hit)} of {len(toks)} script words matched in the take', flush=True)
    if starts[0] is None:
        starts[0] = a0
    # fill the unmatched by character share between matched neighbours, keeping order
    chars = [len(p.replace('\n', ' ')) for p in phrases]
    known = [(i, s) for i, s in enumerate(starts) if s is not None]
    known.append((len(phrases), last_end))
    missing = [k for k, x in enumerate(starts) if x is None]
    if missing:                                  # never silently by spacing: said, and voicecheck b measures it
        print(f'narrate: WARNING phrases {missing} not found in the audio; placed between neighbours, voicecheck decides',
              flush=True)
    for (i, si), (j, sj) in zip(known, known[1:]):
        tot = sum(chars[i:j]) or 1
        acc = si
        for k in range(i + 1, j):
            acc += (sj - si) * chars[k - 1] / tot
            starts[k] = round(acc, 2)
    if not given:                               # ElevenLabs' own word times are exact; the transcriber's run early
        starts = snap(starts, take)
    for k in range(1, len(starts)):             # strictly increasing
        if starts[k] <= starts[k - 1]:
            starts[k] = starts[k - 1] + 0.4
    ends = starts[1:] + [max(last_end, starts[-1] + 0.4)]
    return [(round(a, 2), round(b, 2)) for a, b in zip(starts, ends)], round(last_end, 2)


def expand(job, take):
    """Fill voice_master, voice_open, captions (and shots, with beats) from the take. Returns a short note."""
    n = job['narration']
    phrases = [str(p) for p in n['phrases']]
    lead, tail = float(n.get('lead', LEAD)), float(n.get('tail', TAIL))
    take_secs = round(_dur(take), 3)
    times, last_end = phrase_times(phrases, take, n.get('words'), vscript=voice_script(job))
    job['captions'] = [[a, b, p] for (a, b), p in zip(times, phrases)]
    vm = {'file': n['file'], 'lead': lead, 'tail': tail, 'take_secs': take_secs, 'last_word_end': last_end}
    if n.get('fact_at'):
        k, m = n['fact_at']
        vm['fact_at'] = [times[k][0], times[m][1]]
    job['voice_master'] = vm
    job['voice_open'] = {'file': n['file'], 'duck_db': max(DUCK, int(n.get('duck_db', DUCK))), 'mode': 'speech',
                         'offset': lead}         # down under every sentence, up only in pauses over 1 s (7 Dec 2026)
    job.setdefault('lines', [])
    job['lines'] = []
    job['autofix'] = False
    job['story_blocks'] = False
    job['cut'] = True
    job.setdefault('pace_ok', 'narrated Reel: shots cut on the voice\'s pauses')
    total = round(lead + take_secs + tail, 2)    # the Reel body is set by the audio
    if n.get('beats'):
        shots, bounds = [], []
        for bi, beat in enumerate(n['beats']):
            ps = beat['phrases']
            a = 0.0 if bi == 0 else lead + times[ps[0]][0]
            b = total if bi == len(n['beats']) - 1 else lead + times[n['beats'][bi + 1]['phrases'][0]][0] - 0.12   # cut in the pause
            sh = beat['shots']
            per = (b - a) / len(sh)
            for s in sh:
                f, st = s[0], float(s[1])
                foc = s[2] if len(s) > 2 else None
                shots.append([f, st, round(per, 2), foc])
            bounds.append(round(b, 2))
        drift = round(total - sum(s[2] for s in shots), 2)   # rounding left over goes to the last shot
        shots[-1][2] = round(shots[-1][2] + drift, 2)
        job['shots'] = shots
    else:
        have = sum(float(s[2]) for s in job.get('shots') or [] if isinstance(s, list) and len(s) > 2)
        if job.get('shots') and abs(have - total) > 0.05:
            s = job['shots'][-1]
            s[2] = round(float(s[2]) + total - have, 2)  # the last shot carries the difference: the audio sets the length
    return (f'narration: take {take_secs} s, {len(phrases)} captions, body {total} s '
            f'({lead} s lead + take + {tail} s tail), last word {last_end} s')


def prepare(job):
    """Before anything is fetched: a placeholder voice_master (so every step treats the job as voiced from the start) and,
    with beats, the shots at a nominal length; expand() sets the real times once the take is on disk."""
    n = job.get('narration')
    if not n or job.get('voice_master'):
        return False
    job['voice_master'] = {'file': n['file'], 'lead': float(n.get('lead', LEAD)), 'tail': float(n.get('tail', TAIL)),
                           'pending': True}
    job.setdefault('lines', [])                 # captions replace the story lines; the text check expects the key
    if n.get('beats') and not job.get('shots'):
        job['shots'] = [[s[0], float(s[1]), 2.0, s[2] if len(s) > 2 else None] for b in n['beats'] for s in b['shots']]
        flat = [s for b in n['beats'] for s in b['shots']]
        full = [i for i, s in enumerate(flat) if len(s) > 3 and s[3] == 'full']   # [file, start, focus, "full"]: the shot
        if full:                                                                    # keeps its whole 16:9 frame
            job['hero_full_shots'] = full
    return True


def main(argv):
    if argv[:1] == ['check']:
        probs = check(argv[1])
        print(f'{len(argv[1])} characters' + ('' if not probs else ': ' + '; '.join(probs)))
        return 1 if probs else 0
    if argv[:1] == ['vocalise']:
        print(vocalise(argv[1]))
        return 0
    if argv[:1] == ['pair']:
        job = json.load(open(argv[1], encoding='utf-8'))
        probs = pair_problems(job)
        print('pair: ok' if not probs else 'pair:\n  ' + '\n  '.join(probs))
        return 1 if probs else 0
    if argv[:1] == ['verify']:
        job = json.load(open(argv[1], encoding='utf-8'))
        bad = verify(job, argv[2])
        if bad is None:
            print('verify: no transcriber here; listen to the take')
            return 2
        for want, got in bad:
            print(f'  script «{want}» heard «{got}»')
        print('verify: ok' if not bad else f'verify: {len(bad)} word(s) not heard as written: fix their vocalisation, '
              'generate once more (never the same text); still wrong: a draft with a note for Mohammad')
        return 1 if bad else 0
    if argv[:1] == ['expand']:
        jp, take = argv[1], argv[2]
        job = json.load(open(jp, encoding='utf-8'))
        print(expand(job, take))
        for a, b, p in job.get('captions') or []:
            print(f'  {a:6.2f} {b:6.2f}  {p.splitlines()[0]}')
        if '--write' in argv[3:]:   # a preview by default: the server places captions it finds in the job as written,
            json.dump(job, open(jp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)   # so a written preview
        else:                                                                                # freezes its timing
            print('narrate: preview only; the job file is unchanged (--write to keep it)')  # (8 Dec 2026)
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
