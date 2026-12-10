#!/usr/bin/env python3
"""Platform change watch (Mohammad, 10 Dec 2026).

A system feed, never a news feed: the Claude changelog (ops/backoffice/watch/sources.yaml `system`, read here and only
here; the news watch never reads that key, so no entry can become a story). On every keeper pass:

1. read the RSS (title, link, date); the first pass records every entry as seen (a baseline, no cards);
2. a new entry is read on its own page (meta description and the first paragraphs of the entry);
3. when the title or text mentions scheduled tasks, connectors, artifacts, Claude Code, models, usage or limits, one
   fyi card goes to the inbox (keeper/inbox.json, through the inbox mirror): the entry's date and text and one line on
   what in our setup it could affect. A card stays in inbox.json for 3 days; the mirror keeps it by its id.

State: keeper/platform-seen.json on keeper-status (seen guids, open cards). Off switch: ops/cadence.json
"platform_watch": false. A feed or page that cannot be read is skipped this pass and tried again next pass; it never
stops the keeper.

    python3 platformwatch.py --state keeper/platform-seen.json --inbox keeper/inbox.json [--cadence ops/cadence.json]
"""
import argparse
import datetime as dt
import email.utils
import html
import json
import os
import re
import sys
import urllib.request

FEED = 'https://claude.com/changelog/rss.xml'
UA = 'Mozilla/5.0 (compatible; dxb-keeper platform watch)'
KEEP_DAYS = 3

# topic -> (patterns, what in our setup it could touch)
TOPICS = [
    ('scheduled tasks', r'scheduled task|routine|trigger|cron|send.later|wake.?up',
     'our hourly, half-hourly and Famitsu scheduled tasks and the TGA wake-up (create_trigger, send_later)'),
    ('connectors', r'connector|\bmcp\b',
     'the Publer, ElevenLabs, DeepL and AgentMail connectors every posting and narration step uses'),
    ('artifacts', r'artifact',
     'the inbox page and its stories database (ArtifactData writes from every run)'),
    ('Claude Code', r'claude code|cloud session|remote session|\bgithub\b',
     'the Production 1 and 2 cloud sessions, their GitHub access (gh api) and the repo checkouts'),
    ('models', r'\bmodels?\b|opus|sonnet|haiku|fable',
     'the session models, the Haiku scout and the server grammar stage (ANTHROPIC_API_KEY)'),
    ('usage or limits', r'\busage\b|\blimits?\b|quota|rate.limit|\bcredits?\b|pricing',
     'how many runs, renders and narrated Reels a day the sessions can carry'),
]


def get(url, timeout=20):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode('utf-8', 'replace')


def items(xml):
    out = []
    for blk in re.findall(r'<item>(.*?)</item>', xml, re.S):
        f = {k: (re.search(r'<%s>(.*?)</%s>' % (k, k), blk, re.S) or [None, ''])[1].strip() for k in
             ('title', 'link', 'guid', 'pubDate', 'description')}
        f = {k: html.unescape(re.sub(r'<!\[CDATA\[|\]\]>', '', v)) for k, v in f.items()}
        if f['link'] or f['guid']:
            out.append(f)
    return out


def entry_text(page, title=''):
    """The entry's own words: its meta description, then the first paragraphs after its heading."""
    m = re.search(r'<meta[^>]+(?:name|property)="(?:og:)?description"[^>]+content="([^"]*)"', page)
    desc = html.unescape(m.group(1)).strip() if m else ''
    h = re.search(r'<h1[^>]*>.*?</h1>', page, re.S)
    rest = page[h.end():] if h else page
    paras = []
    for p in re.findall(r'<p[^>]*>(.*?)</p>', rest, re.S)[:6]:
        t = html.unescape(re.sub(r'<[^>]+>', '', p)).strip()
        if len(t) > 30 and t not in paras:
            paras.append(t)
        if sum(len(x) for x in paras) > 900:
            break
    body = ' '.join(paras[:3])
    return (desc + ('\n' + body if body and body[:60] not in desc else '')).strip()[:1200]


def topics(text):
    low = text.lower()
    return [(name, line) for name, pat, line in TOPICS if re.search(pat, low)]


