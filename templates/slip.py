"""Story slip to Reel, no model in the step (adv-20261117-server-news-line-editor-model, Phase 1; Mohammad 17 Nov 2026).

The editor (one hourly Claude task) writes one small slip per story in dxb-queue desk/slips/<id>.json. The server turns
it into a story file and a job by itself: the footage resolver picks the game's official video, the shots are left to
the server ("auto"), the lines are cut from the spoken paragraph in order, the credit covers every footage shot, the
layout is the plain news one (template trailer), and the gates run in auto-fix mode on the render. Names and house rules
are checked mechanically; anything unknown is flagged on the result, never guessed. A slip that cannot be built is
marked failed with the reason. Nothing here posts.

Slip (JSON):
  id            story id, YYYY-MM-DD-<slug> (also the story file name)
  name          optional job and Reel name (default: the id without its date)
  label         the ladder chip: جديد, رسمي, تقرير, تسريب, شائعة, متوفر الآن, تأجيل, السعر, تحديث, نظرة أولى
  sources       [{"role": "primary"|"outlet", "name", "url"}, ...]; رسمي and جديد need a primary
  first_report  where and when the story was first reported (text with a time)
  credit        the on-screen source in Arabic, as names-ar has it: «نينتندو (Nintendo)»
  footage       steam:<appid>, or the game's Nintendo US store, IGN video or playstation.com game page
  headline      on-screen headline (two short lines at most; «\n» sets the break)
  spoken        the story as one paragraph of 2 to 3 Arabic sentences; the lines are cut from it, in order
  instagram     the caption (ends on the hashtag line «#ألعاب #أخبار_الألعاب» plus two tags)
  x, threads    the short texts (no hashtags; Threads ends on its source line)
  tier          0 to 3 (games-news-editor tiers); expires: ISO time after which the slip is not built
  optional: kind (formats.NEWS_MAP kind), theme, game, companies, genre, angle {"why_now", "what_it_means_here"} (needed
            for تقرير and تسريب), date ("17 Nov 2026"), footage_pick (index into the resolver's list), sound ("bed" with
            "bed_reason" when the trailer has no usable sound)

    python3 templates/slip.py check <slip.json>                             problems and flags, no network
    python3 templates/slip.py grammar-sha <slip.json>                       the texts_sha for grammar_review (19 Nov)
    python3 templates/slip.py grammar-stamp <slip.json> --by <reviewer> [--fields hook,x] [--edits n]
                                         record the review per line, with the reviewed wording (6 Dec 2026)
    python3 templates/slip.py grammar-diff <slip.json>                      the lines changed since the review
    python3 templates/slip.py build <slip.json> [--lane live|test] [--result r.json] [--no-resolve]
"""
import datetime as dt
import functools
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import certainty as CT   # noqa: E402  how sure the news is, apart from its label (25 Dec 2026)

LABELS = ('جديد', 'رسمي', 'تقرير', 'تسريب', 'شائعة', 'متوفر الآن', 'تأجيل', 'السعر', 'تحديث', 'نظرة أولى', 'دليل',
          'التقييمات')   # التقييمات: a review roundup on the reviewscores template (2 Dec 2026)
MORE_LABELS = ('موعد الإصدار', 'أرقام', 'حوار', 'فعالية', 'في مثل هذا اليوم', 'رأي')   # with certainty.py on (25 Dec 2026)
# دليل (25 Nov 2026, the evergreen bank): an evergreen piece. Its job carries post_kind evergreen, so the server step never
# schedules it on its own; it goes to Publer as a draft labelled kind:evergreen for a stalled news lane.
NEEDS_PRIMARY = ('جديد', 'رسمي', 'متوفر الآن', 'تأجيل', 'السعر', 'تحديث', 'دليل', 'التقييمات')
REPORT_LABELS = ('تقرير', 'تسريب')
KIND_OF_LABEL = {'متوفر الآن': 'launch', 'تأجيل': 'delay', 'السعر': 'price', 'تحديث': 'update', 'نظرة أولى': 'reveal',
                 'دليل': 'reveal', 'التقييمات': 'reviews', 'موعد الإصدار': 'date', 'أرقام': 'numbers', 'حوار': 'interview',
                 'فعالية': 'event', 'في مثل هذا اليوم': 'retro', 'رأي': 'opinion'}
REVIEW_CARD_SECS = {'scores': 4.6, 'verdict': 4.4, 'totals': 4.2}   # reviewscores cards on the slip lane (2 Dec 2026)
REQUIRED = ('id', 'label', 'sources', 'first_report', 'credit', 'footage', 'headline', 'spoken', 'instagram', 'x',
            'threads', 'tier', 'expires')
GRAMMAR_FIELDS = ('headline', 'spoken', 'credit', 'instagram', 'x', 'threads')   # the texts the grammar stage reviews
# Split by platform (Mohammad, 24 Nov 2026): x and threads are the quick post's texts (the image card on X and Threads);
# reel_x and reel_threads are the Reel's own X and Threads posts, two hours or more later, a different first line that
# leads with what the video shows. Without them the Reel goes to Instagram only. Reviewed by the grammar stage when present.
OPTIONAL_TEXTS = ('reel_x', 'reel_threads', 'hook', 'hook_short')   # hook: the opening card's large line (3 Dec 2026);
# hook_short: its shorter form when the hook does not fit two lines (5 Dec 2026)


