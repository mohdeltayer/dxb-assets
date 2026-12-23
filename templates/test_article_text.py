"""Article text only (Mohammad, 15 Dec 2026): reader comments are never a source, for facts or for the risk level.

The Push Square Until Dawn 2 page (saved 15 Dec 2026, ops/replay/fixtures) is read with sourcetext.article(); the
article's own paragraphs, including the closing ones an unclosed «Related Articles» box swallows, must be there, and no
comment, author bio, related headline or follow button. A reader comment carrying a risk word must not change the
risk level. Run: python3 -m pytest templates/test_article_text.py -q   (or python3 templates/test_article_text.py)
"""
import gzip
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sourcetext as ST  # noqa: E402
import risk  # noqa: E402

FIX = os.path.join(os.path.dirname(HERE), 'ops', 'replay', 'fixtures', 'pushsquare-until-dawn-2-30fps.html.gz')
COMMENT = ('<article class="comment"><div class="body"><p>This is harassment of the fans, the studio should be sued '
           'for defamation and the allegations against them are true, everyone knows it.</p></div></article>')


def page():
    return gzip.open(FIX, 'rt', encoding='utf-8', errors='replace').read()


def test_article_body_whole():
    a = ST.article(page())
    assert a.startswith('Until Dawn 2 Is a 30fps-Only Game on Base PS5 and PS5 Pro')
    assert 'the target frame rate for all PS5 consoles is 30 frames per second' in a
    assert '66GB download size' in a
    assert '28th January 2027 release on PS5' in a          # closing paragraph inside the unclosed related box
    assert 'A post-launch update added a Performance Mode' in a


def test_no_comments_or_furniture():
    a = ST.article(page())
    for junk in ("I'm not playing 30FPS", 'Plus 95 hours of gta 6', 'Liam grew up', 'Subscribe to Push Square',
                 'Stage Tour Song List', 'Related Articles'):
        assert junk not in a, junk


def test_comment_never_changes_risk():
    html = page()
    with_comment = html.replace('</body>', COMMENT + '</body>', 1)
    i = html.find('<article class="comment')          # also inside the page's own comment thread
    if i > 0:
        with_comment = with_comment[:i] + COMMENT + with_comment[i:]
    a, b = ST.article(html), ST.article(with_comment)
    assert a == b
    assert 'harassment' not in b.lower()
    assert risk.EXCEPTIONAL.search(b) is None
    assert not any(p.search(b) for _, p in risk.RISKY if 'harass' in p.pattern)


if __name__ == '__main__':
    for f in (test_article_body_whole, test_no_comments_or_furniture, test_comment_never_changes_risk):
        f()
        print('ok', f.__name__)
