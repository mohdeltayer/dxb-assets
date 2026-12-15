"""Station Final file (Mohammad, 13 Dec 2026, "the keys are the last part", part 3).

The finished Reel, as it will be uploaded, through the checks that already exist, and fixed by itself:

  full decode     every frame decoded once (decodecheck.decode_errors)   fix: re-encode the whole file once; still
                                                                          broken: the hard stop "broken video"
  smear           blocky smear of a damaged source (decodecheck)          flag: the render re-fetches the source on
                                                                          its next pass; never a stop here
  loudness        the body (before the 2 s end card) at -14 LUFS, true     fix: one plain gain on the body only (video
                  peak under -1 dBTP                                      copied); the end card and its jingle untouched (F3)
  length          8 to 120 s with the end card                            flag only
  first frame     not black (mean luma under 12)                          fix: the black lead-in trimmed (up to 1.5 s)

Only an mp4 that cannot be decoded after the re-encode is a stop (broken video, one of the four hard stops). Every
outcome is one record in newsroom/stations/final.jsonl (keysless.log). Switch: ops/cadence.json "stations": {"final"}.

    python3 templates/finalfile.py check <reel.mp4>                     the checks, nothing changed
    python3 templates/finalfile.py run <reel.mp4> [--story ID]           checks, fixes in place, the record; exit 3 on
                                                                          broken video
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TARGET, TOL, PEAK = -14.0, 1.5, -1.0
MIN_S, MAX_S = 8.0, 120.0
BLACK = 12.0


def _run(cmd, timeout=900):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def duration(path):
    r = _run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=nw=1:nk=1', path], 60)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return None


def decode_errors(path):
    try:
        sys.path.insert(0, HERE)
        import decodecheck as DC
        return DC.decode_errors(path)
    except Exception:                                  # noqa: BLE001  numpy missing etc: the plain read
        r = _run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'null', '-'])
        return [l for l in r.stderr.splitlines() if l.strip()] + ([f'ffmpeg exit {r.returncode}'] if r.returncode else [])


def smear(path):
    try:
        sys.path.insert(0, HERE)
        import decodecheck as DC
        return DC.smear_times(path)
    except Exception as e:                             # noqa: BLE001
        return None


END_CARD = 2.0


def loudness(path, upto=None):
    """The body's loudness: everything before the end card (F3 levels the body, the end card and its jingle stay)."""
    lim = ['-t', f'{upto:.3f}'] if upto else []
    r = _run(['ffmpeg', '-hide_banner', '-nostats'] + lim + ['-i', path, '-vn', '-af', 'ebur128=peak=true', '-f', 'null', '-'])
    txt = r.stderr
    i = re.findall(r'I:\s+(-?[\d.]+) LUFS', txt)
    p = re.findall(r'Peak:\s+(-?[\d.]+) dBFS', txt)
    return (float(i[-1]) if i else None, float(p[-1]) if p else None)


def first_luma(path):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-vframes', '1', '-vf', 'scale=64:-2,format=gray',
                        '-f', 'rawvideo', '-'], capture_output=True, timeout=60)
    b = r.stdout
    return sum(b) / len(b) if b else None


def black_lead(path):
    r = _run(['ffmpeg', '-hide_banner', '-t', '3', '-i', path, '-vf', 'blackdetect=d=0.04:pix_th=0.06', '-an', '-f', 'null', '-'], 120)
    m = re.search(r'black_start:0(?:\.0+)?\s+black_end:([\d.]+)', r.stderr)
    return float(m.group(1)) if m else 0.0


def check(path):
    out = {'file': path}
    out['duration'] = duration(path)
    errs = decode_errors(path)
    out['decode_errors'] = len(errs) if errs else 0
    sm = smear(path)
    out['smear'] = sm if sm is not None else 'not read'
    body = (out['duration'] - END_CARD) if out['duration'] and out['duration'] > END_CARD + 3 else None
    out['body_end'] = body
    out['lufs'], out['peak'] = loudness(path, body)
    out['first_luma'] = first_luma(path)
    return out


def _replace(src, dst):
    shutil.move(src, dst)


