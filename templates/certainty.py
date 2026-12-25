"""Colour says how sure the news is; the label word says what kind of news it is (Mohammad, 25 Dec 2026, card
adv-20261225-to-p1-hook-colour-by-label). Two separate signals, the same on every surface: Reel hook block and chip,
quick-post image, Story card, roundup cards.

job["certainty"] (slip, story or job; one of five):
    confirmed   azure       the company or another primary source says it
    reported    amber       a credible outlet says it, not confirmed
    unverified  periwinkle  a rumour or a leak
    ours        green       pieces we compile: guides, lists, weekly episodes, on this day, recaps
    breaking    crimson     confirmed, major, unscheduled; rare
Without the field it is derived (derive()). The label word is the most specific kind that fits (KIND_LABEL); رسمي, تقرير,
شائعة and تسريب are the label only when no kind fits. An outlet reporting a delay is «تأجيل» in amber.

One switch, ops/cadence.json "colour_by_certainty" (env COLOUR_BY_CERTAINTY=1/0 for tests): false puts back the colours and
label checks of before. Only the block, the chip and the quick-post rule take the colour: wave lines, credit rules and
the end card keep the theme. No imports from the other templates: the copy edit gate reads this file in a small checkout."""
import functools
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COLOUR = {'confirmed': (0x28, 0xB6, 0xF6), 'reported': (0xFF, 0xB5, 0x47), 'unverified': (0xA5, 0xA3, 0xFF),
          'ours': (0x3D, 0xDC, 0x97), 'breaking': (0xFF, 0x5A, 0x4E)}
VALUES = tuple(COLOUR)
UNSURE = ('reported', 'unverified')

#: The word that says how sure (a rung) and the value it stands for.
RUNG = {'رسمي': 'confirmed', 'جديد': 'confirmed', 'تقرير': 'reported', 'تسريب': 'unverified', 'شائعة': 'unverified',
        'عاجل': 'breaking'}
KIND_WORDS = ('متوفر الآن', 'موعد الإصدار', 'تأجيل', 'السعر', 'تحديث', 'نظرة أولى', 'أرقام', 'حوار', 'التقييمات', 'فعالية',
              'دليل', 'في مثل هذا اليوم', 'رأي')
LABELS = KIND_WORDS + tuple(RUNG)
OUR_LABELS = ('دليل', 'في مثل هذا اليوم')
OUR_KINDS = {'famitsu', 'weekly', 'recap', 'roundup', 'digest', 'guide', 'list', 'retro', 'anniversary', 'on_this_day',
             'leaving', 'evergreen'}
OUR_TEMPLATES = {'list', 'retro', 'famitsu', 'famitsu_weekly', 'sales_full'}
#: A kind label whose sources are outlets only is a report. An interview, reviews and opinion are their own source.
FACT_LABELS = ('متوفر الآن', 'موعد الإصدار', 'تأجيل', 'السعر', 'تحديث', 'نظرة أولى', 'أرقام', 'فعالية', 'جديد')

#: kind_news -> the label it takes. MUST: the seven kinds where رسمي and تقرير are refused.
KIND_LABEL = {}
for _w, _ks in {
        'متوفر الآن': 'launch release out_now', 'موعد الإصدار': 'date release_date', 'تأجيل': 'delay',
        'السعر': 'price deal', 'تحديث': 'update dlc expansion season patch',
        'نظرة أولى': 'first_look hands_on', 'أرقام': 'numbers sales results record records milestone players charts',
        'حوار': 'interview', 'التقييمات': 'reviews review scores reviewscores', 'فعالية': 'event',
        'دليل': 'guide', 'في مثل هذا اليوم': 'retro anniversary on_this_day', 'رأي': 'opinion'}.items():
    KIND_LABEL.update({k: _w for k in _ks.split()})
MUST = ('متوفر الآن', 'تأجيل', 'السعر', 'أرقام', 'حوار', 'التقييمات', 'تحديث')

NOW = None                     # the running Reel's certainty (settle()), for the layers that get a label and no job


