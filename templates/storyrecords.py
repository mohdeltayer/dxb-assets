"""Story records: one state per story, closed by the server, never left "scheduled" (Mohammad via the advisor,
15 Dec 2026, "close the stale story records").

A record lives in newsroom/records.json under its story id:
  {"state": ..., "since": ISO, "slot": ISO|null, "note": "...", "published": [{"kind", "published_at", "url"}],
   "published_at": ISO (the first form that went live), "replaced_by": id, "reason": "..."}

Quick then Reel (Mohammad, 15 Dec 2026, "posting news quickly doesn't drop posting the reels"): one story, three
outputs, one record. "commission" is "reel" (the default: a story worth a Reel) or "quick" (decided at Commission,
station 2, never after a failure). A quick post on a Reel story writes quick_at and leaves the record open in state
"quick_out" (Reel owed); the Reel writes reel_at and closes it "published"; the Instagram Story writes story_at. Each
carries its Publer evidence (url). A quick-commissioned story closes "published" on its quick post.

States: building, built, scheduled, quick_out (Reel owed), published, held (with a reason), bank (an evergreen piece not yet used), dropped
(with a reason), done (replaced by a newer version, "replaced_by" names it), overdue (still "scheduled" or "built" more
than 2 hours past its slot with no proof of publish: the publish check must decide it).

The Release station writes "published" and "published_at" in the same step that confirms the post is live:
keysless.log("publish_check", story, "pass", ...) calls release() here. serverpost and quickpost call scheduled() when
they record a slot; finalview.submitted_log does the same for an Instagram Story.

    python3 templates/storyrecords.py scheduled <id> --kind reel|quick|story --slot <ISO>
    python3 templates/storyrecords.py published <id> --kind reel|quick|story --at <ISO> [--url U]
    python3 templates/storyrecords.py commission <id> reel|quick   # station 2: the outputs this story gets
    python3 templates/storyrecords.py owed             # Reel stories whose quick post is out and Reel is not
    python3 templates/storyrecords.py replaced <old id> <new id>
    python3 templates/storyrecords.py bank <id> [--note N]
    python3 templates/storyrecords.py held <id> --reason R
    python3 templates/storyrecords.py dropped <id> --reason R
    python3 templates/storyrecords.py sweep            # scheduled/built over 2 h past the slot -> overdue (printed)
    python3 templates/storyrecords.py audit            # the daily desk audit line: records over 24 h not closed
    python3 templates/storyrecords.py rows [--since ISO]   # dashboard rows (collection "stories") as JSON

No keys, tokens or Publer ids are read or written here.
"""
import datetime as dt
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, 'newsroom', 'records.json')
UTC = dt.timezone.utc
KINDS = ('reel', 'quick', 'story')
CLOSED = ('published', 'dropped', 'done', 'bank')
OVERDUE_H = 2
STALE_H = 24
REEL_DUE_H = 3          # the Reel within 3 hours of the quick post


def now():
    return dt.datetime.now(UTC)


def iso(t):
    return t.astimezone(UTC).strftime('%Y-%m-%dT%H:%M:%SZ')


def _t(s):
    try:
        return dt.datetime.fromisoformat(str(s).replace('Z', '+00:00')).astimezone(UTC)
    except (TypeError, ValueError):
        return None


def load(root=ROOT):
    p = os.path.join(root, 'newsroom', 'records.json')
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def save(recs, root=ROOT):
    p = os.path.join(root, 'newsroom', 'records.json')
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(recs, f, ensure_ascii=False, indent=1, sort_keys=True)
    os.replace(tmp, p)


def _set(sid, state, note='', at=None, root=ROOT, **extra):
    recs = load(root)
    r = recs.get(sid) or {}
    old = r.get('state')
    r['state'] = state
    r['since'] = iso(at or now())
    if note:
        r['note'] = (note + (f' (was: {old})' if old and old != state and '(was:' not in note else ''))[:300]
    r.update({k: v for k, v in extra.items() if v is not None})
    recs[sid] = r
    save(recs, root)
    return r


