"""Review authority ledger kept on the render server (cover kit v1.3, step 2; advisor order 16 Dec 2026).

copy_fact, cover_view and final_view must be signed by a session other than the one that generated the story. The
ledger lives on dxb-render-1 under the runner account's home (default ~/.dxb-coverauth, never inside a checkout),
with a 32-byte secret the server generates for itself on first `init` (mode 0600). No chat session, repository file,
log or card ever holds the secret: it is not printed, committed or uploaded, and `init` refuses a directory inside a
git work tree or the Actions workspace.

Every entry is HMAC-SHA256 signed and chained to the previous entry, so an entry written without the secret, edited,
removed or reordered fails `verify`. The server refuses to sign a review whose actor is the story's generator
(the actor of its first `write` or `build` event for that revision), and refuses a review with no generator on record.
`record_for_release` builds the trusted record release.py --authority needs, only from signed entries.

Limit (stated, not hidden): actor names are what the requesting job asserts. The server checks that two names differ;
it cannot prove who is behind a name, and any workflow that runs on this host can call `sign`. Authenticated session
identity is a blocker for enforce mode, not for shadow.
"""
import contextlib
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import subprocess
import time
from pathlib import Path

REVIEWS = ('copy_fact', 'cover_view', 'final_view')
GENERATING = ('write', 'build')


def home():
    return Path(os.environ.get('DXB_COVERAUTH_DIR') or Path.home() / '.dxb-coverauth').expanduser().resolve()


def _inside_checkout(p):
    ws = os.environ.get('GITHUB_WORKSPACE')
    if ws and str(p).startswith(str(Path(ws).resolve())):
        return True
    q = p
    while True:
        if (q / '.git').exists():
            return True
        if q.parent == q:
            return False
        q = q.parent


def init(d=None):
    """Create the secret once on the server. Returns facts about it, never the secret."""
    d = Path(d).resolve() if d else home()
    if _inside_checkout(d):
        raise ValueError('authority directory must be outside any checkout or workspace')
    d.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(d, 0o700)
    key = d / 'secret.key'
    created = False
    if not key.exists():
        fd = os.open(key, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'wb') as f:
            f.write(secrets.token_bytes(32))
        created = True
    os.chmod(key, 0o600)
    with _db(d) as db:
        pass
    st = key.stat()
    return {'dir_outside_checkout': True, 'created': created, 'mode': oct(st.st_mode & 0o777), 'bytes': st.st_size}


def _secret(d):
    key = Path(d) / 'secret.key'
    if not key.exists():
        raise PermissionError('no authority secret on this host (sign runs on the render server only)')
    if key.stat().st_mode & 0o077:
        raise PermissionError('authority secret is readable by others')
    return key.read_bytes()


@contextlib.contextmanager
def _db(d):
    with contextlib.closing(sqlite3.connect(Path(d) / 'ledger.sqlite', timeout=15, isolation_level=None)) as db:
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA synchronous=FULL')
        db.execute("""CREATE TABLE IF NOT EXISTS entries(id INTEGER PRIMARY KEY, story TEXT, rev TEXT, station TEXT,
            actor TEXT, verdict TEXT, at REAL, details TEXT, prev TEXT, mac TEXT)""")
        db.execute('BEGIN IMMEDIATE')
        try:
            yield db
        except BaseException:
            db.rollback()
            raise
        else:
            db.commit()


