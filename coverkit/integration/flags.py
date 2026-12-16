"""Feature-switch readback from the executing worker (cover kit v1.3, step 1; advisor order 16 Dec 2026).

A switch shown as on in a file is not evidence. Each worker that runs a kit station calls `readback()` at start and
reports what it actually read: bootId (this host's boot), configHash (SHA-256 of the exact ops/cadence.json bytes it
loaded), readOK (the file was read and parsed by this process) and `effective`, one boolean per kit station, computed
from what was read, never from defaults. A worker that cannot read the config gets readOK False and every station
False, and newsroom.Ledger refuses its events (`no live feature-switch readback`).

Kit stations map onto the switches the newsroom already has (ops/cadence.json). The kit's own stations (headline_fit,
layout, compose, preflight, cover_view, cover_release, encoded_cover) follow "cover_kit" (absent = "shadow"): in shadow
mode they run and record, but `effective` is False for them, so no claim or release can pass the gate. Nothing here
changes cadence.json.
"""
import hashlib
import json
import os
import socket
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CONFIG = REPO / 'ops' / 'cadence.json'

# kit station -> how its live switch is read from cadence.json
STATION_SWITCH = {
    'intake': ('stations', 'capture'), 'commission': ('stations', 'route'), 'write': ('stations', 'brief'),
    'copy_fact': ('copy_edit',), 'assets': ('stations', 'assets'), 'text_fit': ('stations', 'text_fit'),
    'duplicate': ('stations', 'duplicate'), 'date': ('stations', 'date'), 'sound': ('stations', 'sound'),
    'capture': ('stations', 'capture'), 'final_file': ('stations', 'final'), 'final_view': ('final_viewing',),
    'render': None,  # the renderer itself has no switch; it is effective when the worker read the config
}
KIT_STATIONS = ('headline_fit', 'layout', 'compose', 'preflight', 'cover_view', 'cover_release', 'encoded_cover')


def boot_id():
    try:
        return Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    except OSError:
        return ''


def _get(cfg, path):
    v = cfg
    for k in path:
        if not isinstance(v, dict) or k not in v:
            return None
        v = v[k]
    return v


def readback(config=CONFIG, generator_session='', expected_hash=None):
    """What this process actually read. Never falls back to defaults: an unread config means nothing is effective."""
    out = {'bootId': boot_id(), 'host': socket.gethostname(), 'pid': os.getpid(), 'configPath': str(config),
           'configHash': '', 'readOK': False, 'generatorSession': generator_session, 'effective': {},
           'mode': None, 'python': sys.version.split()[0]}
    try:
        data = Path(config).read_bytes()
        cfg = json.loads(data)
        if not isinstance(cfg, dict):
            raise ValueError('config is not an object')
    except (OSError, ValueError) as e:
        out['error'] = str(e)[:200]
        out['effective'] = {s: False for s in list(STATION_SWITCH) + list(KIT_STATIONS)}
        return out
    out['configHash'] = hashlib.sha256(data).hexdigest()
    out['readOK'] = True
    mode = cfg.get('cover_kit', 'shadow')
    out['mode'] = mode if mode in ('disabled', 'shadow', 'enforce') else 'disabled'
    for st, path in STATION_SWITCH.items():
        out['effective'][st] = True if path is None else _get(cfg, path) is True
    for st in KIT_STATIONS:
        out['effective'][st] = out['mode'] == 'enforce'
    if expected_hash is not None and expected_hash != out['configHash']:
        out['readOK'] = False
        out['error'] = 'config differs from the expected deployment'
    return out


def expected_hash(ref='origin/main'):
    """SHA-256 of ops/cadence.json at a git ref: what the worker should have loaded."""
    import subprocess
    data = subprocess.check_output(['git', '-C', str(REPO), 'show', f'{ref}:ops/cadence.json'])
    return hashlib.sha256(data).hexdigest()


if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', default=str(CONFIG))
    p.add_argument('--generator', default='')
    p.add_argument('--expect', help='expected configHash (or git ref with --expect-ref)')
    p.add_argument('--expect-ref')
    a = p.parse_args()
    exp = a.expect or (expected_hash(a.expect_ref) if a.expect_ref else None)
    r = readback(a.config, a.generator, exp)
    print(json.dumps(r, ensure_ascii=False, indent=1))
    sys.exit(0 if r['readOK'] else 1)