def scheduled(sid, kind='reel', slot=None, root=ROOT):
    """A post recorded at a slot. A story already published stays published (a later form adds to it when it goes live)."""
    recs = load(root)
    r = recs.get(sid) or {}
    forms = dict(r.get('forms') or {})
    forms[kind] = {'slot': slot, 'state': 'scheduled'}
    if r.get('state') == 'published':
        r['forms'] = forms
        recs[sid] = r
        save(recs, root)
        return r
    return _set(sid, 'scheduled', f'{kind} scheduled for {slot}', root=root, slot=slot, forms=forms)


def release(sid, kind='reel', at=None, url=None, root=ROOT, via=None):
    """The Release station: the post is confirmed live. Writes state "published" and "published_at" in this step."""
    at = at or iso(now())
    recs = load(root)
    r = recs.get(sid) or {}
    pub = [p for p in (r.get('published') or []) if p.get('kind') != kind]
    pub.append({'kind': kind if kind in KINDS else 'reel', 'published_at': at, **({'url': url} if url else {}),
                **({'via': via} if via else {})})
    pub.sort(key=lambda p: p.get('published_at') or '')
    forms = dict(r.get('forms') or {})
    forms[kind] = dict(forms.get(kind) or {}, state='published', **({'via': via} if via else {}))
    first = pub[0]['published_at']
    old = r.get('state')
    k = kind if kind in KINDS else 'reel'
    r[k + '_at'] = at
    if url:
        r[k + '_url'] = url
    reel_live = any(p.get('kind') == 'reel' for p in pub)
    if reel_live or r.get('commission') == 'quick':
        state = 'published'
    elif old in ('published',) and not reel_live and r.get('commission') != 'quick':
        state = 'quick_out'
    else:
        state = 'quick_out' if k in ('quick', 'story') else 'published'
    r.update(state=state, since=at if state != old else r.get('since', at), published=pub, published_at=first,
             forms=forms)
    if old != state:
        r['note'] = (f'{k} live {at}; Reel owed' if state == 'quick_out' else f'{k} live {at}') + \
            (f' (was: {old})' if old else '')
    recs[sid] = r
    save(recs, root)
    return r


def commission(sid, what, root=ROOT):
    """Station 2 decides the outputs: "reel" (quick post, Reel, Story) or "quick" (a small story, quick post only)."""
    recs = load(root)
    r = recs.get(sid) or {}
    r['commission'] = 'quick' if what == 'quick' else 'reel'
    r.setdefault('state', 'building')
    r.setdefault('since', iso(now()))
    if r['commission'] == 'quick' and r.get('state') == 'quick_out':
        r['state'] = 'published'
    recs[sid] = r
    save(recs, root)
    return r


def owed(at=None, root=ROOT):
    """[(story id, hours since the quick post)] for Reel stories whose Reel is not live yet."""
    at = at or now()
    out = []
    for sid, r in load(root).items():
        if r.get('state') == 'quick_out' and r.get('commission') != 'quick':
            t = _t(r.get('quick_at')) or _t(r.get('since'))
            out.append((sid, round((at - t).total_seconds() / 3600, 1) if t else None))
    return sorted(out, key=lambda x: -(x[1] or 0))


def replaced(old_id, new_id, root=ROOT):
    return _set(old_id, 'done', f'replaced by {new_id}', root=root, replaced_by=new_id)


def bank(sid, note='', root=ROOT):
    return _set(sid, 'bank', note or 'evergreen bank piece, not yet used', root=root)


def held(sid, reason, root=ROOT):
    return _set(sid, 'held', f'held: {reason}', root=root, reason=reason)


def dropped(sid, reason, root=ROOT):
    return _set(sid, 'dropped', f'dropped: {reason}', root=root, reason=reason)


def sweep(at=None, root=ROOT):
    """Records "scheduled" or "built" more than 2 hours past their slot (or since, with no slot) and no proof of
    publish become "overdue": the publish check proves them published or the desk closes them."""
    at = at or now()
    recs = load(root)
    out = []
    for sid, r in recs.items():
        if r.get('state') not in ('scheduled', 'built'):
            continue
        ref = _t(r.get('slot')) or _t(r.get('since'))
        if ref and (at - ref).total_seconds() > OVERDUE_H * 3600:
            old = r['state']
            r.update(state='overdue', since=iso(at),
                     note=f'over {OVERDUE_H} h past its slot {r.get("slot") or r.get("since")} with no proof of '
                          f'publish (was: {old})')
            out.append(sid)
    if out:
        save(recs, root)
    return out


