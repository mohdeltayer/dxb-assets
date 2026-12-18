#!/usr/bin/env python3
"""A failed live render's result, written to main for the line (18 Dec 2026).

Case: Production 2's slips for Steam Winter Sale, Dragon Quest Monsters 4 and Dave the Diver were each rendered once on
18 Dec. Each render ended in under a minute (the assets station's quick-only fallback, or the cover hook too long for
two lines), but a failed render writes no jobs/done, so the line's build station waited 75 minutes and then recorded
"no render result 75 minutes after the dispatch", with the wrong reason and no trace on the board.

render-live.yml's failure step now runs `renderfail.py write <job> <qc.json> --log <all.log> --run <id>`, which writes
newsroom/render-fail/<job name>.json:
  {"job", "at", "run", "verdict", "findings", "quick_only", "reason"}
line.Build.poll reads it (read()) and ends the build station at once: quick only -> the story finishes as a quick post
(as the assets station said); anything else -> stopped at build with the render's own reason.
"""
import datetime as dt
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DIR = os.path.join(ROOT, 'newsroom', 'render-fail')

QUICK = re.compile(r'quick only \((?:assets station|exact game)[^)]*\):\s*(.+)')


def _now():
    return dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def summarise(qc, log_text=''):
    """(quick_only, reason) from the qc.json and the render log."""
    m = None
    for line in (log_text or '').splitlines():
        mm = QUICK.search(line)
        if mm:
            m = mm
    if m:
        return True, 'quick only: ' + m.group(1).strip()[:300]
    parts = []
    for f in (qc or {}).get('findings') or []:
        d = f.get('detail') or f.get('rule') or ''
        if d and d not in parts:
            parts.append(d)
    if parts:
        return False, '; '.join(parts)[:400]
    tail = [ln.strip() for ln in (log_text or '').splitlines() if ln.strip()][-3:]
    return False, ('render failed: ' + ' | '.join(tail))[:400] if tail else 'render failed (no reason in the log)'


def write(job_path, qc_path, log_path=None, run=None, root=ROOT):
    qc = {}
    try:
        qc = json.load(open(qc_path, encoding='utf-8'))
    except (OSError, ValueError):
        pass
    log_text = ''
    if log_path:
        try:
            log_text = open(log_path, encoding='utf-8', errors='replace').read()
        except OSError:
            pass
    quick, reason = summarise(qc, log_text)
    name = os.path.basename(job_path)[:-5] if job_path.endswith('.json') else os.path.basename(job_path)
    rec = {'job': name, 'at': _now(), 'run': str(run or ''), 'verdict': qc.get('verdict') or 'fail',
           'findings': (qc.get('findings') or [])[:10], 'quick_only': quick, 'reason': reason}
    d = os.path.join(root, 'newsroom', 'render-fail')
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, name + '.json'), 'w', encoding='utf-8') as fh:
        json.dump(rec, fh, ensure_ascii=False, indent=1)
        fh.write('\n')
    print('renderfail: %s: %s' % (name, reason))
    return rec


def main(argv):
    if argv[:1] == ['write'] and len(argv) >= 3:
        log = argv[argv.index('--log') + 1] if '--log' in argv else None
        run = argv[argv.index('--run') + 1] if '--run' in argv else None
        write(argv[1], argv[2], log, run)
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
