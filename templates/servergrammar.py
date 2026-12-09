#!/usr/bin/env python3
"""The grammar stage run by the server on a slip that has none (Mohammad, 9 Dec 2026).

Case: Production 2 runs unattended every hour and writes slips, but its grammar-stamp step is denied in those runs, so
the server refused every slip and nothing was built. The stage now belongs to the server: slip.server_grammar calls
review() on every incoming slip that carries no grammar_review, and the slip is built, never dropped.

With ANTHROPIC_API_KEY on the runner: the texts go to a model with the house rules (the arabic-grammar-review skill and
arabic/house-glossary.md, read fresh from the repository each time). Its required edits are applied field by field (the
corrected text, never a rewrite: a field whose correction changes a number, a Latin name or a link is kept as written
and noted). Without the key: nothing is sent; the caller runs the mechanical house pass (slip.autofix) and stamps
"server-mechanical" with the note that the model review did not run.

    review(slip) -> (slip, edits, by, why)
"""
import json
import os
import re
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MODEL = os.environ.get('GRAMMAR_MODEL', 'claude-sonnet-5-5')
TIMEOUT = 90


def _read(path, limit=60000):
    try:
        return open(os.path.join(ROOT, path), encoding='utf-8').read()[:limit]
    except OSError:
        return ''


def _fields(slip):
    import slip as S
    return [f for f in S.grammar_fields(slip) if str(slip.get(f) or '').strip()]


KEEP = re.compile(r'[A-Za-z][A-Za-z0-9&:\'.+-]*(?:\s+[A-Za-z0-9&:\'.+-]+)*|\d[\d.,:]*|https?://\S+')


def _safe(before, after):
    """A correction may not change the numbers, Latin names or links (the skill's own rule)."""
    return sorted(KEEP.findall(before)) == sorted(KEEP.findall(after))


def review(slip):
    key = os.environ.get('ANTHROPIC_API_KEY')
    if not key:
        return slip, 0, 'server-mechanical', ('model review not run: no ANTHROPIC_API_KEY on the server; the mechanical '
                                              'house pass only (Latin-first lines, digits, dashes, hashtags)')
    fields = _fields(slip)
    texts = {f: str(slip.get(f)) for f in fields}
    rules = (_read('.claude/skills/arabic-grammar-review/SKILL.md', 20000) + '\n\n# House glossary\n' +
             _read('arabic/house-glossary.md', 40000))
    prompt = ('You are the arabic-grammar-review stage for Digital Lounge. Follow these rules exactly.\n\n' + rules +
              '\n\nReview each text below. Return one JSON object only: {"<field>": {"corrected_text": "...", '
              '"required_edits": [{"original": "...", "proposed": "...", "explanation": "..."}]}} for every field. '
              'Apply required edits only; a correct text comes back unchanged.\n\nTEXTS:\n' +
              json.dumps(texts, ensure_ascii=False, indent=1))
    req = urllib.request.Request('https://api.anthropic.com/v1/messages', method='POST',
                                 data=json.dumps({'model': MODEL, 'max_tokens': 8000,
                                                  'messages': [{'role': 'user', 'content': prompt}]}).encode('utf-8'),
                                 headers={'x-api-key': key, 'anthropic-version': '2023-06-01',
                                          'content-type': 'application/json'})
    out = json.loads(urllib.request.urlopen(req, timeout=TIMEOUT).read().decode('utf-8'))
    txt = ''.join(b.get('text', '') for b in out.get('content') or [] if b.get('type') == 'text')
    m = re.search(r'\{.*\}', txt, re.S)
    got = json.loads(m.group(0)) if m else {}
    edits, kept = 0, []
    for f in fields:
        r = got.get(f) or {}
        new = r.get('corrected_text')
        if not isinstance(new, str) or not new.strip() or new == texts[f]:
            continue
        if not _safe(texts[f], new):
            kept.append(f)
            continue
        slip[f] = new
        edits += len(r.get('required_edits') or []) or 1
    why = f'model review ({MODEL}) on {len(fields)} field(s)' + (f'; kept as written (a name or number would change): '
                                                                 f'{", ".join(kept)}' if kept else '')
    return slip, edits, 'server-grammar', why
