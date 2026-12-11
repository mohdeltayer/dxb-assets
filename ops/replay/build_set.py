"""Build the replay set (Mohammad, 11 Dec 2026, Weekend rollout Block 1, A2): ops/replay-set.json.

Three groups, each case with what a station needs to run on it offline:
  stopped_10dec  the stories dropped or held on 10 Dec (from the dashboard export, the story files and
                 newsroom/slipwatch.json; the order counts 24, the files name what is listed here)
  published_60   the last 60 published Reels (newsroom/serverpost.jsonl rows with a slot in the past, newest first)
  named          the named cases, each pinned to the commit that added its first Reel, so the job is read as it was
                 rendered (git show <sha>:jobs/done/<job>.json reads one small JSON, never a media blob)

  python3 ops/replay/build_set.py [--dash <dir of exported dashboard rows>]
"""
import datetime
import glob
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'ops', 'replay-set.json')

# the named cases of the order, with the station each one tests
NAMED = [
    {'case': 'KOTOR leaked trailer v1', 'job': 'kotor-remake-leaked-trailer-microsoft-store', 'version': 1,
     'stations': ['sound', 'assets'], 'expect': 'full trailer whole, own sound, band layout, no 3.6x cover crop'},
    {'case': 'Dogs vs Robots cover', 'job': 'dogs-vs-robots-reveal-day-of-the-devs-tender-claws', 'version': 1,
     'stations': ['assets'], 'expect': 'cover from the official art, not an enlarged frame'},
    {'case': 'Famitsu November sound', 'job': 'famitsu-november-chart-ocarina-688k-gta-vi-249k', 'version': 1,
     'stations': ['sound'], 'expect': 'a numbers Reel takes our bed, the trailer track ignored'},
    {'case': 'Famitsu weekly repeated image', 'job': 'famitsu-nov30-dec6-sales', 'version': 1,
     'stations': ['assets'], 'expect': 'every chart row has its own art, no image twice'},
    {'case': 'Minecraft Shrek v1', 'job': 'minecraft-shrek-dlc-marketplace-mojang', 'version': 1,
     'stations': ['assets'], 'expect': 'the picture shows the Shrek DLC (the news), from its marketplace page'},
    {'case': 'Ace Attorney reveal v1 (old Trilogy footage)', 'job': 'ace-attorney-new-game-announced-capcom-famitsu',
     'version': 1, 'stations': ['assets'], 'expect': 'the new game resolves to its own Steam teaser, never the Trilogy'},
    {'case': 'Game Awards roundup v1 (pictures shifted against lines)', 'job': 'tga-2026-announcements-roundup',
     'version': 1, 'stations': ['assets'], 'expect': 'each beat a pair: the line and its own game picture'},
    {'case': 'Game of the Year Reel held as a duplicate', 'story': '2026-12-11-tga-2026-game-of-the-year-gta-vi',
     'job': 'tga-2026-game-of-the-year-gta-vi', 'version': 1, 'stations': ['duplicate'],
     'expect': 'same game, another fact: passes as a follow-up'},
    {'case': 'GT7 wrong-game assets', 'job': 'gt7-spec-iv-part-2-launches-dec-10', 'version': 1,
     'stations': ['assets'], 'expect': 'Gran Turismo 7 art, not another racing game'},
    {'case': 'Marvel Rivals wrong-game assets', 'job': 'marvel-rivals-season-11-5-doomsday-dracula-dec-11-netease',
     'version': 1, 'stations': ['assets'], 'expect': 'Marvel Rivals art; a hero name never read as a game title'},
    # Station E, date and deadline (11 Dec 2026): the two "old" stops of 10 Dec and relay-dated stories
    {"case": "Ardenfall dated from the first report (old on 10 Dec)", "story": "2026-12-10-ardenfall-early-access-jan-25-steam", "job": None, "version": None, "stations": ["date"], "door": "2026-12-10T10:12:23Z", "first_expected": "2026-12-09T10:30:00Z", "expect": "first report 9 Dec 10:30Z (Rock Paper Shotgun), deadline 10 Dec 10:30Z stamped at the door with 17 min left: first in line, not a ready row 60 min later"},
    {"case": "Layton out now (old at the door)", "story": "2026-12-10-professor-layton-new-world-of-steam-out-now", "job": None, "version": None, "stations": ["date"], "door": "2026-12-10T06:00:00Z", "first_expected": "2026-12-09T00:00:00Z", "result_expected": "fallback", "expect": "US launch 9 Dec: said old at the door, before any build"},
    {"case": "Minecraft Shrek relay time (via GoNintendo)", "story": "2026-12-10-minecraft-shrek-dlc-marketplace-mojang", "job": None, "version": None, "stations": ["date"], "door": "2026-12-10T20:12:28Z", "first_before": "2026-12-10T18:42:00Z", "published": True, "expect": "the relay's 18:42Z is never the first report; the Reel that shipped is not made old"},
    {"case": "Tencent and Vantage relay time (Variety, then Insider Gaming)", "story": "2026-12-09-tencent-448m-ubisoft-vantage-studios-insider-gaming", "job": None, "version": None, "stations": ["date"], "door": "2026-12-09T22:12:28Z", "first_before": "2026-12-09T21:07:00Z", "published": True, "expect": "Insider Gaming's 21:07Z relays Variety: not the first report; not made old"},
    {"case": "Witchfire digest time (our read, not a report)", "story": "2026-12-11-witchfire-release-february-16-2027-game-awards-games-press", "job": None, "version": None, "stations": ["date"], "door": "2026-12-11T02:12:24Z", "first_before": "2026-12-11T01:31:00Z", "published": True, "expect": "the digest time 01:31Z is when we read it, not when it was reported"},
    {"case": "Forza Horizon 6: our read before the outlet", "story": "2026-12-11-forza-horizon-6-racers-paradise-okinawa-january-21-xbox-wire", "job": None, "version": None, "stations": ["date"], "door": "2026-12-11T05:12:24Z", "first_before": "2026-12-11T04:00:01Z", "published": True, "expect": "never the later Famitsu 04:11Z when our digest read it at 04:00Z: the age never moves later"},
    {"case": "Pixel Hero: a JST time read as UTC", "story": "2026-12-01-pixel-hero-scramble-plus-steam-switch-gamespark", "job": None, "version": None, "stations": ["date"], "door": "2026-11-30T23:12:53Z", "first_expected": "2026-11-30T22:30:00Z", "expect": "1 Dec 07:30 JST is 30 Nov 22:30Z (slip.fill_age read 1 Dec 22:30Z, 24 h late)"},
    {"case": "Xbox Wire with followers in brackets (not a relay)", "story": "2026-12-08-gta-vi-xbox-cloud-samsung-smart-tvs-xbox-wire", "job": None, "version": None, "stations": ["date"], "door": "2026-12-08T19:22:48Z", "first_expected": "2026-12-08T18:00:00Z", "published": True, "expect": "Xbox Wire 18:00 UTC stands; «Insider Gaming and The Verge followed» does not make it a relay"},
    {'case': 'the 11 word-list sentences', 'job': None, 'version': None, 'stations': ['text_fit'],
     'expect': 'each sentence fits by rule', 'missing': 'the list is not in the repository; it is in the project doc'},
]