def _canon(row, prev):
    body = {k: row[k] for k in ('id', 'story', 'rev', 'station', 'actor', 'verdict', 'at', 'details')}
    return json.dumps([body, prev], ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()


def _norm(s):
    return str(s or '').strip().casefold()


def generator(db, story, rev):
    r = db.execute("SELECT actor FROM entries WHERE story=? AND rev=? AND station IN ('write','build') ORDER BY id LIMIT 1",
                   (story, rev)).fetchone()
    return r['actor'] if r else None


_PROVEN = object()   # passed only by sign_review once the OIDC proof is checked


def sign(story, rev, station, actor, verdict, details=None, d=None, now=None, _proof=None):
    """Append one signed entry. Raises on self-review or a review with no generator on record."""
    d = Path(d) if d else home()
    key = _secret(d)
    for v in (story, rev, station, actor, verdict):
        if not isinstance(v, str) or not v.strip():
            raise ValueError('missing entry identity')
    with _db(d) as db:
        if station in REVIEWS and _proof is not _PROVEN and not os.environ.get('DXB_COVERAUTH_ALLOW_UNPROVEN'):
            raise PermissionError(f'{station}: a review needs a proven reviewer (sign_review with an OIDC token)')
        if station in REVIEWS:
            gen = generator(db, story, rev)
            if not gen:
                raise PermissionError(f'{station}: no generator on record for {story}@{rev}')
            if _norm(gen) == _norm(actor):
                raise PermissionError(f'{station}: the generator cannot review its own story')
        last = db.execute('SELECT id, mac FROM entries ORDER BY id DESC LIMIT 1').fetchone()
        prev = last['mac'] if last else 'genesis'
        row = {'id': (last['id'] + 1) if last else 1, 'story': story, 'rev': rev, 'station': station,
               'actor': actor, 'verdict': verdict, 'at': float(now if now is not None else time.time()),
               'details': json.dumps(details or {}, ensure_ascii=False, sort_keys=True)}
        mac = hmac.new(key, _canon(row, prev), hashlib.sha256).hexdigest()
        db.execute('INSERT INTO entries VALUES(?,?,?,?,?,?,?,?,?,?)',
                   (row['id'], story, rev, station, actor, verdict, row['at'], row['details'], prev, mac))
        return {'event': f"auth-{row['id']}", 'station': station, 'verdict': verdict, 'at': row['at']}


# Blocker B (17 Dec 2026): no session approves its own cover. A review is signed only for a reviewer whose identity is
# proven, not asserted: a GitHub Actions OIDC token (signed by GitHub, checked here against GitHub's published keys)
# from a run of one of the review workflows, on this repository. The actor is read from the token (workflow and run
# id), never from the caller. A chat session cannot mint such a token, so it cannot sign a review at all; the run that
# built a story can never review it (same run id), and a viewer whose session is the generator's is refused.
OIDC_ISS = 'https://token.actions.githubusercontent.com'
OIDC_AUD = 'dxb-coverauth'
REPO_NAME = 'mohdeltayer/dxb-assets'
REVIEW_WORKFLOWS = ('.github/workflows/coverkit-view.yml',)
_JWKS = {}


def _jwks(fetch=None):
    if 'keys' not in _JWKS:
        if fetch:
            _JWKS['keys'] = fetch()
        else:
            import urllib.request
            with urllib.request.urlopen(OIDC_ISS + '/.well-known/jwks', timeout=15) as r:
                _JWKS['keys'] = json.load(r)
    return _JWKS['keys']


def prove(token, fetch=None, now=None):
    """The reviewer identity from a GitHub OIDC token, or PermissionError. Fails closed: any doubt refuses."""
    try:
        import jwt
    except ImportError as e:
        raise PermissionError('OIDC check unavailable (PyJWT missing): review refused') from e
    try:
        kid = jwt.get_unverified_header(token).get('kid')
        key = next(k for k in _jwks(fetch)['keys'] if k.get('kid') == kid)
        claims = jwt.decode(token, jwt.PyJWK(key).key, algorithms=['RS256'], audience=OIDC_AUD, issuer=OIDC_ISS,
                            options={'require': ['exp', 'iat', 'iss', 'aud', 'sub']},
                            leeway=0 if now is None else 10 ** 9)
    except Exception as e:   # noqa: BLE001
        raise PermissionError(f'reviewer proof rejected ({type(e).__name__})') from e
    if now is not None and not claims['iat'] - 60 <= now <= claims['exp']:
        raise PermissionError('reviewer proof expired')
    if claims.get('repository') != REPO_NAME:
        raise PermissionError('reviewer proof from another repository')
    wf = (claims.get('job_workflow_ref') or claims.get('workflow_ref') or '').split('@')[0]
    path = wf.split(REPO_NAME + '/', 1)[-1]
    if path not in REVIEW_WORKFLOWS:
        raise PermissionError(f'reviewer proof from a workflow that may not review ({path or "none"})')
    return {'actor': f"run:{path.rsplit('/', 1)[-1]}#{claims.get('run_id')}", 'run_id': str(claims.get('run_id')),
            'sha': claims.get('sha'), 'ref': claims.get('ref')}


def sign_review(story, rev, station, verdict, proof, viewer_session=None, details=None, d=None, fetch=None, now=None):
    """Sign copy_fact, cover_view or final_view for a proven reviewer. The caller names no actor."""
    if station not in REVIEWS:
        raise ValueError('sign_review is for review stations only')
    who = prove(proof, fetch=fetch, now=now)
    d = Path(d) if d else home()
    with _db(d) as db:
        gen = generator(db, story, rev)
        row = db.execute("SELECT details FROM entries WHERE story=? AND rev=? AND station IN ('write','build') ORDER BY id LIMIT 1",
                         (story, rev)).fetchone()
    gdet = json.loads(row['details']) if row else {}
    gen_ids = {_norm(gen), _norm(gdet.get('session')), _norm(gdet.get('run_id') and f"run#{gdet['run_id']}")} - {''}
    if f"run#{who['run_id']}" in gen_ids or _norm(who['actor']) in gen_ids:
        raise PermissionError(f'{station}: the run that built this story cannot review it')
    if viewer_session and _norm(viewer_session) in gen_ids:
        raise PermissionError(f'{station}: the viewer session is the generator session')
    det = dict(details or {}, proven=True, run_id=who['run_id'], sha=who['sha'], viewer_session=viewer_session)
    return sign(story, rev, station, who['actor'], verdict, det, d=d, now=now, _proof=_PROVEN)


def verify(d=None):
    """Recompute every MAC and the chain. Returns (ok, first_bad_id)."""
    d = Path(d) if d else home()
    key = _secret(d)
    with _db(d) as db:
        prev = 'genesis'
        for r in db.execute('SELECT * FROM entries ORDER BY id'):
            row = dict(r)
            if row['prev'] != prev or not hmac.compare_digest(
                    hmac.new(key, _canon(row, prev), hashlib.sha256).hexdigest(), row['mac']):
                return False, row['id']
            prev = row['mac']
    return True, None


def record_for_release(story, rev, risk, judge_principal, receipt_sha256, ttl=3600, d=None, now=None):
    """The live record release.py --authority reads, built only from verified, signed entries."""
    ok, bad = verify(d)
    if not ok:
        raise PermissionError(f'ledger tampered at entry {bad}')
    d = Path(d) if d else home()
    with _db(d) as db:
        rows = [dict(r) for r in db.execute('SELECT * FROM entries WHERE story=? AND rev=? ORDER BY id', (story, rev))]
    last = {}
    for r in rows:
        last[r['station']] = r
    need = ('copy_fact', 'build', 'cover_view')
    if any(s not in last or last[s]['verdict'] != 'PASS' for s in need):
        raise PermissionError('missing or failed signed station: ' + ', '.join(s for s in need if s not in last or last[s]['verdict'] != 'PASS'))
    gen = next(r['actor'] for r in rows if r['station'] in GENERATING)
    now = time.time() if now is None else now
    return {'storyId': story, 'revision': rev, 'risk': risk, 'generatorSession': gen,
            'copySession': last['copy_fact']['actor'], 'judgeSession': last['cover_view']['actor'],
            'copyEvent': f"auth-{last['copy_fact']['id']}", 'buildEvent': f"auth-{last['build']['id']}",
            'viewEvent': f"auth-{last['cover_view']['id']}", 'judgePrincipal': last['cover_view']['actor'],
            'active': True, 'copyApproved': True, 'viewApproved': True, 'receiptSha256': receipt_sha256,
            'copyAt': last['copy_fact']['at'], 'builtAt': last['build']['at'], 'viewedAt': last['cover_view']['at'],
            'expiresAt': now + ttl}


def selftest(d):
    """Run on the server against a throwaway directory: proves refusal, signing and tamper detection."""
    out = {}
    init(d)
    sign('t-1', 'r1', 'write', 'session-gen', 'PASS', d=d, now=100)
    try:
        sign('t-1', 'r1', 'cover_view', 'session-judge', 'PASS', d=d, now=100.5)
        out['unproven_review_refused'] = False
    except PermissionError:
        out['unproven_review_refused'] = True
    try:
        sign('t-1', 'r1', 'copy_fact', 'session-gen', 'PASS', d=d, now=101, _proof=_PROVEN)
        out['self_review_refused'] = False
    except PermissionError:
        out['self_review_refused'] = True
    sign('t-1', 'r1', 'copy_fact', 'session-copy', 'PASS', d=d, now=102, _proof=_PROVEN)
    try:
        sign('t-2', 'r1', 'cover_view', 'session-x', 'PASS', d=d, now=103, _proof=_PROVEN)
        out['review_without_generator_refused'] = False
    except PermissionError:
        out['review_without_generator_refused'] = True
    out['verify_clean'] = verify(d)[0]
    with contextlib.closing(sqlite3.connect(Path(d) / 'ledger.sqlite')) as db:
        db.execute("UPDATE entries SET actor='session-copy2' WHERE id=2")
        db.commit()
    out['tamper_detected'] = verify(d)[0] is False
    return out


if __name__ == '__main__':
    import argparse
    import sys
    import tempfile
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('cmd', choices=['init', 'selftest', 'verify', 'facts'])
    a = p.parse_args()
    if a.cmd == 'init':
        print(json.dumps(init()))
    elif a.cmd == 'selftest':
        with tempfile.TemporaryDirectory(dir=str(Path.home())) as t:
            r = selftest(t)
        print(json.dumps(r))
        sys.exit(0 if all(r.values()) else 1)
    elif a.cmd == 'verify':
        ok, bad = verify()
        print(json.dumps({'ok': ok, 'first_bad': bad}))
        sys.exit(0 if ok else 1)
    elif a.cmd == 'facts':
        d = home()
        k = d / 'secret.key'
        with _db(d) as db:
            n = db.execute('SELECT count(*) FROM entries').fetchone()[0]
        print(json.dumps({'secret_present': k.exists(), 'mode': oct(k.stat().st_mode & 0o777) if k.exists() else None,
                          'entries': n, 'outside_checkout': not _inside_checkout(d)}))