def grammar_sha(slip):
    """The hash of the texts the arabic-grammar-review stage passed (Burning Sword case, Mohammad 19 Nov 2026): the
    slip records it as grammar_review.texts_sha after the required edits are applied; any later change to a text
    needs the stage again."""
    import hashlib
    fields = GRAMMAR_FIELDS + tuple(k for k in OPTIONAL_TEXTS if slip.get(k))   # optional texts join only when present
    blob = json.dumps({k: str(slip.get(k) or '') for k in fields}, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(blob.encode('utf-8')).hexdigest()[:16]


def _fsha(text):
    import hashlib
    return hashlib.sha256(str(text or '').encode('utf-8')).hexdigest()[:12]


def grammar_fields(slip):
    return GRAMMAR_FIELDS + tuple(k for k in OPTIONAL_TEXTS if slip.get(k))


def grammar_stamp(slip, by='arabic-grammar-review', fields=None, edits=0, at=None):
    """Record the review (Mohammad, 6 Dec 2026: a line changed after the review goes back to the reviewer for that line
    only). Each reviewed field keeps its hash and its reviewed wording, so a later change to one line needs only that
    line reviewed again, and the reviewed wording can stand in when the reviewer cannot be reached. Returns the slip."""
    g = dict(slip.get('grammar_review') or {})
    fs = list(fields or grammar_fields(slip))
    per, texts = dict(g.get('fields') or {}), dict(g.get('texts') or {})
    for f in fs:
        per[f] = _fsha(slip.get(f))
        texts[f] = str(slip.get(f) or '')
    g.update({'by': by, 'at': at or dt.datetime.now(UTC).strftime('%Y-%m-%dT%H:%M:%SZ'),
              'required_edits': int(g.get('required_edits') or 0) + int(edits or 0), 'fields': per, 'texts': texts})
    slip['grammar_review'] = g
    g['texts_sha'] = grammar_sha(slip)
    return slip


def grammar_diff(slip):
    """The fields whose text changed since the review: [(field, reviewed wording or None, current text)]."""
    g = slip.get('grammar_review') or {}
    per, texts = g.get('fields') or {}, g.get('texts') or {}
    out = []
    for f in grammar_fields(slip):
        if f in per:
            if per[f] != _fsha(slip.get(f)):
                out.append((f, texts.get(f), str(slip.get(f) or '')))
        elif g.get('texts_sha') and g.get('texts_sha') != grammar_sha(slip):
            out.append((f, None, str(slip.get(f) or '')))     # an old stamp (texts_sha only): cannot tell which line
    return out


def grammar_fix(slip):
    """Autofix, never a stop (Mohammad, 6 Dec 2026): a line changed after the review and not stamped again is set back
    to its reviewed wording, and the slip builds. Returns (slip, [notes]). A line with no reviewed wording on record
    (a stamp from before 6 Dec) builds as written, with a note."""
    import copy
    s, notes = copy.deepcopy(slip), []
    for f, before, now in grammar_diff(s):
        if before is not None:
            s[f] = before
            notes.append(f'grammar: {f} changed after the review and was not stamped again: the reviewed wording is used '
                         f'(send {f} alone to the reviewer and run slip.py grammar-stamp --fields {f})')
        else:
            notes.append(f'grammar: {f} may have changed after an old stamp with no reviewed wording on record; built as '
                         'written (stamp with slip.py grammar-stamp from now on)')
    return s, notes


def server_grammar(slip):
    """The grammar stage on the server (Mohammad, 9 Dec 2026: Production 2's unattended runs could not stamp, so the
    server refused every slip). A slip with no grammar_review gets the stage here, never a refusal: with
    ANTHROPIC_API_KEY on the runner, the model review under the arabic-grammar-review rules (templates/servergrammar.py),
    its required edits applied; without it, the mechanical house pass (autofix: Latin-first lines, digits, dashes,
    hashtags) and a stamp by "server-mechanical" with a note that the model review did not run. Returns (slip, notes)."""
    g = slip.get('grammar_review')
    if isinstance(g, dict) and (g.get('texts_sha') or g.get('fields')):
        return slip, []
    import copy
    s, notes = copy.deepcopy(slip), []
    try:
        import servergrammar as SGR
        s, edits, by, why = SGR.review(s)
    except Exception as e:                      # noqa: BLE001  never a stop
        edits, by, why = 0, 'server-mechanical', f'model review failed: {type(e).__name__}: {str(e)[:120]}'
    if by == 'server-mechanical':
        s, fixed = autofix(s)
        edits += len(fixed)
    s = grammar_stamp(s, by=by, edits=edits)
    s['grammar_review']['note'] = why
    notes.append(f'grammar: stamped on the server by {by} ({edits} edit(s)); {why}')
    return s, notes


def grammar_problem(slip):
    """None when the slip carries a grammar review, else the refusal. A review that no longer matches a changed line is
    not a refusal any more (grammar_fix sets the reviewed wording back; 6 Dec 2026)."""
    g = slip.get('grammar_review')
    how = ('run the arabic-grammar-review stage on headline, spoken (the lines are cut from it), credit, instagram, x '
           'and threads, apply every required edit to the slip, then python3 templates/slip.py grammar-stamp <slip> '
           '--by <reviewer> [--edits n]')
    if not isinstance(g, dict) or not (g.get('texts_sha') or g.get('fields')):
        return 'grammar_review missing: ' + how
    return None


ID = re.compile(r'^20\d\d-\d\d-\d\d-[a-z0-9][a-z0-9-]{2,100}$')
NAME = re.compile(r'^[a-z0-9][a-z0-9-]{2,120}$')
ARABIC = re.compile('[؀-ۿ]')
ARABIC_INDIC = re.compile('[٠-٩۰-۹]')
BRACKET = re.compile('((?:[\u0621-\u064A\u0640\u064B-\u0652]+[ \\-]){0,3}[\u0621-\u064A\u0640\u064B-\u0652]+)\\s*\\(([A-Za-z][^()]{1,60})\\)')
NAME_LEAD = ('و', 'شركة', 'استوديو', 'موقع', 'حسب', 'لموقع', 'منصة', 'ناشر', 'الناشر', 'المطور', 'مطور', 'صحيفة', 'مجلة')
NO_BREAK_AFTER = {'في', 'على', 'من', 'إلى', 'عن', 'مع', 'بعد', 'قبل', 'حتى', 'منذ', 'عبر', 'دون', 'بين', 'حول', 'لدى',
                  'عند', 'أو', 'و', 'ثم', 'التي', 'الذي', 'هما', 'هي', 'هو', 'لا', 'لم', 'لن', 'قد', 'أن', 'إن', 'كل',
                  'بعض', 'بسعر', 'بمستوى', 'نحو'}
HASHTAGS_HEAD = '#ألعاب #أخبار_الألعاب'
HOOK_SECS = 3.8          # line 1 enters after textrules.HEAD_CLEAR (3.3 s) once the 0.4 s crossfade is taken off
MIN_SECS = 3.0
BEAT_CHARS = 58          # one beat: two visual lines at most
LINE_CHARS = 30          # one visual line at 54 px, conservatively (Dubai Bold; the server's font check decides)
LINE_SIZE = 54
MAX_BEATS = 12           # every beat of the spoken paragraph is on screen (21 Nov: Circana's lines stopped at 7)
PIECE_MAX = 2.8          # a beat's shot: trailers' clean stretches run about 2.6 to 3.3 s between cuts (Black Mesa, 17 Nov),
PIECE_MIN = 2.2          # so a beat longer than that spans two or three shots and its line runs across them
XFADE = 0.4              # each shot change takes this much off the line's time on screen


def pieces(total):
    """Shot lengths for one beat that needs `total` seconds on screen: as few as keep every shot within PIECE_MAX,
    each change paying its crossfade."""
    k = 1
    while (total + XFADE * (k - 1)) / k > PIECE_MAX:
        k += 1
    each = max(PIECE_MIN, (total + XFADE * (k - 1)) / k)
    return [round(each, 2)] * k
IG_MAX, TH_MAX = 2200, 500
UTC = dt.timezone.utc


def _t(s):
    try:
        x = dt.datetime.fromisoformat(str(s).replace('Z', '+00:00'))
        return x if x.tzinfo else x.replace(tzinfo=UTC)
    except (TypeError, ValueError):
        return None


def _name(slip):
    return slip.get('name') or re.sub(r'^20\d\d-\d\d-\d\d-', '', slip.get('id') or '')


# ---------------------------------------------------------------------------------------------------------- names
def _names_table():
    """{latin lower: arabic} from newsroom/names-ar.md and the glossary rows written «Arabic (Latin)»."""
    table = {}
    for p in (os.path.join(ROOT, 'newsroom', 'names-ar.md'), os.path.join(ROOT, 'arabic', 'house-glossary.md')):
        try:
            text = open(p, encoding='utf-8').read()
        except OSError:
            continue
        for row in text.splitlines():
            if not row.startswith('|'):
                continue
            cells = [c.strip() for c in row.strip('|').split('|')]
            if len(cells) >= 2 and re.search('[A-Za-z]', cells[0]) and ARABIC.search(cells[1]):
                latin = re.sub(r'\s*\(.*?\)\s*', ' ', cells[0]).strip().lower()
                table.setdefault(latin, cells[1])
        for ar, la in BRACKET.findall(text):
            table.setdefault(la.strip().lower(), ar.strip())
    return table


def name_flags(slip, table=None):
    """Every «Arabic (Latin)» pair in the slip's Arabic texts against names-ar and the glossary: an unknown Latin name, or
    an Arabic form other than the listed one, is a flag for the ticket (never a guess, never a refusal)."""
    table = _names_table() if table is None else table
    flags, seen = [], set()
    for field in ('credit', 'headline', 'spoken', 'instagram', 'x', 'threads'):
        for ar, la in BRACKET.findall(str(slip.get(field) or '')):
            words = ar.split()
            while len(words) > 1 and words[0] in NAME_LEAD:   # «حسب ميغا كريت (Mega Crit)»: the name is after the lead
                words = words[1:]
            ar = ' '.join(words)
            key = la.strip().lower()
            if key in seen:
                continue
            seen.add(key)
            known = table.get(key)
            if known is None:
                flags.append(f'name not in names-ar: «{ar.strip()} ({la.strip()})» ({field}); add it there as Proposed')
            elif ar.strip().split()[-1] not in known and known.split()[0] not in ar:
                flags.append(f'name form: «{ar.strip()} ({la.strip()})» ({field}); names-ar has «{known}»')
    return flags


# ---------------------------------------------------------------------------------------------------------- rules
def _paragraphs(text):
    return [p.strip() for p in str(text or '').split('\n') if p.strip()]


def autofix(slip):
    """The slip's texts fixed where a machine can fix them, never refused (Mohammad, 25 Nov 2026, after the 24 to 25 Nov
    outage): an em dash becomes «، », Arabic-Indic digits become Western, a % or + sign that flips is spelt out or dropped
    (textrules._fix_text), a paragraph or headline line that opens on a Latin word is rewrapped or gets its Arabic word
    first (textrules.arabic_first), hashtags leave the X and Threads texts. Returns (slip, [what changed])."""
    import copy
    import textrules as TR
    s, out = copy.deepcopy(slip), []
    try:                                            # station C, text fit (Weekend rollout Block 1, 11 Dec 2026): off in
        import textfit as TF                        # ops/cadence.json "stations" until its replay passes
        if TF.enabled():
            s2, tw = TF.fit_slip(s)
            out += [k for k in ('headline', 'spoken', 'hook_short') if s2.get(k) != s.get(k)]
            s = s2
    except Exception:                               # noqa: BLE001  a station never stops a slip
        pass
    names = [n for n in (s.get('game'), s.get('game_short'), _short(s.get('game'))) if n]
    for field in ('credit', 'headline', 'spoken', 'instagram', 'x', 'threads', 'reel_x', 'reel_threads'):
        t = s.get(field)
        if not isinstance(t, str) or not t:
            continue
        new = re.sub(r'\s*—\s*', '، ', t)
        new = new.translate(str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789'))
        if field in ('headline', 'spoken'):
            new, _ = TR._fix_text(new)
        if field in ('x', 'threads', 'reel_x', 'reel_threads'):
            new = re.sub(r'\s*#\S+', '', new).strip()
        sep = '\n'
        paras = new.split(sep)
        for i, p in enumerate(paras):
            if not p.strip() or (field == 'instagram' and p.lstrip().startswith('#')):
                continue
            fixed, w = TR.arabic_first(p, names)
            paras[i] = fixed
        new = sep.join(paras)
        if field == 'headline':
            new, _ = TR.shorten_headline(new, names)
        if new != t:
            s[field] = new
            out.append(field)
    return s, out


def problems(slip, now=None, reviewed=None):
    """Refusals: a slip with any of these is marked failed, with the reasons. `reviewed` is the slip as the editor wrote
    it, before autofix: the grammar review's texts_sha is checked against that text (25 Nov 2026)."""
    now = now or dt.datetime.now(UTC)
    import textrules as TR
    out = []
    missing = [k for k in REQUIRED if slip.get(k) in (None, '', [])]
    if missing:
        out.append('missing: ' + ', '.join(missing))
    gp = grammar_problem(reviewed or slip)          # Burning Sword case, 19 Nov 2026: a hard stop
    if gp:
        out.append(gp)
    # an unknown name is never a refusal (names rule correction, 21 Nov 2026): textrules.fix writes it in Latin letters
    # and lists it in the job's names_to_review; name_flags still reports it on the result
    sid = str(slip.get('id') or '')
    if sid and not ID.match(sid):
        out.append(f'id {sid!r}: YYYY-MM-DD-<slug>, lower case')
    if slip.get('name') and not NAME.match(slip['name']):
        out.append('name: lower case letters, digits and dashes')
    label = slip.get('label')
    labels = LABELS + (MORE_LABELS if CT.on() else ())
    if label and label not in labels:
        out.append(f'label {label!r}: one of {"، ".join(labels)} (عاجل is the breaking lane, not a slip)')
    srcs = slip.get('sources') or []
    if not isinstance(srcs, list) or any(not isinstance(s, dict) or not str(s.get('url', '')).startswith('http') for s in srcs):
        out.append('sources: a list of {"role", "name", "url"} with http links')
    elif CT.on() and CT.stated(slip) in ('confirmed', 'breaking') and not any(s.get('role') == 'primary' for s in srcs):
        out.append(f'certainty {CT.stated(slip)}: needs a source with "role": "primary" (or "reported" and name the outlet)')
    elif label in NEEDS_PRIMARY and not any(s.get('role') == 'primary' for s in srcs) and \
            not (CT.on() and label in CT.FACT_LABELS and label != 'جديد' and CT.unsure(slip, {})):
        out.append(f'label {label}: needs a source with "role": "primary" (or label it تقرير and name the outlet)')
    if CT.on():
        if slip.get('certainty') and not CT.stated(slip):
            out.append(f'certainty {slip["certainty"]!r}: one of {", ".join(CT.VALUES)}')
        bad = CT.label_problem(label, slip)
        if bad:
            out.append(bad)
    if label in REPORT_LABELS or (CT.on() and label in CT.FACT_LABELS and isinstance(srcs, list) and CT.unsure(slip, {})):
        a = slip.get('angle') if isinstance(slip.get('angle'), dict) else {}
        for k in ('why_now', 'what_it_means_here'):
            if len(str(a.get(k) or '').split()) < 8:
                out.append(f'angle.{k}: at least 8 words for a {label} (what the claim usually means, the precedent, '
                           'what is not confirmed)')
    exp = _t(slip.get('expires'))
    if slip.get('expires') and not exp:
        out.append('expires: an ISO time')
    elif exp and exp <= now:
        out.append(f'expired at {slip["expires"]}')
    try:
        tier = int(slip.get('tier'))
        if tier not in (0, 1, 2, 3):
            raise ValueError
    except (TypeError, ValueError):
        if slip.get('tier') is not None:
            out.append('tier: 0, 1, 2 or 3')
    for field in ('credit', 'headline', 'spoken', 'instagram', 'x', 'threads'):
        text = str(slip.get(field) or '')
        if '—' in text:
            out.append(f'{field}: an em dash (house rule: none)')
        if ARABIC_INDIC.search(text):
            out.append(f'{field}: Arabic-Indic digits (house rule: Western digits)')
        hw = []
        TR.house_words(field, text, hw, slip)
        out += [f"{field}: «{f['text']}»: {f['fix']}" for f in hw]
        if field in ('headline', 'spoken') and re.search(r'[+%](?=[»"\s.،]|$)', text):
            out.append(f'{field}: a + or % sign flips to the far side in right-to-left text; spell it out '
                       '(New Game Plus, «بالمئة») (Dawnwalker test, 17 Nov)')
        for i, p in enumerate(_paragraphs(text) if field != 'headline' else str(text).split('\n')):
            if field == 'instagram' and p.startswith('#'):
                continue
            if not ARABIC.match(p.lstrip('«"“‏( ')):
                out.append(f'{field}: paragraph {i + 1} starts with {p[:20]!r}; every paragraph starts with an Arabic word')
    for field in ('x', 'threads'):
        if '#' in str(slip.get(field) or ''):
            out.append(f'{field}: no hashtags on X and Threads')
    ig = str(slip.get('instagram') or '')
    if ig:
        last = _paragraphs(ig)[-1] if _paragraphs(ig) else ''
        if not last.startswith(HASHTAGS_HEAD):
            out.append(f'instagram: the last line starts with «{HASHTAGS_HEAD}» plus two tags')
        elif len(last.split()) != 4:
            out.append(f'instagram: the hashtag line has {len(last.split())} tags (exactly 4)')
        if len(ig) > IG_MAX:
            out.append(f'instagram: {len(ig)} characters (at most {IG_MAX})')
    if len(str(slip.get('threads') or '')) > TH_MAX:
        out.append(f'threads: {len(slip["threads"])} characters (at most {TH_MAX})')
    if slip.get('credit') and not str(slip['credit']).startswith(('المصدر', 'لقطات')):
        pass                                        # the builder prefixes «المصدر:»
    if slip.get('sound') == 'bed' and len(str(slip.get('bed_reason') or '').split()) < 6:
        out.append('sound bed: "bed_reason" names the trailers checked and why their sound is unusable')
    return out


# ---------------------------------------------------------------------------------------------------------- lines
def _split_at(words, limit, right_max=None):
    """Index to cut a word list so the first part stays under `limit` characters, at a clause comma where possible, and
    so the second part opens on an Arabic word (a visual line never opens on a Latin name or a digit)."""
    best, best_score = None, None
    total = len(' '.join(words))
    for i in range(1, len(words)):
        left = ' '.join(words[:i])
        comma = words[i - 1].endswith('،')
        if len(left) > limit + (12 if comma else 0):   # a clause comma may run a little long: it reads better
            break
        if not ARABIC.match(words[i]) or words[i - 1].rstrip('،') in NO_BREAK_AFTER:
            continue
        score = abs(len(left) - total / 2) - (25 if comma else 0)
        if right_max and total - len(left) - 1 > right_max:
            score += 100                               # the second visual line would run out of the safe zone
        if not comma and re.match(r'^[\d.,%]+$', words[i - 1]):
            score += 15                                # a number stays with the word it counts where it can (DRG, 17
                                                       # Nov: a ban left only «ويصل» alone, a 35-character second line)
        if best_score is None or score < best_score:
            best, best_score = i, score
    return best


def _wrap(text):
    """One beat as one or two visual lines."""
    if len(text) <= LINE_CHARS:
        return text
    words = text.split()
    i = _split_at(words, max(LINE_CHARS, len(text) - LINE_CHARS), right_max=LINE_CHARS + 3)
    if i is None:
        return text
    return ' '.join(words[:i]) + '\n' + ' '.join(words[i:])


def _words(text):
    return [w for w in re.findall(r'[\w\u0600-\u06FF]+', str(text or '')) if len(w) > 2]


def story_sentences(spoken, headline=None):
    """The spoken sentences; the first one is left out when it only restates the headline (reel-check 5: the lines open
    the story, they do not repeat the headline), as long as another sentence remains."""
    import textrules as TR
    sents = [s.strip() for s in TR.spoken_sentences(spoken) if s.strip()]
    head = set(_words(headline))
    if headline and len(sents) > 1 and head and len(head & set(_words(sents[0]))) >= 0.7 * len(head):
        sents = sents[1:]
    return sents


def fits(beat):
    """Both visual lines of a beat inside LINE_CHARS (a few over is left to the server's font check)."""
    return all(len(v) <= LINE_CHARS + 3 for v in _wrap(beat).split('\n'))


def beats(spoken, headline=None):
    """The spoken paragraph cut into beats, in order, every word kept: sentences, then halves at a clause comma or the
    middle until each beat fits two visual lines."""
    out = []
    for s in story_sentences(spoken, headline):
        stack = [s.strip()]
        while stack:
            b = stack.pop(0)
            if len(b) <= BEAT_CHARS and fits(b):
                out.append(b)
                continue
            words = b.split()
            i = _split_at(words, BEAT_CHARS)
            if i is None:
                out.append(b)                       # left to the text check, which names it
                continue
            stack[:0] = [' '.join(words[:i]), ' '.join(words[i:])]
    return out


# ---------------------------------------------------------------------------------------------------------- build
def pick_footage(cands, index=None):
    ok = [c for c in cands if c.get('decode_clean') is not False and c.get('job')]
    if index is not None:
        if not (0 <= int(index) < len(cands)):
            raise ValueError(f'footage_pick {index}: the resolver gave {len(cands)} videos')
        return cands[int(index)]
    if not ok:
        raise ValueError('no decode-clean official video from the footage source')
    return ok[0]


def _switch(name, default=True):
    """A switch in ops/cadence.json; missing means the default."""
    try:
        v = json.load(open(os.path.join(ROOT, 'ops', 'cadence.json'), encoding='utf-8')).get(name)
    except (OSError, ValueError, NameError):
        try:
            v = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'ops',
                                            'cadence.json'), encoding='utf-8')).get(name)
        except (OSError, ValueError):
            return default
    return default if v is None else bool(v)


