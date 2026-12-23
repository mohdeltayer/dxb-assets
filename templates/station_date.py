"""Station E, date and deadline (Mohammad, 11 Dec 2026, Weekend rollout Block 1, E1 to E5).

Behind ops/cadence.json "stations": {"date": false} until its replay passes (`python3 ops/replay/run.py date`). Additive:
no existing check is removed or weakened, the four hard stops are unchanged, and nothing here drops a story by itself
(the 24-hour drop stays slipwatch.autoexpire and slip.age_problem, which now read the station's first report).

E1  The age is counted from the first report, read at the door (`first_report`, `door`). Every dated time in the
    slip's "first_report" and "first_report_search" is read; a time that is a relay's (the segment says via, relayed
    by, carrying, citing, then, rewrite) or our own reading of it (read, seen, digest, built, checked) is never used. The
    earliest remaining time wins; the slip's own "first_report_at" stands unless it is such a relay time. With only
    relay times, 6 hours before the earliest of them is used, never before the start of its day ("date_relay_back_h";
    it errs early, like slip.fill_age's date-only rule). The station
    only ever moves first_report_at earlier, never later. Called by slipwatch (writer_problems, autoexpire) and
    slip.build.
E2  A deadline is stamped on every story: 24 hours from the first report ("deadline"; an update with "update": {"new",
    "at"} counts from its own time; evergreen pieces carry none). The line works nearest deadline first, Big before
    Small (`order_key`): slipwatch dispatches its ready slips in that order and serverpost.sweep gives the nearest
    deadline the earliest free slot; a slot after the deadline moves in between two posts before it when one is free
    (the 29 Nov rule: at least 15 minutes from each), else it stays and the row says by how much (`before_deadline`).
E3  Every station has a time budget in minutes (ops/cadence.json "station_budget_min"; `stations.budgeted`). When it
    runs out the station takes its fallback, records it and hands the story on: the date station's own work, and the
    assets station in render_job.station_b (on a copy of the job; late means the job goes on as it came).
E4  Every built Reel is scheduled at the next free slot in the same pass (serverpost.sweep). Without a Publer read the
    slot comes from the records (repository logs, commitments, the server ledger) and the row says so. A "ready" row
    whose slot passed with the Reel still unscheduled is given the next free slot again. Built and not scheduled for
    more than 30 minutes is a work-order alarm ("built-unscheduled", `unscheduled`).
E5  During a live event Instagram is never kept clear unless Mohammad says so (a hold on the desk board: board.json
    "holds" or a «- HOLD» line). The keeper's Instagram silence alarm runs at every hour of a live event (not only
    12:00 to 24:00 Dubai), and a board line that keeps Instagram clear with no hold from Mohammad is an alarm
    ("ig-kept-clear", `clear_claims`). Live events: newsroom/events.md rows with a Dubai start time, plus
    ops/cadence.json "live_events" [{"name", "start", "end"}] (`live_event`).

  python3 templates/station_date.py                  (the named cases, one line each)
  python3 templates/station_date.py door <slip.json>  (what the station says at the door)
  ops/replay/run.py date                              (the replay through replay_case)
"""
import datetime as dt
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import stations as ST  # noqa: E402

UTC = dt.timezone.utc
DUBAI = dt.timezone(dt.timedelta(hours=4))
DEADLINE_H = 24
UNSCHED_MAX_MIN = 30          # E4: built and not scheduled for longer than this is an alarm
LIVE_EVENT_H = 5              # E5: an event row with a start and no end is live this long
RELAY_BACK_H = 6              # E1: a relay's time stands for a first report this long before it (within its day)
BETWEEN_MIN = 15              # E2/E4: an in-between slot keeps at least this from each post (so-20261129-no-time-asks)
EVENTS_MD = os.path.join(ROOT, 'newsroom', 'events.md')

MONTHS = {m: i + 1 for i, m in enumerate(('jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov',
                                           'dec'))}
ZONES = {'z': 0, 'utc': 0, 'gmt': 0, 'dubai': 4, 'gst': 4, 'jst': 9, 'kst': 9, 'pst': -8, 'pdt': -7, 'pt': -8,
         'est': -5, 'edt': -4, 'et': -5, 'cet': 1, 'cest': 2}
RELAY = re.compile(r'\bvia\b|\brelay\w*|\bcarr(?:y|ying|ied)\b|\bciting\b|\bthen\b|\brewrit\w*|\brepublish\w*|'
                   r'\btranslat\w*|\bpicked up\b|\bfollowed\b', re.I)
