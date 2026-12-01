"""People plate fix (Mohammad, 1 Dec 2026). Autofix only: it never refuses, holds or delays a Reel.

Case: the Atlus / Persona 3 Reel (1 Dec) showed a plate with only «المنتج»: no name, no photo. The story named the person
(«كازوهيسا وادا (Kazuhisa Wada)، المنتج الإبداعي...»), but the parser only looked for an Arabic name followed by a comma
before the role word and fell back to the role alone.

Rules:
  1. The plate needs a name. An empty name, a bare role word, or text that is not a person the story names is replaced by
     the person the story quotes, in the house form «Arabic (Latin)» (names-ar's Arabic where it lists them).
  2. Never a role-only plate, never an empty photo box: photo + name + role; no photo = name + role as a text plate;
     no name found = no plate at all (the story's line carries the role).
  3. Every decision is printed (`personfix: case ...`) and kept in job['person_fix'].

`fix(job)` works on job['person'] entries [photo, name, role, t0, t1, opts]; `find(text)` lists the people a text names.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

AR = r'ء-ي'
LATIN_NAME = r"([A-Z][\w.'-]+(?:\s+[A-Z][\w.'-]+){1,3})"
PAIR = re.compile(r'([' + AR + r'][' + AR + r'\s-]{0,60}?)\s*\(\s*' + LATIN_NAME + r'\s*\)')
STOPWORDS = {'أن', 'إن', 'قال', 'قالت', 'ذكر', 'ذكرت', 'أكد', 'أكدت', 'يقول', 'تقول', 'كشف', 'كشفت', 'صرح', 'صرّح',
             'وقال', 'وقالت', 'وأكد', 'وأضاف', 'أضاف', 'لموقع', 'موقع', 'حسب', 'بحسب', 'عن', 'من', 'في', 'إلى', 'مع',
             'و', 'التابع', 'التابعة', 'استوديو', 'شركة', 'لعبة', 'سلسلة', 'مجلة', 'لـ', 'الذي', 'التي'}
SPEECH = ('قال', 'قالت', 'يقول', 'تقول', 'أكد', 'أكدت', 'صرح', 'صرّح', 'أضاف', 'أوضح', 'كشف', 'كشفت')


def _roles():
    try:
        import storykind as SK
        return tuple(SK.ROLES)
    except Exception:                                   # noqa: BLE001
        return ('المنتج', 'منتج', 'المخرج', 'مخرج', 'الرئيس التنفيذي', 'المؤسس', 'مصمم', 'الكاتب', 'الملحن', 'مبتكر')


def _sections():
    """({latin lower: arabic} for People rows of names-ar, {latin lower} for every other names-ar row)."""
    people, other = {}, set()
    try:
        text = open(os.path.join(ROOT, 'newsroom', 'names-ar.md'), encoding='utf-8').read()
    except OSError:
        return people, other
    sec = ''
    for row in text.splitlines():
        if row.startswith('#'):
            sec = row
            continue
        if not row.startswith('|'):
            continue
        cells = [c.strip() for c in row.strip('|').split('|')]
        if len(cells) < 2 or not re.search('[A-Za-z]', cells[0]) or not re.search('[' + AR + ']', cells[1]):
            continue
        la = re.sub(r'\s*\(.*?\)\s*', ' ', cells[0]).strip().lower()
        note = ' '.join(cells[2:]).lower()
        if 'People' in sec or re.search(r'producer|director|ceo|founder|designer|composer|writer|actor|actress|president|'
                                        r'creator|head of|lead\b', note):
            people[la] = re.sub(r'\s*\(.*?\)\s*', '', cells[1]).strip()
        elif re.search(r'publishers|Studios|Outlets|Places', sec):   # companies, studios, outlets, bodies: never a plate
            other.add(la)
        else:                                       # dated «Added ...» sections mix people and names: Arabic form only
            people.setdefault('~' + la, cells[1])
    return people, other


def is_role(name):
    n = re.sub(r'\s+', ' ', str(name or '')).strip()
    if not n:
        return True
    return any(n == r or n.startswith(r + ' ') and not re.search('[A-Za-z(]', n) for r in _roles())


def find(text, exclude=()):
    """[{'ar', 'latin', 'at', 'score'}] for every person the text names as «Arabic (Latin)», best first: a person names-ar
    lists under People, or a two-to-four-word Latin name that is no company, outlet, game or studio there or in `exclude`."""
    people, other = _sections()
    ex = {str(x).strip().lower() for x in exclude if x}
    out = []
    t = str(text or '')
    for m in PAIR.finditer(t):
        latin = m.group(2).strip()
        low = latin.lower()
        if low in other or low in ex or any(low in e or e in low for e in ex if len(e) > 3):
            continue
        words = [w for w in re.split(r'\s+', m.group(1).strip()) if w]
        keep = []
        for w in reversed(words):                       # walk back from the bracket to the first stop word
            if w in STOPWORDS or any(w == r or w == 'و' + r for r in _roles()) or len(keep) == 4:
                break
            keep.insert(0, w)
        ar = people.get(low) or people.get('~' + low) or ' '.join(keep)
        if not ar:
            continue
        near = t[max(0, m.start() - 60):m.end() + 80]
        score = (3 if low in people else 0) + (2 if any(r in near for r in _roles()) else 0) + \
            (1 if any(s in near for s in SPEECH) else 0)
        out.append({'ar': ar, 'latin': latin, 'at': m.start(), 'score': score})
    out.sort(key=lambda p: (-p['score'], p['at']))
    return out


def role_after(text, latin):
    """The role phrase right after «Arabic (Latin)، ...», cut at «في» or the next comma; '' when none."""
    m = re.search(r'\(\s*' + re.escape(latin) + r'\s*\)\s*[،,]\s*([^،,.:(]{3,80})', str(text or ''))
    if not m:
        return ''
    ph = re.split(r'\s+(?:في|لدى|بشركة|باستوديو)\s+', m.group(1).strip())[0].strip()
    return ph if any(ph.startswith(r) for r in _roles()) else ''


def house(p):
    return f"{p['ar']} ({p['latin']})" if p.get('ar') and p.get('latin') else (p.get('ar') or p.get('latin') or '')


def _story_text(job):
    parts = [job.get('spoken'), job.get('headline')]
    for g in job.get('lines') or []:
        if len(g) > 2:
            parts += [x[0] if isinstance(x, list) else str(x) for x in g[2]]
    return ' . '.join(str(x) for x in parts if x)


def _named(name, found, lib):
    """True when `name` is a person: one the story names, or a people-library entry."""
    n = str(name or '').strip()
    if not n or is_role(n):
        return False
    for p in found:
        if p['latin'].lower() in n.lower() or (p['ar'] and p['ar'] in n):
            return True
    if lib:
        try:
            import people as PL
            if PL.lookup(n, lib):
                return True
        except Exception:                               # noqa: BLE001
            pass
    return bool(re.search(r'\([A-Z][\w.\'-]+(?:\s+[A-Z][\w.\'-]+)+\)', n))   # an explicit «Arabic (Latin)» plate


def fix(job, log=print):
    """Rules 1 to 3 on job['person'] in place. Returns the list of cases applied."""
    entries = job.get('person') or []
    if not entries:
        return []
    try:
        import people as PL
        lib = PL.load()
    except Exception:                                   # noqa: BLE001
        lib = {}
    exclude = list(job.get('companies') or []) + [job.get('game'), job.get('game_short')]
    text = _story_text(job)
    found = find(text, exclude)
    cases, keep = [], []
    for e in entries:
        e = list(e) + [None] * (6 - len(e))
        photo, name, role = e[0], str(e[1] or '').strip(), str(e[2] or '').strip()
        if _named(name, found, lib):
            case = 'kept: the plate names a person the story names'
        elif found:
            p = found[0]
            if is_role(name) and name and not role:
                role = name                             # what was drawn as the name was the role word
            full = role_after(text, p['latin'])
            if not role or (full and full.startswith(role)):
                role = full or role                     # the story's own role phrase, «المنتج الإبداعي والمخرج الرئيسي»
            hit = PL.lookup(p['latin'], lib) if lib else None
            if hit and not photo and PL.photo_of(hit[1]):
                case_photo = ' (photo from the people library is added at build time)'
            else:
                case_photo = ''
            case = f'name filled from the story: «{name or "(empty)"}» -> «{house(p)}»' + case_photo
            name = house(p)
        else:
            case = f'no name in the story for «{name or "(empty)"}»: plate dropped, the line carries the role'
            cases.append(case)
            log('personfix: case ' + case)
            continue
        if photo:
            case += '; plate = photo + name + role'
        else:
            case += '; no photo: name + role as a text plate'
        e[1], e[2] = name, role
        keep.append(e)
        cases.append(case)
        log('personfix: case ' + case)
    job['person'] = keep
    if not keep:
        job.pop('person', None)
        if job.get('subject_person'):
            job['subject_person'] = None
        if job.get('template') == 'people':
            job['template'] = 'trailer'
    elif job.get('subject_person') is not None:
        job['subject_person'] = dict(job.get('subject_person') or {}, name=keep[0][1], role=keep[0][2])
    job['person_fix'] = cases
    return cases


if __name__ == '__main__':
    j = json.load(open(sys.argv[1], encoding='utf-8'))
    fix(j)
    print(json.dumps({'person': j.get('person'), 'subject_person': j.get('subject_person'),
                      'template': j.get('template')}, ensure_ascii=False))