class _AgeStills(Exception):
    """The age lane chose a stills Reel: the footage resolver is skipped (13 Dec 2026)."""


def first_seen(sid, root=None):
    """When the server first saw the slip (newsroom/slipwatch.json), for the age lane: a story first seen after its 24
    hours is not picked up. None when the slip was never seen (it is being seen now)."""
    try:
        st = json.load(open(os.path.join(root or ROOT, 'newsroom', 'slipwatch.json'), encoding='utf-8'))
        st = st.get('slips', st) if isinstance(st, dict) else {}
        return (st.get(sid) or {}).get('first_seen')
    except (OSError, ValueError, AttributeError):
        return None


def stills_fallback(slip, name, n=5):
    """Order of 10 Dec 2026, item 12 (switch "slip_stills_fallback"): when the footage source has no decode-clean
    official video (Twin Peaks, Ananta), the slip builds on the source's official stills instead of failing. Steam: the
    app's library hero (as key art) and its screenshots; a store or IGN page: its og:image. [] when nothing is found."""
    import urllib.request
    src = str(slip.get('footage') or '').strip()
    ua = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) Chrome/124 Safari/537.36'}
    def get(u, t=30):
        with urllib.request.urlopen(urllib.request.Request(u, headers=ua), timeout=t) as r:
            return r.read()
    out = []
    m = re.fullmatch(r'steam:(\d+)', src) or re.search(r'store\.steampowered\.com/app/(\d+)', src)
    try:
        if m:
            app = m.group(1)
            d = json.loads(get(f'https://store.steampowered.com/api/appdetails?appids={app}'))[app].get('data') or {}
            hero = f'https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/{app}/library_hero.jpg'
            try:
                get(hero, 15)
                out.append({'file': f'{name}-keyart.jpg', 'url': hero, 'kind': 'keyart', 'subject': True})
            except Exception:                       # noqa: BLE001  no hero art on this app
                pass
            for i, sc in enumerate((d.get('screenshots') or [])[:n]):
                out.append({'file': f'{name}-still-{i + 1}.jpg', 'url': sc['path_full'].split('?')[0]})
        elif src.startswith('https://'):
            html = get(src).decode('utf-8', 'replace')
            og = re.search(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)', html)
            if og:
                out.append({'file': f'{name}-keyart' + (os.path.splitext(og.group(1).split('?')[0])[1] or '.jpg'),
                            'url': og.group(1), 'kind': 'keyart', 'subject': True})
    except Exception:                               # noqa: BLE001  nothing found is the caller's failure, as before
        return []
    return out