READ = re.compile(r'\bread\b|\bseen\b|\bdigest\b|\bbuilt\b|\bchecked\b|\bfetched\b|\bseq\s*\d', re.I)
EVERGREEN = re.compile(r'evergreen|\bguide\b', re.I)
MON = r'(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)'
DATE_RE = re.compile(r'(?P<iso>(?P<y>\d{4})-(?P<m>\d{2})-(?P<d>\d{2}))'
                     r'|\b(?P<d2>\d{1,2})\s+(?P<mon>' + MON + r')[a-z]*\.?(?:,?\s+(?P<y2>\d{4}))?(?!\d)'
                     r'|\b(?P<mon3>' + MON + r')[a-z]*\.?\s+(?P<d3>\d{1,2})(?!\d)(?:st|nd|rd|th)?(?:,\s*(?P<y3>\d{4}))?',
                     re.I)
TIME_RE = re.compile(r'(?<![\d.:])(?P<h>\d{1,2}):(?P<mi>\d{2})(?::\d{2})?\s*'
                     r'(?P<z>Z\b|UTC(?:\s*[+-]\s*\d{1,2})?|GMT|Dubai|GST|JST|KST|PST|PDT|PT|EST|EDT|ET|CET|CEST)', re.I)


def _t(s):
    if isinstance(s, dt.datetime):
        return s if s.tzinfo else s.replace(tzinfo=UTC)
    try:
        x = dt.datetime.fromisoformat(str(s).strip().replace('Z', '+00:00'))
        return x if x.tzinfo else x.replace(tzinfo=UTC)
    except (TypeError, ValueError):
        return None


def iso(x):
    return x.astimezone(UTC).strftime('%Y-%m-%dT%H:%M:%SZ') if x else None


def hm(x):
    return x.astimezone(UTC).strftime('%d %b %H:%MZ') if x else '?'


def _now():
    return dt.datetime.now(UTC)


def _id_day(obj):
    m = re.match(r'(\d{4})-(\d{2})-(\d{2})-', str((obj or {}).get('id') or ''))
    try:
        return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else None
    except ValueError:
        return None


# ---------------------------------------------------------------------------------------------------------------
# E1: the first report, read at the door
# ---------------------------------------------------------------------------------------------------------------
def _date_of(m, year):
    try:
        if m.group('iso'):
            return dt.date(int(m.group('y')), int(m.group('m')), int(m.group('d')))
        if m.group('d2'):
            mon = MONTHS.get(m.group('mon')[:3].lower())
            return dt.date(int(m.group('y2') or year), mon, int(m.group('d2'))) if mon else None
        mon = MONTHS.get(m.group('mon3')[:3].lower())
        return dt.date(int(m.group('y3') or year), mon, int(m.group('d3'))) if mon else None
    except (TypeError, ValueError):
        return None


def _offset(z):
    z = re.sub(r'\s+', '', z).lower()
    m = re.match(r'utc([+-]\d{1,2})$', z)
    if m:
        return int(m.group(1))
    return ZONES.get(z)


def mentions(text, base_day=None, limit=None):
    """Every dated mention in a first-report text, in order: {'at', 'timed', 'relay', 'read', 'text'}. A time takes the
    nearest date before it in its segment (segments split at ';'), else the first date after it in the segment, else
    the last date named before, else base_day. A
    date with no time is a date-only mention at the start of its day. Mentions later than `limit` (the news's own
    future dates, «Steam page shows 25 Jan 2027») are left out."""
    out = []
    year = (base_day or _now().date()).year
    carry = None
    for seg in re.split(r';', str(text or '')):
        outside = re.sub(r'\([^)]*\)', ' ', seg)       # a relay named in brackets («Insider Gaming followed») is not
        seg_relay = bool(RELAY.search(outside)) and not re.search(r'\bfirst\b', outside, re.I)   # the time's own
        chunks = [(mm.start(), mm.end()) for mm in re.finditer(r'[^(),]+', seg)]
        dates = []
        for m in DATE_RE.finditer(seg):
            d = _date_of(m, year)
            if d and base_day and not (m.group('y2') or m.group('y3') or m.group('iso')) and d > base_day + dt.timedelta(days=1):
                d = d.replace(year=d.year - 1)                  # «3 Dec» read in January is last year's
            if d:
                dates.append((m.start(), m.end(), d))
        times = list(TIME_RE.finditer(seg))
        timed_dates = set()
        for tm in times:
            off = _offset(tm.group('z'))
            if off is None:
                continue
            before = [x for x in dates if x[1] <= tm.start()]
            after = [x for x in dates if x[0] >= tm.end()]     # «release trailer 09:30Z 9 Dec 2026»: the date after it
            pick = before[-1] if before else (after[0] if after else None)
            d = pick[2] if pick else (carry or base_day)
            if pick:
                timed_dates.add(pick[0])
            if not d:
                continue
            try:
                local = dt.datetime(d.year, d.month, d.day, int(tm.group('h')), int(tm.group('mi')))
            except ValueError:
                continue
            at = (local - dt.timedelta(hours=off)).replace(tzinfo=UTC)
            chunk = next((seg[a:b] for a, b in chunks if a <= tm.start() < b), seg)
            out.append({'at': at, 'timed': True, 'relay': seg_relay or bool(RELAY.search(chunk)),
                        'read': bool(READ.search(chunk)),
                        'text': seg.strip()[:120]})
        for a, b, d in dates:
            if a in timed_dates:
                continue
            chunk = next((seg[x:y] for x, y in chunks if x <= a < y), seg)
            out.append({'at': dt.datetime(d.year, d.month, d.day, tzinfo=UTC), 'timed': False, 'relay': seg_relay,
                        'read': bool(READ.search(chunk)), 'text': seg.strip()[:120]})
        if dates:
            carry = dates[-1][2]
    if limit:
        out = [m for m in out if m['at'] <= limit]
    return out