def on():
    """The one switch. Only an explicit false undoes it (a checkout without ops/ follows the rule too)."""
    env = os.environ.get('COLOUR_BY_CERTAINTY')
    if env in ('0', '1'):
        return env == '1'
    try:
        with open(os.path.join(ROOT, 'ops', 'cadence.json'), encoding='utf-8') as f:
            return json.load(f).get('colour_by_certainty') is not False
    except (OSError, ValueError):
        return True


@functools.lru_cache(maxsize=64)
def _story(sid):
    try:
        with open(os.path.join(ROOT, 'newsroom', 'stories', f'{sid}.json'), encoding='utf-8') as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _kinds(*ds):
    return {str(d.get(k) or '').strip().lower() for d in ds for k in ('kind', 'kind_news', 'post_kind')} - {''}


def stated(job, story=None):
    """The value written in the job or its story file, or None."""
    for d in (job, story):
        v = str((d or {}).get('certainty') or '').strip().lower()
        if v in VALUES:
            return v
    return None


def derive(job, story=None):
    """The certainty of a job, slip or story: the written field, else read off the label, the kind and the sources."""
    job = job or {}
    if story is None and job.get('story') and isinstance(job['story'], str):
        story = _story(job['story'])
    story = story or {}
    v = stated(job, story)
    if v:
        return v
    label = str(job.get('label') or story.get('label') or '').strip()
    kinds = _kinds(job, story)
    if label == 'عاجل':
        return 'breaking'
    for w in (label, str(job.get('label_was') or '').strip()):      # label_was: a report the render relabelled «حوار»
        if RUNG.get(w) in UNSURE:
            return RUNG[w]
    if label in OUR_LABELS or kinds & OUR_KINDS or job.get('template') in OUR_TEMPLATES or job.get('bank'):
        return 'ours'
    if label in FACT_LABELS:
        roles = [s.get('role') for s in (job.get('sources') or story.get('sources') or []) if isinstance(s, dict)]
        if any(roles) and 'primary' not in roles:
            return 'reported'                    # never louder than the source
    return 'confirmed'


def settle(job):
    """Keep the running Reel's certainty for reel.head_layer. Called once per render, after the label is final."""
    global NOW
    NOW = derive(job) if on() and isinstance(job, dict) else None
    if NOW:
        print(f'certainty: {NOW} (label {job.get("label")}, {"written" if stated(job) else "derived"})', flush=True)
    return NOW


def colour(job, old=None, story=None):
    """The block and chip colour (RGB) of a job; `old` when the switch is off."""
    return COLOUR[derive(job, story)] if on() else old


def chip_colour(label, old=None):
    """The same for a layer that only knows its label: the running Reel's, else read off the word."""
    return (COLOUR[NOW] if NOW else COLOUR[derive({'label': label})]) if on() else old


def unsure(job, story=None):
    """True for a report, rumour or leak, whatever its label says."""
    return derive(job, story) in UNSURE


def label_problem(label, *ds):
    """Why this label is refused for this kind of news, or None."""
    if not on() or str(label or '').strip() not in ('رسمي', 'تقرير'):
        return None
    for d in ds:                                 # the job's own kind first, then the story's
        for k in ('kind_news', 'kind'):
            kind = str((d or {}).get(k) or '').strip().lower()
            want = KIND_LABEL.get(kind)
            if want in MUST:
                return (f'label «{label}» on a story of kind "{kind}": the label says the kind of news, «{want}»; how '
                        'sure it is goes in "certainty" (confirmed, reported, unverified, ours, breaking). Not that '
                        'kind of news: correct kind_news')
    return None


def opens_right(word, label, certainty):
    """A post may open on the Reel's label or on the word for the same certainty («تقرير: ...» on an amber «تأجيل»)."""
    return word == label or RUNG.get(word) == certainty


OPENING = re.compile(r'\s*(' + '|'.join(sorted(map(re.escape, LABELS), key=len, reverse=True)) + r')\s*:')