def quick_only(res, slip, root, why):
    """The story goes out as a quick post with its official image (X and Threads), never dropped (exact game rule, 11 Dec
    2026; no drop without a hard stop, 13 Dec 2026): the story file is written with quick_only, no job, no Reel."""
    sdir = os.path.join(root, 'newsroom', 'stories')
    os.makedirs(sdir, exist_ok=True)
    spath = os.path.join(sdir, slip['id'] + '.json')
    story = story_file(slip, why)
    story.update(quick_only=True, quick_only_reason=why)
    if os.path.exists(spath):
        old = json.load(open(spath, encoding='utf-8'))
        old.update({k: v for k, v in story.items() if k not in ('status',) and v not in (None, '', [])})
        story = old
    json.dump(story, open(spath, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    res['flags'].append('warning: ' + why)
    res.update(state='quick_only', quick_only=True, quick_only_reason=why, story=os.path.relpath(spath, root))
    return res


def stills_job(job, foot, stills):
    """The job's footage shots moved onto the stills, in turn, the same shot count and lengths, so the lines keep
    their spans; our bed under them."""
    files = [x['file'] for x in stills]
    k = 0
    for sh in job.get('shots') or []:
        if sh and sh[0] == foot['file']:
            sh[0] = files[k % len(files)]
            sh[1] = None
            while len(sh) < 4:
                sh.append(None)
            sh[3] = 0.5
            k += 1
    job['footage'] = [x for x in (job.get('footage') or []) if x.get('file') != foot['file']] + stills
    job['track'] = 'bed'
    job['bed_reason'] = 'stills only: the footage source has no decode-clean official video'
    job['stills_reason'] = {'why': 'no_footage', 'tried': [str(job.get('footage_source') or '')]}
    job.pop('sfx_ok', None)
    return job


def theme_for(slip):
    if slip.get('theme'):
        return slip['theme']
    try:
        import looks
        prev = looks.last(2)
        avoid = {e.get('theme') for e in prev} if len(prev) == 2 and prev[0].get('theme') == prev[1].get('theme') else set()
        return looks.rested('theme', prev, avoid | {'crimson'}) or 'cold'
    except Exception:
        return 'cold'


def story_file(slip, footage_note):
    return {
        'id': slip['id'], 'title': slip.get('title') or slip['headline'].replace('\n', ' '), 'status': 'building',
        'lane': 'digital-lounge', 'game': slip.get('game'), 'game_key': __import__('gamekey').key(slip.get('game')),
        'companies': slip.get('companies') or [],
        'subject_person': ({k: v for k, v in (shape(slip).get('person') or {}).items() if k in ('name', 'role')} or None)
                          if shape(slip)['class'] == 'person' else (False if slip.get('subject_person') is False else None), 'genre': slip.get('genre') or [], 'kind_news': slip.get('kind') or KIND_OF_LABEL.get(slip['label'], 'reveal'),
        **({'certainty': CT.stated(slip)} if CT.on() and CT.stated(slip) else {}),
        'label': slip['label'], 'chip': slip['label'], 'template': shape(slip)['template'], 'sources': slip['sources'],
        'first_report': slip['first_report'],
        'source_type': 'primary' if any(s.get('role') == 'primary' for s in slip['sources']) else 'secondary',
        'footage': footage_note, 'beat': slip.get('beat') or 'news',
        'angle': slip.get('angle') or None, 'spoken': slip['spoken'],
        'texts': dict({'instagram': slip['instagram'], 'x': slip['x'], 'threads': slip['threads']},
                      **{k: slip[k] for k in OPTIONAL_TEXTS if slip.get(k)}),
        'slip': {'tier': slip['tier'], 'expires': slip['expires'], 'built_at': dt.datetime.now(UTC).strftime('%Y-%m-%dT%H:%M:%SZ')},
        'made_by': made_by(slip),
    }


def made_by(slip):
    """Which lane wrote the slip: "p1" only when it says so (its "by" field, or a note opening on p1), else "p2", the
    posting lane, which writes nearly every slip; the Reel takes the Publer label "p2" (Mohammad, 9 Dec 2026)."""
    by = str(slip.get('by') or '').strip().lower()
    if by:
        return 'p1' if by.startswith('p1') or 'production 1' in by else 'p2'
    return 'p1' if re.match(r'\s*p1\b', str(slip.get('note') or ''), re.I) else 'p2'
    return 'p2' if re.match(r'\s*p2\b', str(slip.get('note') or ''), re.I) else 'p1'


HOSTS = {'rockstargames': 'Rockstar Games', 'playstation.com': 'PlayStation', 'nintendo.com': 'Nintendo',
         'xbox.com': 'Xbox', 'ea.com': 'Electronic Arts', 'ubisoft': 'Ubisoft', 'square-enix': 'Square Enix',
         'bandainamco': 'Bandai Namco', 'capcom': 'Capcom'}
FOOT_CLAUSE = re.compile(r'[،,]?\s*\n?\s*(?:و?(?:ال)?لقطات)\b.*$', re.S)


@functools.lru_cache(maxsize=64)
def steam_publisher(appid):
    """The publisher Steam lists for an app (store API, read only); None when it cannot be read."""
    try:
        import urllib.request
        u = f'https://store.steampowered.com/api/appdetails?appids={int(appid)}&filters=basic'
        d = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=20))
        pubs = (d.get(str(int(appid)), {}).get('data') or {}).get('publishers') or []
        return pubs[0] if pubs else None
    except Exception:                               # noqa: BLE001
        return None


def footage_owner(slip, foot):
    """Who the footage actually used belongs to, in Latin: the Steam app's publisher, the official host of a URL, the
    library note, else the slip's first company."""
    if foot.get('steam'):
        p = steam_publisher(foot['steam'])
        if p:
            return p
    url = str(foot.get('url') or '') + ' ' + str(foot.get('note') or '') + ' ' + str(foot.get('repo') or '')
    for host, owner in HOSTS.items():
        if host in url.lower():
            if owner == 'PlayStation' and slip.get('companies'):   # a game trailer on playstation.com is the publisher's
                return slip['companies'][0]
            return owner
    if 'rockstar' in url.lower():
        return 'Rockstar Games'
    return (slip.get('companies') or [None])[0]


def arabic_name(latin, table=None):
    """names-ar's Arabic for a company, trying shorter forms ("Bandai Namco Entertainment" -> "Bandai Namco")."""
    table = _names_table() if table is None else table
    words = str(latin or '').split()
    for n in range(len(words), 0, -1):
        ar = table.get(' '.join(words[:n]).lower())
        if ar:
            return ar, ' '.join(words[:n])
    return None, latin


def footage_credit(slip, foot, table=None):
    """The on-screen credit names the footage actually used (Mohammad, 20 Nov 2026: the Ace Combat 8 credit said
    «صفحة اللعبة على Steam» over Bandai Namco's trailer). The slip's credit keeps its news source; any footage clause
    in it is replaced by the footage's owner: «المصدر: <outlet>،\nولقطات من <owner>», or «المصدر: <owner>» alone."""
    raw = str(slip.get('credit') or '').strip()
    news = FOOT_CLAUSE.sub('', raw).strip().rstrip('،,: ')
    news = re.sub(r'^المصدر\s*:?\s*', '', news).strip()
    owner = footage_owner(slip, foot)
    if not owner:                                   # nothing known about the footage: the slip's own words stand
        return raw if raw.startswith(('المصدر', 'لقطات')) else f'المصدر: {raw}'
    ar, lat = arabic_name(owner, table)
    who = f'{ar} ({lat})' if ar else owner
    game = str(slip.get('game') or '').strip().lower()
    if ar and game and (lat.lower() in game or game in lat.lower()):
        # The owner's name is the story's game or platform (10 Dec 2026, Xbox console story on Xbox Game Studios
        # footage): never in Arabic letters, the Latin alone (names-ar rule, textrules.arabic_game_name).
        who = lat
    if news and ar and ar in news:                  # the outlet is the footage's owner: one name is enough
        return f'المصدر: {news}'
    return f'المصدر: {news}،\nولقطات من {who}' if news else f'المصدر: {who}'


def _first(v):
    """A list given for a one-value field takes its first entry (10 Dec 2026)."""
    if isinstance(v, (list, tuple)):
        return next((str(x) for x in v if x), None)
    return v


def _short(game):
    """The game's name before its subtitle ("Clair Obscur: Expedition 33" -> "Clair Obscur"), for the headline rule
    (19 Nov) when the slip gives no game_short (audit 21 Nov 2026, item 5, cause 2); None when there is no subtitle."""
    g = str(game or '').strip()
    return g.split(':')[0].strip() if ':' in g and len(g.split(':')[0].strip()) >= 3 else None


CARD_SECS = 4.2           # the figure card on the numbers template: the count-up (0.9 s) and the read
PERSON_SECS = 3.5         # the people template's photo window is open on frame 0 beside the headline, then steps aside


def shape(slip):
    """The story kind, template and skin the server picks for this slip (audit 21 Nov 2026, items 1 and 3)."""
    import storykind as SK
    skin, skin_why = SK.skin_for(slip.get('genre'), slip.get('game'), slip.get('kind'), slip.get('label'))
    if slip.get('review_scores'):                # a review roundup: the reviewscores template (2 Dec 2026)
        return {'class': 'reviews', 'template': 'reviewscores', 'skin': skin, 'skin_why': skin_why,
                'why': 'the slip carries review scores (adv-20261104-review-scores-template, on the slip lane 2 Dec 2026)'}
    cls, why = SK.classify(slip)
    out = {'class': cls, 'template': SK.TEMPLATE_OF[cls], 'why': why, 'skin': skin, 'skin_why': skin_why}
    if cls == 'numbers':
        out['figure'] = SK.figure(slip)
        if not out['figure'] or not out['figure'].get('value'):
            out.update({'class': 'trailer', 'template': 'trailer', 'why': why + '; no figure read, so trailer'})
    if cls == 'person':
        out['person'] = SK.person(slip)
        if not out['person']:
            out.update({'class': 'trailer', 'template': 'trailer', 'why': why + '; no person read, so trailer'})
    return out


def split_role(name, role):
    """(name, role) with a role word that leads the name moved to the role (Mohammad, 23 Nov 2026: «الممثل ستيف ماكوين»
    was the whole plate). A «Arabic (Latin)» pair keeps only the person's own words; the words before it join the role
    («رئيسة الهيئة لارا الخطيب (Lara Al-Khatib)» -> «Lara Al-Khatib», «رئيسة الهيئة»)."""
    import storykind as SK
    n, r = ' '.join(str(name or '').split()), str(role or '').strip()
    m = re.search(r'(.*?)\s*\(([A-Za-z][^()]{1,60})\)\s*$', n)
    if m:
        la = m.group(2).strip()
        words = m.group(1).split()
        k = max(1, min(len(words), len(la.split())))
        lead = ' '.join(words[:-k])
        if lead:
            r = (lead + (' ' + r if r and r not in lead else '')).strip()
        return SK._plate_name(' '.join(words[-k:]), la), r
    for w in sorted(SK.ROLES, key=len, reverse=True):
        if n.startswith(w + ' ') and len(n.split()) > len(w.split()):
            rest = n[len(w):].strip()
            return rest, (w + (' ' + r if r else '')).strip()
    return n, r


def review_problems(slip):
    """What a review-roundup slip must carry (the reviewscores template): the aggregator pages, 4 to 6 outlets each with
    its score as printed and the review date, and a high and a low verdict with the reviewer and short quotes (15 words
    at most in Arabic, the original wording kept in "en")."""
    rs = slip.get('review_scores')
    if not rs:
        return []
    out = []
    if not rs.get('mc') or not rs.get('oc'):
        out.append('review_scores: "mc" (Metacritic slug) and "oc" (OpenCritic "<id>/<slug>") are required; the build '
                   'reads the totals from both pages (never typed by hand)')
    sp = rs.get('spread') or []
    if not 4 <= len(sp) <= 6:
        out.append(f'review_scores.spread: 4 to 6 outlets ({len(sp)} given)')
    for r in sp:
        if not (r.get('outlet') and r.get('score') and r.get('date')):
            out.append(f"review_scores.spread row {r.get('outlet')}: outlet, score as printed and date are required")
    for side in ('high', 'low'):
        v = rs.get(side)
        if not v:
            out.append(f'review_scores.{side}: a verdict card (outlet, reviewer, score, positive, negative) is required')
            continue
        for k in ('outlet', 'reviewer', 'score'):
            if not v.get(k):
                out.append(f'review_scores.{side}.{k} is required')
        for q in ('positive', 'negative'):
            qq = v.get(q) or {}
            if not qq.get('ar'):
                out.append(f'review_scores.{side}.{q}.ar is required (a faithful excerpt, 15 words at most)')
            elif len(qq['ar'].split()) > 15:
                out.append(f'review_scores.{side}.{q}.ar is {len(qq["ar"].split())} words (15 at most)')
            if qq and not qq.get('en') and not v.get('arabic_source'):
                out.append(f'review_scores.{side}.{q}.en: keep the original wording for the translation check')
    return out