def relay_back_h(cadence=None):
    """E1: how far before a relay's (or our read's) time the first report is taken when nothing earlier is dated
    (ops/cadence.json "date_relay_back_h", default 6; never before the start of the relay's day)."""
    c = cadence if cadence is not None else (ST._load(ST.CADENCE, {}) or {})
    v = c.get('date_relay_back_h')
    return float(v) if isinstance(v, (int, float)) and v >= 0 else RELAY_BACK_H


def first_report(obj, now=None):
    """E1: {'at', 'how', 'was', 'changed', 'relay', 'earlier_dates'} for a slip or story dict. `at` is the earliest
    report time that is not a relay's or our own read; `was` the slip's own first_report_at (or what slip.fill_age reads
    from its words). Never later than a trusted `was`."""
    now = now or _now()
    base = _id_day(obj)
    limit = now + dt.timedelta(minutes=5)
    texts = [str(obj.get('first_report') or '')] + [str(x) for x in (obj.get('first_report_search') or [])
                                                    if isinstance(x, str)]
    ms = []
    for i, tx in enumerate(texts):
        ms += [dict(m, src=i) for m in mentions(tx, base, limit)]
    was = _t(obj.get('first_report_at'))
    how_was = 'first_report_at'
    if not was:
        try:
            import slip as SL
            was = _t(SL.fill_age(dict(obj))[0].get('first_report_at'))
            how_was = 'read from first_report'
        except Exception:                               # noqa: BLE001
            was = None
    timed = [m for m in ms if m['timed']]
    usable = [m for m in timed if not m['relay'] and not m['read']]
    relayish = [m for m in timed if m['relay'] or m['read']]
    near = lambda a, b: abs((a - b).total_seconds()) < 90   # noqa: E731
    out = {'was': iso(was), 'relay': [], 'earlier_dates': []}
    was_relay = bool(was) and any(near(was, m['at']) for m in relayish) and not any(near(was, m['at']) for m in usable)
    if was_relay:
        out['relay'].append(hm(was))
    own = how_was == 'first_report_at'                 # the writer's own field; a parse of the words is redone here
    cands = [m['at'] for m in usable] + ([was] if was and own and not was_relay else [])
    first_relay = min((m['at'] for m in relayish), default=None)
    if cands and not (first_relay and first_relay < min(cands)):
        at = min(cands)
        how = 'earliest report in first_report' if usable and at == min(m['at'] for m in usable) else how_was
    elif first_relay:                                   # a relay or our read came before any report we can date: the
        back = relay_back_h()                           # report itself was earlier: RELAY_BACK_H before, not before
        at = max(first_relay.replace(hour=0, minute=0, second=0), first_relay - dt.timedelta(hours=back))   # its day
        how = "only a relay's or a read time before it (%s): %g h before it, within its day" % (hm(first_relay), back)
    elif any(not m['timed'] for m in ms):
        at = min(m['at'] for m in ms if not m['timed'])
        how = 'a date with no time: the start of its day'
    elif base:
        at = dt.datetime(base.year, base.month, base.day, tzinfo=UTC)
        how = "no first report time: the start of the story's day"
    else:
        at, how = None, 'no first report and no story day'
    if was and own and at and at > was and not was_relay:   # the station never moves the writer's age later
        at, how = was, how_was
    out['relay'] += [hm(m['at']) for m in relayish if at and m['at'] > at][:4]
    out['earlier_dates'] = sorted({m['at'].strftime('%d %b') for m in ms if not m['timed'] and at and m['at'] < at
                                   - dt.timedelta(hours=24)})[:3]
    out.update(at=at, how=how, changed=bool(at and was and at < was - dt.timedelta(seconds=59)))
    return out


