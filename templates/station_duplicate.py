"""The duplicate station's replay (Mohammad, 11 Dec 2026, Weekend rollout Block 1, D).

The station itself is the Publer gate in templates/publercheck.py, changed and live since 11 Dec:
  D1 strict match: same game AND same news fact, on a fresh read (Publer when readable, else the scheduling records
     and the desk board: publercheck.from_logs / server_gate);
  D2 a new fact on an old story passes as a follow-up (label followup) or, with "update": {"new"}, as an update; the
     earlier post is named in the gate line;
  D3 posts labelled lane:quick (or kind:quick) never block a Reel (publercheck.reels_only).
This module replays it: each case is gated against the posts the records held at the moment the story was first
seen (submission time before that moment), so a later post cannot make an old case look like a duplicate.

  python3 templates/station_duplicate.py            (prints the D card lines)
  ops/replay/run.py duplicate                        (the named GOTY case through replay_case)
"""
import datetime as dt
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import publercheck as P  # noqa: E402

REPO = os.path.dirname(HERE)
SLIPS = os.environ.get('DXB_SLIPS', '')        # a dxb-queue desk/slips checkout, for stories with no story file

# the four false duplicates of 10 Dec and the GOTY hold of 11 Dec (each should pass), and one true duplicate as the
# control (it should stay held), and the quick-post rule (a Reel after its own quick post passes)
CASES = [
    {'story': '2026-12-09-iraq-bans-gta-6-cmc-ign-middle-east', 'expect': 'pass', 'why': 'GTA VI, another fact (a ban)'},
    {'story': '2026-12-10-gta-vi-online-summer-2027-kotaku', 'expect': 'pass',
     'why': 'GTA VI, another fact (Online timing); held on 10 Dec as overlap'},
    {'story': '2026-12-11-cyberpunk-night-city-stories-netflix-2027-push-square', 'expect': 'pass',
     'why': 'Cyberpunk, another fact (a Netflix series)'},
    {'story': '2026-12-10-ea-savvy-merger-ft-4gamer', 'expect': 'pass', 'why': 'EA business news; held on 10 Dec as overlap'},
    {'story': '2026-12-11-tga-2026-game-of-the-year-gta-vi', 'expect': 'pass', 'why': 'GTA VI, Game of the Year'},
    {'story': '2026-12-08-warhammer-40000-rogue-trader-processional-of-the-damned-final-dlc-steam', 'expect': 'stop',
     'at': '2026-12-09T14:52:00Z',
     'why': 'named by Mohammad (12 Dec) as the fourth false duplicate of 10 Dec; on replay it is the same game AND the '
            'same fact as 2026-12-08-rogue-trader-processional-of-the-damned-out-now-owlcat (posted 8 Dec 17:35Z): '
            'the fourth and last story DLC, Processional of the Damned, out now; a correct hold'},
    {'story': '2026-12-09-stranger-than-heaven-final-story-trailer-dec-17-show-sega', 'expect': 'stop',
     'at': '2026-12-09T09:00:00Z',
     'why': 'control: gated after the special-show post of the same 17 Dec show (07:58Z); at its own first sighting '
            '(02:12Z) nothing was posted yet and it was dropped as old, not as a duplicate'},
]


def _t(s):
    try:
        x = dt.datetime.fromisoformat(str(s).replace('Z', '+00:00'))
        return x if x.tzinfo else x.replace(tzinfo=dt.timezone.utc)
    except ValueError:
        return None


def load_story(sid):
    for p in (os.path.join(REPO, 'newsroom', 'stories', sid + '.json'),
              os.path.join(SLIPS, sid + '.json') if SLIPS else ''):
        if p and os.path.exists(p):
            try:
                return json.load(open(p, encoding='utf-8'))
            except ValueError:
                pass
    return None


def first_seen(sid):
    sw = json.load(open(os.path.join(REPO, 'newsroom', 'slipwatch.json'), encoding='utf-8'))
    v = sw.get(sid) or {}
    return _t(v.get('first_seen') or v.get('dispatched_at')) if isinstance(v, dict) else None