def review_cards(slip, name, totals):
    """(gfx cards, the job's review_scores block, flags) for a review roundup: the spread, the high and the low verdict,
    and the totals read from Metacritic and OpenCritic by the build (none when the read failed: the card is left out)."""
    rs = slip['review_scores']
    flags = []
    gfx = [{'file': f'{name}-rs-gfx-spread.png', 'kind': 'scores', 'title': rs.get('title') or 'تقييمات المواقع',
            'rows': [{'outlet': r['outlet'], 'score': r['score'], 'date': r['date']} for r in rs['spread']]}]
    verdicts = []
    for side, note in (('high', 'أعلى تقييم حتى الآن'), ('low', 'أدنى تقييم حتى الآن')):
        v = rs[side]
        gfx.append({'file': f'{name}-rs-gfx-{side}.png', 'kind': 'verdict', 'outlet': v['outlet'],
                    'reviewer': v['reviewer'], 'score': v['score'], 'score_note': v.get('score_note') or note,
                    'positive': v['positive']['ar'], 'negative': v['negative']['ar']})
        verdicts.append({'outlet': v['outlet'], 'reviewer': v['reviewer'], 'score': v['score'],
                         'positive': v['positive'], 'negative': v['negative'],
                         **({'arabic_source': True} if v.get('arabic_source') else {})})
    block = {'mc': rs['mc'], 'oc': rs['oc'], 'spread': rs['spread'], 'verdicts': verdicts}
    if totals:
        mc, oc = totals.get('metacritic') or {}, totals.get('opencritic') or {}
        block.update(totals_read_at=totals['read_at'],
                     metacritic={'score': mc.get('score'), 'reviews': mc.get('reviews'), 'url': mc.get('url')},
                     opencritic={'average': oc.get('top_critic_average'), 'recommended': oc.get('percent_recommended'),
                                 'critics': oc.get('top_critic_reviews'), 'reviews': oc.get('reviews'), 'url': oc.get('url')})
        if mc.get('score') is not None and oc.get('top_critic_average') is not None:
            import reviewscores as RS
            day, hm = RS.dubai(totals['read_at'])
            gfx.append({'file': f'{name}-rs-gfx-totals.png', 'kind': 'totals',
                        'metacritic': {'score': mc['score'], 'reviews': mc.get('reviews')},
                        'opencritic': {'average': oc['top_critic_average'], 'recommended': oc.get('percent_recommended'),
                                       'critics': oc.get('top_critic_reviews')},
                        'read': f'حتى الساعة {hm} بتوقيت الإمارات\nيوم {day}'})
        else:
            flags.append('review totals: an aggregator has no score yet; the totals card is left out')
    else:
        flags.append('review totals: the Metacritic and OpenCritic read failed; the totals card is left out')
    return gfx, block, flags


def job_from(slip, foot, lane='live', theme=None, spare=()):
    """The job, ready for the render: the template the story kind picks (numbers, people, debate or trailer), the
    skin its genre picks, server-picked shots, lines cut from the spoken paragraph."""
    import textrules as TR
    name = _name(slip)
    f = foot['file']
    kind = shape(slip)
    import linecut as LC                          # full sentences or clauses, 3 to 6 lines (Mohammad, 23 Nov 2026)
    cut_lines, cut_probs = LC.cut(story_sentences(slip['spoken'], slip['headline']))
    bs = [t for t, _ in cut_lines]
    line_flags = [f'lines: {x}' for x in cut_probs]
    shots = [[f, 'auto', HOOK_SECS, None]]
    gfx = []
    if kind['class'] == 'numbers':              # the figure on its own card over the game's moving footage, after the hook
        fig = kind['figure']
        card = {'file': f'{name}-gfx-figure.png', 'kind': 'fact', 'value': fig['value']}
        if fig.get('label'):
            card['label'] = fig['label']
        if fig.get('note'):
            card['note'] = fig['note']
        gfx.append(card)
        shots.append([card['file'], 0.0, CARD_SECS, None])
    review_block = None
    if kind['class'] == 'reviews':              # the spread, the high and low verdicts, the totals, after the hook
        rg, review_block, rflags = review_cards(slip, name, slip.get('_review_totals'))
        gfx += rg
        line_flags += rflags
        for c in rg:
            shots.append([c['file'], 0.0, REVIEW_CARD_SECS[c['kind']], None])
    lines = []
    for b, size in cut_lines:                       # one line stays up across the shots its reading time needs
        a = len(shots)
        for secs in pieces(TR.read_secs(b.replace('\n', ' ')) + 0.8):
            shots.append([f, 'auto', secs, None])
        lines.append([a, len(shots) - 1, [[b, {'size': size}]]])
    if len(shots) < 4:                              # a short story still breathes: footage after the last line
        shots += [[f, 'auto', MIN_SECS, None] for _ in range(4 - len(shots))]
    credit = footage_credit(slip, foot)
    out_dir = 'cards/test' if lane == 'test' else f'cards/{dt.date.today():%Y-%m}'
    track = 'bed' if slip.get('sound') == 'bed' else [f, 0.0]
    job = {
        'name': name, 'story': slip['id'], 'footage_source': slip.get('footage'), 'kind_news': slip.get('kind') or KIND_OF_LABEL.get(slip['label'], 'reveal'),
        'story_class': kind['class'], 'story_class_why': kind['why'], 'skin_why': kind['skin_why'],
        'built_by': 'server-slip', 'render_lane': 'server',
        'out': f'{out_dir}/{name}-reel-v1.mp4',
        'split_fallback': 'ladder',               # sound ladder (21 Nov): split, music only, franchise theme, our bed
        'footage': [foot] + [x for x in spare if x.get('file') and x['file'] != f], 'shots': shots, 'lines': lines,
        'credits': [[0, len(shots) - 1, credit, {'size': 40, 'band': True}]],
        'spoken': slip['spoken'], 'headline': slip['headline'], 'label': slip['label'],
        **({'certainty': CT.stated(slip)} if CT.on() and CT.stated(slip) else {}),
        'game': slip.get('game'), 'game_short': _first(slip.get('game_short')) or _short(slip.get('game')),
        'game_key': __import__('gamekey').key(slip.get('game')), 'genre': slip.get('genre') or [],
        'texts': {k: slip.get(k) for k in ('instagram', 'x', 'threads') if slip.get(k)},
        'source': re.sub(r'^المصدر:\s*', '', credit).replace('\n', ' '), 'date': slip.get('date') or dt.date.today().strftime('%-d %b %Y'),
        'theme': theme or theme_for(slip), 'style': None, 'template': kind['template'], 'skin': kind['skin'], 'cut': False,
        'track': track, 'track_from_first_shot': track != 'bed',
        'angle': slip.get('angle') or None,
        **({'post_kind': 'evergreen'} if slip['label'] == 'دليل' else {}),
        'decision_log': {'source': 'server slip build (adv-20261117-server-news-line-editor-model Phase 1)',
                         'template': f"{kind['template']}: {kind['why']}", 'skin': f"{kind['skin']}: {kind['skin_why']}",
                         'footage': f'{foot.get("name") or f} from the resolver ({slip["footage"]})',
                         'shots': 'server-picked clean stretches in source order (autoshots)',
                         'music': 'the trailer\'s own sound from the first shot (sound ladder: split, music only, '
                                  'franchise theme, our bed)' if track != 'bed'
                                  else 'our bed: ' + str(slip.get('bed_reason'))},
        'reel_check': reel_check(slip, foot),
    }
    if slip.get('hook'):                          # the opening card's free hook sentence (Mohammad, 3 Dec 2026)
        job['opener_hook'] = slip['hook']
    if slip.get('hook_short'):                    # the cover's fallback, never a cut hook (Mohammad, 5 Dec 2026)
        job['hook_short'] = slip['hook_short']
    for k in ('hook_names', 'game_aliases', 'story_image', 'cover_subject', 'hook_first'):   # cover keys the server reads (9 Dec 2026)
        if slip.get(k):
            job[k] = slip[k]
    if isinstance(slip.get('platforms'), list) and slip['platforms']:   # platform chips (Mohammad, 4 Dec 2026): never guessed
        job['platforms'] = [str(p) for p in slip['platforms']][:8]
    if line_flags:
        job['line_flags'] = line_flags
    if gfx:
        job['gfx'] = gfx
        job['ground_footage'] = [f, 4.0, 60.0]   # the calmest stretch of the trailer behind the card, moving
    if review_block:
        job['review_scores'] = review_block
        job['label'] = 'التقييمات'
        job['kind_news'] = 'reviews'
    if kind['class'] == 'person':
        p = dict(kind['person'])
        photo = f'{name}-person.jpg'
        import people as PL                       # the people photo library (Mohammad, 22 Nov 2026, items 1 to 3)
        hit = PL.lookup(' '.join(str(x) for x in (p.get('latin'), p.get('name'), slip.get('spoken'),
                                                  slip.get('headline')) if x))
        if hit and (not p.get('latin') or p['name'] == p.get('role') or not p.get('name')):
            p['name'] = PL.plate_name(hit[1])     # the plate always carries the name, never the role alone
            if p.get('role') == p['name']:
                p['role'] = ''
        if not p.get('role') and p.get('name') and kind['person'].get('name') not in (None, '', p['name']):
            p['role'] = kind['person']['name']    # what the parser took for the name was the role phrase
        p['name'], p['role'] = split_role(p.get('name') or '', p.get('role') or '')
        lib = PL.photo_of(hit[1]) if hit and not p.get('photo') else None
        if not lib and not p.get('photo') and not hit and os.environ.get('DXB_PEOPLE_LOOKUP') != 'off':   # look them up now
            got = PL.resolve(p.get('name') or '', p.get('role') or '', latin=p.get('latin'))
            if got:                               # Wikidata's portrait on Commons, cropped, added to the library
                hit = got
                lib = PL.photo_of(got[1])
                job['people_added'] = [got[0]]
            else:                                 # Commons refused: the register entry waits for people-library.yml
                pend = [k for k, e in PL.load().items() if e.get('pending') and not e.get('photo')
                        and (p.get('name') in (e.get('aliases') or []) or (p.get('latin') or '') == e.get('name_latin'))]
                if pend:
                    job['people_added'] = pend[:1]
                    job['people_pending'] = pend[:1]
        if p.get('photo'):                        # the slip's official photo (press kit, the company's page)
            job['footage'].append({'file': photo, 'url': p['photo']})
            ps = {'name': p['name'], 'role': p.get('role') or '', 'photo_source': p['photo']}
        elif lib:                                 # the library's photo, with its credit from the rights register
            job['footage'].append({'file': photo, 'repo': lib[0]})
            p.setdefault('credit', lib[1])
            p.setdefault('focus', lib[2])
            ps = {'name': p['name'], 'role': p.get('role') or '', 'photo_source': hit[1].get('source_url')}
            job['person_library'] = hit[0]
        else:                                     # no photo: a name card on the plate, the footage running behind it;
            photo = None                          # the box is never filled with game footage (22 Nov 2026, item 2)
            ps = {'name': p['name'], 'role': p.get('role') or '', 'photo_source': None}
            job['person_photo'] = 'none'
            job['searched'] = ['people library (templates/assets/people.json): ' +
                               (f'{hit[0]} has no photo yet' if hit else 'not listed') + '; the slip carried no photo; '
                               'name card on the plate (22 Nov 2026)']
        opts = {'focus': list(p.get('focus') or (0.5, 0.4))}
        if p.get('credit'):
            opts['credit'] = p['credit']
        job['person'] = [[photo, p['name'], p.get('role') or '', 0.0, PERSON_SECS, opts]]
        job['subject_person'] = ps
    if track == 'bed':
        job['bed_reason'] = slip.get('bed_reason')
    if slip.get('rerender'):                        # a rebuilt slip after a director send-back names why (qc.py rerender)
        job['rerender'] = slip['rerender']
    if slip.get('subject_person') is False and not job.get('person'):   # a game's characters, not a person (11 Dec 2026)
        job['subject_person'] = False
    if lane == 'test':
        job['render_lane'] = 'hosted'
        job['lane_reason'] = 'Phase 1 test (no Publer upload, no ledgers)'
    return job


