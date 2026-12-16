"""The one gate in front of the renderer and the sender (cover kit v1.3, steps 3, 7, 8 and 10).

Only an approved, current, claimed job starts exactly one render and one send:
- `correct()` runs at most three ordered corrections per story (reposition, alternate approved art, other layout or
  shorter approved copy; a rewrite counts) through kit corrections.py, with its database outside every job folder
  (~/.dxb-coverkit/corrections.sqlite or $DXB_COVERKIT_STATE). The count survives restarts; after the third failure
  only that story is quarantined.
- `start_render()` asks the story ledger (kit newsroom.Ledger, one timeline per story across revisions) to reserve the
  render: worker readback, every station before the render passed in this revision, copy_fact and cover_view by a
  session other than the generator, the released cover bound to the cover_release event, a reason for every render
  after the first, no render already in flight. Then the renderer is called once.
- `send()` checks the mode (shadow sends nothing), the final checks after the render in order, the delivery record
  for this exact MP4 (offset 0, hold 1000 ms), then takes the claim (ledger + shared GitClaims) BEFORE the transport
  is called, once. An exception from the transport marks the claim UNCERTAIN; it is never retried here.
- `buffer_payload()` writes the Instagram thumbnailOffset as integer 0 (present, never dropped as falsy) and leaves it
  out on X and Threads.
"""
import json
import os
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1] / 'kit'
sys.path.insert(0, str(KIT))
from newsroom import Ledger  # noqa: E402,F401
import corrections as kitcorr  # noqa: E402

STEPS = kitcorr.STEPS   # ('reposition', 'alternate', 'layout_or_copy')


def state_dir():
    d = Path(os.environ.get('DXB_COVERKIT_STATE') or Path.home() / '.dxb-coverkit').expanduser().resolve()
    d.mkdir(parents=True, exist_ok=True)
    return d


def correct(ledger, story, rev, job_dir, callbacks, actor, db=None):
    """callbacks: {'reposition': f, 'alternate': f, 'layout_or_copy': f}, each f(n) -> PASS|RETRY|REVIEW|ERROR."""
    db = Path(db) if db else state_dir() / 'corrections.sqlite'

    def cb(step, n):
        ledger.event(story, rev, 'correction', 'START', actor, n, f'attempt {n}: {step}')
        try:
            out = callbacks[step](n)
        except Exception as e:   # a crashed correction is an ERROR, and the attempt stays spent
            out = 'ERROR'
            ledger.event(story, rev, 'correction', 'ERROR', actor, n, f'{step} raised {type(e).__name__}: {e}'[:300])
            return out
        ledger.event(story, rev, 'correction', out if out != 'PASS' else 'PASS', actor, n, f'{step} -> {out}')
        return out

    res = kitcorr.run(db, story, job_dir, cb)
    if res['state'] == 'quarantined':
        ledger.event(story, rev, 'quarantine', 'BLOCK', actor, res['attempts'], 'three corrections failed; this story only')
    return res


def start_render(ledger, story, rev, flags, release, renderer, reason=''):
    """Reserve, then call the renderer exactly once. Returns the renderer's result (must carry 'mp4' hash)."""
    n = ledger.reserve_render(story, rev, flags, release, reason)
    try:
        out = renderer(story, rev, release['cover'])
    except Exception as e:
        ledger.event(story, rev, 'render', 'ERROR', flags['generatorSession'], n, f'renderer raised: {e}'[:300])
        raise
    ledger.event(story, rev, 'render', 'PASS', flags['generatorSession'], n,
                 reason or ('first render' if n == 0 else 'render'), mp4=out['mp4'])
    return out


def buffer_payload(platform, asset_id, text, offset_ms=0):
    post = {'text': text, 'assets': [{'video': {'id': asset_id}}]}
    if platform == 'instagram':
        if type(offset_ms) is not int or offset_ms != 0:
            raise ValueError('thumbnailOffset must be integer 0')
        post['assets'][0]['video']['metadata'] = {'thumbnailOffset': 0}
        post['metadata'] = {'instagram': {'type': 'reel', 'shouldShareToFeed': True}}
    return post


def send(ledger, claims, story, rev, flags, delivery, transport, platform, account, text, asset_id, actor):
    """One send for one claimed destination. Shadow mode: never calls the transport."""
    if flags.get('mode') != 'enforce':
        ledger.event(story, rev, 'send_skipped', 'SKIP', actor, 0, f'mode {flags.get("mode")}: no sending')
        return {'sent': False, 'reason': 'shadow'}
    meta = ledger.claim(story, rev, flags, platform, account, delivery)   # raises on any stale or failed check
    won, rec = claims.claim(story, platform, account, rev, delivery['mp4Sha256'], actor)
    if not won:
        ledger.event(story, rev, 'claim_blocked', 'BLOCK', actor, 0, f'already claimed by {rec.get("actor")} ({rec.get("state")})')
        return {'sent': False, 'reason': 'claimed', 'by': rec}
    payload = buffer_payload(platform, asset_id, text, meta.get('thumbnailOffset', 0) if platform == 'instagram' else 0)
    try:
        remote = transport(platform, account, json.loads(json.dumps(payload)))
    except Exception as e:
        claims.uncertain(story, platform, account, f'{type(e).__name__}: {e}'[:200])
        ledger.event(story, rev, 'send', 'UNCERTAIN', actor, 0, f'transport raised: {e}'[:300])
        return {'sent': None, 'reason': 'uncertain; reconcile, do not retry'}
    claims.submitted(story, platform, account, remote)
    ledger.submitted(story, platform, account, remote)
    ledger.event(story, rev, 'send', 'PASS', actor, 0, f'{platform} submitted')
    return {'sent': True, 'remote': remote}