def run(path, story=None, log=True):
    tmp = tempfile.mkdtemp(prefix='final-')
    c = check(path)
    fixed, flags, stop = [], [], None
    if c['decode_errors']:
        o = os.path.join(tmp, 'reenc.mp4')
        r = _run(['ffmpeg', '-y', '-v', 'error', '-err_detect', 'ignore_err', '-i', path, '-c:v', 'libx264', '-preset',
                  'veryfast', '-crf', '17', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags',
                  '+faststart', o])
        if r.returncode == 0 and os.path.exists(o) and not decode_errors(o):
            _replace(o, path)
            fixed.append(f're-encoded ({c["decode_errors"]} decode error line(s) before, none after)')
            c = check(path)
        else:
            stop = f'broken video: {c["decode_errors"]} decode error line(s), the re-encode did not decode clean'
    if not stop and c['first_luma'] is not None and c['first_luma'] < BLACK:
        lead = black_lead(path)
        if 0 < lead <= 1.5:
            o = os.path.join(tmp, 'trim.mp4')
            r = _run(['ffmpeg', '-y', '-v', 'error', '-ss', f'{lead:.3f}', '-i', path, '-c:v', 'libx264', '-preset',
                      'veryfast', '-crf', '17', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags',
                      '+faststart', o])
            if r.returncode == 0:
                _replace(o, path)
                fixed.append(f'black lead-in of {lead:.2f} s trimmed')
                c = check(path)
        else:
            flags.append(f'first frame dark (luma {c["first_luma"]:.0f}), no black lead-in to trim')
    if not stop and c['lufs'] is not None and abs(c['lufs'] - TARGET) > TOL:
        gain = TARGET - c['lufs']
        if gain > 0 and c['peak'] is not None:          # a boost never pushes the peak past -1 dBTP; a quiet Reel is
            gain = min(gain, PEAK - c['peak'])          # never made quieter by the peak rule (replay, Minecraft)
        if abs(gain) >= 0.5 and (gain > 0) == (TARGET > c['lufs']):
            o = os.path.join(tmp, 'level.mp4')
            en = f":enable='lt(t,{c['body_end']:.3f})'" if c.get('body_end') else ''
            r = _run(['ffmpeg', '-y', '-v', 'error', '-i', path, '-c:v', 'copy', '-af', f'volume={gain:.2f}dB{en}',
                      '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', o])
            if r.returncode == 0:
                before = c['lufs']
                _replace(o, path)
                c = check(path)
                fixed.append(f're-levelled {before:.1f} -> {c["lufs"]:.1f} LUFS (gain {gain:+.1f} dB, peak {c["peak"]})')
        else:
            flags.append(f'loudness {c["lufs"]:.1f} LUFS, held by the -1 dBTP peak')
    if isinstance(c['smear'], list) and c['smear']:
        flags.append('smear at ' + ', '.join(f'{a:.1f}-{b:.1f} s' for a, b, *_ in c['smear'][:3]) +
                     ': the render re-fetches the source')
    cover_fail = None                                  # (advisor order, 15 Dec 2026, b): a cover whose picture fills
    try:                                               # less than the full frame fails Final file; the render is kept
        import emptyground as EG                       # so the cover station rebuilds the cover alone (cover-only)
        cf = EG.check(path, until=1.0)
        if EG.backdrop_on():                           # (Mohammad, 15 Dec 2026, 7): the blurred backdrop, never the
            bg = EG.body_ground(path)                  # plain ground, behind footage in the body
            if bg:
                cf.append('BODY: ' + bg)
        if cf:
            cover_fail = '; '.join(cf)
    except Exception as e:                             # noqa: BLE001
        cover_fail = f'cover not measured ({type(e).__name__})'
    if c['duration'] and not MIN_S <= c['duration'] <= MAX_S:
        flags.append(f'length {c["duration"]:.1f} s outside {MIN_S:.0f} to {MAX_S:.0f} s')
    shutil.rmtree(tmp, ignore_errors=True)
    result = 'fallback' if (stop or flags or cover_fail) and not fixed else ('fixed' if fixed else 'pass')
    if cover_fail:
        result = 'fallback'
        flags.insert(0, f'COVER FAILS: {cover_fail} (the cover must be one picture full screen; rebuild with cover-only.yml)')
    what = stop or '; '.join(fixed + flags) or (f'decode clean, {c["lufs"]} LUFS, {c["duration"]:.1f} s' if c['duration'] else 'clean')
    rec = {'result': result, 'what': what, 'stop': bool(stop), 'check': c, 'cover_fail': cover_fail}
    if log and story:
        try:
            import keysless as KL
            KL.log('final', story, result, ('hard stop: ' if stop else '') + what)
        except Exception:                              # noqa: BLE001
            pass
    return rec


def main(argv):
    if len(argv) >= 2 and argv[0] in ('check', 'run'):
        if argv[0] == 'check':
            print(json.dumps(check(argv[1]), ensure_ascii=False, default=str))
            return 0
        story = argv[argv.index('--story') + 1] if '--story' in argv else None
        r = run(argv[1], story)
        print('FINAL_JSON: ' + json.dumps({k: v for k, v in r.items() if k != 'check'}, ensure_ascii=False))
        return 3 if r['stop'] else 0
    print(__doc__)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