def posts_at(moment, hours=48, exclude=None):
    """The posts the repository's records held at `moment`: a submission written before it, its slot within the
    window. Quick posts are not in these logs (they live in quickpost.jsonl) and never count for a Reel (D3)."""
    seen, out = set(), []
    for path in (os.path.join(REPO, 'newsroom', 'submissions.jsonl'), os.path.join(REPO, 'newsroom', 'published.jsonl'),
                 os.path.join(REPO, 'newsroom', 'serverpost.jsonl')):
        if not os.path.exists(path):
            continue
        for line in open(path, encoding='utf-8'):
            try:
                r = json.loads(line)
            except ValueError:
                continue
            sid = r.get('story')
            if not sid or sid in seen or sid == exclude or r.get('state', 'published') not in ('scheduled', 'published'):
                continue
            wrote, slot = _t(r.get('at')), _t(r.get('slot') or r.get('at'))
            if not wrote or not slot or wrote > moment or moment - slot > dt.timedelta(hours=hours):
                continue
            s = load_story(sid) or {}
            seen.add(sid)
            out.append({'state': 'published' if slot <= moment else 'scheduled', 'at': slot.strftime('%Y-%m-%dT%H:%M:%SZ'),
                        'text': (s.get('texts') or {}).get('instagram') or (s.get('texts') or {}).get('x') or '',
                        'labels': ['story:' + re.sub(r'^\d{4}-\d{2}-\d{2}-', '', sid)], 'media': [],
                        'network': 'logs', 'story': sid, 'game': s.get('game')})
    return out


def run_case(sid, moment=None, posts=None):
    s = load_story(sid)
    if not s:
        return None
    moment = moment or first_seen(sid) or _t(s.get('first_report_at')) or dt.datetime.now(dt.timezone.utc)
    posts = posts if posts is not None else posts_at(moment, exclude=sid)
    text = (s.get('texts') or {}).get('instagram') or (s.get('texts') or {}).get('x') or s.get('instagram') or s.get('x') or ''
    act, line = P.verdict(sid, P.story_key(sid), s.get('game'), text, P.reels_only(posts), update=s.get('update'))
    return {'action': act, 'line': line, 'posts': len(posts), 'moment': moment.strftime('%Y-%m-%dT%H:%M:%SZ')}


def quick_rule():
    """D3: a Reel right after its own story's quick post on X and Threads is not a duplicate."""
    sid = '2026-12-11-replay-quick-rule-x'
    q = {'state': 'published', 'at': '2026-12-11T01:09:00Z', 'text': 'رسمي: Tales of the Abyss Reprise في 2027',
         'labels': ['kind:quick', 'lane:quick', 'story:replay-quick-rule-x'], 'media': [], 'network': 'X',
         'story': sid, 'game': 'Tales of the Abyss Reprise'}
    act, line = P.verdict(sid, P.story_key(sid), 'Tales of the Abyss Reprise', 'رسمي: Tales of the Abyss Reprise في 2027',
                          P.reels_only([q]))
    return act


def replay_case(case, job, story):
    """ops/replay/run.py hook: the named GOTY case, and any published Reel (a shipped Reel must not now be stopped
    by its own earlier posts)."""
    sid = case.get('story') or (story or {}).get('id')
    if not sid:
        return {'result': 'pass', 'applies': False, 'expect_met': None}
    # a published Reel is gated as it stood just before its own slot (it never went through the slip lane, so
    # slipwatch has no first sighting, and "now" would count the posts that came after it)
    moment = _t(case['slot']) - dt.timedelta(minutes=1) if case.get('slot') else None
    r = run_case(sid, moment=moment)
    if r is None:
        return {'result': 'pass', 'applies': False, 'what': 'no story or slip on file', 'expect_met': None}
    ok = r['action'] in P.OK
    named = bool(case.get('case'))
    return {'result': 'pass' if ok else 'fallback', 'what': r['line'][:200],
            'expect_met': ok if named else None, 'applies': True, 'drops': (not named) and not ok}


def main():
    rows = []
    for c in CASES:
        r = run_case(c['story'], moment=_t(c['at']) if c.get('at') else None)
        if r is None:
            rows.append((c, None))
            print('%-72s  not on file' % c['story'])
            continue
        got = 'pass' if r['action'] in P.OK else 'stop'
        rows.append((c, got))
        print('%-72s  expect %-4s got %-4s (%s, %d posts at %s)' % (c['story'][:72], c['expect'], got, r['action'],
                                                                   r['posts'], r['moment']))
    q = quick_rule()
    print('quick-post rule (D3): a Reel after its own quick post ->', q)
    bad = [c['story'] for c, got in rows if got and got != c['expect']]
    print('replay', 'passes' if not bad and q in P.OK else 'FAILS: %s' % bad)
    return 0 if not bad and q in P.OK else 1


if __name__ == '__main__':
    sys.exit(main())