def day(pub):
    try:
        return email.utils.parsedate_to_datetime(pub).astimezone(dt.timezone.utc).strftime('%d %b %Y %H:%MZ')
    except (TypeError, ValueError):
        return pub or 'undated'


def card(it, text, hits, now):
    slug = re.sub(r'[^a-z0-9-]+', '-', (it['link'] or it['guid']).rstrip('/').rsplit('/', 1)[-1].lower())[:80]
    names = ', '.join(n for n, _ in hits)
    affect = '; '.join(l for _, l in hits[:2])
    return {'id': 'platform-' + slug, 'kind': 'fyi', 'to': 'mohammad', 'from': 'keeper platform watch',
            'title': 'Platform change: %s' % it['title'][:90],
            'summary': '%s (%s). Could affect: %s.' % (day(it['pubDate']), names, affect),
            'body': 'Claude changelog, %s\n%s\n\n%s\n\nCould affect in our setup: %s.\nSource: %s' % (
                day(it['pubDate']), it['title'], text or '(the entry page could not be read; title only)', affect,
                it['link']),
            'created_at': now.strftime('%Y-%m-%dT%H:%M:%SZ')}


def run(state_path, inbox_path, cadence=None, now=None, fetch=get):
    now = now or dt.datetime.now(dt.timezone.utc)
    try:
        if cadence and json.load(open(cadence)).get('platform_watch') is False:
            print('platformwatch: off (ops/cadence.json platform_watch)')
            return 0
    except (OSError, ValueError):
        pass
    try:
        st = json.load(open(state_path))
    except (OSError, ValueError):
        st = {}
    seen = set(st.get('seen') or [])
    open_cards = [c for c in (st.get('cards') or [])
                  if (now - dt.datetime.strptime(c['created_at'], '%Y-%m-%dT%H:%M:%SZ').replace(
                      tzinfo=dt.timezone.utc)).days < KEEP_DAYS]
    try:
        its = items(fetch(FEED))
    except Exception as e:                                          # noqa: BLE001  the next pass tries again
        print('platformwatch: feed not read (%s); %d open card(s) kept' % (type(e).__name__, len(open_cards)))
        its = None
    if its is not None:
        baseline = not st.get('seen')
        for it in its:
            key = it['guid'] or it['link']
            if key in seen:
                continue
            seen.add(key)
            if baseline:
                continue
            try:
                text = entry_text(fetch(it['link']), it['title']) if it['link'] else ''
            except Exception:                                       # noqa: BLE001
                text = it.get('description') or ''
            hits = topics(it['title'] + ' ' + text)
            if hits:
                c = card(it, text, hits, now)
                if c['id'] not in {x['id'] for x in open_cards}:
                    open_cards.append(c)
                    print('platformwatch: card %s (%s)' % (c['id'], ', '.join(n for n, _ in hits)))
            else:
                print('platformwatch: %s: no topic of ours' % it['title'][:80])
        print('platformwatch: %d entries, %s, %d open card(s)' % (
            len(its), 'baseline recorded' if baseline else 'checked', len(open_cards)))
    st = {'feed': FEED, 'read_at': now.strftime('%Y-%m-%dT%H:%M:%SZ'), 'seen': sorted(seen)[-400:],
          'cards': open_cards}
    with open(state_path, 'w', encoding='utf-8') as f:
        json.dump(st, f, ensure_ascii=False, indent=1)
        f.write('\n')
    if inbox_path:
        try:
            ib = json.load(open(inbox_path))
        except (OSError, ValueError):
            ib = {'generated_at': now.strftime('%Y-%m-%dT%H:%M:%SZ'), 'cards': []}
        ids = {c['id'] for c in open_cards}
        ib['cards'] = [c for c in ib.get('cards') or [] if c.get('id') not in ids] + open_cards
        with open(inbox_path, 'w', encoding='utf-8') as f:
            json.dump(ib, f, ensure_ascii=False, indent=1)
            f.write('\n')
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--state', required=True)
    ap.add_argument('--inbox')
    ap.add_argument('--cadence')
    a = ap.parse_args(argv)
    try:
        return run(a.state, a.inbox, a.cadence)
    except Exception as e:                                          # noqa: BLE001  never stops the keeper
        print('platformwatch: skipped (%s: %s)' % (type(e).__name__, e))
        return 0


if __name__ == '__main__':
    sys.exit(main())