# ---------------------------------------------------------------------------------------------------------------
# E2: the deadline and the line's order
# ---------------------------------------------------------------------------------------------------------------
def is_evergreen(obj):
    k = str(obj.get('kind') or obj.get('post_kind') or obj.get('kind_news') or '').lower()
    return k == 'evergreen' or obj.get('chip') == 'دليل' or obj.get('label') == 'دليل' or \
        bool(EVERGREEN.search(str(obj.get('first_report') or '')) and re.search(r'\bread\b', str(obj.get('first_report'))))


def is_big(obj):
    sl = obj.get('slip') if isinstance(obj.get('slip'), dict) else {}
    tier = obj.get('tier', sl.get('tier'))
    return bool(obj.get('big')) or str(tier) == '0' or obj.get('label') == 'عاجل' or obj.get('chip') == 'عاجل' or \
        str(obj.get('kind') or '').lower() == 'breaking'


def _update_new(obj):
    u = obj.get('update')
    u = u.get('new') if isinstance(u, dict) else u
    return str(u or '').strip() if len(str(u or '').split()) >= 4 else ''


def deadline(obj, now=None, fr=None, door_at=None):
    """(deadline, why). 24 hours from the first report; an update counts from its own "at" (else from the door,
    said so); evergreen pieces carry none."""
    if is_evergreen(obj):
        return None, 'evergreen: no deadline'
    if _update_new(obj):
        u = obj.get('update') if isinstance(obj.get('update'), dict) else {}
        ua = _t(u.get('at'))
        if ua:
            return ua + dt.timedelta(hours=DEADLINE_H), 'an update: 24 h from its own time'
        if door_at:
            return door_at + dt.timedelta(hours=DEADLINE_H), 'an update with no time: 24 h from the door'
    fr = fr or first_report(obj, now)
    if not fr['at']:
        return None, fr['how']
    return fr['at'] + dt.timedelta(hours=DEADLINE_H), '24 h from the first report'


def order_key(obj):
    """Nearest deadline first, Big before Small: deadlines are compared by the hour, and inside the same hour a Big
    story goes first; no deadline (evergreen) goes last."""
    d = _t(obj.get('deadline'))
    try:                                            # no drop on age (Mohammad, 13 Dec 2026): inside each rank (Big, then
        import agelane as AL                        # Small) the shortest time left goes first, to the minute
        if AL.on():
            big = 0 if obj.get('big') or is_big(obj) else 1
            if not d:
                return (big, dt.datetime.max.replace(tzinfo=UTC), '')
            return (big, d, iso(d))
    except ImportError:
        pass
    if not d:
        return (dt.datetime.max.replace(tzinfo=UTC), 1, '')
    return (d.replace(minute=0, second=0, microsecond=0), 0 if obj.get('big') or is_big(obj) else 1, iso(d))


def order(items):
    return sorted(items, key=order_key)