def stale(at=None, root=ROOT, recs=None):
    """Records over 24 hours old not published, dropped, done, bank, or held with a reason."""
    at = at or now()
    recs = recs if recs is not None else load(root)
    out = []
    for sid, r in recs.items():
        st = r.get('state')
        if st in CLOSED or (st == 'held' and r.get('reason')):
            continue
        t = _t(r.get('since'))
        if t is None or (at - t).total_seconds() > STALE_H * 3600:
            out.append((sid, st))
    return out


def audit_line(at=None, root=ROOT):
    late = [(sid, h) for sid, h in owed(at, root) if h is not None and h > REEL_DUE_H]
    s = stale(at, root)
    if late:
        s = s + [(sid, f'Reel owed {h} h after its quick post') for sid, h in late if sid not in dict(s)]
    head = ', '.join(f'{sid} ({st})' for sid, st in s[:5])
    return f'stale records (over 24 h, not published, dropped, done, bank or held with a reason): {len(s)}' + \
        (f' (target 0): {head}' + (' ...' if len(s) > 5 else '') if s else ' (target 0)')


def rows(since=None, root=ROOT):
    """Dashboard rows for the collection "stories": id, state, since, note, published, published_at."""
    t0 = _t(since)
    out = []
    for sid, r in sorted(load(root).items()):
        if t0 and (_t(r.get('since')) or t0) < t0:
            continue
        row = {'state': r.get('state'), 'since': r.get('since'), 'updated_at': r.get('since'), 'note': r.get('note', '')}
        for k in ('published', 'published_at', 'replaced_by', 'reason', 'commission', 'quick_at', 'reel_at', 'story_at',
                  'quick_url', 'reel_url', 'story_url'):
            if r.get(k):
                row[k] = r[k]
        out.append({'id': sid, 'data': row})
    return out


def _arg(argv, name, default=None):
    return argv[argv.index(name) + 1] if name in argv and argv.index(name) + 1 < len(argv) else default


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    cmd = argv[0]
    if cmd == 'scheduled' and len(argv) >= 2:
        print(json.dumps(scheduled(argv[1], _arg(argv, '--kind', 'reel'), _arg(argv, '--slot')), ensure_ascii=False))
    elif cmd == 'published' and len(argv) >= 2:
        print(json.dumps(release(argv[1], _arg(argv, '--kind', 'reel'), _arg(argv, '--at'), _arg(argv, '--url'), via=_arg(argv, '--via')),
                         ensure_ascii=False))
    elif cmd == 'commission' and len(argv) >= 3:
        print(json.dumps(commission(argv[1], argv[2]), ensure_ascii=False))
    elif cmd == 'owed':
        for sid, h in owed():
            print(f'Reel owed: {sid} ({h} h since the quick post)')
    elif cmd == 'replaced' and len(argv) >= 3:
        print(json.dumps(replaced(argv[1], argv[2]), ensure_ascii=False))
    elif cmd == 'bank' and len(argv) >= 2:
        print(json.dumps(bank(argv[1], _arg(argv, '--note', '')), ensure_ascii=False))
    elif cmd == 'held' and len(argv) >= 2:
        print(json.dumps(held(argv[1], _arg(argv, '--reason', 'no reason given')), ensure_ascii=False))
    elif cmd == 'dropped' and len(argv) >= 2:
        print(json.dumps(dropped(argv[1], _arg(argv, '--reason', 'no reason given')), ensure_ascii=False))
    elif cmd == 'sweep':
        for sid in sweep():
            print(f'overdue: {sid}')
    elif cmd == 'audit':
        print(audit_line())
    elif cmd == 'rows':
        print(json.dumps(rows(_arg(argv, '--since')), ensure_ascii=False, indent=1))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