def git(*args):
    try:
        return subprocess.run(['git', '-C', ROOT] + list(args), capture_output=True, text=True, timeout=60).stdout
    except (OSError, subprocess.SubprocessError):
        return ''


REPO = 'mohdeltayer/dxb-assets'


def api_commits(path):
    """The commit list for one path from GitHub (the clone is shallow), oldest last: [(sha, message)]."""
    out = []
    for page in (1, 2, 3):
        try:
            r = subprocess.run(['gh', 'api', 'repos/%s/commits?path=%s&per_page=100&page=%d' % (REPO, path, page)],
                               capture_output=True, text=True, timeout=60)
            rows = json.loads(r.stdout or '[]')
        except (OSError, subprocess.SubprocessError, ValueError):
            break
        if not isinstance(rows, list) or not rows:
            break
        out += [(c['sha'], c['commit']['message'].splitlines()[0]) for c in rows]
        if len(rows) < 100:
            break
    return out


def first_reel_commit(job, version):
    """The render commit of the job's Reel number `version`: the Nth 'Render <job>' commit on jobs/done/<job>.json
    (oldest first), from GitHub's history of that one file. The job file is read at that commit."""
    reel = 'cards/2026-12/%s-reel-v%d.mp4' % (job, version)
    hist = api_commits('jobs/done/%s.json' % job)
    renders = [sha for sha, msg in reversed(hist) if msg.startswith('Render %s ' % job) or msg == 'Render %s' % job]
    if len(renders) >= version:
        return renders[version - 1], reel
    return None, reel


def load(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def stopped_10dec(dash_dir=None):
    sys.path.insert(0, os.path.join(ROOT, 'templates'))
    import stations as S
    c = S.count('2026-12-10', dash=S.dash_rows(dash_dir) if dash_dir else None)
    rows = []
    for sid, v in c['stories'].items():
        base = sid[11:]
        job = next((j for j in (base,) if os.path.exists(os.path.join(ROOT, 'jobs', 'done', j + '.json'))
                    or os.path.exists(os.path.join(ROOT, 'jobs', 'live', j + '.json'))), None)
        rows.append({'story': sid, 'state': v['state'], 'reason': v['reason'], 'job': job,
                     'station': S.REASON_STATION.get(v['reason'], 'other')})
    return rows


def published_60(now=None):
    now = now or datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    seen, out = set(), []
    lines = open(os.path.join(ROOT, 'newsroom', 'serverpost.jsonl'), encoding='utf-8').read().splitlines()
    for ln in reversed(lines):
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        if r.get('state') != 'scheduled' or not r.get('slot') or r['slot'] > now:
            continue
        sid = r.get('story')
        if not sid or sid in seen:
            continue
        seen.add(sid)
        base = r.get('base') or sid[11:]
        out.append({'story': sid, 'job': base, 'out': r.get('out'), 'slot': r['slot'],
                    'job_file': next((p for p in ('jobs/done/%s.json' % base, 'jobs/live/%s.json' % base)
                                      if os.path.exists(os.path.join(ROOT, p))), None)})
        if len(out) == 60:
            break
    return out


def named():
    out = []
    for n in NAMED:
        n = dict(n)
        if n.get('job') and n.get('version'):
            sha, reel = first_reel_commit(n['job'], n['version'])
            n['reel'] = reel
            n['commit'] = sha
            n['job_file'] = 'jobs/done/%s.json' % n['job']
            if not sha:
                n['missing'] = n.get('missing') or 'no commit found that added the first Reel'
        out.append(n)
    return out


def main(argv):
    dash = argv[argv.index('--dash') + 1] if '--dash' in argv else None
    data = {'about': __doc__.strip().splitlines()[0], 'built_at': datetime.datetime.now(datetime.timezone.utc)
            .strftime('%Y-%m-%dT%H:%M:%SZ'),
            'stopped_10dec': stopped_10dec(dash), 'published_60': published_60(), 'named': named()}
    data['counts'] = {k: len(data[k]) for k in ('stopped_10dec', 'published_60', 'named')}
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print(json.dumps(data['counts']), OUT)
    for n in data['named']:
        if n.get('missing'):
            print('named case missing:', n['case'], '-', n['missing'])
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
