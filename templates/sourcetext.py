"""The original source text of a story, read once and kept (Mohammad and the advisor, 14 Dec 2026, station line v2).

The copy edit and the final viewing stations compare the Arabic with the SOURCE, never with the record: this module reads
the story's source pages (its "sources" urls, primary first, then the outlets) and keeps their plain text in
newsroom/sources/<story>.json ({"story", "pages": [{"url", "role", "name", "fetched_at", "chars", "text"}]}). A page that
cannot be read (a script-only page, a refusal) is kept with "text": "" and its "error", so a reader knows what it did
not see. Nothing here judges anything.

  python3 templates/sourcetext.py get <story id> [--refresh]   # read (or reuse) and print the char counts
  python3 templates/sourcetext.py add <story id> <url> <file> [--role primary]  # a saved page (HTML: article body only) or text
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


#: Page parts that are never the article (Mohammad, 15 Dec 2026): reader comments, related links, adverts, navigation,
#: share and newsletter blocks, review and report widgets. Matched on tag, ARIA role, itemtype, id and class.
DROP_TAGS = ('script', 'style', 'noscript', 'svg', 'nav', 'footer', 'form', 'iframe', 'button', 'select',
             'template', 'dialog', 'menu')
DROP_ROLES = ('navigation', 'banner', 'contentinfo', 'complementary', 'search', 'dialog', 'menu', 'menubar')
DROP_WORDS = re.compile(r'(?:^|[-_ ])(comments?|disqus|replies|reply|respond|discussion|community|forum|related|'
                        r'recommend\w*|more-?stories|trending|popular|most-?read|read-?next|promo\w*|advert\w*|ads?|'
                        r'sponsor\w*|affiliate|newsletter|subscribe|share|sharing|social|sidebar|breadcrumbs?|'
                        r'menu|navbar|nav|footer|cookie|consent|gdpr|login|signin|sign-?up|paywall|outbrain|taboola|'
                        r'reviews?|ratings?|report|modal|toast|tags?-?list|tags?-?wrap|author|author-?bio|byline-?box|listing|see-?also)(?:$|[-_ ])', re.I)


COMMENT = re.compile(r'(?:^|[-_ ])(comments?|disqus|replies|reply|respond|discussion|community|forum)(?:$|[-_ ])', re.I)


def _key(el):
    a = getattr(el, 'attrs', None) or {}
    return ' '.join([str(a.get('id', ''))] + list(a.get('class') or [])), str(a.get('itemtype', '')).lower(), \
        str(a.get('role', '')).lower()


def _is_comment(el):
    """Reader comments are never a source, whatever they hold (Mohammad, 15 Dec 2026)."""
    key, itype, _ = _key(el)
    return 'comment' in itype or bool(key.strip() and COMMENT.search(key))


def _keep_prose(el):
    """Keep the article paragraphs inside a box that is otherwise furniture (an unclosed «Related Articles» aside on
    Push Square swallows the closing paragraphs and the comment section): comments always go, children holding prose
    stay, the rest of the box goes."""
    for ch in list(el.children):
        if not getattr(ch, 'name', None):
            continue
        if _is_comment(ch):
            ch.decompose()
            continue
        key, itype, role = _key(ch)
        if ch.name != 'p' and (role in DROP_ROLES or (key.strip() and DROP_WORDS.search(key))):
            ch.decompose()                       # furniture inside the box (related list, author bio) goes whole
            continue
        prose = [x for x in ([ch] if ch.name == 'p' else ch.find_all('p')) if len(x.get_text(' ', strip=True)) > 60]
        if not prose:
            ch.decompose()
        elif ch.name != 'p':
            _keep_prose(ch)
    el.unwrap()


def article(page):
    """The headline and the article body of an HTML page, by page structure (Mohammad, 15 Dec 2026): reader comments,
    related links, adverts, navigation, share blocks and review widgets are removed by tag, role, itemtype, id and
    class; the body is the article element (or articleBody, or main) that holds the most paragraph text. Reader
    comments are never a source. Not cut to a length. Falls back to plain() when no parser is installed."""
    try:
        from bs4 import BeautifulSoup
    except ImportError:
        return plain(page)
    try:
        soup = BeautifulSoup(page, 'lxml')
    except Exception:                                    # noqa: BLE001
        soup = BeautifulSoup(page, 'html.parser')
    og = soup.find('meta', attrs={'property': 'og:title'})
    h1 = soup.find('h1')
    title = (h1.get_text(' ', strip=True) if h1 else '') or (og.get('content', '') if og else '')
    pub = soup.find('meta', attrs={'property': 'article:published_time'}) or \
        soup.find('meta', attrs={'itemprop': 'datePublished'}) or soup.find('meta', attrs={'name': 'date'})
    tm = soup.find('time', attrs={'datetime': True})
    published = (pub.get('content', '') if pub else '') or (tm.get('datetime', '') if tm else '')
    for t in soup(list(DROP_TAGS)):
        t.decompose()
    for el in list(soup.find_all(True)):
        if getattr(el, 'attrs', None) is not None and el.parent is not None and _is_comment(el) \
                and el.name not in ('html', 'body', 'main'):
            el.decompose()
    for el in list(soup.find_all(True)):
        if el.parent is None:
            continue
        attrs = getattr(el, 'attrs', None) or {}
        role = str(attrs.get('role', '')).lower()
        itype = str(attrs.get('itemtype', '')).lower()
        key = ' '.join([str(attrs.get('id', ''))] + list(attrs.get('class') or []))
        if el.name == 'aside' or role in DROP_ROLES or 'comment' in itype or 'review' in itype or \
                (key.strip() and DROP_WORDS.search(key)):
            if el.name in ('html', 'body', 'main'):
                continue
            if el.find('p', string=None) is not None and any(len(x.get_text(' ', strip=True)) > 60 for x in el.find_all('p')):
                _keep_prose(el)                  # broken markup can nest the article's own paragraphs in a box
            else:
                el.decompose()
    cands = soup.select('[itemprop=articleBody]') + soup.find_all('article') + soup.find_all('main')
    def ptext(el):
        return sum(len(p.get_text(' ', strip=True)) for p in el.find_all(['p', 'li', 'h2', 'h3', 'dd', 'dt']))
    body = max(cands, key=ptext) if cands else (soup.body or soup)
    if cands and ptext(body) < 400:
        body = soup.body or soup
    for br in body.find_all('br'):
        br.replace_with('\n')
    lines = []
    for el in body.find_all(['h1', 'h2', 'h3', 'h4', 'p', 'li', 'dt', 'dd', 'blockquote', 'figcaption', 'td', 'th']):
        if el.find(['p', 'li']) and el.name not in ('li', 'dd'):
            continue
        txt = re.sub(r'\s+', ' ', el.get_text(' ', strip=True)).strip()
        linked = sum(len(a.get_text(' ', strip=True)) for a in el.find_all('a'))
        if (len(txt) < 160 and linked >= 0.8 * len(txt)) or re.match(r'(?i)(subscribe|follow us|sign up|join our)\b', txt):
            continue                             # a line that is only a link: a related headline, a follow button
        if len(txt) > 1 and (not lines or txt != lines[-1]):
            lines.append(txt)
    text = '\n'.join(lines) if lines else re.sub(r'\n\s*\n+', '\n', body.get_text('\n', strip=True))
    head = [x for x in (title, f'Published: {published}' if published else '') if x]
    if head and not text.startswith(title or '\0'):
        text = '\n'.join(head) + '\n' + text
    elif published:
        text = text.replace(title, title + '\nPublished: ' + published, 1)
    return text


def plain(page):
    """Fallback (no HTML parser): scripts, styles, navigation and footers removed, block tags as line breaks."""
    t = re.sub(r'(?is)<(script|style|noscript|svg|nav|footer|header|form|aside)\b.*?</\1>', ' ', page)
    m = re.search(r'(?is)<article\b.*?</article>', t)
    if m and len(m.group(0)) > 1500:
        t = m.group(0)
    t = re.sub(r'(?i)<br\s*/?>|</(p|div|li|h[1-6]|tr|section)>', '\n', t)
    t = re.sub(r'(?s)<[^>]+>', ' ', t)
    t = html.unescape(t)
    t = re.sub(r'[ \t\r\f\v\xa0]+', ' ', t)
    lines = [x.strip() for x in t.split('\n')]
    return '\n'.join(x for x in lines if len(x) > 1)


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
            f"Publisher: {', '.join(x.get('publishers') or [])}\n{plain(x.get('short_description') or '')}\n{desc}")


def fetch(url):
    try:
        st = steam_text(url)
        if st is not None:
            return st, None
        req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': 'en,ar;q=0.8'})
        raw = urllib.request.urlopen(req, timeout=40).read()
        return article(raw.decode('utf-8', 'replace')), None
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
    if re.search(r'(?i)<(html|body|article|div)\b', text[:5000]):
        text = article(text)                     # a saved page: the article body only, never its comments
    rec['pages'].append({'url': url, 'role': role, 'name': name, 'fetched_at': now(), 'chars': len(text),
                         'text': text, 'via': 'added'})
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
        role = argv[argv.index('--role') + 1] if '--role' in argv else 'outlet'
        add(argv[1], argv[2], open(argv[3], encoding='utf-8', errors='replace').read(), role=role)
        return 0
    print(__doc__)
    return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