def reel_check(slip, foot):
    """What the server checked, with its evidence; the editor's review covers the rest at the ticket."""
    prim = next((s for s in slip['sources'] if s.get('role') == 'primary'), slip['sources'][0])
    return {
        'source read and first report noted': f'yes: {prim.get("name")} ({prim.get("url")}); first report: {slip["first_report"]}',
        'not already posted (ledger find)': 'yes: ledger.py find recorded in the story file at build',
        'angle before lines': 'yes: ' + ('angle in the slip' if slip.get('angle') else 'plain news; the spoken paragraph carries hook and payoff'),
        'one spoken paragraph, lines cut from it in order': 'yes: slip.beats() keeps every word in order; the text check confirms it',
        'names match names-ar': 'yes: slip.name_flags() run; flags listed on the result for the editor',
        'release verbs and house rules': 'yes: slip.problems() (Arabic first, no em dash, Western digits, hashtags only on Instagram)',
        'footage first, official': f'yes: {foot.get("job", foot).get("url") or "steam " + str(foot.get("steam"))} from the resolver, decode clean',
        'credit on every clip': 'yes: one credit over every shot',
        'sound': 'yes: trailer sound from the first shot, split per shot on the server' if slip.get('sound') != 'bed'
                 else 'yes: our bed, ' + str(slip.get('bed_reason')),
        'picture matches the lines': 'n/a: shots are picked by the server; the editor reviews the look frames at the ticket',
    }


SLIP_HARD = ('missing: ', 'id ', 'name: ', 'expired at', 'expires: ', 'grammar_review')   # cannot be built: no input, no path, out of date


def split_problems(probs):
    """Templates never refuse (adv-20261118-templates-never-refuse A): a slip stops only when it cannot be built
    (fields missing, a bad id or name, expired) or its text is bidi-broken (a paragraph or headline opening on a
    non-Arabic word, a flipping sign). Everything else is a flag on the result and the slip builds."""
    hard, soft = [], []
    for x in probs:
        if x.startswith(SLIP_HARD) or 'every paragraph starts with an Arabic word' in x or 'flips to the far side' in x:
            hard.append(x)
        else:
            soft.append(x)
    return hard, soft


TRAILER_WORDS = re.compile(r'(عرض(?:ًا)? (لعب|رسمي|جديد|الإطلاق|دعائي|القصة|الكشف|أول|سينمائي|اللعب)|العرض (الرسمي|الجديد|الأول|الدعائي|السينمائي)|تريلر|إعلان دعائي)')   # «عرض» alone is also a sale
APOLOGY = re.compile(r'(وليست من عرض|ليست من عرض|ليست من العرض|من عرض سابق|من عرض رسمي سابق|من عروض سابقة|من عروض رسمية سابقة)')


def trailer_news(slip):
    """True for a story whose news is a trailer or a gameplay video: "trailer_news" in the slip, else the headline names
    a trailer (عرض، العرض، تريلر)."""
    if 'trailer_news' in slip:
        return bool(slip['trailer_news'])
    return bool(TRAILER_WORDS.search(str(slip.get('headline') or '').replace('\n', ' ')))


def exact_footage(slip, r):
    """Footage resolves the exact game (Mohammad, 11 Dec 2026; templates/exactgame.py). The slip's Steam source and every
    Steam candidate (library entries included) must be the game itself: a store name equal to the game or an alias (a
    DLC story on its base game stays), and for a new-game story not out before the story date. Returns
    (candidates kept, notes, the source's rejection or None, new-game story)."""
    import exactgame as EG
    view = EG.slip_view(slip, KIND_OF_LABEL.get(slip.get('label'), 'reveal'))
    ng = EG.new_game_story(view)
    if not EG.enabled() or not slip.get('game'):
        return r.get('candidates') or [], [], None, ng
    game, al, on = slip['game'], EG.job_aliases(view), EG.story_date(view)
    def bad(app):
        return EG.app_problem(EG.app_info(app), game, al, ng, on)
    src = str(slip.get('footage') or '').strip()
    m = re.fullmatch(r'steam:(\d+)', src) or re.search(r'store\.steampowered\.com/app/(\d+)', src)
    rejected = bad(m.group(1)) if m else None
    notes, keep = [], []
    for c in r.get('candidates') or []:
        app = (c.get('job') or {}).get('steam')
        why = (rejected if m and str(app) == m.group(1) else bad(app)) if app else None
        if why:
            notes.append(f'footage: {c.get("name")} dropped: {why}')
        else:
            keep.append(c)
    if rejected:
        notes.insert(0, f'footage: the source {src} is not the game: {rejected}')
    return keep, notes, rejected, ng


def official_page(slip):
    """The first primary source's https page (for the new game's official stills), else None."""
    for x in slip.get('sources') or []:
        u = str(x.get('url') or '')
        if x.get('role') == 'primary' and u.startswith('https://') and not re.search(r'youtube\.com|youtu\.be|x\.com|twitter\.com', u):
            return u
    return None


def trailer_problem(slip):
    """Trailer news shows that trailer (Mohammad, 26 Oct and 6 Dec 2026). The caption never apologises for the footage:
    a text that says the shots are from an older trailer is refused; the story waits for the trailer, or goes out on
    the game's key art with motion ("footage_kind": "keyart")."""
    if not trailer_news(slip):
        return None
    for f in ('spoken', 'instagram', 'x', 'threads', 'reel_x', 'reel_threads', 'credit'):
        m = APOLOGY.search(str(slip.get(f) or ''))
        if m:
            return (f'trailer news: {f} says the footage is not the trailer («{m.group(0)}»). Trailer news shows that '
                    'trailer: fetch it, or the story waits, or it is built as a full job (not a slip) on the official key '
                    'art with motion; the caption never apologises for the footage')
    return None


def trailer_footage_problem(slip, cand):
    """Trailer news on a video whose name does not carry the story's own name (Hudson on the "DMon Hero Trailer") is
    stand-in footage: refused. Key art with motion is the way out ("footage_kind": "keyart")."""
    if not trailer_news(slip) or slip.get('footage_kind') == 'keyart':
        return None
    try:
        import publercheck as PC
        terms = PC.topic_terms(' '.join(str(slip.get(k) or '') for k in ('headline', 'hook', 'x')), slip.get('game'))
    except Exception:                               # noqa: BLE001
        return None
    nm = str(cand.get('name') or '').lower()
    if terms and not any(t in nm for t in terms):
        return (f'trailer news: the footage found is «{cand.get("name")}», not the trailer the story is about '
                f'({", ".join(sorted(terms))}). Trailer news shows that trailer: an official copy (publisher, Steam, '
                'press site, the platform store), or the story waits, or it is built as a full job (not a slip) on the '
                'official key art with motion')
    return None



MONTHS_EN = {m: i + 1 for i, m in enumerate(('jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov',
                                                'dec'))}


def fill_age(slip):
    """The server fills what the slip's own words already say (Mohammad, 7 Dec 2026: Production 2's slips sat unbuilt for
    14 hours, one reason being a missing first_report_at). first_report_at: an ISO time in "first_report", else the
    earliest "HH:MMZ" there on the day it names (or the story id's day). first_report_search: "first_report" and the
    named sources, when that gives two places. Returns (slip, notes); never invents a time it cannot read."""
    slip, notes = dict(slip), []
    txt = str(slip.get('first_report') or '')
    if not _t(slip.get('first_report_at')) and txt:
        iso = None
        m = re.search(r'(\d{4}-\d{2}-\d{2})[T ](\d{1,2}:\d{2})', txt)
        if m:
            iso = f'{m.group(1)}T{m.group(2).zfill(5)}:00Z'
        else:
            times = re.findall(r'\b(\d{1,2}):(\d{2})\s*(?:Z|UTC|GMT)\b', txt)   # «07:35Z», «11:11 UTC» (9 Dec 2026)
            md = re.search(r'\b(\d{1,2})\s+([A-Za-z]{3})[a-z]*\.?\s+(\d{4})', txt)
            day = None
            if md and md.group(2).lower() in MONTHS_EN:
                day = dt.date(int(md.group(3)), MONTHS_EN[md.group(2).lower()], int(md.group(1)))
            else:
                mi = re.match(r'(\d{4})-(\d{2})-(\d{2})-', str(slip.get('id') or ''))
                if mi:
                    day = dt.date(int(mi.group(1)), int(mi.group(2)), int(mi.group(3)))
            if times and day:
                h, mnt = min((int(a), int(b)) for a, b in times)
                iso = f'{day.isoformat()}T{h:02d}:{mnt:02d}:00Z'
            elif day and md:                     # a date with no time (9 Dec 2026, Production 2's slips): the start of
                iso = f'{day.isoformat()}T00:00:00Z'   # that day, the earliest it can be, so the 24-hour rule errs early
                notes.append('first_report_at: no time in first_report, the start of its day is used')
        if iso:
            slip['first_report_at'] = iso
            notes.append(f'first_report_at filled by the server from first_report: {iso}')
    if len(slip.get('first_report_search') or []) < 2:
        cand = ([txt] if txt else []) + [' '.join(x for x in (str(s.get('name') or ''), str(s.get('url') or '')) if x)
                                         for s in slip.get('sources') or [] if isinstance(s, dict)]
        cand = [c for c in dict.fromkeys(cand) if c]
        if len(cand) >= 2:
            slip['first_report_search'] = cand[:6]
            notes.append('first_report_search filled by the server from first_report and the sources')
    if slip.get('subject_person') and not slip.get('person'):   # the people template reads "person" (7 Dec 2026)
        sp = slip['subject_person']
        if isinstance(sp, dict) and sp.get('name'):
            slip['person'] = {k: v for k, v in (('name', sp.get('name')), ('role', sp.get('role')),
                                                 ('photo', sp.get('photo') or sp.get('photo_source'))) if v}
            notes.append('person taken from subject_person')
    return slip, notes


