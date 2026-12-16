"""One durable claim per story, platform and account, taken before any Buffer call (cover kit v1.3, step 4).

Case: the Palworld Side by Side Reel went out twice on 15 to 16 Dec (Publer's already-scheduled post fired at 22:30
Dubai and the Buffer post at 03:15 Dubai), because each sender checked only its own queue.

Both Production accounts run in different containers, so a SQLite file cannot be shared between them. The claim store
is a git branch used as a compare-and-swap register: a claim is one file, claims/<story>/<platform>__<account>.json,
added in one commit and pushed; git refuses a push that is not a fast-forward, so when two senders race, exactly one
push lands and the other re-reads, finds the file and stands down. No file is ever deleted.

States: RESERVED (taken, before the network call) -> SUBMITTED (Buffer returned an id) or UNCERTAIN (the call's
outcome is unknown: timeout, crash). An UNCERTAIN or stale RESERVED claim is reconciled by reading Buffer for the
story; it is never retried blindly and never released automatically: no match in Buffer leaves it HELD for a person.

Shadow mode: nothing here calls Buffer; `lister` is passed in (a mock in tests, Buffer list_posts in a real adapter).
"""
import json
import os
import re
import subprocess
import time
from pathlib import Path

PLATFORMS = ('instagram', 'x', 'threads')


def _slug(s):
    s = str(s or '').strip()
    if not s or not re.fullmatch(r'[A-Za-z0-9._-]{1,120}', s):
        raise ValueError(f'not a canonical id: {s!r}')
    return s


def canonical_story(story_id):
    """Story ids are YYYY-MM-DD-<slug>, lower case (CLAUDE.md, One story, one post)."""
    s = _slug(story_id).lower()
    if not re.match(r'^\d{4}-\d{2}-\d{2}-', s):
        raise ValueError('story id must be YYYY-MM-DD-<slug>')
    return s


class GitClaims:
    """A clone of the claims branch. `remote` is the origin the senders share."""

    def __init__(self, clone, branch='coverkit-claims', remote='origin'):
        self.clone, self.branch, self.remote = Path(clone), branch, remote

    def _git(self, *a, check=True):
        return subprocess.run(['git', '-C', str(self.clone), *a], capture_output=True, text=True, check=check)

    def _sync(self):
        self._git('fetch', '-q', self.remote, self.branch, check=False)
        r = self._git('rev-parse', '--verify', '-q', f'{self.remote}/{self.branch}', check=False)
        if r.returncode == 0:
            self._git('checkout', '-q', '-B', self.branch, f'{self.remote}/{self.branch}')

    def path(self, story, platform, account):
        if platform not in PLATFORMS:
            raise ValueError('invalid platform')
        return self.clone / 'claims' / canonical_story(story) / f'{platform}__{_slug(account)}.json'

    def read(self, story, platform, account):
        self._sync()
        p = self.path(story, platform, account)
        return json.loads(p.read_text()) if p.exists() else None

    def claim(self, story, platform, account, rev, mp4, actor, tries=4):
        """Returns (True, record) when this sender holds the claim, (False, existing) when another does."""
        for _ in range(tries):
            self._sync()
            p = self.path(story, platform, account)
            if p.exists():
                return False, json.loads(p.read_text())
            rec = {'story': canonical_story(story), 'platform': platform, 'account': account, 'rev': rev,
                   'mp4': mp4, 'actor': actor, 'state': 'RESERVED', 'at': time.time(), 'history': []}
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
            self._git('add', str(p))
            self._git('-c', 'user.name=coverkit-claims', '-c', 'user.email=claims@invalid', 'commit', '-q', '-m',
                      f'claim {rec["story"]} {platform} {account}')
            if self._git('push', '-q', self.remote, f'HEAD:{self.branch}', check=False).returncode == 0:
                return True, rec
            self._git('reset', '-q', '--hard', 'HEAD~1')   # lost the race: drop our commit, re-read
        raise RuntimeError('claim store unreachable: hold, do not send')

    def _update(self, story, platform, account, change, note):
        for _ in range(4):
            self._sync()
            p = self.path(story, platform, account)
            rec = json.loads(p.read_text())
            rec['history'].append({'from': rec['state'], 'at': time.time(), 'note': note})
            rec.update(change)
            p.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
            self._git('add', str(p))
            self._git('-c', 'user.name=coverkit-claims', '-c', 'user.email=claims@invalid', 'commit', '-q', '-m', note)
            if self._git('push', '-q', self.remote, f'HEAD:{self.branch}', check=False).returncode == 0:
                return rec
            self._git('reset', '-q', '--hard', 'HEAD~1')
        raise RuntimeError('claim store unreachable')

    def submitted(self, story, platform, account, external_id):
        if not str(external_id).strip():
            raise ValueError('missing remote id')
        return self._update(story, platform, account, {'state': 'SUBMITTED', 'external': str(external_id)}, 'submitted')

    def uncertain(self, story, platform, account, why):
        return self._update(story, platform, account, {'state': 'UNCERTAIN'}, f'uncertain: {why}')

    def reconcile(self, story, platform, account, lister, stale_s=600, now=None):
        """Settle a RESERVED/UNCERTAIN claim from what Buffer shows. Never retries, never frees the claim."""
        rec = self.read(story, platform, account)
        if not rec or rec['state'] in ('SUBMITTED', 'HELD'):
            return rec
        now = time.time() if now is None else now
        if rec['state'] == 'RESERVED' and now - rec['at'] < stale_s:
            return rec   # a live sender may still be working on it
        hits = [p for p in lister(story, platform, account) if p.get('id')]
        if len(hits) == 1:
            return self._update(story, platform, account, {'state': 'SUBMITTED', 'external': hits[0]['id']},
                                'reconciled: found in Buffer')
        why = 'no matching post in Buffer' if not hits else f'{len(hits)} matching posts in Buffer'
        return self._update(story, platform, account, {'state': 'HELD'}, f'reconcile held: {why}; a person decides')
