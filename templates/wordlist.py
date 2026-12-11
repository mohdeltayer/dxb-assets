"""The house word list, rewritten at the text fit station (Mohammad, 12 Dec 2026, Block 1 answers, item 2).

Every rule below is a row of arabic/house-glossary.md, quoted by its row name; the station replaces the refused form
with the glossary's form in the headline, the hooks, the lines, the spoken paragraph and the post texts. A term with
no glossary row is flagged, never rewritten by guess ("آلهة": no row yet, 12 Dec 2026).

  apply(text, state=None) -> (text, [what])     state carries first-mention marks across fields of one story
  flags(text) -> [what]                           refused forms with no glossary row (left as written, reported)
"""
import re

MONTHS = ('يناير|فبراير|مارس|أبريل|إبريل|مايو|يونيو|يوليو|أغسطس|سبتمبر|أكتوبر|نوفمبر|ديسمبر|ربيع|صيف|خريف|شتاء|'
          'الربع|عام|العام|\\d')
B = r'(?<![؀-ۿ\w])'          # an Arabic word boundary (no letter before)
E = r'(?![؀-ۿ\w])'           # and none after


def _first(state, key):
    seen = state.setdefault('seen', set())
    if key in seen:
        return False
    seen.add(key)
    return True


def _black_friday(text, state, out):
    pat = re.compile(B + r'(الجمعة السوداء|بلاك فرايداي|بلاك فرايدي)' + E)
    def rep(m):
        out.append(f'«{m.group(1)}» -> «الجمعة البيضاء» (glossary: Black Friday)')
        return 'الجمعة البيضاء (White Friday)' if _first(state, 'white_friday') else 'الجمعة البيضاء'
    return pat.sub(rep, text)


def _physical(text, state, out):
    pairs = [(r'النسخة الورقية', 'النسخة المطبوعة'), (r'النسخة المادية', 'النسخة المطبوعة'),
             (r'النسخ الورقية', 'النسخ المطبوعة'), (r'النسخ المادية', 'النسخ المطبوعة'),
             (r'نسخة ورقية', 'نسخة مطبوعة'), (r'نسخة مادية', 'نسخة مطبوعة'),
             (r'نسخ ورقية', 'نسخ مطبوعة'), (r'نسخ مادية', 'نسخ مطبوعة')]
    for a, b in pairs:
        n = len(re.findall(B + a + E, text))
        if n:
            text = re.sub(B + a + E, b, text)
            out.append(f'«{a}» -> «{b}» (glossary: Physical edition)')
    return text


def _pokemon(text, state, out):
    pat = re.compile(B + r'(و|ف)?(ال)?بوكيمون' + E)
    def rep(m):
        out.append(f'«{m.group(0)}» -> «Pokémon» (glossary: Pokémon)')
        return (m.group(1) + ' ' if m.group(1) else '') + 'Pokémon'
    return pat.sub(rep, text)


def _bioware(text, state, out):
    pat = re.compile(B + r'بايووير' + E + r'(\s*\(BioWare\))?|' + B + r'بايوير' + E + r'(\s*\(BioWare\))?')
    def rep(m):
        had_bracket = bool(m.group(1) or m.group(2))
        spelled_wrong = m.group(0).startswith('بايووير')
        first = _first(state, 'bioware')
        new = 'بايوير (BioWare)' if first else 'بايوير'
        if spelled_wrong or (first and not had_bracket) or (not first and had_bracket):
            out.append(f'«{m.group(0)}» -> «{new}» (glossary: BioWare)')
            return new
        return m.group(0)
    return pat.sub(rep, text)


def _ancestors(text, state, out):
    if not re.search(B + r'(و|ف)?أسلافنا' + E, text):
        return text
    out.append('«أسلافنا» -> «أسلاف الإنسان» with «حسب وصف الاستوديو» (glossary: Evolution as a game\'s theme)')
    parts = re.split(r'(?<=[.!؟?])\s+', text)
    for i, p in enumerate(parts):
        if re.search(B + r'(و|ف)?أسلافنا' + E, p):
            p = re.sub(B + r'(و|ف)?أسلافنا' + E, lambda m: (m.group(1) or '') + 'أسلاف الإنسان', p)
            if 'حسب وصف الاستوديو' not in p:
                m = re.search(r'[.!؟?]$', p)
                p = (p[:-1] + '، حسب وصف الاستوديو' + p[-1]) if m else p + '، حسب وصف الاستوديو'
            parts[i] = p
    return ' '.join(parts) if len(parts) > 1 else parts[0]


def _bare_arrives(text, state, out):
    # «تصل اللعبة في 2027» -> «ستصدر اللعبة في 2027»; «تصل إلى» + a platform is the allowed form and is left alone
    pat = re.compile(B + r'(و)?تصل' + E + r'(?=(?:\s+(?!إلى' + E + r')\S+){0,4}?\s+(?:في|خلال|يوم)\s+(?:' + MONTHS + r'))')
    def rep(m):
        out.append(f'«{m.group(0)}» -> «{(m.group(1) or "")}ستصدر» (glossary: Release verbs)')
        return (m.group(1) or '') + 'ستصدر'
    return pat.sub(rep, text)


def _wuxia(text, state, out):
    pat = re.compile(r'(?<!\()' + B + r'ووشيا' + E + r'(?!\s*\()')
    def rep(m):
        out.append('«ووشيا» -> «فنون القتال الصينية (Wuxia)» (glossary: Wuxia)')
        return 'فنون القتال الصينية (Wuxia)'
    return pat.sub(rep, text)


def _countdown(text, state, out):
    pat = re.compile(B + r'(و)?(يتبقى|تتبقى|يتبقّى|تتبقّى)' + E)
    def rep(m):
        out.append(f'«{m.group(0)}» -> «{(m.group(1) or "")}باقي» (glossary: Countdown)')
        return (m.group(1) or '') + 'باقي'
    return pat.sub(rep, text)


RULES = (_black_friday, _physical, _pokemon, _bioware, _ancestors, _bare_arrives, _wuxia, _countdown)
NO_ROW = {'آلهة': 'no glossary row for "gods" (12 Dec 2026): left as written, reported'}


def apply(text, state=None):
    if not isinstance(text, str) or not text:
        return text, []
    state = state if state is not None else {}
    out = []
    for r in RULES:
        text = r(text, state, out)
    return text, out


def flags(text):
    if not isinstance(text, str):
        return []
    return [f'«{w}»: {why}' for w, why in NO_ROW.items() if re.search(B + r'(ال)?' + w + E, text)]