def date_station(slip, now=None):
    """Station E, date and deadline (Mohammad, 11 Dec 2026; templates/station_date.py), on only with ops/cadence.json
    "stations": {"date": true}: first_report_at from the first report anywhere, never a relay's or our own read time
    (it only moves earlier), "deadline" 24 h from it and "big", with the station record. Returns (slip, notes); never a
    stop, an error leaves the slip as it came."""
    try:
        import stations as ST_
        if not ST_.enabled('date'):
            return slip, []
        import station_date as SD_
        before = slip.get('first_report_at')
        slip, e = SD_.door(slip, now or dt.datetime.now(UTC))
        note = ['date station: %s%s' % (e['result'], (': ' + e['what']) if e.get('what') else '')]
        if slip.get('first_report_at') != before:
            note.append(f'first_report_at moved to {slip.get("first_report_at")} (was {before}): never a relay\'s time')
        return slip, note
    except Exception as e:                          # noqa: BLE001
        return slip, [f'date station not run: {type(e).__name__}: {e}']


def age_problem(slip, now=None):
    """A story is dated from its first report anywhere, not from the outlet that relayed it (Mohammad, 6 Dec 2026: the
    103-year-old Tekken 8 entrant was reported in Japan on 27 Nov; we posted on 3 Dec from IGN's rewrite). The slip
    carries "first_report_at" (ISO) and "first_report_search" (where it looked: the publisher, the Japanese, Korean or
    Chinese press, the event's own account). Older than 24 hours with nothing new ("update": {"new": ...}): dropped."""
    now = now or dt.datetime.now(UTC)
    at = _t(slip.get('first_report_at'))
    if not at:
        return ('first_report_at missing: the ISO time of the first report anywhere (not the relay), and '
                '"first_report_search": [where you looked]')
    if len(slip.get('first_report_search') or []) < 2:
        return 'first_report_search: at least two places searched for an earlier report (the original language press included)'
    upd = slip.get('update')
    upd = upd.get('new') if isinstance(upd, dict) else upd
    if now - at > dt.timedelta(hours=24) and len(str(upd or '').split()) < 4:
        return (f'first reported {slip["first_report_at"]}, {(now - at).total_seconds() / 3600:.0f} h ago: older than 24 h '
                'with nothing new; drop it, or "update": {"new": "<what is new since then>"}')
    return None


def person_problem(slip):
    """A story about a person shows the person (Mohammad, 6 Dec 2026). The slip lane builds it on the people template:
    the slip's photo, the people library or a Commons portrait, else a name card with the places searched (7 Dec 2026:
    the lane no longer refuses a person story). Refused only when the story reads as a person story but no person can be
    read from it: then the one missing field is named."""
    try:
        import buildgate as BG
        if BG.person_story({'headline': slip.get('headline'), 'hook': slip.get('hook'), 'spoken': slip.get('spoken'),
                            'kind_news': slip.get('kind')}, {'subject_person': slip.get('subject_person')}):
            if shape(slip).get('class') == 'person':
                return None
            return ('a person story but no person read: add "person": {"name": "<Arabic name (Latin)>", "role": "<role>", '
                    '"photo": "<official photo URL, optional>"} and "kind": "people"')
    except Exception:                               # noqa: BLE001
        return None
    return None