def door(obj, now=None, stamp=True):
    """The station at the door: returns (obj copy with first_report_at moved earlier when a relay's time had been used,
    "deadline", "big" and the station record; entry). Never drops: an old story is said, the drop stays the 24-hour
    rule's."""
    now = now or _now()
    o = dict(obj)

    def work():
        fr = first_report(o, now)
        dl, why = deadline(o, now, fr, door_at=now)
        return fr, dl, why
    res, late, _secs = ST.budgeted('date', work)
    if late or res is None:
        e = ST.entry('fallback', 'time budget ran out: the slip as it came, no deadline stamped (E3)')
        if stamp:
            ST.stamp(o, 'date', e['result'], e.get('what', ''))
        return o, e
    fr, dl, why = res
    o['big'] = bool(o.get('big')) or is_big(o)
    notes = []
    if fr['at'] and fr['changed']:
        o['first_report_at'] = iso(fr['at'])
        notes.append('first report %s (was %s: %s)' % (hm(fr['at']), hm(_t(fr['was'])),
                                                       "a relay's time" if fr['relay'] else 'a later time'))
    elif fr['at'] and not _t(o.get('first_report_at')):
        o['first_report_at'] = iso(fr['at'])
    if dl:
        o['deadline'] = iso(dl)
    if not dl:
        result, what = 'pass', why
    elif dl <= now and not _update_new(o):
        h = (now - fr['at']).total_seconds() / 3600 if fr['at'] else 0
        result, what = 'fallback', 'old at the door: first report %s, %.0f h before; deadline %s passed' % (
            hm(fr['at']), h, hm(dl))
    else:
        left = int((dl - now).total_seconds() // 60)
        what = '; '.join(notes + ['deadline %s (%s, %d h %02d min left)%s' % (hm(dl), why, left // 60, left % 60,
                                                                             ', Big' if o['big'] else '')])
        result = 'fixed' if fr['changed'] else 'pass'
        if fr['changed'] or 'start of' in fr['how'] or 'relay' in fr['how']:
            what = fr['how'] + '; ' + what
    if stamp:
        ST.stamp(o, 'date', result, what, at=iso(now))
    return o, ST.entry(result, what, at=iso(now))


def story_stamp(story, slip_after_door):
    """slip.build: the door's results carried onto the story file (first_report_at, deadline, big, the record)."""
    for k in ('first_report_at', 'deadline', 'big'):
        if slip_after_door.get(k) not in (None, ''):
            story[k] = slip_after_door[k]
    e = (slip_after_door.get('stations') or {}).get('date')
    if isinstance(e, dict):
        ST.stamp(story, 'date', e['result'], e.get('what', ''), e.get('at'))
    return story


def story_deadline(story, now=None):
    """A built story's deadline: its stamped one, else computed from its words (stories built before the station)."""
    d = _t(story.get('deadline'))
    if d:
        return d
    return deadline(story, now)[0]


# ---------------------------------------------------------------------------------------------------------------
# E2 + E4: the slot, the deadline, built and not scheduled
# ---------------------------------------------------------------------------------------------------------------
def before_deadline(now, slot, dl, post_times, lead_min=15, between=BETWEEN_MIN):
    """(slot, note). A slot after the deadline moves to the earliest time between two posts, at least `between`
    minutes from each and lead_min out, that is still before the deadline; with none free it stays and the note says
    how late it is. Never earlier than lead_min from now."""
    if not dl or not slot or slot <= dl:
        return slot, ''
    x = (now + dt.timedelta(minutes=lead_min)).replace(second=0, microsecond=0)
    x += dt.timedelta(minutes=(5 - x.minute % 5) % 5)
    while x <= dl:
        if all(abs((p - x).total_seconds()) >= between * 60 for p in post_times if p):
            return x, 'in between two posts before its deadline %s (E2)' % hm(dl)
        x += dt.timedelta(minutes=5)
    return slot, 'the next free slot is %d min after its deadline %s; scheduled there, noted (E2)' % (
        int((slot - dl).total_seconds() // 60), hm(dl))


def stopped(story, sid=None):
    """A drop or hold on record for the story (the story file's "dropped", "held", "reel_dropped", its status, or
    slipwatch's state dropped or expired): a Reel the desks stopped is never re-slotted."""
    st = story or {}
    if any(isinstance(st.get(k), dict) and st[k].get('reason') for k in ('dropped', 'held', 'reel_dropped')):
        return True
    if re.search(r'dropped|held|pulled|parked', str(st.get('status', '')), re.I) or st.get('held_by_mohammad'):
        return True
    try:
        sw = json.load(open(os.path.join(ROOT, 'newsroom', 'slipwatch.json'), encoding='utf-8'))
        v = sw.get(sid or st.get('id')) or {}
        return isinstance(v, dict) and v.get('state') in ('dropped', 'expired')
    except (OSError, ValueError):
        return False


def reslot_ok(story, sid, now):
    """E4: (ok, why). A ready Reel whose slot passed is slotted again only while its story is not stopped and its
    deadline is still ahead; past it, the alarm stays for the exceptions desk."""
    if stopped(story, sid):
        return False, 'stopped on record'
    dl = story_deadline(dict(story or {}, id=sid), now)
    if dl and dl <= now:
        return False, 'past its deadline %s' % hm(dl)
    return True, ''


def unscheduled(now=None, minutes=UNSCHED_MAX_MIN):
    """E4: [{'story', 'base', 'minutes', 'state', 'slot'}] for Reels rendered in the server's window that are neither
    scheduled nor decided (held, duplicate, dropped) more than `minutes` after the render."""
    import serverpost as SP
    now = now or _now()
    ledger, subs = SP.jsonl(SP.LEDGER), SP.jsonl(SP.SUBMISSIONS)
    done_states = ('scheduled', 'published')
    out = []
    for base, e in sorted(SP.candidates(now).items(), key=lambda kv: kv[1]['_at']):
        job = SP.load(os.path.join(SP.REPO, 'jobs', 'done', base + '.json'))
        if not isinstance(job, dict) or not str(job.get('out') or '').startswith('cards/20') or \
                os.path.basename(job.get('out') or '') != e['name']:
            continue
        sid = job.get('story')
        story = SP.load(os.path.join(SP.STORIES, f'{sid}.json'), None) if sid else None
        if not isinstance(story, dict):
            continue
        if (isinstance(job.get('intro'), dict) and job['intro'].get('series')) or job.get('post_kind') == 'evergreen' \
                or story.get('held_by_mohammad') or re.search(r'dropped|held|pulled|parked', str(story.get('status', '')), re.I):
            continue
        if any(r.get('story') == sid and r.get('state') in done_states for r in subs) or \
                any(r.get('story') == sid and r.get('state') == 'scheduled' for r in ledger):
            continue
        mine = [r for r in ledger if r.get('base') == base]
        if any(r.get('state') in ('held', 'duplicate') and r.get('out') == job.get('out') for r in mine):
            continue                                    # decided: its own alarm (serverpost-held) carries it
        age = int((now - e['_at']).total_seconds() // 60)
        if age <= minutes:
            continue
        if stopped(story, sid):
            continue
        last = mine[-1] if mine else {}
        dl = story_deadline(dict(story, id=sid), now)
        out.append({'story': sid, 'base': base, 'minutes': age, 'state': last.get('state') or 'no server row',
                    'slot': last.get('slot'), 'past_deadline': bool(dl and dl <= now), 'deadline': iso(dl)})
    return out


def unscheduled_alarms(now=None):
    """E4 for the keeper's work order (only with the date station on)."""
    if not ST.enabled('date'):
        return []
    try:
        rows = unscheduled(now)
    except Exception:                                   # noqa: BLE001  the alarm never breaks the work order
        return []
    return [{'key': 'unsched|' + r['base'], 'kind': 'built-unscheduled',
             'line': ('%s built %d min ago and not scheduled (%s%s): ' % (
                 r['base'], r['minutes'], r['state'], (' for ' + r['slot']) if r.get('slot') else '')) + (
                 'past its deadline %s: the exceptions desk posts it with a note, or a quick post when no slot is left (E4; nothing dropped for age, 13 Dec 2026)'
                 % r['deadline'] if r.get('past_deadline') else
                 'schedule it at the next free slot now; without a Publer read, from the records, and say so (E4)'),
             'clears': 'serverpost.py scheduled <story> --slot <ISO> after the submit reads complete'} for r in rows]


# ---------------------------------------------------------------------------------------------------------------
# E5: live events and Instagram
# ---------------------------------------------------------------------------------------------------------------
LIVE_WORDS = re.compile(r'show|showcase|direct|state of play|awards|livestream|live stream|stream|presentation|'
                        r'special program|festival|keynote|summit|expo|nintendo|xbox|playstation', re.I)
DUBAI_AT = re.compile(r'(\d{1,2}):(\d{2})\s*Dubai(?:\W{0,3}(?:[A-Za-z]{3}[a-z]*\.?\s+)?(\d{1,2})\s+([A-Za-z]{3}))?', re.I)


def events_from_md(text):
    """[{'name', 'start', 'end'}] from newsroom/events.md rows with a Dubai start time (and a day in the date column or
    beside the time). Rows that are not shows (a season start, an update) are left out."""
    out = []
    for line in str(text or '').splitlines():
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) < 3 or not LIVE_WORDS.search(cells[1]):
            continue
        dm = re.match(r'(\d{1,2})(?:\s+(?:and|to)\s+\d{1,2})?\s+([A-Za-z]{3})[a-z]*\s+(\d{4})', cells[0])
        found = list(DUBAI_AT.finditer(cells[2].replace('*', '')))
        tm = next((m for m in found if m.group(3)), found[0] if found else None)   # a Dubai time with its day first
        if not dm or not tm or MONTHS.get(dm.group(2)[:3].lower()) is None:
            continue
        year, mon, day = int(dm.group(3)), MONTHS[dm.group(2)[:3].lower()], int(dm.group(1))
        if tm.group(3) and MONTHS.get((tm.group(4) or '')[:3].lower()):
            mon, day = MONTHS[tm.group(4)[:3].lower()], int(tm.group(3))
        try:
            start = dt.datetime(year, mon, day, int(tm.group(1)), int(tm.group(2)), tzinfo=DUBAI).astimezone(UTC)
        except ValueError:
            continue
        end = None
        rng = re.search(r'(\d{1,2}):(\d{2})\s*to\s*(\d{1,2}):(\d{2})\s*Dubai', cells[2])
        if rng:
            try:
                e = dt.datetime(year, mon, day, int(rng.group(3)), int(rng.group(4)), tzinfo=DUBAI).astimezone(UTC)
                end = e if e > start else e + dt.timedelta(days=1)
            except ValueError:
                end = None
        out.append({'name': re.sub(r'\s*\(.*', '', cells[1])[:80], 'start': start,
                    'end': end or start + dt.timedelta(hours=LIVE_EVENT_H)})
    return out


def live_event(now=None, events_md=None, cadence=None):
    """The live event at `now`, {'name', 'start', 'end'}, or None."""
    now = now or _now()
    if events_md is None:
        try:
            events_md = open(EVENTS_MD, encoding='utf-8').read()
        except OSError:
            events_md = ''
    c = cadence if cadence is not None else (ST._load(ST.CADENCE, {}) or {})
    evs = events_from_md(events_md)
    for e in c.get('live_events') or []:
        s, en = _t(e.get('start')), _t(e.get('end'))
        if s:
            evs.append({'name': str(e.get('name') or 'live event'), 'start': s,
                        'end': en or s + dt.timedelta(hours=LIVE_EVENT_H)})
    for e in sorted(evs, key=lambda x: x['start']):
        if e['start'] <= now < e['end']:
            return e
    return None


CLEAR_CLAIM = re.compile(r'(?:kept|keep|keeping|keeps|stays?|left|leave|held)\s+(?:\w+\s+){0,3}clear\b[^.;]{0,40}'
                         r'(?:instagram|\bIG\b)|(?:instagram|\bIG\b)[^.;]{0,30}\b(?:kept|keep|keeping|stays?|left)\s+clear',
                         re.I)


def clear_claims(board_md, now=None):
    """Board lines (the last 24 hours) that keep Instagram clear: [line]."""
    return [ln.strip()[:200] for ln in str(board_md or '').splitlines()
            if ln.lstrip().startswith('-') and CLEAR_CLAIM.search(ln)]


def ig_clear_allowed(board, board_md):
    """Instagram may be kept clear only on Mohammad's word: a hold on the desk board."""
    try:
        sys.path.insert(0, os.path.join(ROOT, 'ops', 'backoffice', 'keeper'))
        import workorder as W
        return W.board_hold(board, board_md)
    except Exception:                                   # noqa: BLE001
        return bool(board_md and re.search(r'^\s*-?\s*HOLD\b', board_md, re.M))


def clear_alarms(board, board_md, now=None):
    """E5 for the work order (date station on): a board line keeping Instagram clear, with no hold from Mohammad."""
    if not ST.enabled('date') or ig_clear_allowed(board, board_md):
        return []
    return [{'key': 'igclear|%s' % re.sub(r'[^0-9A-Za-z]+', '', ln)[:40], 'kind': 'ig-kept-clear',
             'line': 'Instagram is never kept clear during a live event unless Mohammad says so (E5); the board says: %s'
                     % ln[:160],
             'clears': 'Reels scheduled on Instagram in the window, or a hold from Mohammad on the board'}
            for ln in clear_claims(board_md, now)]


# ---------------------------------------------------------------------------------------------------------------
# the replay
# ---------------------------------------------------------------------------------------------------------------
# Stories the records name but whose slip is not in this repository (the desk slip was removed after the drop):
# reconstructed from the desk board line that dropped it, so the replay reads what the door would have read.
RECON = {
    '2026-12-10-professor-layton-new-world-of-steam-out-now': {
        'id': '2026-12-10-professor-layton-new-world-of-steam-out-now', 'game': 'Professor Layton and the New World of Steam',
        'first_report': 'LEVEL-5 launch, 9 Dec 2026 (US launch day)', 'door': '2026-12-10T06:00:00Z',
        'note': "reconstructed from the desk board, 10 Dec 06:00Z p1-desk: 'Layton out now dropped (old: US launch 9 Dec)'"},
}


def _slip_of(case, story):
    sid = case.get('story') or (story or {}).get('id')
    if sid in RECON:
        return dict(RECON[sid])
    s = dict(story or {})
    if sid and not s.get('id'):
        s['id'] = sid
    return s


def _door_time(case, s):
    if case.get('door'):
        return _t(case['door'])
    if s.get('door'):
        return _t(s['door'])
    try:
        sw = json.load(open(os.path.join(ROOT, 'newsroom', 'slipwatch.json'), encoding='utf-8'))
        v = sw.get(s.get('id')) or {}
        if _t(v.get('first_seen')):
            return _t(v['first_seen'])
    except (OSError, ValueError):
        pass
    sl = s.get('slip') if isinstance(s.get('slip'), dict) else {}
    if _t(sl.get('built_at')):
        return _t(sl['built_at'])
    if case.get('slot'):
        return _t(case['slot']) - dt.timedelta(minutes=45)
    return None


def _old_rule(s, at):
    """What the 24-hour rule said before the station (slip.fill_age's first report), at the door time `at`."""
    try:
        import slip as SL
        f = _t(SL.fill_age(dict(s))[0].get('first_report_at'))
    except Exception:                                   # noqa: BLE001
        f = _t(s.get('first_report_at'))
    return bool(f and at and at - f > dt.timedelta(hours=DEADLINE_H) and not _update_new(s)), f


def replay_case(case, job, story):
    """ops/replay/run.py hook. Named cases carry "first_expected" (the true first report, ISO) and optionally
    "result_expected"; the stopped stories of 10 Dec apply when their reason is "old"; a published Reel regresses
    ("drops") when the station's first report would make it old at its door while the rule before it did not."""
    s = _slip_of(case, story)
    if not s.get('first_report') and not s.get('first_report_at'):
        return {'result': 'pass', 'applies': False, 'what': 'no first report on file', 'expect_met': None, 'drops': False}
    at = _door_time(case, s)
    if not at:
        return {'result': 'pass', 'applies': False, 'what': 'no door time on file', 'expect_met': None, 'drops': False}
    o, e = door(s, at, stamp=False)
    fr = first_report(s, at)
    what = '%s (door %s; first report %s, %s)' % (e.get('what', e['result']), hm(at), hm(fr['at']), fr['how'])
    old_before, f_before = _old_rule(s, at)
    old_now = e['result'] == 'fallback' and what.startswith('old at the door')
    named = bool(case.get('case'))
    met = None
    if named and (case.get('first_expected') or case.get('first_before')):
        met = bool(fr['at'])
        if met and case.get('first_expected'):
            met = abs((fr['at'] - _t(case['first_expected'])).total_seconds()) < 90
        if met and case.get('first_before'):       # a relay's (or our read's) time is never the first report
            met = fr['at'] < _t(case['first_before'])
        if met and case.get('result_expected'):
            met = e['result'] == case['result_expected']
        if met and case.get('published'):          # a Reel that shipped is not made old at its door
            met = not old_now
    elif case.get('state') and case.get('reason') == 'old':
        # the station's cases on 10 Dec: dated from the first report at the door, the deadline stamped; an old story
        # is said at the door (not after a build), a fresh one goes first in line
        met = bool(fr['at']) and bool(o.get('deadline')) and (old_now or e['result'] in ('pass', 'fixed'))
    applies = named or case.get('reason') == 'old' or e['result'] != 'pass'
    if case.get('state') and case.get('reason') != 'old':
        applies = False
    drops = (not named) and not case.get('state') and old_now and not old_before
    return {'result': e['result'], 'what': what[:300], 'expect_met': met, 'applies': applies, 'drops': drops,
            'deadline': o.get('deadline'), 'first_report_at': iso(fr['at']), 'before': iso(f_before)}


def main(argv):
    if argv[:1] == ['door'] and len(argv) > 1:
        s = json.load(open(argv[1], encoding='utf-8'))
        o, e = door(s, stamp=False)
        print('date station: %s%s; deadline %s' % (e['result'], (': ' + e['what']) if e.get('what') else '',
                                                    o.get('deadline')))
        return 0
    data = json.load(open(os.path.join(ROOT, 'ops', 'replay-set.json'), encoding='utf-8'))
    bad = 0
    for c in data.get('named', []) + [x for x in data.get('stopped_10dec', []) if x.get('reason') == 'old']:
        if 'date' not in (c.get('stations') or ['date']):
            continue
        st = {}
        p = os.path.join(ROOT, 'newsroom', 'stories', (c.get('story') or '') + '.json')
        if os.path.exists(p):
            st = json.load(open(p, encoding='utf-8'))
        r = replay_case(c, {}, st)
        bad += r.get('expect_met') is False
        print('%-64s %-8s met=%s  %s' % ((c.get('case') or c.get('story'))[:64], r['result'], r.get('expect_met'),
                                          r.get('what', '')[:160]))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
