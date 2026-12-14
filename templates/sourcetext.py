"""The original source text of a story, read once and kept (Mohammad and the advisor, 14 Dec 2026, station line v2).

The copy edit and the final viewing stations compare the Arabic with the SOURCE, never with the record: this module reads
the story's source pages (its "sources" urls, primary first, then the outlets) and keeps their plain text in
newsroom/sources/<story>.json ({"story", "pages": [{"url", "role", "name", "fetched_at", "chars", "text"}]}). A page that
cannot be read (a script-only page, a refusal) is kept with "text": "" and its "error", so a reader knows what it did
not see. Nothing here judges anything.

  python3 templates/sourcetext.py get <story id> [--refresh]   # read (or reuse) and print the char counts
  python3 templates/sourcetext.py add <story id> <url> <file>  # a page read another way (a helper's fetch), kept as given
"""
import datetime as dt
import html
import json
import os
import re
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DIR = os.path.join(ROOT, 'newsroom', 'sources')
STORIES = os.path.join(ROOT, 'newsroom', 'stories')
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
MAX_CHARS = 30000
UTC = dt.timezone.utc


def now():
    return dt.datetime.now(UTC).strftime('%Y-%m-%dT%H:%M:%SZ')


def plain(page):
    """Plain article text from HTML: scripts, styles, navigation and footers removed, block tags as line breaks."""
    t = re.sub(r'(?is)<(script|style|noscript|svg|nav|footer|header|form|aside)\b.*?</\1>', ' ', page)
    m = re.search(r'(?is)<article\b.*?</article>', t)
    if m and len(m.group(0)) > 1500:
        t = m.group(0)
    t = re.sub(r'(?i)<br\s*/?>|</(p|div|li|h[1-6]|tr|section)>', '\n', t)
    t = re.sub(r'(?s)<[^>]+>', ' ', t)
    t = html.unescape(t)
    t = re.sub(r'[ \t\r\f\v ]+', ' ', t)
    lines = [x.strip() for x in t.split('\n')]
    return '\n'.join(x for x in lines if len(x) > 1)[:MAX_CHARS]


def steam_text(url):
    """A Steam store page: the store API's name, short and long description and release date (the page itself is long)."""
    m = re.search(r'store\.steampowered\.com/app/(\d+)', url)
    if not m:
        return None
    app = m.group(1)
    req = urllib.request.Request(f'https://store.steampowered.com/api/appdetails?appids={app}&l=english',
                                 headers={'User-Agent': UA})
    d = json.loads(urllib.request.urlopen(req, timeout=30).read().decode('utf-8')).get(app, {})
    x = d.get('data') or {}
    if not x:
        return ''
    desc = plain(x.get('detailed_description') or '')
    rel = (x.get('release_date') or {}).get('date', '')
    return (f"{x.get('name', '')}\nRelease date: {rel}\nDeveloper: {', '.join(x.get('developers') or [])}\n"
            f"Publisher: {', '.join(x.get('publishers') or [])}\n{plain(x.get('short_description') or '')}\n{desc}")[:MAX_CHARS]


def fetch(url):
    try:
        st = steam_text(url)
        if st is not None:
            return st, None
        req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': 'en,ar;q=0.8'})
        raw = urllib.request.urlopen(req, timeout=40).read()
        return plain(raw.decode('utf-8', 'replace')), None
    except Exception as e:                       # noqa: BLE001
        return '', f'{type(e).__name__}: {str(e)[:160]}'


def story_sources(story):
    out = []
    for s in story.get('sources') or []:
        if isinstance(s, dict) and str(s.get('url') or '').startswith('http'):
            out.append(s)
    out.sort(key=lambda s: 0 if s.get('role') == 'primary' else 1)
    return out


def load_story(sid, root=ROOT):
    try:
        return json.load(open(os.path.join(root, 'newsroom', 'stories', f'{sid}.json')))
    except Exception:                            # noqa: BLE001
        return {}


def path(sid, root=ROOT):
    return os.path.join(root, 'newsroom', 'sources', f'{sid}.json')


def get(sid, refresh=False, root=ROOT):
    """The kept source pages of a story, read now when missing (or with refresh)."""
    p = path(sid, root)
    if os.path.exists(p) and not refresh:
        try:
            return json.load(open(p))
        except Exception:                        # noqa: BLE001
            pass
    story = load_story(sid, root)
    pages = []
    for s in story_sources(story):
        text, err = fetch(s['url'])
        row = {'url': s['url'], 'role': s.get('role', ''), 'name': s.get('name', ''), 'fetched_at': now(),
               'chars': len(text), 'text': text}
        if err:
            row['error'] = err
        pages.append(row)
    rec = {'story': sid, 'pages': pages}
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(rec, open(p, 'w'), ensure_ascii=False, indent=1)
    return rec


def add(sid, url, text, role='outlet', name='', root=ROOT):
    rec = get(sid, root=root) if os.path.exists(path(sid, root)) else {'story': sid, 'pages': []}
    rec['pages'] = [p for p in rec['pages'] if p.get('url') != url]
    rec['pages'].append({'url': url, 'role': role, 'name': name, 'fetched_at': now(), 'chars': len(text),
                         'text': text[:MAX_CHARS], 'via': 'added'})
    json.dump(rec, open(path(sid, root), 'w'), ensure_ascii=False, indent=1)
    return rec


def text_of(rec):
    """All readable source text, each page headed by its role and url; NFKC so full-width digits (Famitsu) read as
    digits."""
    import unicodedata
    return unicodedata.normalize('NFKC', _join(rec))


def _join(rec):
    return '\n\n'.join(f"[{p.get('role') or 'source'}] {p.get('url')}\n{p.get('text', '')}"
                       for p in rec.get('pages') or [] if p.get('text'))


def main(argv):
    if len(argv) >= 2 and argv[0] == 'get':
        rec = get(argv[1], refresh='--refresh' in argv)
        for p in rec['pages']:
            print(f"{p.get('role', ''):8} {p.get('chars', 0):6} chars  {p['url']}  {p.get('error', '')}")
        return 0 if any(p.get('text') for p in rec['pages']) else 2
    if len(argv) >= 4 and argv[0] == 'add':
        add(argv[1], argv[2], open(argv[3]).read())
        return 0
    print(__doc__)
    return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