def build(slip, lane='live', resolve=True, root=ROOT, now=None):
    """Writes the story file and the job; returns the result {state, problems, flags, job, story, footage}."""
    res = {'id': slip.get('id'), 'state': 'failed', 'problems': [], 'flags': [], 'at': dt.datetime.now(UTC).strftime('%Y-%m-%dT%H:%M:%SZ')}
    slip, snotes = server_grammar(slip)             # no review on the slip: the server runs the stage (9 Dec 2026)
    slip, gnotes = grammar_fix(slip)                # a line changed after the review: its reviewed wording (6 Dec 2026)
    gnotes = snotes + gnotes
    slip, anotes = fill_age(slip)                   # what the slip's own words say, filled by the server (7 Dec 2026)
    gnotes = gnotes + anotes
    slip, dnote = date_station(slip, now)           # station E at the door (behind "stations": {"date"}, 11 Dec 2026)
    gnotes = gnotes + dnote
    reviewed = slip                                 # the grammar review read this text
    slip, fixed_fields = autofix(slip)              # fixed, never refused (25 Nov 2026)
    hard, soft = split_problems(problems(slip, now, reviewed=reviewed))
    if fixed_fields:
        res['flags'].append('slip texts fixed mechanically: ' + ', '.join(fixed_fields))
    res['flags'] += gnotes
    res['problems'] = hard + review_problems(slip)
    if res['problems']:
        return res
    res['flags'] = res['flags'] + name_flags(slip) + [f'warning: {x}' for x in soft]
    hk, gm = str(slip.get('hook') or ''), [str(slip.get(k) or '').lower() for k in ('game', 'game_short')]
    if hk and any(gm) and not any(g and g in hk.lower() for g in gm):   # the card shows the hook as supplied (3 Dec 2026)
        res['flags'].append('warning: the hook does not name the game; the opening card shows it exactly as written')
    name = _name(slip)
    # Publer is the source of truth (Mohammad, 23 Nov 2026), checked by game and topic, never by story name (Overwatch
    # Hudson, 6 Dec 2026: one Reel posted at 10:51 and 13:00 Dubai under two story names). A live slip needs the session's
    # passing gate row (publercheck.py gate <id> --stage build, on a fresh connector read of the scheduled posts and the
    # last 2 days of published ones), and the repository's logs plus that read's snapshot are checked again here. A story
    # already live is never built for a second post; the same game and topic stops unless "update": {"new": "..."}.
    if lane == 'live':
        import publercheck as PC
        upd = slip.get('update') or ({'new': slip['repeat_ok']} if slip.get('repeat_ok') else None)
        why = PC.require(slip.get('id'), 'build', now)
        # no session row: the server writes it (9 Dec 2026); a slip that now declares an update is gated again, not held
        # to an earlier stop row (10 Dec 2026: Cyberpunk and GT7 kept failing on their first stop after update.new)
        if why and ('missing' in why or 'older than' in why or (upd and 'skip it' in why)):
            act, line = PC.server_gate(slip.get('id'), slip.get('game'), slip.get('instagram') or slip.get('x') or '',
                                       update=upd, now=now)
            res['flags'].append(line)
            why = PC.require(slip.get('id'), 'build', now)
        if why:
            res['problems'].append(why)
            return res
        try:
            logs = PC.from_logs(now) + PC.snapshot_posts(now)
            same = [p for p in logs if p.get('story') == slip.get('id')]
            posts = [p for p in logs if p.get('story') != slip.get('id')]
            act, line = PC.verdict(slip.get('id'), name, slip.get('game'), slip.get('instagram') or slip.get('x') or '',
                                   posts, update=upd)
            if same and same[0].get('state') == 'published':
                act, line = 'offer', f'already live ({same[0]["at"]}): offer the rebuild on the desk board; it posts only on Mohammad\'s word'
            if act in ('stop', 'offer'):
                res['problems'].append(line.replace('publer check', 'already in Publer') + ' (note it on the board)')
                return res
            if act == 'update':
                res['flags'].append(line)
        except Exception as e:                      # noqa: BLE001  the check never breaks the lane
            res['flags'].append(f'publer check not run: {type(e).__name__}: {e}')
    age = None
    if lane == 'live':                              # dated from the first report anywhere (Mohammad, 6 Dec 2026)
        import agelane as AL
        ap = age_problem(slip, now)
        if AL.on() and slip.get('first_report_at') and len(slip.get('first_report_search') or []) >= 2:
            # age picks the line, never the end (Mohammad, 13 Dec 2026): stills at 6 h left, the tray at 3, quick at 1
            age = AL.lane(slip['first_report_at'], now or dt.datetime.now(UTC), seen=first_seen(slip.get('id')))
            if age['lane'] == 'not_picked_up':
                res['problems'].append(ap or age['reason'])
                return res
            if age['reason']:
                res['flags'].append('age: ' + age['reason'])
            res['age_lane'] = age['lane']
            if age['lane'] == 'quick':
                q = AL.to_quick(slip, age['reason'], now or dt.datetime.now(UTC), root=root, run=resolve)
                res.update(state='quick_only', quick_only=True, quick_only_reason=age['reason'],
                           story=os.path.relpath(os.path.join(root, 'newsroom', 'stories', slip['id'] + '.json'), root),
                           quick_image=q['image'])
                return res
            if age['lane'] == 'tray':
                img = AL.to_tray(slip, age['reason'], now or dt.datetime.now(UTC), root=root,
                                 image=None if resolve else '')
                res.update(state='tray', tray=True, tray_reason=age['reason'], quick_image=img,
                           story=os.path.relpath(os.path.join(root, 'newsroom', 'stories', slip['id'] + '.json'), root))
                return res
        elif ap:
            res['problems'].append(ap)
            return res
    pp = person_problem(slip)                       # people stories show the person: a full job, not a slip (6 Dec 2026)
    if pp:
        res['problems'].append(pp)
        return res
    tp = trailer_problem(slip)                      # trailer news shows that trailer (26 Oct 2026; Hudson, 6 Dec 2026)
    if tp:
        res['problems'].append(tp)
        return res
    stills = None
    if resolve and age and age['lane'] == 'stills':  # 6 h left, no render started: a stills Reel (13 Dec 2026)
        import agelane as AL
        stills, _src = AL.official_stills(slip)
        if len(stills) < 2:                         # one picture is not a Reel (assets station, unchanged): quick
            stills = []
        if not stills:
            q = AL.to_quick(slip, AL.MOVE['quick'] + ': fewer than two official stills for a stills Reel (' + age['reason'] + ')',
                            now or dt.datetime.now(UTC), root=root)
            res.update(state='quick_only', quick_only=True, quick_only_reason=q['row']['note'], quick_image=q['image'],
                       story=os.path.relpath(os.path.join(root, 'newsroom', 'stories', slip['id'] + '.json'), root))
            return res
        res['flags'].append(f'age: built on {len(stills)} official stills ({age["reason"]})')
    if resolve:
        try:
            import footage as FT
            if stills:                              # the age lane chose stills: the resolver is not asked
                raise _AgeStills('age lane: stills')
            r = FT.resolve(slip['footage'], name=name, max_n=3, game=slip.get('game'))   # the game's library first
        except _AgeStills:
            r = {'candidates': []}
        except (Exception, SystemExit) as e:        # no drop without a hard stop (Mohammad, 13 Dec 2026, item 1: the
            page = official_page(slip)              # Xbox survey slip pointed at a console page and ended here): the
            stills = []                             # story's official stills, then a quick post, never a failed slip
            for src in dict.fromkeys(x for x in (page, str(slip.get('footage') or '')) if x):
                stills = stills_fallback(dict(slip, footage=src), name)
                if stills:
                    break
            if not stills:
                return quick_only(res, slip, root, f'quick only: the footage source {slip["footage"]} gave nothing '
                                  f'({type(e).__name__}: {e}) and no official stills were found')
            res['flags'].append(f'footage: the resolver stopped on {slip["footage"]} ({type(e).__name__}: {e}); built '
                                f'on {len(stills)} official stills instead (no drop without a hard stop, 13 Dec 2026)')
            r = {'candidates': []}
        cands, egnotes, rejected, newgame = exact_footage(slip, r)   # the exact game, never the series (11 Dec 2026)
        res['flags'] += egnotes
        c = {'job': dict(stills[0]), 'name': 'stills'} if stills else None
        if not cands and egnotes and not stills:               # the ladder: the reveal trailer, the new game's stills, quick post only
            import exactgame as EG
            view = EG.slip_view(slip, KIND_OF_LABEL.get(slip.get('label'), 'reveal'))
            app = EG.steam_search(slip.get('game'), EG.job_aliases(view), newgame, EG.story_date(view))
            if app and str(app) not in str(slip.get('footage')):
                try:
                    r = FT.resolve(f'steam:{app}', name=name, max_n=3, game=None)
                    cands = [x for x in r.get('candidates') or [] if not x.get('library')]
                    res['flags'].append(f'footage: the game\'s own Steam app {app}: {len(cands)} video(s)')
                except Exception as e:          # noqa: BLE001
                    res['flags'].append(f'footage: Steam app {app} not read: {type(e).__name__}: {e}')
            if not cands:
                page = official_page(slip)
                stills = stills_fallback(dict(slip, footage=page), name) if page else []
                if stills:
                    res['flags'].append(f'footage: built on {len(stills)} official stills of the story\'s primary page '
                                        f'({page}), never the series\' older footage (exact game rule, 11 Dec 2026)')
                    c = {'job': dict(stills[0]), 'name': 'stills'}
                else:                           # quick post only: the story file is written, no job, no Reel
                    why = ('quick only: no footage or official stills of the game itself (' + '; '.join(egnotes) +
                           '); the Reel is never built on another game\'s footage (exact game rule, 11 Dec 2026)')
                    return quick_only(res, slip, root, why)
        pick = slip.get('footage_pick')
        if cands and cands[0].get('library') and pick is not None:   # the library wins over a page pick (20 Nov 2026)
            res['flags'].append(f'footage_pick {pick} ignored: the footage library has {cands[0].get("name")} for this game')
            pick = None
        try:
            c = c or pick_footage(cands, pick)
        except ValueError as e:
            src = dict(slip, footage=official_page(slip) or '') if rejected else slip   # never the rejected app's stills
            stills = stills_fallback(src, name) if _switch('slip_stills_fallback') and 'no decode-clean' in str(e) else []
            if not stills:
                res['problems'].append(f'footage: {e} ({slip["footage"]}; {r.get("error") or str(len(cands)) + " found"})')
                return res
            res['flags'].append(f'footage: {e} ({slip["footage"]}); built on {len(stills)} official stills instead '
                                f'(order of 10 Dec 2026, item 12)')
            c = {'job': dict(stills[0]), 'name': 'stills'}
        foot = dict(c['job'])
        tf = None if stills else trailer_footage_problem(slip, c)
        if tf:
            res['problems'].append(tf)
            return res
        # the resolver's other clean videos ride along: autoshots takes from them once the first runs out of clean
        # stretches (Black Mesa, 17 Nov: 15 shots asked of a trailer with 15 clean stretches)
        spare = [] if stills else [dict(x['job']) for x in cands if x is not c and x.get('job') and x.get('decode_clean') is not False]
        res['footage'] = {k: c.get(k) for k in ('name', 'width', 'height', 'fps', 'mbps', 'rows', 'duration', 'decode_clean')}
        if c.get('mbps') and c.get('height') and c['height'] < 1080:
            res['flags'].append(f'footage {c["width"]}x{c["height"]}: under 1080p, the quality gate may ask for the showcase layout')
    else:
        foot = {'file': f'{name}-trailer.mp4', 'url': 'https://example.invalid/test.mp4'}
        spare = []
    if slip.get('review_scores') and resolve:     # the totals from the aggregators' own pages, at build time
        try:
            import reviewscores as RS
            import tempfile
            out = os.path.join(tempfile.mkdtemp(prefix='reviews-'), 'totals.json')
            slip = dict(slip, _review_totals=RS.fetch(slip['review_scores']['mc'], slip['review_scores']['oc'],
                                                      fresh=True, out=out))
            t = slip['_review_totals']
            res['flags'].append(f"review totals read {t['read_at']}: Metacritic {t['metacritic'].get('score')} "
                                f"({t['metacritic'].get('reviews')} reviews), OpenCritic top critic "
                                f"{t['opencritic'].get('top_critic_average')}")
        except Exception as e:                    # noqa: BLE001  the Reel still builds, without the totals card
            res['flags'].append(f'review totals not read: {type(e).__name__}: {e}')
    job = job_from(slip, foot, lane, spare=spare)
    if resolve and stills:
        job = stills_job(job, foot, stills)
    tf_rec = None
    try:                                            # station C, text fit, before the mechanical fixes (11 Dec 2026)
        import textfit as TF
        if TF.enabled():
            tf_rec = TF.fit_job(job)
            if tf_rec['result'] != 'pass':
                res['flags'].append(f"text fit: {tf_rec['result']}: {tf_rec['what']}")
    except Exception as e:                          # noqa: BLE001  a station never stops a slip
        res['flags'].append(f'text fit station skipped: {type(e).__name__}: {e}')
    import textrules as TR
    job, fixed = TR.fix(job)                        # the same mechanical fixes the render applies (glued prefix, signs)
    if fixed:
        res['flags'].append('text fixed mechanically: ' + '; '.join(f"{c['where']}: {c['what']}" for c in fixed))
    if job.get('names_to_review'):                  # for a proper Arabic form later (names rule correction, 21 Nov 2026)
        res['names_to_review'] = job['names_to_review']
    story = story_file(slip, f'Official video from the resolver ({slip["footage"]}): {foot.get("url") or foot.get("steam")}')
    sdir = os.path.join(root, 'newsroom', 'stories')
    jdir = os.path.join(root, 'jobs', 'test' if lane == 'test' else 'live')
    os.makedirs(sdir, exist_ok=True)
    os.makedirs(jdir, exist_ok=True)
    spath = os.path.join(sdir, slip['id'] + '.json')
    if os.path.exists(spath):                       # an existing story keeps its own record; the slip adds to it
        old = json.load(open(spath, encoding='utf-8'))
        old.update({k: v for k, v in story.items() if k not in ('status',) and v not in (None, '', [])})
        story = old
    if tf_rec:                                      # the station's record on the story file too (A1)
        import stations as ST_
        ST_.stamp(story, 'text_fit', tf_rec['result'], tf_rec['what'])
    if isinstance((slip.get('stations') or {}).get('date'), dict):   # station E: first report, deadline, Big (A1)
        import station_date as SD_
        SD_.story_stamp(story, slip)
    if age and age['lane'] == 'stills':             # the age lane's move, on the station status (13 Dec 2026)
        import stations as ST_
        ST_.stamp(story, 'date', 'fallback', age['reason'])
        story['age_lane'] = 'stills'
    json.dump(story, open(spath, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    jpath = os.path.join(jdir, name + '.json')
    json.dump(job, open(jpath, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    import softgate as SG_
    hard = [f for f in TR.hard(TR.check(job)) if SG_.text_hard(f)]
    res['flags'] += [f"warning: text: {f['where']}: {f.get('fix') or f['rule']}" for f in TR.hard(TR.check(job))
                     if not SG_.text_hard(f)]
    if hard:
        res['problems'] += [f"text: {f['where']}: {f.get('fix') or f['rule']}" for f in hard]
    res.update(job=os.path.relpath(jpath, root), story=os.path.relpath(spath, root),
               state='failed' if res['problems'] else 'built', lines=len(job['lines']), shots=len(job['shots']))
    return res


def main(argv):
    if argv[:1] == ['grammar-stamp'] and len(argv) > 1:          # the reviewer records its review (6 Dec 2026)
        p = argv[1]
        sl = json.load(open(p, encoding='utf-8'))
        opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
        fs = [x for x in (opt('--fields') or '').split(',') if x] or None
        grammar_stamp(sl, opt('--by', 'arabic-grammar-review'), fs, int(opt('--edits', 0)))
        json.dump(sl, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('stamped: ' + ', '.join(fs or grammar_fields(sl)))
        return 0
    if argv[:1] == ['grammar-diff'] and len(argv) > 1:           # what goes back to the reviewer: changed lines only
        sl = json.load(open(argv[1], encoding='utf-8'))
        d = grammar_diff(sl)
        for f, before, now in d:
            print(f'{f}:\n  reviewed: {before!r}\n  now:      {now!r}')
        print('no line changed since the review' if not d else f'{len(d)} line(s) to review: ' + ', '.join(x[0] for x in d))
        return 0
    if len(argv) < 2 or argv[0] not in ('check', 'build', 'grammar-sha'):
        raise SystemExit(__doc__)
    slip = json.load(open(argv[1], encoding='utf-8'))
    if argv[0] == 'grammar-sha':
        print(grammar_sha(slip))
        return 0
    if argv[0] == 'check':
        fixed_slip, _fx = autofix(slip)
        p, fl = problems(fixed_slip, reviewed=slip), name_flags(slip)
        for x in p:
            print('REFUSED: ' + x)
        for x in fl:
            print('FLAG: ' + x)
        if not p:
            print('slip: ok; beats: ' + ' | '.join(beats(slip['spoken'], slip.get('headline'))))
        return 1 if p else 0
    lane = argv[argv.index('--lane') + 1] if '--lane' in argv else 'live'
    res = build(slip, lane, resolve='--no-resolve' not in argv)
    out = argv[argv.index('--result') + 1] if '--result' in argv else None
    if out:
        json.dump(res, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('SLIP_RESULT: ' + json.dumps(res, ensure_ascii=False))
    return 0 if res['state'] == 'built' else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
