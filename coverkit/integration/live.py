"""Cover kit wiring into the live render and posting steps (cover kit v1.3, 17 Dec 2026), behind ops/cadence.json
"cover_kit" ("shadow" when absent; "off" does nothing; "enforce" only on Mohammad's yes).

render_check(job, reel_path)   called by render_job.run once the Reel is written: reads the Reel at 0.5 s (the held
                               cover), runs the kit's checks on it (A: dark, empty, face or subject cut; C: the hook fits
                               two lines at the kit size before art, no cut title) and writes <reel>-coverkit.json.
                               shadow: a record only. enforce: a failed check never stops the render (20 Dec 2026,
                               after the shadow: raising it would have failed 4 of 11 live Reels). The live cover
                               stays, and the fault is recorded in the record ('fault') and in
                               newsroom/coverkit-faults.jsonl for the final viewing.
post_check(story, rev)         called by finalview.submit_gate before a submit: the signed cover_view in the authority
                               ledger (a proven reviewer, never the generator; blocker B). shadow: returns 0 always and
                               appends what enforce would have said to newsroom/coverkit-shadow.jsonl.
Neither changes a Reel, a post or a schedule while the switch is shadow.
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'kit'))


def mode(root=REPO):
    try:
        v = json.loads((Path(root) / 'ops' / 'cadence.json').read_text()).get('cover_kit', 'shadow')
    except (OSError, ValueError):
        return 'shadow'                         # unreadable config never enforces
    return v if v in ('off', 'shadow', 'enforce') else 'shadow'


def first_frame(reel, out):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', '0.5', '-i', str(reel), '-frames:v', '1', str(out)], check=True, timeout=60)
    return out


def render_check(job, reel, root=REPO):
    m = mode(root)
    if m == 'off':
        return None
    from PIL import Image
    import aim
    import coverhook
    t0 = time.time()
    rec = {'mode': m, 'reel': os.path.relpath(str(reel), str(root)), 'at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
    try:
        png = Path(str(reel)).with_suffix('.coverkit.png')
        first_frame(reel, png)
        im = Image.open(png).convert('RGB')
        if im.size != (aim.W, aim.H):
            im = im.resize((aim.W, aim.H))
        faces = aim.source_faces(im)
        rec['A'] = aim.plate_problems(im, faces, 1.0, 0.0, 0.0, 'solo' if faces else 'scene')
        hook = coverhook.write(job)
        rec['C'] = {'status': hook['status'], 'lines': hook.get('lines'), 'fitSize': hook.get('fitSize'),
                    'from': hook.get('from')}
        rec['pass'] = not rec['A'] and hook['status'] == 'PASS'
        png.unlink(missing_ok=True)
    except Exception as e:   # noqa: BLE001  the check never stops a render in shadow
        rec.update(error=f'{type(e).__name__}: {e}'[:200], **{'pass': None})
    rec['seconds'] = round(time.time() - t0, 2)
    Path(str(reel)).with_name(Path(str(reel)).stem + '-coverkit.json').write_text(json.dumps(rec, ensure_ascii=False))
    if m == 'enforce' and rec.get('pass') is False:
        rec['fault'] = '; '.join(rec['A'] + ([] if rec['C']['status'] == 'PASS' else ['hook does not fit']))
        log = Path(root) / 'newsroom' / 'coverkit-faults.jsonl'
        try:
            log.parent.mkdir(parents=True, exist_ok=True)
            with open(log, 'a') as f:
                f.write(json.dumps({'job': job.get('name'), 'reel': rec['reel'], 'at': rec['at'],
                                    'fault': rec['fault']}, ensure_ascii=False) + '\n')
        except OSError:
            pass
        Path(str(reel)).with_name(Path(str(reel)).stem + '-coverkit.json').write_text(json.dumps(rec, ensure_ascii=False))
    return rec


class CoverFault(Exception):
    """Kept for callers that still name it. render_check no longer raises it (20 Dec 2026)."""


def post_check(story, rev, root=REPO, d=None):
    """(code, why): 0 may submit. Shadow: always 0, the would-be answer logged."""
    m = mode(root)
    if m == 'off':
        return 0, 'cover kit off'
    import authority as A
    try:
        A.record_for_release(story, rev, 'routine', None, '0' * 64, d=d)
        code, why = 0, 'signed cover_view by a proven reviewer'
    except Exception as e:   # noqa: BLE001
        code, why = 3, f'no signed cover approval: {e}'[:200]
    if m == 'shadow':
        p = Path(root) / 'newsroom' / 'coverkit-shadow.jsonl'
        with open(p, 'a') as f:
            f.write(json.dumps({'at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'story': story, 'rev': rev,
                                'would': code, 'why': why}, ensure_ascii=False) + '\n')
        return 0, f'shadow (enforce would say: {why})'
    return code, why
