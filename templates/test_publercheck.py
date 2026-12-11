"""publercheck on the 23 Nov captions (inKONBINI posted twice; the day's GTA VI stories were all different news)."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import publercheck as P

V1 = ('لعبة inKONBINI تفوز بجائزة DevGAMM Choice\n\nحسب بيان رسمي، فازت لعبة inKONBINI: One Store. Many Stories بجائزة '
      'DevGAMM Choice في حفل DevGAMM Awards 2026 الذي أقيم في لشبونة يوم 18 نوفمبر.')
V2 = ('تقرير: فازت لعبة inKONBINI: One Store. Many Stories بجائزة DevGAMM Choice في حفل DevGAMM Awards في لشبونة يوم 18 '
      'نوفمبر، مع عرض خاص على النسخة المطبوعة المحدودة. المصدر: Games Press.')
NEURA = ('مشارك في تجارب Neuralink يلعب GTA VI بعقله\n\nذكر موقع آي جي إن (IGN) أن شركة Neuralink نشرت مقطعا لمشارك في '
         'تجاربها السريرية يلعب GTA VI بعقله فقط عبر شريحة مزروعة في دماغه.')
MEMO = ('ذكر موقع آي جي إن (IGN) أن مطورا في روكستار (Rockstar Games) كرّم والدته الراحلة بنصب تذكاري داخل لعبة GTA VI يمكن '
        'للاعبين زيارته شمال بلدة Hamlet.')


def post(text, state, labels=(), media=()):
    return {'caption': text, 'status': state, 'labels': list(labels), 'media': [{'name': m} for m in media],
            'channel': 'Instagram', 'when': 'Mon, Nov 23 at 12:30 PM UTC+4'}


def test_same_news_published_stops():
    act, line = P.verdict('s2', 'inkonbini-v2', 'inKONBINI: One Store. Many Stories', V2, [post(V1, 'Published')])
    assert act == 'stop' and 'already published' in line


def test_different_gta_news_prepares():
    act, _ = P.verdict('s', 'gta-vi-developer-memorial-mother-ign', 'GTA VI', MEMO, [post(NEURA, 'Published')])
    assert act == 'prepare'


def test_same_story_scheduled_replaces():
    p = post(V1, 'Scheduled', labels=['story:inkonbini-devgamm-choice-award-games-press'])
    act, _ = P.verdict('s', 'inkonbini-devgamm-choice-award-games-press', 'inKONBINI', V2, [p])
    assert act == 'replace'


def test_same_story_by_media_published_is_offered_not_posted():
    p = post('x', 'Published', media=['inkonbini-devgamm-choice-award-games-press-reel-v1.mp4'])
    act, line = P.verdict('s', 'inkonbini-devgamm-choice-award-games-press', 'inKONBINI', V2, [p])
    assert act == 'offer' and 'desk board' in line


def test_same_news_scheduled_under_other_story_stops():
    act, line = P.verdict('s2', 'other-job', 'inKONBINI', V2, [post(V1, 'Scheduled')])
    assert act == 'stop' and 'already scheduled' in line


def test_thresholds():
    assert P.similarity(V1, V2) >= P.SAME_NEWS
    assert P.similarity(NEURA, MEMO) < P.SAME_NEWS


# Overwatch Hudson, 6 Dec 2026: one Reel posted at 10:51 and 13:00 Dubai under two story names.
HUD = ('رسمي: عرض لعب جديد للبطل Hudson في Overwatch\n\nنُشر العرض الرسمي على قناتي PlayStation وXbox، ويقدّم البطل '
       'الجديد في لعبة Overwatch من بليزارد (Blizzard). وبحسب خارطة بليزارد، سيصل Hudson مع الموسم السادس في 8 ديسمبر.')
HUD_OTHER = ('تقرير: Overwatch تكشف عن Hudson، بطلها الجديد\n\nذكر موقع بوليغون (Polygon) أن بليزارد (Blizzard) كشفت عن '
             'البطل الجديد في أول عرض له، وهو روبوت محقق يحمل مسدسًا.')
OW_OTHER = ('رسمي: Overwatch تضيف خريطة جديدة اسمها Aatlis مع تحديث منتصف الموسم، بحسب بليزارد (Blizzard).')


def test_same_story_other_name_live_is_offered():
    live = post(HUD, 'Published', labels=['story:2026-12-06-overwatch-hudson-gameplay-trailer-season-6-dec-8'])
    act, _ = P.verdict('overwatch-hudson-gameplay-trailer-season-6', 'overwatch-hudson-gameplay-trailer-season-6',
                       'Overwatch', HUD, [live])
    assert act == 'offer'


def test_same_game_and_topic_other_story_stops_unless_update():
    live = post(HUD_OTHER, 'Published', labels=['story:2026-12-03-overwatch-hudson-new-hero-reveal-polygon-v2'])
    act, _ = P.verdict('2026-12-06-overwatch-hudson-trailer', 'overwatch-hudson-trailer', 'Overwatch', HUD, [live])
    assert act == 'stop'
    act, line = P.verdict('2026-12-06-overwatch-hudson-trailer', 'overwatch-hudson-trailer', 'Overwatch', HUD, [live],
                          update={'new': 'the first gameplay trailer and the Season 6 date'})
    assert act == 'update' and 'gameplay trailer' in line


def test_same_game_other_topic_prepares():
    live = post(OW_OTHER, 'Published', labels=['story:2026-12-05-overwatch-aatlis-map'])
    act, _ = P.verdict('2026-12-06-overwatch-hudson-trailer', 'overwatch-hudson-trailer', 'Overwatch', HUD, [live])
    assert act == 'prepare'


def test_topic_terms_skip_companies_and_platforms():
    assert P.topic_terms(HUD, 'Overwatch') == {'hudson'}


def _live(text, label, when):
    return {'caption': text, 'status': 'Published', 'labels': [label], 'channel': 'Instagram', 'when': when}


def test_gate_case_hudson_13_00():
    import datetime as dt
    now = dt.datetime(2026, 12, 6, 9, 5, tzinfo=dt.timezone.utc)
    old = _live(OW_OTHER, 'story:2026-12-04-overwatch-aatlis-map', 'Fri, Dec 4 at 1:35 AM UTC+4')
    live = _live(HUD, 'story:2026-12-06-overwatch-hudson-gameplay-trailer-season-6-dec-8', 'Sun, Dec 6 at 10:51 AM UTC+4')
    sid = '2026-12-06-overwatch-hudson-gameplay-trailer-season-6'
    assert P.gate(sid, 'schedule', [old, live], 'Overwatch', HUD, now=now, write=False)[0] == 'offer'
    assert P.gate(sid, 'schedule', [live], 'Overwatch', HUD, now=now, write=False)[0] == 'stop'      # 2 h read only
    assert P.gate('overwatch-hudson-gameplay-trailer-season-6', 'schedule', [old, live], 'Overwatch', HUD, now=now,
                  write=False)[0] == 'stop'                                                          # no date prefix


def test_same_game_other_fact_is_followup():
    """11 Dec 2026: the GOTY Reel was held as a duplicate of the Iraq ban story; both spell out Grand Theft Auto VI."""
    ban = 'رسمي: حظرت هيئة الإعلام في العراق لعبة Grand Theft Auto VI من روكستار (Rockstar Games) بحسب IGN Middle East.'
    goty = 'رسمي: فازت Grand Theft Auto VI من روكستار (Rockstar Games) بجائزة لعبة العام في The Game Awards 2026.'
    posts = [{'state': 'published', 'at': '2026-12-10T03:40:00Z', 'text': ban, 'labels': ['story:iraq-bans-gta-6'],
              'network': 'instagram'}]
    act, line = P.verdict('2026-12-11-tga-2026-game-of-the-year-gta-vi', 'tga-2026-game-of-the-year-gta-vi',
                          'GTA VI', goty, posts)
    assert act == 'prepare' and 'follow-up' in line
